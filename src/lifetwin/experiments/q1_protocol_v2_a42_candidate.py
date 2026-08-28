from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Mapping


PROTOCOL = Path(
    "research/early_cycle_shift/q1_protocol_v2/"
    "PROTOCOL_V2_1_AMENDMENT_A42_NASA_RANDOM_WALK_CROSSWALK_ENDPOINT_CANDIDATE_20260826.json"
)


class ProtocolA42CandidateValidationError(ValueError):
    pass


def validate_a42_payload(payload: Mapping[str, Any]) -> None:
    if payload.get("status") != "candidate_locked_pre_numeric_access_not_effective":
        raise ProtocolA42CandidateValidationError("A42 must remain a candidate")
    if payload.get("parent_selection_run_id") != "D_LFPDATA_SOURCE_SELECTION_V2_1_A1":
        raise ProtocolA42CandidateValidationError("A42 parent selection drifted")
    if payload.get("source_family_id") != "NASA_AMES_18650":
        raise ProtocolA42CandidateValidationError("A42 family drifted")
    campaigns = payload.get("campaigns")
    if not isinstance(campaigns, list) or [item.get("campaign_id") for item in campaigns] != ["NASA_AMES_RANDOM_WALK", "NASA_AMES_ORDINARY_AGEING"]:
        raise ProtocolA42CandidateValidationError("A42 campaign split drifted")
    for item in campaigns:
        if item.get("chemistry_status") != "unknown_li_ion_not_lfp_confirmed":
            raise ProtocolA42CandidateValidationError("A42 chemistry must remain unknown")
    access = payload.get("allowed_before_numeric_access")
    if not isinstance(access, Mapping):
        raise ProtocolA42CandidateValidationError("A42 access contract missing")
    for key in ("raw_payload_bytes", "matlab_or_r_deserialization", "numeric_rows_capacity_or_life_labels", "individual_endpoint_or_event_rows"):
        if access.get(key) is not False:
            raise ProtocolA42CandidateValidationError(f"A42 forbidden access drifted: {key}")
    reference = payload.get("reference_rule")
    if not isinstance(reference, Mapping) or reference.get("post_landmark_reference_forbidden") is not True or reference.get("reference_coordinate_must_be_pre_landmark") is not True:
        raise ProtocolA42CandidateValidationError("A42 reference rule drifted")
    gate = payload.get("scientific_gate")
    if not isinstance(gate, Mapping) or any(gate.get(key) != 0 for key in ("analysis_eligible_comparable_family_increment", "model_ready_family_increment", "holdout_family_increment")):
        raise ProtocolA42CandidateValidationError("A42 scientific increments must remain zero")
    if gate.get("training_authorized") is not False or gate.get("prediction_commitment_authorized") is not False or gate.get("holdout_scoring_authorized") is not False:
        raise ProtocolA42CandidateValidationError("A42 authorization drifted")


def validate_a42_file(root: Path = Path(".")) -> None:
    payload = json.loads((root / PROTOCOL).read_text(encoding="utf-8"))
    if not isinstance(payload, Mapping):
        raise ProtocolA42CandidateValidationError("A42 JSON must be an object")
    validate_a42_payload(payload)
