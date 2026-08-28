from __future__ import annotations

import json
from pathlib import Path

from lifetwin.data.integrity import canonical_json_sha256
from lifetwin.experiments.early_cycle_protocol_freeze import (
    validate_protocol_freeze_record,
)


REPOSITORY_ROOT = Path(__file__).resolve().parents[1]
FREEZE_RECORD = (
    REPOSITORY_ROOT
    / "research"
    / "early_cycle_shift"
    / "PROTOCOL_FREEZE_RECORD_V1_20260823.json"
)


def test_checked_in_protocol_freeze_graph_is_valid_and_non_authorizing() -> None:
    report = validate_protocol_freeze_record(
        FREEZE_RECORD,
        repository_root=REPOSITORY_ROOT,
    )

    assert report["status"] == "valid"
    assert report["machine_protocol_freeze_valid"] is True
    assert report["training_authorized_by_validation"] is False
    assert report["development_release_authorized_by_validation"] is False
    assert report["holdout_open_authorized_by_validation"] is False
    assert report["holdout_scoring_authorized_by_validation"] is False


def test_protocol_freeze_detects_content_tampering(tmp_path: Path) -> None:
    attacked = FREEZE_RECORD.read_text(encoding="utf-8").replace(
        '"tests_passed": 147',
        '"tests_passed": 148',
    )
    target = tmp_path / "freeze.json"
    target.write_text(attacked, encoding="utf-8")

    report = validate_protocol_freeze_record(
        target,
        repository_root=REPOSITORY_ROOT,
    )

    assert report["machine_protocol_freeze_valid"] is False
    assert "protocol freeze content hash changed" in report["issues"]
    assert "integrated regression count changed" in report["issues"]


def test_protocol_freeze_detects_rehashed_artifact_substitution(
    tmp_path: Path,
) -> None:
    payload = json.loads(FREEZE_RECORD.read_text(encoding="utf-8"))
    payload["frozen_artifact_file_sha256"][
        "research/early_cycle_shift/STUDY_PROTOCOL_V1_DRAFT.md"
    ] = "0" * 64
    payload.pop("protocol_freeze_content_sha256")
    payload["protocol_freeze_content_sha256"] = canonical_json_sha256(payload)
    target = tmp_path / "freeze.json"
    target.write_text(json.dumps(payload), encoding="utf-8")

    report = validate_protocol_freeze_record(
        target,
        repository_root=REPOSITORY_ROOT,
    )

    assert report["machine_protocol_freeze_valid"] is False
    assert any("STUDY_PROTOCOL_V1_DRAFT.md" in issue for issue in report["issues"])
