from __future__ import annotations

import json
from pathlib import Path

import pytest

from scripts import run_a55_source_specific_endpoint_coarsening as runner


def test_protocol_is_frozen_to_three_development_endpoint_releases() -> None:
    payload = runner._load_protocol(runner.DEFAULT_PROTOCOL)
    sources = {item["source_family_id"] for item in payload["input_contract"]}
    assert sources == {
        "MATR_A123_FASTCHARGE",
        "UCONN_ISU_ILCC_AGING",
        "MICHIGAN_BATTERY_LAB_NMC",
    }
    assert payload["scientific_scope"]["tongji_access"] is False
    assert payload["scientific_scope"]["model_training"] is False


def test_protocol_hash_drift_fails_before_output_creation(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    protocol = json.loads(runner.DEFAULT_PROTOCOL.read_text(encoding="utf-8"))
    protocol["input_contract"][0]["sha256"] = "0" * 64
    changed = tmp_path / "changed_protocol.json"
    changed.write_text(json.dumps(protocol), encoding="utf-8")
    output = tmp_path / "output"
    with pytest.raises(runner.A55RunnerError, match="input bytes changed"):
        runner.run(protocol_path=changed, output_dir=output)
    assert not output.exists()


def test_existing_output_is_refused_before_protocol_or_endpoint_read(
    tmp_path: Path,
) -> None:
    output = tmp_path / "existing"
    output.mkdir()
    with pytest.raises(runner.A55RunnerError, match="refusing to reuse"):
        runner.run(protocol_path=tmp_path / "missing.json", output_dir=output)
