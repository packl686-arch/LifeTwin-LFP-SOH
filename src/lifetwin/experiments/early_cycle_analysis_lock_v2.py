from __future__ import annotations

import hashlib
import json
import math
from pathlib import Path
import re
from typing import Mapping

from lifetwin.data.integrity import canonical_json_sha256
from lifetwin.experiments.early_cycle_h1 import (
    FROZEN_BOOTSTRAP_RESAMPLES,
    FROZEN_BOOTSTRAP_SEED,
    FROZEN_MODEL_SEEDS,
    FROZEN_TIE_BREAK_SEED,
)
from lifetwin.experiments.early_cycle_h2 import (
    FROZEN_RANDOM_REJECTION_PERMUTATIONS,
    FROZEN_RANDOM_REJECTION_SEED,
    FROZEN_TARGET_SELECTIVE_COVERAGE,
    H2_JOINT_METHOD_ID,
    H2_SINGLE_METHOD_IDS,
)
from lifetwin.experiments.early_cycle_h2_source_scores import (
    FROZEN_SUPPORT_QUANTILE,
)
from lifetwin.experiments.early_cycle_robustness import (
    FROZEN_ROBUSTNESS_SEEDS,
    ROBUSTNESS_SCENARIOS,
)


ANALYSIS_LOCK_V2_SCHEMA_VERSION = (
    "lifetwin.analysis_code_supplement_lock.v0.2"
)
ANALYSIS_LOCK_V2_FILENAME = "ANALYSIS_CODE_SUPPLEMENT_LOCK_V2_20260823.json"
EXPECTED_V2_ARTIFACT_PATHS = {
    "protocol_amendment_v3": (
        "research/early_cycle_shift/PROTOCOL_AMENDMENT_V3_20260823.json"
    ),
    "environment_lock_v1": (
        "research/early_cycle_shift/ENVIRONMENT_LOCK_V1_20260823.json"
    ),
    "h1_analysis_code": "src/lifetwin/experiments/early_cycle_h1.py",
    "h1_analysis_tests": "tests/test_early_cycle_h1.py",
    "h2_development_code": "src/lifetwin/experiments/early_cycle_h2.py",
    "h2_development_tests": "tests/test_early_cycle_h2.py",
    "h2_source_score_code": (
        "src/lifetwin/experiments/early_cycle_h2_source_scores.py"
    ),
    "h2_source_score_tests": "tests/test_early_cycle_h2_source_scores.py",
    "h2_truth_free_export_code": (
        "src/lifetwin/experiments/early_cycle_h2_export.py"
    ),
    "h2_truth_free_export_tests": "tests/test_early_cycle_h2_export.py",
    "h2_sealed_scoring_code": (
        "src/lifetwin/experiments/early_cycle_h2_sealed_scoring.py"
    ),
    "h2_sealed_scoring_tests": "tests/test_early_cycle_h2_sealed_scoring.py",
    "robustness_plan": (
        "research/early_cycle_shift/ROBUSTNESS_ANALYSIS_PLAN_V0.json"
    ),
    "robustness_code": "src/lifetwin/experiments/early_cycle_robustness.py",
    "robustness_tests": "tests/test_early_cycle_robustness.py",
    "robustness_reporting_code": (
        "src/lifetwin/experiments/early_cycle_robustness_reporting.py"
    ),
    "robustness_reporting_tests": (
        "tests/test_early_cycle_robustness_reporting.py"
    ),
    "h3_readiness_gate": (
        "research/early_cycle_shift/H3_READINESS_GATE_V0.json"
    ),
    "h3_readiness_tests": "tests/test_early_cycle_h3_readiness.py",
    "analysis_lock_v2_validator_code": (
        "src/lifetwin/experiments/early_cycle_analysis_lock_v2.py"
    ),
    "analysis_lock_v2_validator_tests": (
        "tests/test_early_cycle_analysis_lock_v2.py"
    ),
    "canonical_integrity_dependency": "src/lifetwin/data/integrity.py",
    "selective_metrics_dependency": "src/lifetwin/evaluation/selective.py",
    "selective_scores_dependency": (
        "src/lifetwin/experiments/early_cycle_scores.py"
    ),
    "model_grid_dependency": (
        "src/lifetwin/experiments/early_cycle_model_grid.py"
    ),
    "source_cv_dependency": (
        "src/lifetwin/experiments/early_cycle_source_cv.py"
    ),
    "lodo_dependency": "src/lifetwin/experiments/early_cycle_lodo.py",
    "landmark_feature_dependency": (
        "src/lifetwin/features/early_cycle_landmark.py"
    ),
    "prediction_commitment_dependency": (
        "src/lifetwin/experiments/early_cycle_commitment.py"
    ),
    "base_sealed_scoring_dependency": (
        "src/lifetwin/experiments/early_cycle_sealed_scoring.py"
    ),
}
_SHA256 = re.compile(r"^[0-9a-f]{64}$")


