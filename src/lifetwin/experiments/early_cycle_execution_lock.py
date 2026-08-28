from __future__ import annotations

import hashlib
import json
from pathlib import Path
import re
from typing import Mapping

from lifetwin.data.integrity import canonical_json_sha256
from lifetwin.experiments.early_cycle_analysis_lock_v2 import (
    validate_analysis_code_supplement_lock_v2,
)
from lifetwin.experiments.early_cycle_h1 import FROZEN_MODEL_SEEDS
from lifetwin.experiments.early_cycle_robustness import (
    FROZEN_ROBUSTNESS_SEEDS,
    ROBUSTNESS_SCENARIOS,
)
from lifetwin.features.early_cycle_relative_retention import (
    RELATIVE_RETENTION_RULE_ID,
)


EXECUTION_LOCK_SCHEMA_VERSION = (
    "lifetwin.authorized_execution_supplement_lock.v0.5"
)
EXECUTION_LOCK_FILENAME = "AUTHORIZED_EXECUTION_SUPPLEMENT_LOCK_V5_20260823.json"
EXECUTION_LOCK_ID = "AUTHORIZED_EARLY_CYCLE_EXECUTION_SUPPLEMENT_V5_20260823"
PREPARED_MANIFEST_RELATIVE_PATH = (
    "research/early_cycle_shift/authorized_runs/"
    "USER_EXPLICIT_TRAIN_AUTHORIZATION_20260823_064022Z/"
    "formal_development_v0/prepared_inputs_v1/prepare_manifest.json"
)
EXPECTED_ARTIFACT_PATHS = {
    "previous_execution_lock_v4": (
        "research/early_cycle_shift/"
        "AUTHORIZED_EXECUTION_SUPPLEMENT_LOCK_V4_20260823.json"
    ),
    "previous_execution_lock_v3": (
        "research/early_cycle_shift/"
        "AUTHORIZED_EXECUTION_SUPPLEMENT_LOCK_V3_20260823.json"
    ),
    "previous_execution_lock_v2": (
        "research/early_cycle_shift/"
        "AUTHORIZED_EXECUTION_SUPPLEMENT_LOCK_V2_20260823.json"
    ),
    "previous_execution_lock_v1": (
        "research/early_cycle_shift/"
        "AUTHORIZED_EXECUTION_SUPPLEMENT_LOCK_V1_20260823.json"
    ),
    "base_protocol_freeze": (
        "research/early_cycle_shift/PROTOCOL_FREEZE_RECORD_V1_20260823.json"
    ),
    "analysis_lock_v2": (
        "research/early_cycle_shift/ANALYSIS_CODE_SUPPLEMENT_LOCK_V2_20260823.json"
    ),
    "protocol_amendment_v4": (
        "research/early_cycle_shift/PROTOCOL_AMENDMENT_V4_20260823.json"
    ),
    "protocol_amendment_v5": (
        "research/early_cycle_shift/PROTOCOL_AMENDMENT_V5_20260823.json"
    ),
    "protocol_amendment_v6": (
        "research/early_cycle_shift/PROTOCOL_AMENDMENT_V6_20260823.json"
    ),
    "protocol_amendment_v7": (
        "research/early_cycle_shift/PROTOCOL_AMENDMENT_V7_20260823.json"
    ),
    "protocol_amendment_v8": (
        "research/early_cycle_shift/PROTOCOL_AMENDMENT_V8_20260823.json"
    ),
    "formal_h1_h2_attempt_a1": (
        "research/early_cycle_shift/FORMAL_H1_H2_ATTEMPT_20260823_A1.json"
    ),
    "formal_h1_h2_attempt_a2": (
        "research/early_cycle_shift/FORMAL_H1_H2_ATTEMPT_20260823_A2.json"
    ),
    "formal_robustness_attempt_a1": (
        "research/early_cycle_shift/FORMAL_ROBUSTNESS_ATTEMPT_20260823_A1.json"
    ),
    "formal_robustness_attempt_a2": (
        "research/early_cycle_shift/FORMAL_ROBUSTNESS_ATTEMPT_20260823_A2.json"
    ),
    "robustness_resume_authorization_v1": (
        "research/early_cycle_shift/ROBUSTNESS_RESUME_AUTHORIZATION_20260823.json"
    ),
    "train_authorization": "research/early_cycle_shift/TRAIN_AUTHORIZATION.json",
    "development_release_plan": (
        "research/early_cycle_shift/DEVELOPMENT_RELEASE_MANIFEST_PLAN_V0.json"
    ),
    "development_release_record": (
        "research/early_cycle_shift/AUTHORIZED_DEVELOPMENT_RELEASE_RECORD_20260823.json"
    ),
    "experiment_design_lock": (
        "research/early_cycle_shift/EXPERIMENT_DESIGN_LOCK_V0.json"
    ),
    "prepared_input_manifest": PREPARED_MANIFEST_RELATIVE_PATH,
    "frozen_lodo_manifest": (
        "research/early_cycle_shift/authorized_runs/"
        "USER_EXPLICIT_TRAIN_AUTHORIZATION_20260823_064022Z/"
        "formal_development_v0/lodo_v1/lodo_manifest.json"
    ),
    "frozen_lodo_selection_record": (
        "research/early_cycle_shift/authorized_runs/"
        "USER_EXPLICIT_TRAIN_AUTHORIZATION_20260823_064022Z/"
        "formal_development_v0/lodo_v1/selection_record.json"
    ),
    "failed_analysis_v2_truth_free_manifest": (
        "research/early_cycle_shift/authorized_runs/"
        "USER_EXPLICIT_TRAIN_AUTHORIZATION_20260823_064022Z/"
        "formal_development_v0/analysis_v2/truth_free/truth_free_manifest.json"
    ),
    "frozen_robustness_truth_free_manifest": (
        "research/early_cycle_shift/authorized_runs/"
        "USER_EXPLICIT_TRAIN_AUTHORIZATION_20260823_064022Z/"
        "formal_development_v0/robustness_v1/truth_free/"
        "robustness_truth_free_manifest.json"
    ),
    "frozen_robustness_predictions": (
        "research/early_cycle_shift/authorized_runs/"
        "USER_EXPLICIT_TRAIN_AUTHORIZATION_20260823_064022Z/"
        "formal_development_v0/robustness_v1/truth_free/"
        "robustness_predictions.csv"
    ),
    "relative_retention_feature_code": (
        "src/lifetwin/features/early_cycle_relative_retention.py"
    ),
    "relative_retention_feature_tests": (
        "tests/test_early_cycle_relative_retention.py"
    ),
    "authorized_run_code": (
        "src/lifetwin/experiments/early_cycle_authorized_run.py"
    ),
    "authorized_run_tests": "tests/test_early_cycle_authorized_run.py",
    "authorized_robustness_code": (
        "src/lifetwin/experiments/early_cycle_robustness_authorized.py"
    ),
    "authorized_robustness_tests": (
        "tests/test_early_cycle_robustness_authorized.py"
    ),
    "authorized_runner_script": (
        "scripts/run_authorized_early_cycle_development.py"
    ),
    "robustness_resume_script": (
        "scripts/resume_authorized_early_cycle_robustness_scoring.py"
    ),
    "execution_lock_validator_code": (
        "src/lifetwin/experiments/early_cycle_execution_lock.py"
    ),
    "execution_lock_validator_tests": (
        "tests/test_early_cycle_execution_lock.py"
    ),
}
_SHA256 = re.compile(r"^[0-9a-f]{64}$")


