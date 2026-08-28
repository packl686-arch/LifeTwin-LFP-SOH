from __future__ import annotations

import importlib.util
from pathlib import Path

import pytest


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "extend_source_transport_estimands_v2_30_40.py"


def _module(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.syspath_prepend(str(ROOT / "scripts"))
    spec = importlib.util.spec_from_file_location("transport_extension", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_extension_has_only_30_and_40_family_scenarios(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    module = _module(monkeypatch)
    result = module.write_extension(tmp_path / "extension", replicates=20)
    assert result["transport_scenarios"] == 64
    assert result["family_counts"] == [30, 40]
    csv_text = (tmp_path / "extension" / "transport_estimand_sensitivity_30_40.csv").read_text()
    assert ",30," in csv_text
    assert ",40," in csv_text
