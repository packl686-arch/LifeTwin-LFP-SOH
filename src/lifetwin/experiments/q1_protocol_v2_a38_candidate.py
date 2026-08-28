from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Mapping


PROTOCOL = Path("research/early_cycle_shift/q1_protocol_v2/PROTOCOL_V2_1_AMENDMENT_A38_FARASIS_RAW_SEMANTICS_PILOT_20260826.json")


class ProtocolA38CandidateValidationError(ValueError):
    pass


def validate_a38_payload(payload: Mapping[str, Any]) -> None:
    if payload.get("status") != "candidate_only_pre_numeric_row_access":
        raise ProtocolA38CandidateValidationError("A38 must remain candidate-only")
    if payload.get("source_family_id") != "FARASIS_COMMERCIAL_NMC" or payload.get("training_authorized") is not False:
        raise ProtocolA38CandidateValidationError("A38 source or training boundary drifted")
    selection = payload.get("selection_rule")
    if not isinstance(selection, Mapping) or selection.get("representative_count") != 8 or selection.get("selection_uses_outcome_or_lifetime") is not False:
        raise ProtocolA38CandidateValidationError("A38 representative rule drifted")
    outputs = payload.get("outputs_allowed")
    if not isinstance(outputs, Mapping) or outputs.get("individual_rows_or_raw_values") is not False or outputs.get("endpoint_events_or_l80") is not False or outputs.get("support_or_model_count_increment") != 0:
        raise ProtocolA38CandidateValidationError("A38 output boundary drifted")
    access = payload.get("allowed_row_access")
    if not isinstance(access, Mapping) or access.get("number_relationship_xlsx_allowed") is not False or access.get("imported_cycle_life_or_efc_labels_allowed") is not False:
        raise ProtocolA38CandidateValidationError("A38 forbidden input boundary drifted")


def validate_a38_file(root: Path = Path(".")) -> None:
    payload = json.loads((root / PROTOCOL).read_text(encoding="utf-8"))
    if not isinstance(payload, Mapping):
        raise ProtocolA38CandidateValidationError("A38 JSON must be an object")
    validate_a38_payload(payload)
