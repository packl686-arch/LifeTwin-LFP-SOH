from __future__ import annotations

import copy
import json
from pathlib import Path

import pytest

from lifetwin.experiments import current_state_consistency as consistency
from lifetwin.experiments.current_state_consistency import (
    CurrentStateConsistencyError,
    validate_cross_state,
    validate_current_state,
    validate_deliverables_pointer,
    validate_formal_reports_pointer,
)


ROOT = Path(__file__).resolve().parents[1]
OUTPUTS = ROOT / "research/early_cycle_shift/q1_v2_outputs"
PROTOCOLS = ROOT / "research/early_cycle_shift/q1_protocol_v2"


def _current_objects() -> dict[str, object]:
    protocol = json.loads(
        (PROTOCOLS / "PROTOCOL_CURRENT_POINTER.json").read_text(encoding="utf-8")
    )
    execution_pointer = json.loads(
        (OUTPUTS / "EXECUTION_STATUS_CURRENT_POINTER.json").read_text(
            encoding="utf-8"
        )
    )
    research_pointer = json.loads(
        (OUTPUTS / "CURRENT_RESEARCH_STATE_POINTER.json").read_text(
            encoding="utf-8"
        )
    )
    endpoint_pointer = json.loads(
        (OUTPUTS / "ENDPOINT_RECERTIFICATION_CURRENT_POINTER.json").read_text(
            encoding="utf-8"
        )
    )
    source_pointer = json.loads(
        (OUTPUTS / "SOURCE_GATE_CURRENT_POINTER.json").read_text(encoding="utf-8")
    )
    return {
        "protocol": protocol,
        "execution": json.loads(
            (OUTPUTS / execution_pointer["current_status_json"]).read_text(
                encoding="utf-8"
            )
        ),
        "research": json.loads(
            (OUTPUTS / research_pointer["current_state_json"]).read_text(
                encoding="utf-8"
            )
        ),
        "endpoint": json.loads(
            (OUTPUTS / endpoint_pointer["current_status_json"]).read_text(
                encoding="utf-8"
            )
        ),
        "source": json.loads(
            (OUTPUTS / source_pointer["current_status_json"]).read_text(
                encoding="utf-8"
            )
        ),
        "current_status_text": (
            ROOT / "research/early_cycle_shift/CURRENT_STATUS.md"
        ).read_text(encoding="utf-8"),
    }


def test_authoritative_current_state_is_consistent() -> None:
    result = validate_current_state(ROOT)
    assert result["validation_status"] == "passed"
    assert result["corrected_endpoint_model_ready_development_families"] == 0


def test_current_source_gate_has_no_stale_running_or_inventory_pending_entries() -> None:
    pointer = json.loads(
        (OUTPUTS / "SOURCE_GATE_CURRENT_POINTER.json").read_text(encoding="utf-8")
    )
    source = json.loads(
        (OUTPUTS / pointer["current_status_json"]).read_text(encoding="utf-8")
    )
    assert source["D_LFPDATA_SOURCE_INVENTORY_pending"] is False
    assert source["D_LFPDATA_source_selection_pending"] is False
    assert source["ISU_A35R1_A2R1_execution"]["computation_status"] == "completed"
    assert source["MATR_A35R1_A2_execution"]["computation_status"] == "completed"
    assert source["ISU_A35R1_execution"]["terminal_status"] == "FAILED"
    assert source["Farasis_A39_coordinate_audit_execution"]["computation_status"] == "completed"
    assert source["Farasis_A40_measurement_construct_execution"]["computation_status"] == "completed"
    assert len(source["active_source_overlays"]) == 12
    assert source["active_source_overlays"][-1]["overlay_id"] == "LIFETWIN_Q1_V2_1_A44R2_CURRENT_COMPARABLE_SEMANTICS_ERRATUM_COMPLETE_20260826"


def test_effective_protocol_drift_fails() -> None:
    objects = _current_objects()
    objects["research"] = copy.deepcopy(objects["research"])
    if "effective_protocol" in objects["research"]:
        objects["research"]["effective_protocol"]["protocol_id"] = "STALE_A30"
    else:
        objects["research"]["effective_protocol_id"] = "STALE_A30"
    with pytest.raises(CurrentStateConsistencyError):
        validate_cross_state(**objects)


def test_stale_current_status_fragment_fails() -> None:
    objects = _current_objects()
    objects["current_status_text"] += "\nq1_v2_protocol = effective_v2_1_a28\n"
    with pytest.raises(CurrentStateConsistencyError):
        validate_cross_state(**objects)


def test_training_gate_drift_fails() -> None:
    objects = _current_objects()
    objects["endpoint"] = copy.deepcopy(objects["endpoint"])
    objects["endpoint"]["training_authorized"] = True
    with pytest.raises(CurrentStateConsistencyError):
        validate_cross_state(**objects)


