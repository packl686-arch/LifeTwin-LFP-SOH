from __future__ import annotations

import json
from pathlib import Path
import re
from typing import Mapping

import numpy as np
import pandas as pd

from lifetwin.data.integrity import canonical_json_sha256
from lifetwin.evaluation.selective import (
    absolute_log_lifetime_error,
    hashed_tie_breakers,
    selective_risk_curve,
)
from lifetwin.experiments.early_cycle_commitment import (
    _validate_config as _validate_commitment_config,
)
from lifetwin.experiments.early_cycle_h1 import (
    FROZEN_BOOTSTRAP_RESAMPLES,
    FROZEN_BOOTSTRAP_SEED,
    FROZEN_TIE_BREAK_SEED,
)
from lifetwin.experiments.early_cycle_h2 import (
    FROZEN_TARGET_SELECTIVE_COVERAGE,
    H2_JOINT_METHOD_ID,
    H2_SINGLE_METHOD_IDS,
    _sampled_curves,
)
from lifetwin.experiments.early_cycle_sealed_scoring import (
    _eligible_index_sha256,
    _load_commitment_tables,
    _paired_prefix_summary,
    _read_sealed_truth,
    _score_prefix,
    _sha256_file,
    _validate_scoring_config,
)


H2_SEALED_SCORE_SCHEMA_VERSION = "lifetwin.h2_sealed_score.v0.1"
H2_SEALED_SCORE_FILENAMES = frozenset(
    {"aggregate_metrics.json", "scoring_manifest.json", "hashes.sha256"}
)
H2_SEALED_METHOD_COLUMNS = {
    "ambiguity_only": "ambiguity_percentile",
    "domain_only": "domain_percentile",
    "uncertainty_only": "uncertainty_log_scale",
    H2_JOINT_METHOD_ID: "joint_risk_score",
}
_SHA256 = re.compile(r"^[0-9a-f]{64}$")


class H2SealedScoringError(ValueError):
    """Raised when aggregate-only one-time H2 scoring is not safe."""


def _read_commitment_config(package: Path) -> dict[str, object]:
    payload = json.loads(
        (package / "commitment_config.json").read_text(encoding="utf-8")
    )
    content_hash = payload.pop("commitment_config_content_sha256", None)
    truth_fields_present = payload.pop("truth_fields_present", None)
    individual_outcomes_present = payload.pop("individual_outcomes_present", None)
    config = _validate_commitment_config(payload)
    if canonical_json_sha256(config) != content_hash:
        raise H2SealedScoringError("commitment configuration content hash changed")
    if truth_fields_present is not False or individual_outcomes_present is not False:
        raise H2SealedScoringError("commitment configuration contains outcome access")
    return config


def _authorize_before_truth_open(
    commitment_directory: Path,
    truth_directory: Path,
    *,
    config: Mapping[str, object],
    execution_scope: str,
    scoring_authorization_receipt: Mapping[str, str] | None,
) -> str:
    if execution_scope == "synthetic_test":
        return "SYNTHETIC_H2_SCORING_ONLY"
    if execution_scope != "authorized_one_time_h2_scoring":
        raise H2SealedScoringError("unsupported H2 sealed scoring scope")
    required = {
        "scoring_authorization_id",
        "scoring_authorization_file_sha256",
        "prediction_commitment_manifest_file_sha256",
        "sealed_truth_manifest_file_sha256",
        "eligible_opaque_id_index_sha256",
        "h2_scoring_code_file_sha256",
        "analysis_code_supplement_lock_file_sha256",
        "scoring_config_content_sha256",
    }
    if scoring_authorization_receipt is None or set(
        scoring_authorization_receipt
    ) != required:
        raise H2SealedScoringError(
            "one-time H2 scoring requires an exact authorization before truth open"
        )
    if not str(scoring_authorization_receipt["scoring_authorization_id"]).strip():
        raise H2SealedScoringError("H2 scoring authorization ID cannot be empty")
    for field in required - {"scoring_authorization_id"}:
        if not _SHA256.fullmatch(str(scoring_authorization_receipt[field])):
            raise H2SealedScoringError(f"{field} is not a SHA-256 digest")
    supplement_lock = (
        Path(__file__).resolve().parents[3]
        / "research"
        / "early_cycle_shift"
        / "ANALYSIS_CODE_SUPPLEMENT_LOCK_V2_20260823.json"
    )
    if not supplement_lock.is_file():
        raise H2SealedScoringError("H2 analysis supplement lock is missing")
    expected = {
        "prediction_commitment_manifest_file_sha256": _sha256_file(
            commitment_directory / "commitment_manifest.json"
        ),
        "sealed_truth_manifest_file_sha256": _sha256_file(
            truth_directory / "truth_manifest.json"
        ),
        "h2_scoring_code_file_sha256": _sha256_file(Path(__file__)),
        "analysis_code_supplement_lock_file_sha256": _sha256_file(
            supplement_lock
        ),
        "scoring_config_content_sha256": canonical_json_sha256(config),
    }
    for field, expected_hash in expected.items():
        if scoring_authorization_receipt[field] != expected_hash:
            raise H2SealedScoringError(f"H2 authorization binding changed: {field}")
    return str(scoring_authorization_receipt["scoring_authorization_id"])


