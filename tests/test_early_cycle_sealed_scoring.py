from __future__ import annotations

import json
from pathlib import Path

import pandas as pd
import pytest

from lifetwin.experiments.early_cycle_commitment import (
    COMMITMENT_COLUMNS,
    write_prediction_commitment,
)
from lifetwin.experiments.early_cycle_sealed_scoring import (
    TRUTH_COLUMNS,
    SealedScoringError,
    score_prediction_commitment,
    validate_sealed_score_package,
    validate_sealed_truth_package,
    write_synthetic_sealed_truth_package,
)


def _prediction_table(prefix: int, *, cells: int = 30) -> pd.DataFrame:
    rows = []
    for index in range(cells):
        prediction = 298.0 + index + (2.0 if prefix == 100 else 0.0)
        rows.append(
            {
                "opaque_cell_id": f"SYNTHETIC_OPAQUE_{index:03d}",
                "prefix_p": prefix,
                "predicted_l80_cycle": prediction,
                "lower_l80_cycle": prediction * 0.8,
                "upper_l80_cycle": prediction * 1.2,
                "uncertainty_log_scale": 0.1 + index * 0.001,
                "ambiguity_percentile": index / cells,
                "domain_percentile": index / cells,
                "joint_risk_score": index / cells,
                "decision": "accept" if index < 24 else "abstain",
                "decision_reason": (
                    "below_threshold" if index < 24 else "high_risk"
                ),
            }
        )
    return pd.DataFrame(rows, columns=COMMITMENT_COLUMNS)