def _sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _workspace_root_from_lock(lock_path: Path) -> Path:
    resolved = lock_path.resolve()
    if resolved.name != ANALYSIS_LOCK_V2_FILENAME:
        raise ValueError("analysis supplement V2 lock filename changed")
    try:
        return resolved.parents[2]
    except IndexError as exc:
        raise ValueError("analysis supplement V2 lock path is too shallow") from exc


def _expected_design() -> dict[str, object]:
    return {
        "primary_landmarks": [50, 100],
        "model_seeds": list(FROZEN_MODEL_SEEDS),
        "bootstrap_seed": FROZEN_BOOTSTRAP_SEED,
        "bootstrap_resamples": FROZEN_BOOTSTRAP_RESAMPLES,
        "tie_break_seed": FROZEN_TIE_BREAK_SEED,
        "random_rejection_seed": FROZEN_RANDOM_REJECTION_SEED,
        "random_rejection_permutations": FROZEN_RANDOM_REJECTION_PERMUTATIONS,
        "target_selective_coverage": FROZEN_TARGET_SELECTIVE_COVERAGE,
        "h2_single_method_ids": list(H2_SINGLE_METHOD_IDS),
        "h2_joint_method_id": H2_JOINT_METHOD_ID,
        "h2_source_threshold_identity": [
            "held_out_source_family_id",
            "prefix_p",
            "model_seed",
            "method_id",
        ],
        "h2_source_score_minimum_per_unit": 25,
        "h2_source_support_quantile": FROZEN_SUPPORT_QUANTILE,
        "h2_source_threshold_rule": (
            "sorted_index_floor_0.8_times_n_minus_one_accept_ties"
        ),
        "h2_per_prefix_rule": "all_three_single_nonrandom_baselines_must_pass",
        "h2_cross_landmark_rule": "both_p50_and_p100_must_pass",
        "robustness_scenario_ids": list(ROBUSTNESS_SCENARIOS),
        "robustness_seeds": list(FROZEN_ROBUSTNESS_SEEDS),
        "real_robustness_execution_scope_implemented": False,
        "h3_status": "excluded_blocked_no_role_locked_few_shot_target",
    }


def _expected_authorization_boundary() -> dict[str, object]:
    return {
        "train_authorization_artifact_exists": False,
        "training_authorized": False,
        "real_h1_h2_authorized": False,
        "real_robustness_authorized": False,
        "holdout_input_open_authorized": False,
        "holdout_truth_release_authorized": False,
        "holdout_scoring_authorized": False,
        "lock_validation_authorizes_execution": False,
    }


def _validate_protocol_amendment_binding(
    lock: Mapping[str, object], root: Path, issues: list[str]
) -> None:
    amendment_path = (
        root
        / "research"
        / "early_cycle_shift"
        / "PROTOCOL_AMENDMENT_V3_20260823.json"
    )
    if not amendment_path.is_file() or lock.get(
        "protocol_amendment_v3_file_sha256"
    ) != _sha256_file(amendment_path):
        issues.append("protocol amendment V3 file binding changed")
        return
    amendment = json.loads(amendment_path.read_text(encoding="utf-8"))
    declared_content_hash = amendment.pop("amendment_content_sha256", None)
    if canonical_json_sha256(amendment) != declared_content_hash:
        issues.append("protocol amendment V3 internal content hash changed")
    if lock.get("protocol_amendment_v3_content_sha256") != declared_content_hash:
        issues.append("protocol amendment V3 content binding changed")