def _sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _expected_execution_design(root: Path) -> dict[str, object]:
    # Imported lazily so the authorized runner can validate this lock immediately
    # before its first real fit without creating a module-import cycle.
    from lifetwin.experiments.early_cycle_authorized_run import (
        FROZEN_EXECUTABLE_MODEL_ORDER,
        FROZEN_SPLIT_SEEDS,
        FROZEN_TIE_BREAK_SEED,
        frozen_candidate_grid,
    )

    grid, order = frozen_candidate_grid(
        root / EXPECTED_ARTIFACT_PATHS["experiment_design_lock"]
    )
    candidate_payload = {
        model_id: grid[model_id] for model_id in FROZEN_EXECUTABLE_MODEL_ORDER
    }
    return {
        "development_source_family_ids": [
            "MATR_A123_FASTCHARGE",
            "UCONN_ISU_ILCC_AGING",
        ],
        "primary_landmarks": [50, 100],
        "feature_proxy_rule_id": RELATIVE_RETENTION_RULE_ID,
        "feature_proxy_interpretation": (
            "per_cell_discharge_capacity_relative_to_cycle_1_not_laboratory_soh"
        ),
        "model_order": list(order),
        "candidate_count_by_model": {
            model_id: len(grid[model_id]) for model_id in order
        },
        "candidate_grid_content_sha256": canonical_json_sha256(candidate_payload),
        "model_seeds": list(FROZEN_MODEL_SEEDS),
        "inner_split_seeds": list(FROZEN_SPLIT_SEEDS),
        "tie_break_seed": FROZEN_TIE_BREAK_SEED,
        "neighbor_k_grid": [5, 10, 20],
        "ambiguity_dispersion_grid": [
            "median_absolute_deviation",
            "interquartile_range",
        ],
        "nominal_interval_coverage": 0.9,
        "h1_risk_without_ambiguity_formula": (
            "beta_times_domain_percentile_plus_gamma_times_uncertainty_percentile_"
            "without_renormalization"
        ),
        "fixed_predictor_persisted_after_formal_lodo": True,
        "source_crossfit_persisted_after_formal_lodo": True,
        "frozen_prediction_csv_float_precision": "round_trip",
        "formal_lodo_rerun_allowed": False,
        "h1_a2_nonidentifiable_recovery_action": (
            "all_20_primary_units_not_estimable_no_imputation_no_drop_no_retune"
        ),
        "h1_a2_recovery_may_support_h1": False,
        "h2_continues_independently_after_h1_not_estimable": True,
        "robustness_scenarios": {
            key: dict(value) for key, value in ROBUSTNESS_SCENARIOS.items()
        },
        "robustness_seeds": list(FROZEN_ROBUSTNESS_SEEDS),
        "robustness_perturbs_target_prefix_only": True,
        "robustness_model_refit_or_reselection_allowed": False,
        "robustness_invalid_cell_replacement_allowed": False,
        "robustness_role": "descriptive_only_cannot_rescue_failed_h1_or_h2",
        "robustness_campaign_size_grouping": [
            "source_family_id",
            "campaign_id",
            "prefix_p",
        ],
        "robustness_resume_mode": (
            "score_exact_frozen_truth_free_predictions_once_with_distinct_"
            "prediction_and_scoring_execution_receipts"
        ),
    }


