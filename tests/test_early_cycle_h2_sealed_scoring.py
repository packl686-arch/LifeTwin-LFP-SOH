from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from lifetwin.experiments.early_cycle_commitment import (
    COMMITMENT_COLUMNS,
    write_prediction_commitment,
)
from lifetwin.experiments.early_cycle_h2_sealed_scoring import (
    H2SealedScoringError,
    score_h2_prediction_commitment,
    validate_h2_sealed_score_package,
)
from lifetwin.experiments.early_cycle_sealed_scoring import (
    TRUTH_COLUMNS,
    write_synthetic_sealed_truth_package,
)


def _prediction_table(prefix: int, *, joint_equals_ambiguity: bool = False) -> pd.DataFrame:
    rows: list[dict[str, object]] = []
    risk_by_index: list[tuple[float, int]] = []
    values: list[tuple[float, float, float, float]] = []
    for index in range(30):
        ambiguity = ((index * 7) % 30) / 29
        domain = ((index * 11) % 30) / 29
        uncertainty = ((index * 13) % 30) / 29
        joint = (
            ambiguity
            if joint_equals_ambiguity
            else 0.5 * ambiguity + 0.25 * domain + 0.25 * uncertainty
        )
        values.append((ambiguity, domain, uncertainty, joint))
        risk_by_index.append((joint, index))
    accepted = {index for _, index in sorted(risk_by_index)[:24]}
    for index, (ambiguity, domain, uncertainty, joint) in enumerate(values):
        truth = 300.0 + index
        prediction = truth * np.exp(0.01 + 0.25 * joint)
        rows.append(
            {
                "opaque_cell_id": f"SYNTHETIC_OPAQUE_{index:03d}",
                "prefix_p": prefix,
                "predicted_l80_cycle": prediction,
                "lower_l80_cycle": prediction * 0.8,
                "upper_l80_cycle": prediction * 1.2,
                "uncertainty_log_scale": uncertainty,
                "ambiguity_percentile": ambiguity,
                "domain_percentile": domain,
                "joint_risk_score": joint,
                "decision": "accept" if index in accepted else "abstain",
                "decision_reason": (
                    "target_unlabeled_batch_rank"
                    if index in accepted
                    else "higher_frozen_joint_risk"
                ),
            }
        )
    return pd.DataFrame(rows, columns=COMMITMENT_COLUMNS)


def _truth_table() -> pd.DataFrame:
    rows: list[dict[str, object]] = []
    for prefix in (50, 100):
        for index in range(30):
            observed = index < 27
            rows.append(
                {
                    "opaque_cell_id": f"SYNTHETIC_OPAQUE_{index:03d}",
                    "prefix_p": prefix,
                    "event_observed": observed,
                    "is_right_censored": not observed,
                    "l80_cycle": 300.0 + index if observed else None,
                    "followup_cycle": 300.0 + index if observed else 250.0,
                }
            )
    return pd.DataFrame(rows, columns=TRUTH_COLUMNS)


def _commitment_config(commitment_id: str) -> dict[str, object]:
    return {
        "commitment_id": commitment_id,
        "created_at_utc": "2026-08-23T05:00:00.000Z",
        "design_lock_file_sha256": "a" * 64,
        "development_release_plan_file_sha256": "b" * 64,
        "model_configuration_sha256": "c" * 64,
        "score_configuration_sha256": "d" * 64,
        "code_bundle_sha256": "e" * 64,
        "environment_lock_sha256": "f" * 64,
        "tie_break_seed": 2026082391,
        "threshold_scenario": "target_unlabeled_batch_ranking",
        "target_selective_coverage": 0.8,
    }


def _scoring_config(commitment_id: str, run_id: str) -> dict[str, object]:
    return {
        "scoring_run_id": run_id,
        "created_at_utc": "2026-08-23T05:01:00.000Z",
        "commitment_id": commitment_id,
        "tie_break_seed": 2026082391,
        "random_rejection_seed": 2026082381,
        "random_rejection_permutations": 1000,
        "target_selective_coverage": 0.8,
        "nominal_interval_coverage": 0.9,
        "primary_error": "absolute_natural_log_L80_error",
        "primary_evaluation_population": (
            "observed_L80_after_landmark_complete_cases"
        ),
        "right_censored_policy": (
            "retain_counts_never_extrapolate_exclude_from_primary_metrics"
        ),
        "output_policy": "aggregate_only_no_cell_ids_no_individual_outcomes",
    }