def validate_analysis_code_supplement_lock_v2(
    lock_file: str | Path,
    *,
    workspace_root: str | Path | None = None,
) -> dict[str, object]:
    path = Path(lock_file)
    issues: list[str] = []
    try:
        root = (
            Path(workspace_root).resolve()
            if workspace_root is not None
            else _workspace_root_from_lock(path)
        )
        lock = json.loads(path.read_text(encoding="utf-8"))
        payload = dict(lock)
        content_hash = payload.pop("lock_content_sha256", None)
        if canonical_json_sha256(payload) != content_hash:
            issues.append("analysis supplement V2 lock content hash changed")
        if lock.get("schema_version") != ANALYSIS_LOCK_V2_SCHEMA_VERSION:
            issues.append("analysis supplement V2 lock schema changed")
        if lock.get("status") != "frozen_ready_for_separate_human_authorization":
            issues.append("analysis supplement V2 lock status changed")
        base_freeze = (
            root
            / "research"
            / "early_cycle_shift"
            / "PROTOCOL_FREEZE_RECORD_V1_20260823.json"
        )
        if not base_freeze.is_file() or lock.get(
            "base_protocol_freeze_record_file_sha256"
        ) != _sha256_file(base_freeze):
            issues.append("base protocol freeze binding changed")
        historical_v1 = (
            root
            / "research"
            / "early_cycle_shift"
            / "ANALYSIS_CODE_SUPPLEMENT_LOCK_V1_20260823.json"
        )
        if not historical_v1.is_file() or lock.get(
            "superseded_analysis_lock_v1_file_sha256"
        ) != _sha256_file(historical_v1):
            issues.append("superseded analysis lock V1 history binding changed")
        _validate_protocol_amendment_binding(lock, root, issues)

        artifacts = lock.get("artifacts")
        if not isinstance(artifacts, list):
            issues.append("analysis supplement V2 artifact inventory is not a list")
            artifacts = []
        by_id: dict[str, Mapping[str, object]] = {}
        for item in artifacts:
            if not isinstance(item, Mapping):
                issues.append("analysis supplement V2 artifact row is invalid")
                continue
            artifact_id = str(item.get("artifact_id", ""))
            if not artifact_id or artifact_id in by_id:
                issues.append("analysis supplement V2 artifact IDs are invalid")
                continue
            by_id[artifact_id] = item
        if set(by_id) != set(EXPECTED_V2_ARTIFACT_PATHS):
            issues.append("analysis supplement V2 artifact IDs changed")
        for artifact_id, relative_path in EXPECTED_V2_ARTIFACT_PATHS.items():
            item = by_id.get(artifact_id)
            if item is None:
                continue
            if set(item) != {"artifact_id", "relative_path", "file_sha256"}:
                issues.append(f"artifact fields changed: {artifact_id}")
                continue
            if item.get("relative_path") != relative_path:
                issues.append(f"artifact path changed: {artifact_id}")
                continue
            candidate = (root / relative_path).resolve()
            try:
                candidate.relative_to(root)
            except ValueError:
                issues.append(f"artifact escapes workspace: {artifact_id}")
                continue
            declared_hash = str(item.get("file_sha256", ""))
            if not _SHA256.fullmatch(declared_hash):
                issues.append(f"artifact hash is invalid: {artifact_id}")
            elif not candidate.is_file() or _sha256_file(candidate) != declared_hash:
                issues.append(f"artifact bytes changed: {artifact_id}")

        if lock.get("frozen_analysis_design") != _expected_design():
            issues.append("frozen analysis V2 design changed")
        if lock.get("authorization_boundary") != _expected_authorization_boundary():
            issues.append("analysis supplement V2 authorization boundary changed")
        tests = lock.get("validation_evidence")
        if not isinstance(tests, Mapping):
            issues.append("analysis supplement V2 validation evidence is missing")
        else:
            passed = tests.get("integrated_tests_passed")
            failed = tests.get("integrated_tests_failed")
            if (
                isinstance(passed, bool)
                or not isinstance(passed, int)
                or passed < 1
                or failed != 0
            ):
                issues.append("analysis supplement V2 test evidence changed")
            if tests.get("ruff_status") != "passed":
                issues.append("analysis supplement V2 Ruff status changed")
        if not math.isclose(
            float(
                lock.get("frozen_analysis_design", {}).get(
                    "target_selective_coverage", math.nan
                )
            ),
            FROZEN_TARGET_SELECTIVE_COVERAGE,
        ):
            issues.append("target selective coverage changed")
    except (OSError, ValueError, KeyError, TypeError, json.JSONDecodeError) as exc:
        issues.append(str(exc))
    return {
        "status": "valid" if not issues else "invalid",
        "machine_analysis_supplement_lock_v2_valid": not issues,
        "issues": issues,
        "training_authorized_by_validation": False,
        "real_analysis_authorized_by_validation": False,
        "real_robustness_authorized_by_validation": False,
        "holdout_scoring_authorized_by_validation": False,
    }