def _compact_ranked_metrics(
    error: np.ndarray,
    score: np.ndarray,
    tie: np.ndarray,
) -> dict[str, object]:
    curve = selective_risk_curve(
        error,
        score,
        tie_breakers=tie,
        target_coverage=FROZEN_TARGET_SELECTIVE_COVERAGE,
    )
    return {
        "aurc": float(curve["aurc"]),
        "target_coverage_requested": float(curve["target_coverage_requested"]),
        "target_accepted_count": int(curve["target_accepted_count"]),
        "target_coverage_realized": float(curve["target_coverage_realized"]),
        "target_accepted_risk": float(curve["target_accepted_risk"]),
        "full_coverage_risk": float(curve["full_coverage_risk"]),
        "risk_score_tie_count": int(curve["risk_score_tie_count"]),
    }


def _h2_prefix_report(joined: pd.DataFrame) -> dict[str, object]:
    observed = joined[joined["event_observed"]].sort_values(
        "opaque_cell_id", kind="mergesort"
    )
    if len(observed) < 25:
        raise H2SealedScoringError("H2 sealed observed cohort is below 25")
    error = absolute_log_lifetime_error(
        observed["l80_cycle"], observed["predicted_l80_cycle"]
    )
    tie = hashed_tie_breakers(
        observed["opaque_cell_id"].tolist(), seed=FROZEN_TIE_BREAK_SEED
    )
    scores = {
        method_id: observed[column].to_numpy(dtype=float)
        for method_id, column in H2_SEALED_METHOD_COLUMNS.items()
    }
    ranked = {
        method_id: _compact_ranked_metrics(error, score, tie)
        for method_id, score in scores.items()
    }
    rng = np.random.default_rng(FROZEN_BOOTSTRAP_SEED)
    draws = rng.integers(
        0,
        len(observed),
        size=(FROZEN_BOOTSTRAP_RESAMPLES, len(observed)),
    )
    joint_aurc, joint_risk = _sampled_curves(
        error, scores[H2_JOINT_METHOD_ID], tie, draws
    )

    def interval(values: np.ndarray) -> dict[str, float]:
        return {
            "lower": float(np.quantile(values, 0.025)),
            "median": float(np.quantile(values, 0.5)),
            "upper": float(np.quantile(values, 0.975)),
        }

    comparisons: dict[str, object] = {}
    baseline_passes: list[bool] = []
    for baseline_id in H2_SINGLE_METHOD_IDS:
        baseline_aurc, baseline_risk = _sampled_curves(
            error, scores[baseline_id], tie, draws
        )
        aurc_delta = (
            ranked[H2_JOINT_METHOD_ID]["aurc"] - ranked[baseline_id]["aurc"]
        )
        risk_delta = (
            ranked[H2_JOINT_METHOD_ID]["target_accepted_risk"]
            - ranked[baseline_id]["target_accepted_risk"]
        )
        aurc_interval = interval(joint_aurc - baseline_aurc)
        risk_interval = interval(joint_risk - baseline_risk)
        point_better_both = bool(aurc_delta < 0 and risk_delta < 0)
        significant_one_without_point_worsening_other = bool(
            (aurc_interval["upper"] < 0 and risk_delta <= 0)
            or (risk_interval["upper"] < 0 and aurc_delta <= 0)
        )
        passes = point_better_both or significant_one_without_point_worsening_other
        baseline_passes.append(passes)
        comparisons[baseline_id] = {
            "joint_minus_baseline_aurc": float(aurc_delta),
            "joint_minus_baseline_80_percent_risk": float(risk_delta),
            "paired_bootstrap_aurc_delta": aurc_interval,
            "paired_bootstrap_80_percent_risk_delta": risk_interval,
            "point_better_on_both_metrics": point_better_both,
            "significant_on_one_without_point_worsening_other": (
                significant_one_without_point_worsening_other
            ),
            "frozen_per_baseline_rule_passed": passes,
            "negative_delta_favors_joint": True,
        }
    return {
        "eligible_case_count": len(joined),
        "observed_event_count": len(observed),
        "right_censored_count": int(joined["is_right_censored"].sum()),
        "ranked_complete_case_method_reports": ranked,
        "joint_vs_single_method_comparisons": comparisons,
        "paired_bootstrap": {
            "unit": "physical_cell_paired_across_methods",
            "resamples": FROZEN_BOOTSTRAP_RESAMPLES,
            "seed": FROZEN_BOOTSTRAP_SEED,
            "confidence_level": 0.95,
        },
        "h2_prefix_support_rule_passed": all(baseline_passes),
        "source_threshold_component_comparison": {
            "status": "not_estimable_from_v1_commitment",
            "reason": (
                "v1 commitment contains only the committed joint action and does not "
                "contain source-threshold actions for all single-score methods"
            ),
        },
    }