def _expected_result_exposure_state() -> dict[str, object]:
    return {
        "real_development_packages_exist": True,
        "individual_development_labels_released": True,
        "prepared_development_inputs_exist": True,
        "real_model_fit_performed": True,
        "formal_lodo_performed": True,
        "formal_lodo_selection_results_exposed": True,
        "failed_h1_h2_attempt_recorded": True,
        "truth_free_h1_h2_scores_produced": True,
        "all_h1_primary_units_known_nonidentifiable": True,
        "formal_h1_result_produced": True,
        "formal_h1_support_status": "not_estimable_not_supported",
        "formal_h2_development_result_produced": True,
        "formal_h2_confirmatory_result_produced": False,
        "robustness_truth_free_predictions_frozen": True,
        "robustness_prediction_row_count": 152000,
        "robustness_outcomes_file_read_after_prediction_freeze": True,
        "robustness_metrics_computed": False,
        "real_robustness_report_produced": False,
        "process_sealed_input_opened": False,
        "process_sealed_truth_opened": False,
        "process_sealed_scoring_performed": False,
    }


def _expected_authorization_boundary() -> dict[str, object]:
    return {
        "user_authorized_weeks_1_through_20": True,
        "exact_train_authorization_bound": True,
        "development_model_training_authorized": True,
        "formal_development_lodo_authorized": True,
        "formal_development_h1_h2_authorized": True,
        "formal_development_robustness_authorized": True,
        "robustness_scoring_resume_authorized": True,
        "robustness_scoring_resume_scope": (
            "exact_frozen_prediction_outcome_join_and_descriptive_report_only"
        ),
        "robustness_resume_requires_dual_execution_receipts": True,
        "team_member_review_required": False,
        "process_sealed_input_open_authorized_by_this_artifact": False,
        "process_sealed_truth_open_authorized_by_this_artifact": False,
        "process_sealed_scoring_authorized_by_this_artifact": False,
        "process_sealed_sequence": (
            "development_result_freeze_then_final_model_lock_then_input_open_then_"
            "prediction_commitment_then_one_time_truth_scoring"
        ),
    }


def _validated_content_hash(path: Path, field: str) -> str:
    value = json.loads(path.read_text(encoding="utf-8"))
    payload = dict(value)
    declared = payload.pop(field, None)
    if not isinstance(declared, str) or canonical_json_sha256(payload) != declared:
        raise ValueError(f"internal content hash changed: {path.name}")
    return declared


