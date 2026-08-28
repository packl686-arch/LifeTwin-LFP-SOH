from __future__ import annotations

import json
from pathlib import Path

from lifetwin.data.integrity import canonical_json_sha256
from lifetwin.experiments.early_cycle_analysis_lock import (
    ANALYSIS_LOCK_FILENAME,
    validate_analysis_code_supplement_lock,
)


WORKSPACE = Path(__file__).resolve().parents[1]
LOCK = (
    WORKSPACE
    / "research"
    / "early_cycle_shift"
    / ANALYSIS_LOCK_FILENAME
)


def _copy_with_change(tmp_path: Path, change) -> Path:
    payload = json.loads(LOCK.read_text(encoding="utf-8"))
    change(payload)
    content = dict(payload)
    content.pop("lock_content_sha256", None)
    payload["lock_content_sha256"] = canonical_json_sha256(content)
    output = tmp_path / ANALYSIS_LOCK_FILENAME
    output.write_text(
        json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    return output


def test_superseded_v1_lock_detects_changed_analysis_bytes_and_never_authorizes() -> None:
    report = validate_analysis_code_supplement_lock(LOCK)

    assert report["machine_analysis_supplement_lock_valid"] is False
    assert any("artifact bytes changed" in issue for issue in report["issues"])
    assert report["training_authorized_by_validation"] is False
    assert report["real_analysis_authorized_by_validation"] is False
    assert report["holdout_scoring_authorized_by_validation"] is False


def test_analysis_supplement_lock_detects_content_tampering(tmp_path: Path) -> None:
    payload = json.loads(LOCK.read_text(encoding="utf-8"))
    payload["status"] = "tampered"
    output = tmp_path / ANALYSIS_LOCK_FILENAME
    output.write_text(json.dumps(payload), encoding="utf-8")

    report = validate_analysis_code_supplement_lock(
        output, workspace_root=WORKSPACE
    )

    assert report["machine_analysis_supplement_lock_valid"] is False
    assert any("content hash" in issue for issue in report["issues"])


def test_rehashed_analysis_design_change_still_fails_semantic_gate(
    tmp_path: Path,
) -> None:
    output = _copy_with_change(
        tmp_path,
        lambda payload: payload["frozen_analysis_design"].update(
            {"target_selective_coverage": 0.75}
        ),
    )

    report = validate_analysis_code_supplement_lock(
        output, workspace_root=WORKSPACE
    )

    assert report["machine_analysis_supplement_lock_valid"] is False
    assert any("analysis design" in issue for issue in report["issues"])


def test_rehashed_artifact_substitution_still_fails_byte_gate(
    tmp_path: Path,
) -> None:
    def attack(payload: dict[str, object]) -> None:
        artifacts = payload["artifacts"]
        target = next(
            item for item in artifacts if item["artifact_id"] == "h1_analysis_code"
        )
        target["file_sha256"] = "0" * 64

    output = _copy_with_change(tmp_path, attack)

    report = validate_analysis_code_supplement_lock(
        output, workspace_root=WORKSPACE
    )

    assert report["machine_analysis_supplement_lock_valid"] is False
    assert any("artifact bytes changed" in issue for issue in report["issues"])


def test_rehashed_authorization_flip_never_passes(tmp_path: Path) -> None:
    output = _copy_with_change(
        tmp_path,
        lambda payload: payload["authorization_boundary"].update(
            {"training_authorized": True}
        ),
    )

    report = validate_analysis_code_supplement_lock(
        output, workspace_root=WORKSPACE
    )

    assert report["machine_analysis_supplement_lock_valid"] is False
    assert any("authorization boundary" in issue for issue in report["issues"])
