from __future__ import annotations

import json
from pathlib import Path

from lifetwin.data.integrity import canonical_json_sha256
from lifetwin.experiments.early_cycle_execution_lock import (
    EXECUTION_LOCK_FILENAME,
    validate_authorized_execution_supplement_lock,
)


ROOT = Path(__file__).resolve().parents[1]
LOCK = ROOT / "research" / "early_cycle_shift" / EXECUTION_LOCK_FILENAME


def test_workspace_authorized_execution_supplement_lock_is_valid() -> None:
    result = validate_authorized_execution_supplement_lock(
        LOCK, workspace_root=ROOT
    )

    assert result["status"] == "valid", result["issues"]
    assert result["development_execution_authorized_by_lock"] is True
    assert result["process_sealed_input_open_authorized_by_lock"] is False
    assert result["process_sealed_truth_open_authorized_by_lock"] is False
    assert result["process_sealed_scoring_authorized_by_lock"] is False


def test_execution_lock_rejects_rehashed_design_drift(tmp_path: Path) -> None:
    value = json.loads(LOCK.read_text(encoding="utf-8"))
    value["frozen_execution_design"]["model_seeds"] = [1, 2, 3, 4, 5]
    payload = dict(value)
    payload.pop("lock_content_sha256")
    value["lock_content_sha256"] = canonical_json_sha256(payload)
    changed = tmp_path / EXECUTION_LOCK_FILENAME
    changed.write_text(
        json.dumps(value, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )

    result = validate_authorized_execution_supplement_lock(
        changed, workspace_root=ROOT
    )

    assert result["status"] == "invalid"
    assert "frozen execution design changed" in result["issues"]
