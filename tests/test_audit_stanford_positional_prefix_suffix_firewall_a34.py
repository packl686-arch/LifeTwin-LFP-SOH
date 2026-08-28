from __future__ import annotations

import importlib
from pathlib import Path

from scripts import audit_stanford_positional_prefix_suffix_firewall_a34 as a34


ROOT = Path(__file__).resolve().parents[1]


def test_a34_module_entrypoint_imports_without_archive_access() -> None:
    imported = importlib.import_module(
        "scripts.audit_stanford_positional_prefix_suffix_firewall_a34"
    )
    assert imported.RUN_ID.endswith("V2_1_A34_A1")


def test_a34_binds_immutable_a33_interruption() -> None:
    result = a34._validate_a33_interruption(ROOT)
    assert result["scientific_gate_status"] == "not_evaluated"
    assert result["failed_sha256"] == a34.A33_FAILURE_SHA256
    assert not result["same_run_retried_or_resumed"]


def test_a34_run_id_does_not_reuse_prior_attempts() -> None:
    assert a34.RUN_ID != a34.a32.RUN_ID
    assert not a34.RUN_ID.endswith("V2_1_A33_A1")