def _packages(
    tmp_path: Path,
    *,
    commitment_id: str = "synthetic_h2_v0",
    joint_equals_ambiguity: bool = False,
) -> tuple[Path, Path]:
    commitment = tmp_path / f"prediction_commitment_{commitment_id}"
    write_prediction_commitment(
        {
            50: _prediction_table(
                50, joint_equals_ambiguity=joint_equals_ambiguity
            ),
            100: _prediction_table(
                100, joint_equals_ambiguity=joint_equals_ambiguity
            ),
        },
        commitment,
        commitment_config=_commitment_config(commitment_id),
        execution_scope="synthetic_test",
    )
    truth = tmp_path / "sealed_truth_synthetic_h2_truth_v0"
    write_synthetic_sealed_truth_package(
        _truth_table(),
        truth,
        truth_package_id="synthetic_h2_truth_v0",
        created_at_utc="2026-08-23T05:00:30.000Z",
    )
    return commitment, truth


def test_h2_sealed_synthetic_score_is_aggregate_only_and_valid(tmp_path: Path) -> None:
    commitment, truth = _packages(tmp_path)
    output = tmp_path / "sealed_h2_score_synthetic_h2_score_v0"

    manifest = score_h2_prediction_commitment(
        commitment,
        truth,
        output,
        scoring_config=_scoring_config(
            "synthetic_h2_v0", "synthetic_h2_score_v0"
        ),
        execution_scope="synthetic_test",
    )
    report = validate_h2_sealed_score_package(output)
    metrics = json.loads(
        (output / "aggregate_metrics.json").read_text(encoding="utf-8")
    )

    assert report["machine_h2_score_valid"] is True
    assert report["rerun_authorized_by_validation"] is False
    assert manifest["assertions"]["aggregate_only_output"] is True
    assert metrics["h2_overall_support_rule"] == "both_primary_landmarks_must_pass"
    assert metrics["h2_overall_support_rule_passed"] is True
    assert metrics["h2_prefix_reports"]["50"]["observed_event_count"] == 27
    assert metrics["claims_boundary"]["external_confirmation_claim_allowed"] is False
    output_text = "".join(path.read_text(encoding="utf-8") for path in output.iterdir())
    assert "SYNTHETIC_OPAQUE_" not in output_text


def test_h2_sealed_negative_result_is_reported_without_redefinition(
    tmp_path: Path,
) -> None:
    commitment, truth = _packages(tmp_path, joint_equals_ambiguity=True)
    output = tmp_path / "sealed_h2_score_synthetic_h2_score_v0"

    score_h2_prediction_commitment(
        commitment,
        truth,
        output,
        scoring_config=_scoring_config(
            "synthetic_h2_v0", "synthetic_h2_score_v0"
        ),
        execution_scope="synthetic_test",
    )
    metrics = json.loads(
        (output / "aggregate_metrics.json").read_text(encoding="utf-8")
    )

    assert metrics["h2_overall_support_rule_passed"] is False
    comparison = metrics["h2_prefix_reports"]["50"][
        "joint_vs_single_method_comparisons"
    ]["ambiguity_only"]
    assert comparison["frozen_per_baseline_rule_passed"] is False


def test_h2_real_scope_checks_authorization_before_truth_open(tmp_path: Path) -> None:
    with pytest.raises(H2SealedScoringError, match="before truth open"):
        score_h2_prediction_commitment(
            tmp_path / "missing_commitment",
            tmp_path / "missing_truth",
            tmp_path / "sealed_h2_score_synthetic_h2_score_v0",
            scoring_config=_scoring_config(
                "synthetic_h2_v0", "synthetic_h2_score_v0"
            ),
            execution_scope="authorized_one_time_h2_scoring",
        )


def test_h2_commitment_tampering_blocks_scoring(tmp_path: Path) -> None:
    commitment, truth = _packages(tmp_path)
    with (commitment / "predictions_p050.csv").open("a", encoding="utf-8") as stream:
        stream.write("\n")

    with pytest.raises(H2SealedScoringError, match="commitment is invalid"):
        score_h2_prediction_commitment(
            commitment,
            truth,
            tmp_path / "sealed_h2_score_synthetic_h2_score_v0",
            scoring_config=_scoring_config(
                "synthetic_h2_v0", "synthetic_h2_score_v0"
            ),
            execution_scope="synthetic_test",
        )


def test_h2_score_refuses_overwrite(tmp_path: Path) -> None:
    commitment, truth = _packages(tmp_path)
    output = tmp_path / "sealed_h2_score_synthetic_h2_score_v0"
    config = _scoring_config("synthetic_h2_v0", "synthetic_h2_score_v0")
    score_h2_prediction_commitment(
        commitment,
        truth,
        output,
        scoring_config=config,
        execution_scope="synthetic_test",
    )

    with pytest.raises(FileExistsError, match="refusing to overwrite"):
        score_h2_prediction_commitment(
            commitment,
            truth,
            output,
            scoring_config=config,
            execution_scope="synthetic_test",
        )