def score_h2_prediction_commitment(
    commitment_directory: str | Path,
    sealed_truth_directory: str | Path,
    output_directory: str | Path,
    *,
    scoring_config: Mapping[str, object],
    execution_scope: str,
    scoring_authorization_receipt: Mapping[str, str] | None = None,
) -> dict[str, object]:
    """Score H2 once, returning aggregates without any opaque cell identity."""
    try:
        config = _validate_scoring_config(scoring_config)
    except ValueError as exc:
        raise H2SealedScoringError(str(exc)) from exc
    commitment_path = Path(commitment_directory)
    truth_path = Path(sealed_truth_directory)
    output = Path(output_directory)
    expected_name = f"sealed_h2_score_{config['scoring_run_id']}"
    if output.name != expected_name:
        raise H2SealedScoringError("H2 score directory name changed")
    if output.exists() and any(output.iterdir()):
        raise FileExistsError(f"refusing to overwrite H2 score: {output}")
    authorization_id = _authorize_before_truth_open(
        commitment_path,
        truth_path,
        config=config,
        execution_scope=execution_scope,
        scoring_authorization_receipt=scoring_authorization_receipt,
    )
    try:
        commitment_tables, commitment_manifest = _load_commitment_tables(
            commitment_path
        )
        truth, truth_manifest = _read_sealed_truth(truth_path)
        commitment_config = _read_commitment_config(commitment_path)
    except (OSError, ValueError, KeyError, TypeError) as exc:
        raise H2SealedScoringError(str(exc)) from exc
    if config["commitment_id"] != commitment_manifest["commitment_id"] or config[
        "commitment_id"
    ] != commitment_config["commitment_id"]:
        raise H2SealedScoringError("H2 scoring commitment ID changed")
    if execution_scope == "synthetic_test" and (
        not truth["opaque_cell_id"].str.startswith("SYNTHETIC_OPAQUE_").all()
        or any(
            not table["opaque_cell_id"].str.startswith("SYNTHETIC_OPAQUE_").all()
            for table in commitment_tables.values()
        )
    ):
        raise H2SealedScoringError("synthetic H2 scoring accepts only synthetic IDs")
    if execution_scope == "authorized_one_time_h2_scoring":
        assert scoring_authorization_receipt is not None
        if scoring_authorization_receipt[
            "eligible_opaque_id_index_sha256"
        ] != truth_manifest["eligible_opaque_id_index_sha256"]:
            raise H2SealedScoringError("authorized H2 opaque-ID index changed")
    joined: dict[int, pd.DataFrame] = {}
    for prefix in (50, 100):
        prediction = commitment_tables[prefix]
        outcome = truth[truth["prefix_p"] == prefix]
        if set(prediction["opaque_cell_id"]) != set(outcome["opaque_cell_id"]):
            raise H2SealedScoringError(
                f"p{prefix} H2 commitment/truth identity sets differ"
            )
        joined[prefix] = prediction.merge(
            outcome,
            on=["opaque_cell_id", "prefix_p"],
            how="inner",
            validate="one_to_one",
        )
    h2_prefix = {
        str(prefix): _h2_prefix_report(joined[prefix]) for prefix in (50, 100)
    }
    h2_both = all(
        h2_prefix[str(prefix)]["h2_prefix_support_rule_passed"]
        for prefix in (50, 100)
    )
    metrics: dict[str, object] = {
        "schema_version": H2_SEALED_SCORE_SCHEMA_VERSION,
        "scoring_run_id": config["scoring_run_id"],
        "evaluation_role": "process_sealed_retrospective_holdout",
        "base_metric_prefix_reports": {
            str(prefix): _score_prefix(joined[prefix], config=config)
            for prefix in (50, 100)
        },
        "paired_prefix_report": _paired_prefix_summary(joined),
        "h2_prefix_reports": h2_prefix,
        "h2_overall_support_rule": "both_primary_landmarks_must_pass",
        "h2_overall_support_rule_passed": h2_both,
        "h2_failure_action": (
            "report_negative_result_and_do_not_change_weights_thresholds_or_holdout"
        ),
        "committed_threshold_scenario": commitment_config["threshold_scenario"],
        "claims_boundary": {
            "external_confirmation_claim_allowed": False,
            "source_threshold_all_method_comparison_claim_allowed": False,
            "individual_outcomes_returned": False,
            "right_censored_l80_extrapolated": False,
        },
    }
    output.mkdir(parents=True, exist_ok=True)
    (output / "aggregate_metrics.json").write_text(
        json.dumps(metrics, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    provenance: dict[str, object] = {
        "schema_version": H2_SEALED_SCORE_SCHEMA_VERSION,
        "scoring_run_id": config["scoring_run_id"],
        "created_at_utc": config["created_at_utc"],
        "execution_scope": execution_scope,
        "scoring_authorization_id": authorization_id,
        "commitment_id": commitment_manifest["commitment_id"],
        "truth_package_id": truth_manifest["truth_package_id"],
        "commitment_manifest_file_sha256": _sha256_file(
            commitment_path / "commitment_manifest.json"
        ),
        "truth_manifest_file_sha256": _sha256_file(
            truth_path / "truth_manifest.json"
        ),
        "eligible_opaque_id_index_sha256": _eligible_index_sha256(truth),
        "scoring_config_content_sha256": canonical_json_sha256(config),
        "h2_scoring_code_file_sha256": _sha256_file(Path(__file__)),
        "aggregate_metrics_file_sha256": _sha256_file(
            output / "aggregate_metrics.json"
        ),
        "assertions": {
            "authorization_checked_before_truth_csv_open": True,
            "commitment_validated_before_join": True,
            "precommitted_scores_used_without_refit": True,
            "aggregate_only_output": True,
            "cell_ids_or_individual_outcomes_written": False,
            "scoring_output_authorizes_rerun": False,
        },
    }
    manifest = {
        **provenance,
        "manifest_content_sha256": canonical_json_sha256(provenance),
    }
    (output / "scoring_manifest.json").write_text(
        json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    hashes = (
        f"{_sha256_file(output / 'aggregate_metrics.json')}  aggregate_metrics.json\n"
        f"{_sha256_file(output / 'scoring_manifest.json')}  scoring_manifest.json\n"
    )
    (output / "hashes.sha256").write_text(hashes, encoding="utf-8")
    return manifest


def validate_h2_sealed_score_package(
    package_directory: str | Path,
) -> dict[str, object]:
    package = Path(package_directory)
    issues: list[str] = []
    if not package.is_dir():
        issues.append("H2 sealed score directory is missing")
    else:
        observed = frozenset(path.name for path in package.iterdir())
        if observed != H2_SEALED_SCORE_FILENAMES:
            issues.append("H2 sealed score file inventory changed")
    if not issues:
        try:
            manifest = json.loads(
                (package / "scoring_manifest.json").read_text(encoding="utf-8")
            )
            payload = dict(manifest)
            content_hash = payload.pop("manifest_content_sha256", None)
            if canonical_json_sha256(payload) != content_hash:
                issues.append("H2 scoring manifest hash changed")
            if manifest.get("schema_version") != H2_SEALED_SCORE_SCHEMA_VERSION:
                issues.append("H2 scoring schema changed")
            declared: dict[str, str] = {}
            for line in (package / "hashes.sha256").read_text(
                encoding="utf-8"
            ).splitlines():
                parts = line.split()
                if len(parts) != 2:
                    issues.append("invalid H2 score hash line")
                else:
                    declared[parts[1]] = parts[0]
            if set(declared) != {"aggregate_metrics.json", "scoring_manifest.json"}:
                issues.append("H2 score hash inventory changed")
            for filename in declared:
                if declared[filename] != _sha256_file(package / filename):
                    issues.append(f"H2 score file hash changed: {filename}")
            if manifest.get("aggregate_metrics_file_sha256") != _sha256_file(
                package / "aggregate_metrics.json"
            ):
                issues.append("H2 aggregate metrics manifest hash changed")
            metrics = json.loads(
                (package / "aggregate_metrics.json").read_text(encoding="utf-8")
            )
            if metrics.get("schema_version") != H2_SEALED_SCORE_SCHEMA_VERSION:
                issues.append("H2 aggregate metric schema changed")
            if set(metrics.get("h2_prefix_reports", {})) != {"50", "100"}:
                issues.append("H2 aggregate prefix inventory changed")
        except (OSError, ValueError, KeyError, TypeError) as exc:
            issues.append(str(exc))
    return {
        "status": "valid" if not issues else "invalid",
        "machine_h2_score_valid": not issues,
        "issues": issues,
        "rerun_authorized_by_validation": False,
    }
