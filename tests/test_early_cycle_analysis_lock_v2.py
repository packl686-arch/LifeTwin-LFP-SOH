from __future__ import annotations

import json
from pathlib import Path

from lifetwin.data.integrity import canonical_json_sha256
from lifetwin.experiments.early_cycle_analysis_lock_v2 import (
    ANALYSIS_LOCK_V2_FILENAME,
    validate_analysis_code_supplement_lock_v2,
)


WORKSPACE = Path(__file__).resolve().parents[1]
LOCK = (
    WORKSPACE
    / "research"
    / "early_cycle_shift"
    / ANALYSIS_LOCK_V2_FILENAME
)


def _copy_with_change(tmp_path: Path, change) -> Path:
    payload = json.loads(LOCK.read_text(encoding="utf-8"))
    change(payload)
    content = dict(payload)
    content.pop("lock_content_sha256", None)
    payload["lock_content_sha256"] = canonical_json_sha256(content)
    output = tmp_path / ANALYSIS_LOCK_V2_FILENAME
    output.write_text(
        json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    return output


def test_analysis_supplement_v2_lock_is_valid_but_never_authorizes() -> None:
    report = validate_analysis_code_supplement_lock_v2(LOCK)

    assert report["machine_analysis_supplement_lock_v2_valid"] is True
    assert report["training_authorized_by_validation"] is False
    assert report["real_analysis_authorized_by_validation"] is False
    assert report["real_robustness_authorized_by_validation"] is False
    assert report["holdout_scoring_authorized_by_validation"] is False


def test_analysis_supplement_v2_detects_content_tampering(tmp_path: Path) -> None:
    payload = json.loads(LOCK.read_text(encoding="utf-8"))
    payload["status"] = "tampered"
    output = tmp_path / ANALYSIS_LOCK_V2_FILENAME
    output.write_text(json.dumps(payload), encoding="utf-8")

    report = validate_analysis_code_supplement_lock_v2(
        output, workspace_root=WORKSPACE
    )

    assert report["machine_analysis_supplement_lock_v2_valid"] is False
    assert any("content hash" in issue for issue in report["issues"])


def test_rehashed_h2_threshold_identity_change_fails_semantic_gate(
    tmp_path: Path,
) -> None:
    output = _copy_with_change(
        tmp_path,
        lambda payload: payload["frozen_analysis_design"].update(
            {"h2_source_threshold_identity": ["prefix_p", "method_id"]}
        ),
    )

    report = validate_analysis_code_supplement_lock_v2(
        output, workspace_root=WORKSPACE
    )

    assert report["machine_analysis_supplement_lock_v2_valid"] is False
    assert any("V2 design" in issue for issue in report["issues"])


def test_rehashed_v2_artifact_substitution_fails_byte_gate(tmp_path: Path) -> None:
    def attack(payload: dict[str, object]) -> None:
        artifacts = payload["artifacts"]
        target = next(
            item
            for item in artifacts
            if item["artifact_id"] == "h2_source_score_code"
        )
        target["file_sha256"] = "0" * 64

    output = _copy_with_change(tmp_path, attack)

    report = validate_analysis_code_supplement_lock_v2(
        output, workspace_root=WORKSPACE
    )

    assert report["machine_analysis_supplement_lock_v2_valid"] is False
    assert any("artifact bytes changed" in issue for issue in report["issues"])


def test_rehashed_v2_authorization_flip_never_passes(tmp_path: Path) -> None:
    output = _copy_with_change(
        tmp_path,
        lambda payload: payload["authorization_boundary"].update(
            {"training_authorized": True}
        ),
    )

    report = validate_analysis_code_supplement_lock_v2(
        output, workspace_root=WORKSPACE
    )

    assert report["machine_analysis_supplement_lock_v2_valid"] is False
    assert any("authorization boundary" in issue for issue in report["issues"])
