from __future__ import annotations

import hashlib
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
INDEX = ROOT / "research/early_cycle_shift/reproducibility/D_LFPDATA_USAGE_BOUNDARY_CURRENT_20260827.json"
NOTE = ROOT / "research/early_cycle_shift/reproducibility/D_LFPDATA_USAGE_BOUNDARY_CURRENT_20260827.md"


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _index() -> dict:
    return json.loads(INDEX.read_text(encoding="utf-8"))


def test_current_index_is_explicit_about_d_drive_scientific_boundary() -> None:
    index = _index()
    state = index["current_scientific_state"]
    assert index["status"] == "current_usage_index_no_scientific_increment"
    assert state["current_analysis_eligible_comparable_families"] == 0
    assert state["model_ready_families"] == 0
    assert state["interval_holdout_families"] == 0
    assert state["training_authorized"] is False
    assert state["lodo_authorized"] is False
    assert state["holdout_scoring_authorized"] is False
    assert state["jcr_q1_reached"] is False
    note = NOTE.read_text(encoding="utf-8")
    assert "has therefore been **used**, but not as a current training or" in note


def test_a50r2_flow_and_zero_increment_are_machine_checkable() -> None:
    item = next(
        row
        for row in _index()["numeric_diagnostic_access"]
        if row["run_id"].endswith("A50R2_A1")
    )
    flow = item["flow"]
    assert flow["processed_members"] == 181
    assert flow["at_risk"] == flow["interval_events"] + flow["right_censored"]
    assert item["scientific_increment"] == 0
    assert flow["physical_cycle_100_claim"] is False


def test_a53r4_is_a_non_executed_candidate_with_bound_hashes() -> None:
    item = next(row for row in _index()["metadata_only_access"] if row["run_id"] == "A53R4")
    assert item["execution_status"] == "candidate_not_executed"
    assert item["values_or_identity_opened"] is False
    for key in ("protocol", "runner", "test"):
        path = ROOT / item[f"{key}_path"]
        assert _sha256(path) == item[f"{key}_sha256"]


def test_same_archive_is_explicitly_paired_to_both_stanford_diagnostics() -> None:
    rows = _index()["numeric_diagnostic_access"]
    assert len(rows) == 2
    archive_hashes = {row["archive_sha256"] for row in rows}
    assert archive_hashes == {"0b79cbec6b28adebb0511df60f28cc8e9bf88eb13101cd660a744112de1e2548"}
    assert {row["scientific_increment"] for row in rows} == {0}
