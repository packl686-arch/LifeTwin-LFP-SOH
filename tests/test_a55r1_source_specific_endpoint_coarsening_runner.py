from __future__ import annotations

import json
from pathlib import Path

import pytest

from scripts import run_a55r1_source_specific_endpoint_coarsening as runner


def test_protocol_retains_failed_a55_and_zero_scientific_increment() -> None:
    payload = runner._load_protocol(runner.DEFAULT_PROTOCOL)
    assert payload["supersedes"]["terminal_status"] == "failed_closed_execution_contract"
    assert payload["scientific_scope"]["model_training"] is False
    assert payload["scientific_scope"]["tongji_access"] is False
    assert payload["scientific_scope"]["scientific_evidence_increment"] == 0


def test_input_drift_fails_before_output_creation(tmp_path: Path) -> None:
    payload = json.loads(runner.DEFAULT_PROTOCOL.read_text(encoding="utf-8"))
    payload["input_contract"][1]["bytes"] += 1
    changed = tmp_path / "changed.json"
    changed.write_text(json.dumps(payload), encoding="utf-8")
    output = tmp_path / "output"
    with pytest.raises(runner.A55R1RunnerError, match="input bytes changed"):
        runner.run(protocol_path=changed, output_dir=output)
    assert not output.exists()


def test_existing_output_is_never_reused(tmp_path: Path) -> None:
    output = tmp_path / "existing"
    output.mkdir()
    with pytest.raises(runner.A55R1RunnerError, match="refusing to reuse"):
        runner.run(protocol_path=tmp_path / "missing.json", output_dir=output)
