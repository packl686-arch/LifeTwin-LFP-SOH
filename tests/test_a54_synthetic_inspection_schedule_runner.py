from __future__ import annotations

import json
from pathlib import Path

import pytest

from scripts.run_a54_synthetic_inspection_schedule_sensitivity import (
    A54RunnerError,
    DEFAULT_PROTOCOL,
    run,
)


def test_a54_runner_is_synthetic_complete_and_non_scientific(tmp_path: Path) -> None:
    output = tmp_path / "a54"
    result = run(protocol_path=DEFAULT_PROTOCOL, output_dir=output)
    assert result["terminal_status"] == "completed_synthetic_mechanism_diagnostic"
    assert result["coarsened_dense_matches_direct_common"] is True
    assert result["raw_common_minus_dense_nll"] < 0.0
    assert result["project_data_read"] is False
    assert result["tongji_accessed"] is False
    assert result["scientific_evidence_increment"] == 0
    complete = json.loads((output / "COMPLETE.json").read_text(encoding="utf-8"))
    assert complete["scientific_evidence_increment"] == 0


def test_a54_refuses_to_reuse_run_directory(tmp_path: Path) -> None:
    output = tmp_path / "a54"
    output.mkdir()
    with pytest.raises(A54RunnerError, match="refusing to reuse"):
        run(protocol_path=DEFAULT_PROTOCOL, output_dir=output)


def test_a54_protocol_drift_fails_before_output_creation(tmp_path: Path) -> None:
    payload = json.loads(DEFAULT_PROTOCOL.read_text(encoding="utf-8"))
    payload["synthetic_design"]["rate"] = 0.004
    protocol = tmp_path / "tampered_protocol.json"
    protocol.write_text(json.dumps(payload), encoding="utf-8")
    output = tmp_path / "a54"
    with pytest.raises(A54RunnerError, match="synthetic design changed"):
        run(protocol_path=protocol, output_dir=output)
    assert not output.exists()