def _expected_upstream_content_hashes(root: Path) -> dict[str, str]:
    bindings = {
        "previous_execution_lock_v4_content_sha256": (
            "previous_execution_lock_v4",
            "lock_content_sha256",
        ),
        "previous_execution_lock_v3_content_sha256": (
            "previous_execution_lock_v3",
            "lock_content_sha256",
        ),
        "previous_execution_lock_v2_content_sha256": (
            "previous_execution_lock_v2",
            "lock_content_sha256",
        ),
        "previous_execution_lock_v1_content_sha256": (
            "previous_execution_lock_v1",
            "lock_content_sha256",
        ),
        "base_protocol_freeze_content_sha256": (
            "base_protocol_freeze",
            "protocol_freeze_content_sha256",
        ),
        "analysis_lock_v2_content_sha256": (
            "analysis_lock_v2",
            "lock_content_sha256",
        ),
        "protocol_amendment_v4_content_sha256": (
            "protocol_amendment_v4",
            "amendment_content_sha256",
        ),
        "protocol_amendment_v5_content_sha256": (
            "protocol_amendment_v5",
            "amendment_content_sha256",
        ),
        "protocol_amendment_v6_content_sha256": (
            "protocol_amendment_v6",
            "amendment_content_sha256",
        ),
        "protocol_amendment_v7_content_sha256": (
            "protocol_amendment_v7",
            "amendment_content_sha256",
        ),
        "protocol_amendment_v8_content_sha256": (
            "protocol_amendment_v8",
            "amendment_content_sha256",
        ),
        "formal_h1_h2_attempt_a1_content_sha256": (
            "formal_h1_h2_attempt_a1",
            "attempt_content_sha256",
        ),
        "formal_h1_h2_attempt_a2_content_sha256": (
            "formal_h1_h2_attempt_a2",
            "attempt_content_sha256",
        ),
        "formal_robustness_attempt_a1_content_sha256": (
            "formal_robustness_attempt_a1",
            "record_content_sha256",
        ),
        "formal_robustness_attempt_a2_content_sha256": (
            "formal_robustness_attempt_a2",
            "record_content_sha256",
        ),
        "robustness_resume_authorization_v1_content_sha256": (
            "robustness_resume_authorization_v1",
            "record_content_sha256",
        ),
        "train_authorization_content_sha256": (
            "train_authorization",
            "authorization_content_sha256",
        ),
        "development_release_record_content_sha256": (
            "development_release_record",
            "record_content_sha256",
        ),
        "experiment_design_content_sha256": (
            "experiment_design_lock",
            "lock_content_sha256",
        ),
        "prepared_manifest_content_sha256": (
            "prepared_input_manifest",
            "manifest_content_sha256",
        ),
        "frozen_lodo_manifest_content_sha256": (
            "frozen_lodo_manifest",
            "manifest_content_sha256",
        ),
        "frozen_lodo_selection_record_content_sha256": (
            "frozen_lodo_selection_record",
            "selection_record_content_sha256",
        ),
        "failed_analysis_v2_truth_free_manifest_content_sha256": (
            "failed_analysis_v2_truth_free_manifest",
            "manifest_content_sha256",
        ),
        "frozen_robustness_truth_free_manifest_content_sha256": (
            "frozen_robustness_truth_free_manifest",
            "manifest_content_sha256",
        ),
    }
    return {
        field: _validated_content_hash(
            root / EXPECTED_ARTIFACT_PATHS[artifact_id], content_field
        )
        for field, (artifact_id, content_field) in bindings.items()
    }


