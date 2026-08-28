from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Mapping


PROTOCOL = Path(
    "research/early_cycle_shift/q1_protocol_v2/"
    "PROTOCOL_V2_1_AMENDMENT_A39_FARASIS_COORDINATE_AUDIT_20260826.json"
)


class ProtocolA39CandidateValidationError(ValueError):
    pass


_REQUIRED_COLUMNS = {
    "current (A)",
    "voltage (V)",
    "step_no",
    "rpt",
    "soc",
    "time_stamp",
    "temp",
    "net_thrgh_ah",
    "del_time",
}


def validate_a39_payload(payload: Mapping[str, Any]) -> None:
    if payload.get("status") != "candidate_only_pre_coordinate_audit":
        raise ProtocolA39CandidateValidationError("A39 must remain candidate-only")
    if payload.get("parent_run_id") != "FARASIS_A38_RAW_SEMANTICS_PILOT_V2_1_A1":
        raise ProtocolA39CandidateValidationError("A39 parent run drifted")
    if payload.get("source_family_id") != "FARASIS_COMMERCIAL_NMC":
        raise ProtocolA39CandidateValidationError("A39 source family drifted")
    if payload.get("scientific_evidence_increased_by_candidate_creation") is not False:
        raise ProtocolA39CandidateValidationError("A39 candidate evidence boundary drifted")

    selection = payload.get("selection_rule")
    if not isinstance(selection, Mapping):
        raise ProtocolA39CandidateValidationError("A39 selection rule missing")
    if selection.get("representative_count") != 8:
        raise ProtocolA39CandidateValidationError("A39 representative count drifted")
    if selection.get("selection_uses_outcome_or_lifetime") is not False:
        raise ProtocolA39CandidateValidationError("A39 selection is outcome-dependent")
    if selection.get("selection_uses_coordinate_values") is not False:
        raise ProtocolA39CandidateValidationError("A39 selection is coordinate-dependent")

    access = payload.get("allowed_row_access")
    if not isinstance(access, Mapping):
        raise ProtocolA39CandidateValidationError("A39 access contract missing")
    if set(access.get("columns", [])) != _REQUIRED_COLUMNS:
        raise ProtocolA39CandidateValidationError("A39 column contract drifted")
    if access.get("number_relationship_xlsx_allowed") is not False:
        raise ProtocolA39CandidateValidationError("A39 workbook boundary drifted")
    if access.get("imported_cycle_life_or_efc_labels_allowed") is not False:
        raise ProtocolA39CandidateValidationError("A39 imported-label boundary drifted")

    coordinate = payload.get("frozen_coordinate_audit")
    if not isinstance(coordinate, Mapping):
        raise ProtocolA39CandidateValidationError("A39 coordinate contract missing")
    if set(coordinate.get("candidate_coordinates", [])) != {
        "net_thrgh_ah",
        "step_no",
        "time_stamp",
    }:
        raise ProtocolA39CandidateValidationError("A39 coordinate fields drifted")
    if coordinate.get("noninterpolation") is not True:
        raise ProtocolA39CandidateValidationError("A39 must remain non-interpolated")
    if coordinate.get("p100_or_l80_decision") is not False:
        raise ProtocolA39CandidateValidationError("A39 cannot create endpoints")
    if coordinate.get("physical_cycle_equivalence_claim") is not False:
        raise ProtocolA39CandidateValidationError("A39 cannot claim physical-cycle equivalence")

    outputs = payload.get("outputs_allowed")
    if not isinstance(outputs, Mapping):
        raise ProtocolA39CandidateValidationError("A39 output contract missing")
    for key in (
        "individual_rows_or_raw_values",
        "endpoint_events_or_l80",
        "reference_capacity_or_risk_set",
        "training_authorized",
    ):
        if outputs.get(key) is not False:
            raise ProtocolA39CandidateValidationError(f"A39 output boundary drifted: {key}")
    if outputs.get("support_or_model_count_increment") != 0:
        raise ProtocolA39CandidateValidationError("A39 support increment drifted")


def validate_a39_file(root: Path = Path(".")) -> None:
    payload = json.loads((root / PROTOCOL).read_text(encoding="utf-8"))
    if not isinstance(payload, Mapping):
        raise ProtocolA39CandidateValidationError("A39 JSON must be an object")
    validate_a39_payload(payload)
