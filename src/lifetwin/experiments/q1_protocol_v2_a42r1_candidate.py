from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Mapping


PROTOCOL = Path(
    "research/early_cycle_shift/q1_protocol_v2/"
    "PROTOCOL_V2_1_AMENDMENT_A42R1_NASA_CROSSWALK_PATH_FIX_20260826.json"
)


class ProtocolA42R1ValidationError(ValueError):
    pass


def validate_a42r1_payload(payload: Mapping[str, Any]) -> None:
    if payload.get("status") != "frozen_for_single_metadata_crosswalk_after_preaccess_path_failure":
        raise ProtocolA42R1ValidationError("A42R1 status drifted")
    if payload.get("parent_run_id") != "NASA_AMES_RANDOM_WALK_COORDINATE_ENDPOINT_A42_V2_1_A1":
        raise ProtocolA42R1ValidationError("A42R1 parent run drifted")
    if payload.get("run_id") != "NASA_AMES_RANDOM_WALK_COORDINATE_ENDPOINT_A42R1_V2_1_A1":
        raise ProtocolA42R1ValidationError("A42R1 run id drifted")
    if payload.get("run_basename") != "nasa_a42r1a1" or payload.get("source_family_id") != "NASA_AMES_18650":
        raise ProtocolA42R1ValidationError("A42R1 identity drifted")
    parent_failure = payload.get("parent_failure")
    if not isinstance(parent_failure, Mapping) or parent_failure.get("numeric_values_opened") is not False:
        raise ProtocolA42R1ValidationError("A42R1 parent failure boundary drifted")
    access = payload.get("allowed_before_numeric_access")
    if not isinstance(access, Mapping):
        raise ProtocolA42R1ValidationError("A42R1 access contract missing")
    for key in ("raw_payload_bytes", "matlab_or_r_deserialization", "numeric_rows_capacity_or_life_labels", "individual_endpoint_or_event_rows"):
        if access.get(key) is not False:
            raise ProtocolA42R1ValidationError(f"A42R1 forbidden access drifted: {key}")
    gate = payload.get("scientific_gate")
    if not isinstance(gate, Mapping) or any(gate.get(key) != 0 for key in ("support_or_model_count_increment", "analysis_eligible_comparable_family_increment", "model_ready_family_increment", "holdout_family_increment")):
        raise ProtocolA42R1ValidationError("A42R1 scientific increments drifted")
    if any(gate.get(key) is not False for key in ("training_authorized", "prediction_commitment_authorized", "holdout_scoring_authorized")):
        raise ProtocolA42R1ValidationError("A42R1 authorization drifted")


def validate_a42r1_file(root: Path = Path(".")) -> None:
    payload = json.loads((root / PROTOCOL).read_text(encoding="utf-8"))
    if not isinstance(payload, Mapping):
        raise ProtocolA42R1ValidationError("A42R1 JSON must be an object")
    validate_a42r1_payload(payload)
