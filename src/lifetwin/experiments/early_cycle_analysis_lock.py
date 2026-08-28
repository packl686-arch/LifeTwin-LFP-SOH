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


ANALYSIS_LOCK_SCHEMA_VERSION = "lifetwin.analysis_code_supplement_lock.v0.1"
ANALYSIS_LOCK_FILENAME = "ANALYSIS_CODE_SUPPLEMENT_LOCK_V1_20260823.json"
EXPECTED_ARTIFACT_PATHS = {
    "protocol_amendment_v2": (
        "research/early_cycle_shift/PROTOCOL_AMENDMENT_V2_20260823.json"
    ),
    "environment_lock_v1": (
        "research/early_cycle_shift/ENVIRONMENT_LOCK_V1_20260823.json"
    ),
    "h1_analysis_code": "src/lifetwin/experiments/early_cycle_h1.py",
    "h1_analysis_tests": "tests/test_early_cycle_h1.py",
    "h2_development_code": "src/lifetwin/experiments/early_cycle_h2.py",
    "h2_development_tests": "tests/test_early_cycle_h2.py",
    "h2_sealed_scoring_code": (
        "src/lifetwin/experiments/early_cycle_h2_sealed_scoring.py"
    ),
    "h2_sealed_scoring_tests": "tests/test_early_cycle_h2_sealed_scoring.py",
    "analysis_lock_validator_code": (
        "src/lifetwin/experiments/early_cycle_analysis_lock.py"
    ),
    "analysis_lock_validator_tests": "tests/test_early_cycle_analysis_lock.py",
    "canonical_integrity_dependency": "src/lifetwin/data/integrity.py",
    "selective_metrics_dependency": "src/lifetwin/evaluation/selective.py",
    "selective_scores_dependency": (
        "src/lifetwin/experiments/early_cycle_scores.py"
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
    if resolved.name != ANALYSIS_LOCK_FILENAME:
        raise ValueError("analysis supplement lock filename changed")
    try:
        return resolved.parents[2]
    except IndexError as exc:
        raise ValueError("analysis supplement lock path is too shallow") from exc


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
        "h2_per_prefix_rule": "all_three_single_nonrandom_baselines_must_pass",
        "h2_cross_landmark_rule": "both_p50_and_p100_must_pass",
        "h3_status": "excluded_blocked_no_role_locked_few_shot_target",
    }


def validate_analysis_code_supplement_lock(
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
            issues.append("analysis supplement lock content hash changed")
        if lock.get("schema_version") != ANALYSIS_LOCK_SCHEMA_VERSION:
            issues.append("analysis supplement lock schema changed")
        if lock.get("status") != (
            "frozen_ready_for_separate_human_authorization"
        ):
            issues.append("analysis supplement lock status changed")
        base_freeze = root / "research" / "early_cycle_shift" / (
            "PROTOCOL_FREEZE_RECORD_V1_20260823.json"
        )
        if not base_freeze.is_file() or lock.get(
            "base_protocol_freeze_record_file_sha256"
        ) != _sha256_file(base_freeze):
            issues.append("base protocol freeze binding changed")
        artifacts = lock.get("artifacts")
        if not isinstance(artifacts, list):
            issues.append("analysis supplement artifact inventory is not a list")
            artifacts = []
        by_id: dict[str, Mapping[str, object]] = {}
        for item in artifacts:
            if not isinstance(item, Mapping):
                issues.append("analysis supplement artifact row is invalid")
                continue
            artifact_id = str(item.get("artifact_id", ""))
            if not artifact_id or artifact_id in by_id:
                issues.append("analysis supplement artifact IDs are invalid")
                continue
            by_id[artifact_id] = item
        if set(by_id) != set(EXPECTED_ARTIFACT_PATHS):
            issues.append("analysis supplement artifact IDs changed")
        for artifact_id, relative_path in EXPECTED_ARTIFACT_PATHS.items():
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
            issues.append("frozen analysis design changed")
        authorization = lock.get("authorization_boundary")
        expected_authorization = {
            "train_authorization_artifact_exists": False,
            "training_authorized": False,
            "real_h1_h2_authorized": False,
            "holdout_input_open_authorized": False,
            "holdout_truth_release_authorized": False,
            "holdout_scoring_authorized": False,
            "lock_validation_authorizes_execution": False,
        }
        if authorization != expected_authorization:
            issues.append("analysis supplement authorization boundary changed")
        tests = lock.get("validation_evidence")
        if not isinstance(tests, Mapping):
            issues.append("analysis supplement validation evidence is missing")
        else:
            passed = tests.get("integrated_tests_passed")
            failed = tests.get("integrated_tests_failed")
            if (
                isinstance(passed, bool)
                or not isinstance(passed, int)
                or passed < 1
                or failed != 0
            ):
                issues.append("analysis supplement test evidence changed")
            if tests.get("ruff_status") != "passed":
                issues.append("analysis supplement Ruff status changed")
        if not math.isclose(
            float(lock.get("frozen_analysis_design", {}).get(
                "target_selective_coverage", math.nan
            )),
            FROZEN_TARGET_SELECTIVE_COVERAGE,
        ):
            issues.append("target selective coverage changed")
    except (OSError, ValueError, KeyError, TypeError, json.JSONDecodeError) as exc:
        issues.append(str(exc))
    return {
        "status": "valid" if not issues else "invalid",
        "machine_analysis_supplement_lock_valid": not issues,
        "issues": issues,
        "training_authorized_by_validation": False,
        "real_analysis_authorized_by_validation": False,
        "holdout_scoring_authorized_by_validation": False,
    }
