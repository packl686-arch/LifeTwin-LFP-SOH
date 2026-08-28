from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Mapping


PROTOCOL = Path(
    "research/early_cycle_shift/q1_protocol_v2/"
    "PROTOCOL_V2_1_AMENDMENT_A40_FARASIS_MEASUREMENT_CONSTRUCT_GATE_20260826.json"
)


class ProtocolA40CandidateValidationError(ValueError):
    pass


def validate_a40_payload(payload: Mapping[str, Any]) -> None:
    if payload.get("status") != "candidate_only_pre_metadata_construct_audit":
        raise ProtocolA40CandidateValidationError("A40 must remain candidate-only")
    if payload.get("parent_run_id") != "FARASIS_A39_COORDINATE_AUDIT_V2_1_A1":
        raise ProtocolA40CandidateValidationError("A40 parent run drifted")
    if payload.get("source_family_id") != "FARASIS_COMMERCIAL_NMC":
        raise ProtocolA40CandidateValidationError("A40 source family drifted")
    evidence = payload.get("allowed_evidence")
    if not isinstance(evidence, Mapping):
        raise ProtocolA40CandidateValidationError("A40 evidence contract missing")
    for key in ("raw_archive_payload", "number_relationship_xlsx", "individual_rows_or_lifetime_labels"):
        if evidence.get(key) is not False:
            raise ProtocolA40CandidateValidationError(f"A40 forbidden evidence boundary drifted: {key}")
    rule = payload.get("frozen_decision_rule")
    if not isinstance(rule, Mapping) or rule.get("result_driven_rescue") is not False:
        raise ProtocolA40CandidateValidationError("A40 decision rule drifted")
    outputs = payload.get("outputs_allowed")
    if not isinstance(outputs, Mapping):
        raise ProtocolA40CandidateValidationError("A40 output contract missing")
    for key in ("individual_rows_or_raw_values", "endpoint_events_or_l80", "training_authorized"):
        if outputs.get(key) is not False:
            raise ProtocolA40CandidateValidationError(f"A40 output boundary drifted: {key}")
    if outputs.get("support_or_model_count_increment") != 0:
        raise ProtocolA40CandidateValidationError("A40 support increment drifted")


def validate_a40_file(root: Path = Path(".")) -> None:
    payload = json.loads((root / PROTOCOL).read_text(encoding="utf-8"))
    if not isinstance(payload, Mapping):
        raise ProtocolA40CandidateValidationError("A40 JSON must be an object")
    validate_a40_payload(payload)