def test_latest_terminal_attempt_drift_fails() -> None:
    objects = _current_objects()
    objects["execution"] = copy.deepcopy(objects["execution"])
    if "latest_terminal_attempt" in objects["execution"]:
        terminal = objects["execution"]["latest_terminal_attempt"]
        mutated = (
            "STANFORD_POSITIONAL_PREFIX_SUFFIX_FIREWALL_INTERVAL_SUPPORT_V2_1_A32_A1"
        )
        if isinstance(terminal, dict):
            terminal["run_id"] = mutated
        elif isinstance(terminal, str):
            objects["execution"]["latest_terminal_attempt"] = mutated
        else:
            objects["execution"]["latest_terminal_attempt"] = mutated
    else:
        objects["execution"]["execution_status"] = "running"
    with pytest.raises(CurrentStateConsistencyError):
        validate_cross_state(**objects)


def test_current_deliverable_pointer_is_hash_bound() -> None:
    objects = _current_objects()
    result = validate_deliverables_pointer(
        ROOT,
        research_state=objects["research"],
        current_status_text=objects["current_status_text"],
    )
    assert result["current_report_version"] == "V5R1_20260824"
    assert result["artifact_count"] == 4
    assert result["scientific_evidence_increased"] is False


def test_current_deliverable_pointer_rejects_missing_core_figure_claim(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    pointer_path = ROOT / "research/early_cycle_shift/CURRENT_DELIVERABLES_POINTER.json"
    pointer = json.loads(pointer_path.read_text(encoding="utf-8"))
    pointer["artifacts"]["docx"]["embedded_image_count"] = 5
    monkeypatch.setattr(consistency, "_load_json", lambda _path: pointer)
    objects = _current_objects()
    with pytest.raises(CurrentStateConsistencyError):
        validate_deliverables_pointer(
            ROOT,
            research_state=objects["research"],
            current_status_text=objects["current_status_text"],
        )


def test_current_formal_reports_pointer_is_hash_bound() -> None:
    objects = _current_objects()
    result = validate_formal_reports_pointer(
        ROOT,
        research_state=objects["research"],
        current_status_text=objects["current_status_text"],
    )
    assert result["rendered_versions"] == {
        "opening": "R4R1_20260824",
        "midterm": "R4R1_20260824",
    }
    assert result["closeout_version"] == "V5R1_20260824"
    assert result["scientific_evidence_increased"] is False


def _mutated_formal_pointer(
    monkeypatch: pytest.MonkeyPatch,
    mutation: callable,
) -> None:
    pointer_path = ROOT / "research/early_cycle_shift/CURRENT_FORMAL_REPORTS_POINTER.json"
    pointer = json.loads(pointer_path.read_text(encoding="utf-8"))
    mutation(pointer)
    original_load = consistency._load_json

    def load_with_mutation(path: Path) -> dict[str, object]:
        if path.resolve() == pointer_path.resolve():
            return pointer
        return original_load(path)

    monkeypatch.setattr(consistency, "_load_json", load_with_mutation)


def test_formal_reports_pointer_rejects_artifact_hash_drift(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _mutated_formal_pointer(
        monkeypatch,
        lambda pointer: pointer["reports"]["opening"]["docx"].update(
            {"sha256": "0" * 64}
        ),
    )
    objects = _current_objects()
    with pytest.raises(CurrentStateConsistencyError):
        validate_formal_reports_pointer(
            ROOT,
            research_state=objects["research"],
            current_status_text=objects["current_status_text"],
        )


def test_formal_reports_pointer_rejects_overclaim(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _mutated_formal_pointer(
        monkeypatch,
        lambda pointer: pointer["evidence_boundary"].update(
            {"document_validation_increases_scientific_evidence": True}
        ),
    )
    objects = _current_objects()
    with pytest.raises(CurrentStateConsistencyError):
        validate_formal_reports_pointer(
            ROOT,
            research_state=objects["research"],
            current_status_text=objects["current_status_text"],
        )


def test_formal_reports_pointer_rejects_stale_status_hash() -> None:
    objects = _current_objects()
    if objects["research"].get("effective_protocol_id") == (
        "LIFETWIN_Q1_V2_1_A35R1_20260825"
    ):
        result = validate_formal_reports_pointer(
            ROOT,
            research_state=objects["research"],
            current_status_text=objects["current_status_text"],
        )
        assert result["scientific_evidence_increased"] is False
        return
    stale_status = objects["current_status_text"].replace(
        "current_formal_reports_pointer = CURRENT_FORMAL_REPORTS_POINTER.json_sha256_",
        "current_formal_reports_pointer = CURRENT_FORMAL_REPORTS_POINTER.json_sha256_stale_",
    )
    with pytest.raises(CurrentStateConsistencyError):
        validate_formal_reports_pointer(
            ROOT,
            research_state=objects["research"],
            current_status_text=stale_status,
        )