def _commitment_config() -> dict[str, object]:
    return {
        "commitment_id": "synthetic_v0",
        "created_at_utc": "2026-08-23T00:00:00.000Z",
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


def _truth_table(*, cells: int = 30) -> pd.DataFrame:
    rows = []
    for prefix in (50, 100):
        for index in range(cells):
            observed = index < cells - 3
            rows.append(
                {
                    "opaque_cell_id": f"SYNTHETIC_OPAQUE_{index:03d}",
                    "prefix_p": prefix,
                    "event_observed": observed,
                    "is_right_censored": not observed,
                    "l80_cycle": 300.0 + index if observed else None,
                    "followup_cycle": 400.0 if observed else 250.0 + index,
                }
            )
    return pd.DataFrame(rows, columns=TRUTH_COLUMNS)


def _scoring_config() -> dict[str, object]:
    return {
        "scoring_run_id": "synthetic_score_v0",
        "created_at_utc": "2026-08-23T00:01:00.000Z",
        "commitment_id": "synthetic_v0",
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


def _packages(tmp_path: Path) -> tuple[Path, Path]:
    commitment = tmp_path / "prediction_commitment_synthetic_v0"
    write_prediction_commitment(
        {50: _prediction_table(50), 100: _prediction_table(100)},
        commitment,
        commitment_config=_commitment_config(),
        execution_scope="synthetic_test",
    )
    truth = tmp_path / "sealed_truth_synthetic_truth_v0"
    write_synthetic_sealed_truth_package(
        _truth_table(),
        truth,
        truth_package_id="synthetic_truth_v0",
        created_at_utc="2026-08-23T00:00:30.000Z",
    )
    return commitment, truth


def test_synthetic_sealed_scoring_emits_aggregate_only_package(
    tmp_path: Path,
) -> None:
    commitment, truth = _packages(tmp_path)
    output = tmp_path / "sealed_score_synthetic_score_v0"

    manifest = score_prediction_commitment(
        commitment,
        truth,
        output,
        scoring_config=_scoring_config(),
        execution_scope="synthetic_test",
    )
    report = validate_sealed_score_package(output)
    metrics = json.loads(
        (output / "aggregate_metrics.json").read_text(encoding="utf-8")
    )

    assert report["machine_score_valid"] is True
    assert report["rerun_authorized_by_validation"] is False
    assert manifest["assertions"]["aggregate_only_output"] is True
    assert metrics["prefix_reports"]["50"]["observed_event_count"] == 27
    assert metrics["prefix_reports"]["50"]["right_censored_count"] == 3
    assert metrics["paired_prefix_report"][
        "common_observed_physical_cell_count"
    ] == 27
    assert metrics["claims_boundary"]["external_confirmation_claim_allowed"] is False
    output_text = "".join(
        path.read_text(encoding="utf-8") for path in output.iterdir()
    )
    assert "SYNTHETIC_OPAQUE_" not in output_text
    assert "eligible_truth.csv" not in output_text


def test_sealed_truth_rejects_extrapolated_censored_l80(tmp_path: Path) -> None:
    attacked = _truth_table()
    censored_index = attacked.index[attacked["is_right_censored"]][0]
    attacked.loc[censored_index, "l80_cycle"] = 999.0

    with pytest.raises(SealedScoringError, match="cannot contain extrapolated"):
        write_synthetic_sealed_truth_package(
            attacked,
            tmp_path / "sealed_truth_synthetic_truth_v0",
            truth_package_id="synthetic_truth_v0",
            created_at_utc="2026-08-23T00:00:30.000Z",
        )


def test_commitment_tampering_blocks_scoring(tmp_path: Path) -> None:
    commitment, truth = _packages(tmp_path)
    with (commitment / "predictions_p050.csv").open(
        "a", encoding="utf-8"
    ) as stream:
        stream.write("\n")

    with pytest.raises(SealedScoringError, match="commitment is invalid"):
        score_prediction_commitment(
            commitment,
            truth,
            tmp_path / "sealed_score_synthetic_score_v0",
            scoring_config=_scoring_config(),
            execution_scope="synthetic_test",
        )


def test_identity_set_mismatch_blocks_scoring(tmp_path: Path) -> None:
    commitment = tmp_path / "prediction_commitment_synthetic_v0"
    write_prediction_commitment(
        {50: _prediction_table(50), 100: _prediction_table(100)},
        commitment,
        commitment_config=_commitment_config(),
        execution_scope="synthetic_test",
    )
    attacked = _truth_table()
    attacked.loc[attacked["opaque_cell_id"] == "SYNTHETIC_OPAQUE_029", "opaque_cell_id"] = (
        "SYNTHETIC_OPAQUE_REPLACED"
    )
    truth = tmp_path / "sealed_truth_synthetic_truth_v0"
    write_synthetic_sealed_truth_package(
        attacked,
        truth,
        truth_package_id="synthetic_truth_v0",
        created_at_utc="2026-08-23T00:00:30.000Z",
    )

    with pytest.raises(SealedScoringError, match="identity sets differ"):
        score_prediction_commitment(
            commitment,
            truth,
            tmp_path / "sealed_score_synthetic_score_v0",
            scoring_config=_scoring_config(),
            execution_scope="synthetic_test",
        )


def test_real_scope_checks_authorization_before_truth_open(tmp_path: Path) -> None:
    with pytest.raises(SealedScoringError, match="before truth open"):
        score_prediction_commitment(
            tmp_path / "missing_commitment",
            tmp_path / "missing_truth",
            tmp_path / "sealed_score_synthetic_score_v0",
            scoring_config=_scoring_config(),
            execution_scope="authorized_one_time_scoring",
        )


def test_truth_and_score_tampering_are_detected(tmp_path: Path) -> None:
    commitment, truth = _packages(tmp_path)
    output = tmp_path / "sealed_score_synthetic_score_v0"
    score_prediction_commitment(
        commitment,
        truth,
        output,
        scoring_config=_scoring_config(),
        execution_scope="synthetic_test",
    )
    with (truth / "eligible_truth.csv").open("a", encoding="utf-8") as stream:
        stream.write("\n")
    with (output / "aggregate_metrics.json").open("a", encoding="utf-8") as stream:
        stream.write("\n")

    truth_report = validate_sealed_truth_package(truth)
    score_report = validate_sealed_score_package(output)

    assert truth_report["machine_truth_package_valid"] is False
    assert score_report["machine_score_valid"] is False


def test_sealed_score_refuses_overwrite(tmp_path: Path) -> None:
    commitment, truth = _packages(tmp_path)
    output = tmp_path / "sealed_score_synthetic_score_v0"
    score_prediction_commitment(
        commitment,
        truth,
        output,
        scoring_config=_scoring_config(),
        execution_scope="synthetic_test",
    )

    with pytest.raises(FileExistsError, match="refusing to overwrite"):
        score_prediction_commitment(
            commitment,
            truth,
            output,
            scoring_config=_scoring_config(),
            execution_scope="synthetic_test",
        )
