from __future__ import annotations

from pathlib import Path

import pytest

from lifetwin.experiments.isu_a35r1_source_lock import build_plan


def test_isu_lock_does_not_open_while_matr_nominal_a2_is_pending() -> None:
    root = Path(__file__).resolve().parents[1]
    with pytest.raises(Exception):
        build_plan(root, verification_time="2026-08-26T04:00:00+08:00", passed_count=5)


def test_isu_lock_rejects_current_state_drift(monkeypatch: pytest.MonkeyPatch) -> None:
    root = Path(__file__).resolve().parents[1]
    import lifetwin.experiments.isu_a35r1_source_lock as module

    original = module._read_json

    def fake(path: Path):
        if path.name == "CURRENT_RESEARCH_STATE_POINTER.json":
            return {"current_state_json": "missing.json"}
        return original(path)

    monkeypatch.setattr(module, "_read_json", fake)
    with pytest.raises(Exception):
        build_plan(root, verification_time="2026-08-26T04:00:00+08:00", passed_count=5)
