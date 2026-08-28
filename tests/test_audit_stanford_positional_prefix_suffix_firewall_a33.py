from __future__ import annotations

import importlib
from pathlib import Path

from scripts import audit_stanford_positional_prefix_suffix_firewall_a33 as a33


ROOT = Path(__file__).resolve().parents[1]


def test_a33_module_entrypoint_imports_without_archive_access() -> None:
    imported = importlib.import_module(
        "scripts.audit_stanford_positional_prefix_suffix_firewall_a33"
    )
    assert imported.RUN_ID.endswith("V2_1_A33_A1")


def test_a33_binds_immutable_a32_failure() -> None:
    result = a33._validate_a32_failure(ROOT)
    assert result["scientific_gate_status"] == "not_evaluated"
    assert result["sha256"] == a33.A32_FAILURE_SHA256


def test_a33_run_id_does_not_reuse_a32() -> None:
    assert a33.RUN_ID != a33.a32.RUN_ID
