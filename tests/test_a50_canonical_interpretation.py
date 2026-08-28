"""Regression checks for the A50R1/A50R2 interpretation boundary."""

from __future__ import annotations

import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
INDEX = ROOT / "research/early_cycle_shift/reproducibility/A50R2_RESULT_BOUNDARY_NOTICE_20260826.json"


def _read(path: str) -> dict:
    return json.loads((ROOT / path).read_text(encoding="utf-8"))


def test_a50r1_raw_result_requires_erratum_interpretation() -> None:
    index = json.loads(INDEX.read_text(encoding="utf-8"))
    a50r1 = index["paired_versions"]["a50r1"]
    erratum = _read(a50r1["erratum_path"])
    assert a50r1["raw_result_direct_read"] == "superseded_for_interpretation"
    assert erratum["original_result_remains_immutable"] is True
    assert erratum["observed_execution_facts"]["restricted_builtin_pickle_deserialization_executed"] is True
    assert erratum["scientific_interpretation_correction"]["current_model_ready_increment"] == 0


def test_a50r2_completed_manifest_and_canonical_increment_boundary() -> None:
    index = json.loads(INDEX.read_text(encoding="utf-8"))
    result = _read(index["paired_versions"]["a50r2"]["result_path"])
    manifest = _read(index["paired_versions"]["a50r2"]["manifest_path"])
    complete = _read(
        "research/early_cycle_shift/q1_v2_outputs/"
        "stanford_numeric_capacity_only_v2_1_a50r2_a1/COMPLETE.json"
    )
    assert complete["computation_status"] == "completed"
    assert manifest["run_id"] == complete["run_id"] == index["run_id"]
    assert result["execution_status"] == "completed"
    assert result["numeric_interval_support_audit"]["aggregate"]["completed_member_count"] == 181
    assert index["scientific_increment"]["current_comparable_increment"] == 0
    assert index["scientific_increment"]["current_model_ready_increment"] == 0
    assert index["scientific_increment"]["interval_holdout_increment"] == 0


def test_current_a44r2_pointer_is_unchanged() -> None:
    pointer = _read("research/early_cycle_shift/q1_v2_outputs/CURRENT_RESEARCH_STATE_POINTER.json")
    assert pointer["latest_completed_execution"] == "SOURCE_COMPARABILITY_AUDIT_A44R1_V2_1_A1"
    assert pointer["in_flight_execution"] is None