def validate_authorized_execution_supplement_lock(
    lock_file: str | Path,
    *,
    workspace_root: str | Path,
) -> dict[str, object]:
    """Validate the exact pre-fit execution graph and development authority."""

    path = Path(lock_file)
    root = Path(workspace_root).resolve()
    issues: list[str] = []
    try:
        lock = json.loads(path.read_text(encoding="utf-8"))
        payload = dict(lock)
        declared = payload.pop("lock_content_sha256", None)
        if canonical_json_sha256(payload) != declared:
            issues.append("execution supplement lock content hash changed")
        if path.name != EXECUTION_LOCK_FILENAME:
            issues.append("execution supplement lock filename changed")
        if lock.get("schema_version") != EXECUTION_LOCK_SCHEMA_VERSION:
            issues.append("execution supplement lock schema changed")
        if lock.get("lock_id") != EXECUTION_LOCK_ID:
            issues.append("execution supplement lock ID changed")
        if lock.get("status") != (
            "frozen_authorized_for_week13_scoring_resume_with_dual_receipts"
        ):
            issues.append("execution supplement lock status changed")

        artifacts = lock.get("artifacts")
        if not isinstance(artifacts, list):
            issues.append("execution supplement artifact inventory is invalid")
            artifacts = []
        by_id: dict[str, Mapping[str, object]] = {}
        for row in artifacts:
            if not isinstance(row, Mapping):
                issues.append("execution supplement artifact row is invalid")
                continue
            artifact_id = str(row.get("artifact_id", ""))
            if not artifact_id or artifact_id in by_id:
                issues.append("execution supplement artifact IDs are invalid")
                continue
            by_id[artifact_id] = row
        if set(by_id) != set(EXPECTED_ARTIFACT_PATHS):
            issues.append("execution supplement artifact inventory changed")
        for artifact_id, relative_path in EXPECTED_ARTIFACT_PATHS.items():
            row = by_id.get(artifact_id)
            if row is None:
                continue
            if set(row) != {"artifact_id", "relative_path", "file_sha256"}:
                issues.append(f"artifact fields changed: {artifact_id}")
                continue
            if row.get("relative_path") != relative_path:
                issues.append(f"artifact path changed: {artifact_id}")
                continue
            candidate = (root / relative_path).resolve()
            try:
                candidate.relative_to(root)
            except ValueError:
                issues.append(f"artifact escapes workspace: {artifact_id}")
                continue
            expected_sha256 = str(row.get("file_sha256", ""))
            if not _SHA256.fullmatch(expected_sha256):
                issues.append(f"artifact hash is invalid: {artifact_id}")
            elif not candidate.is_file() or _sha256_file(candidate) != expected_sha256:
                issues.append(f"artifact bytes changed: {artifact_id}")

        analysis_validation = validate_analysis_code_supplement_lock_v2(
            root / EXPECTED_ARTIFACT_PATHS["analysis_lock_v2"],
            workspace_root=root,
        )
        if analysis_validation["status"] != "valid":
            issues.extend(
                f"analysis lock V2: {issue}"
                for issue in analysis_validation["issues"]
            )
        if lock.get("upstream_content_sha256") != _expected_upstream_content_hashes(
            root
        ):
            issues.append("execution supplement upstream content binding changed")
        if lock.get("frozen_execution_design") != _expected_execution_design(root):
            issues.append("frozen execution design changed")
        if lock.get("result_exposure_state_at_lock") != _expected_result_exposure_state():
            issues.append("execution supplement result exposure state changed")
        if lock.get("authorization_boundary") != _expected_authorization_boundary():
            issues.append("execution supplement authorization boundary changed")
        evidence = lock.get("validation_evidence")
        if not isinstance(evidence, Mapping):
            issues.append("execution supplement validation evidence is missing")
        else:
            passed = evidence.get("targeted_tests_passed")
            if (
                isinstance(passed, bool)
                or not isinstance(passed, int)
                or passed < 1
                or evidence.get("targeted_tests_failed") != 0
                or evidence.get("ruff_status") != "passed"
                or evidence.get("real_model_fit_during_validation") is not False
                or evidence.get("lodo_rerun_during_validation") is not False
                or evidence.get("frozen_source_crossfit_receipts_checked") != 20
                or evidence.get("h1_a2_recovery_tests_passed") != 1
                or evidence.get("frozen_robustness_prediction_rows_checked")
                != 152000
                or evidence.get(
                    "robustness_cohort_index_regression_tests_passed"
                )
                != 1
                or evidence.get("resume_scoring_performed_during_validation")
                is not False
            ):
                issues.append("execution supplement validation evidence changed")
    except (OSError, ValueError, TypeError, KeyError) as exc:
        issues.append(str(exc))

    valid = not issues
    return {
        "status": "valid" if valid else "invalid",
        "machine_execution_lock_valid": valid,
        "issues": issues,
        "lock_id": EXECUTION_LOCK_ID if valid else None,
        "development_execution_authorized_by_lock": valid,
        "process_sealed_input_open_authorized_by_lock": False,
        "process_sealed_truth_open_authorized_by_lock": False,
        "process_sealed_scoring_authorized_by_lock": False,
    }
