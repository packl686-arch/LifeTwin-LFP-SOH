from __future__ import annotations

import json
from pathlib import Path

from lifetwin.data.integrity import canonical_json_sha256
from lifetwin.experiments.early_cycle_environment import (
    validate_frozen_environment,
)


REPOSITORY_ROOT = Path(__file__).resolve().parents[1]
LOCK_FILE = (
    REPOSITORY_ROOT
    / "research"
    / "early_cycle_shift"
    / "ENVIRONMENT_LOCK_V1_20260823.json"
)


def test_checked_in_environment_lock_matches_current_execution_environment() -> None:
    report = validate_frozen_environment(
        LOCK_FILE,
        repository_root=REPOSITORY_ROOT,
    )

    assert report["status"] == "valid"
    assert report["machine_environment_valid"] is True
    assert report["training_authorized_by_validation"] is False
    assert report["holdout_open_authorized_by_validation"] is False


def test_environment_lock_detects_content_tampering(tmp_path: Path) -> None:
    attacked = LOCK_FILE.read_text(encoding="utf-8").replace(
        '"python_version": "3.12.13"',
        '"python_version": "0.0.0"',
    )
    target = tmp_path / "environment.json"
    target.write_text(attacked, encoding="utf-8")

    report = validate_frozen_environment(target, repository_root=REPOSITORY_ROOT)

    assert report["machine_environment_valid"] is False
    assert "environment lock content hash changed" in report["issues"]
    assert "runtime changed: python_version" in report["issues"]


def test_environment_lock_detects_rehashed_distribution_change(tmp_path: Path) -> None:
    payload = json.loads(LOCK_FILE.read_text(encoding="utf-8"))
    payload["installed_distribution_versions"]["numpy"] = "0.0.0"
    payload.pop("environment_lock_content_sha256")
    payload["environment_lock_content_sha256"] = canonical_json_sha256(payload)
    target = tmp_path / "environment.json"
    target.write_text(json.dumps(payload), encoding="utf-8")

    report = validate_frozen_environment(target, repository_root=REPOSITORY_ROOT)

    assert report["machine_environment_valid"] is False
    assert "distribution version changed: numpy" in report["issues"]
