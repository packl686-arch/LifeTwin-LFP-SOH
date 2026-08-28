from __future__ import annotations

import json
from pathlib import Path

import pytest

from lifetwin.experiments.farasis_a56_rpt_runner import (
    FarasisA56RunError,
    _report,
    validate_preaccess_lock,
)


def test_human_report_keeps_scientific_boundary_and_flow() -> None:
    report = _report(
        {
            "primary_flow": {
                "total": 123,
                "at_risk": 80,
                "interval_event": 50,
                "right_censored": 30,
                "reference_incomplete": 10,
                "already_failed_at_or_before_RPT5": 20,
                "no_post_landmark_followup": 13,
            },
            "support_gate": {"passed": True},
        }
    )
    assert "not p100" in report
    assert "At risk after the fifth valid RPT: 80" in report
    assert "current comparable/model-ready/holdout increments are all zero" in report


def test_preaccess_validator_rejects_receipt_that_does_not_bind_lock(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    protocol = tmp_path / "protocol.json"
    lock = tmp_path / "lock.json"
    receipt = tmp_path / "receipt.json"
    implementation = tmp_path / "implementation.py"
    protocol.write_text("{}\n", encoding="utf-8")
    implementation.write_text("pass\n", encoding="utf-8")
    import lifetwin.experiments.farasis_a56_rpt_runner as runner

    monkeypatch.setattr(runner, "PROTOCOL", Path("protocol.json"))
    monkeypatch.setattr(runner, "LOCK", Path("lock.json"))
    monkeypatch.setattr(runner, "LOCK_RECEIPT", Path("receipt.json"))
    lock.write_text(
        json.dumps(
            {
                "run_id": runner.RUN_ID,
                "run_basename": runner.RUN_BASENAME,
                "status": "locked_for_one_development_only_numeric_qualification_run",
                "protocol_sha256": "0" * 64,
                "implementation_files": [],
            }
        ),
        encoding="utf-8",
    )
    receipt.write_text(
        json.dumps({"implementation_lock_sha256": "0" * 64}), encoding="utf-8"
    )
    with pytest.raises(FarasisA56RunError, match="does not bind"):
        validate_preaccess_lock(tmp_path)
