from __future__ import annotations

import json
from pathlib import Path
import subprocess
import sys

import pytest

from scripts import run_a55r2_source_specific_endpoint_coarsening as runner


def test_direct_cli_help_has_no_scripts_namespace_import_failure() -> None:
    completed = subprocess.run(
        [sys.executable, str(Path(runner.__file__).resolve()), "--help"],
        cwd=runner.PROJECT_ROOT,
        capture_output=True,
        text=True,
        check=False,
    )
    assert completed.returncode == 0, completed.stderr
    assert "--protocol" in completed.stdout


def test_protocol_incorporates_a55r1_scientific_contract() -> None:
    payload, base = runner._load_protocol(runner.DEFAULT_PROTOCOL)
    assert base["protocol_id"].endswith("A55R1_SOURCE_SPECIFIC_ENDPOINT_COARSENING_20260827")
    assert payload["scientific_scope"]["model_training"] is False
    assert payload["scientific_scope"]["tongji_access"] is False


def test_contract_hash_drift_fails_before_output(tmp_path: Path) -> None:
    payload = json.loads(runner.DEFAULT_PROTOCOL.read_text(encoding="utf-8"))
    payload["incorporated_scientific_contract"]["sha256"] = "0" * 64
    changed = tmp_path / "changed.json"
    changed.write_text(json.dumps(payload), encoding="utf-8")
    output = tmp_path / "output"
    with pytest.raises(runner.A55R2RunnerError, match="contract bytes changed"):
        runner.run(protocol_path=changed, output_dir=output)
    assert not output.exists()


def test_existing_output_is_never_reused(tmp_path: Path) -> None:
    output = tmp_path / "existing"
    output.mkdir()
    with pytest.raises(runner.A55R2RunnerError, match="refusing to reuse"):
        runner.run(protocol_path=tmp_path / "missing.json", output_dir=output)
