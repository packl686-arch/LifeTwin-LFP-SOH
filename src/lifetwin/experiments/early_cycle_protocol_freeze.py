from __future__ import annotations

import hashlib
import json
from pathlib import Path

from lifetwin.data.integrity import canonical_json_sha256
from lifetwin.experiments.early_cycle_environment import (
    validate_frozen_environment,
)


PROTOCOL_FREEZE_SCHEMA_VERSION = "lifetwin.protocol_freeze_record.v0.1"


def _sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def validate_protocol_freeze_record(
    record_file: str | Path,
    *,
    repository_root: str | Path,
) -> dict[str, object]:
    """Validate the frozen artifact graph without granting any execution right."""
    issues: list[str] = []
    path = Path(record_file)
    root = Path(repository_root)
    try:
        record = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError, TypeError) as exc:
        return {
            "status": "invalid",
            "machine_protocol_freeze_valid": False,
            "issues": [str(exc)],
            "training_authorized_by_validation": False,
        }
    payload = dict(record)
    content_hash = payload.pop("protocol_freeze_content_sha256", None)
    if canonical_json_sha256(payload) != content_hash:
        issues.append("protocol freeze content hash changed")
    if record.get("schema_version") != PROTOCOL_FREEZE_SCHEMA_VERSION:
        issues.append("protocol freeze schema changed")
    if record.get("status") != "frozen_ready_for_separate_human_authorization":
        issues.append("protocol freeze status changed")
    artifacts = record.get("frozen_artifact_file_sha256", {})
    if not isinstance(artifacts, dict) or not artifacts:
        issues.append("frozen artifact inventory is invalid")
    else:
        for relative, expected in sorted(artifacts.items()):
            target = root / relative
            if not target.is_file():
                issues.append(f"frozen artifact is missing: {relative}")
            elif _sha256_file(target) != expected:
                issues.append(f"frozen artifact changed: {relative}")
    environment_relative = record.get("environment_lock_file")
    if not isinstance(environment_relative, str):
        issues.append("environment lock path is invalid")
    else:
        environment_report = validate_frozen_environment(
            root / environment_relative,
            repository_root=root,
        )
        if not environment_report["machine_environment_valid"]:
            issues.extend(
                f"environment: {issue}" for issue in environment_report["issues"]
            )
    assertions = record.get("assertions", {})
    required_assertions = {
        "real_development_release_exists": False,
        "real_development_labels_released": False,
        "real_model_fit_performed": False,
        "formal_lodo_performed": False,
        "sealed_holdout_input_opened": False,
        "sealed_holdout_truth_opened": False,
        "sealed_holdout_scoring_performed": False,
        "independent_human_review_required": False,
        "team_member_mutual_review_required": False,
        "protocol_freeze_itself_authorizes_training": False,
        "protocol_freeze_itself_authorizes_holdout_open": False,
    }
    if not isinstance(assertions, dict):
        issues.append("protocol freeze assertions are invalid")
    else:
        for field, expected in required_assertions.items():
            if assertions.get(field) is not expected:
                issues.append(f"protocol freeze assertion changed: {field}")
    if record.get("integrated_regression", {}).get("tests_passed") != 147:
        issues.append("integrated regression count changed")
    return {
        "status": "valid" if not issues else "invalid",
        "machine_protocol_freeze_valid": not issues,
        "issues": issues,
        "freeze_id": record.get("freeze_id"),
        "training_authorized_by_validation": False,
        "development_release_authorized_by_validation": False,
        "holdout_open_authorized_by_validation": False,
        "holdout_scoring_authorized_by_validation": False,
    }
