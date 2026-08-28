from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Mapping


PROTOCOL = Path(
    "research/early_cycle_shift/q1_protocol_v2/"
    "PROTOCOL_V2_1_AMENDMENT_A41_D_LFPDATA_NASA_SOURCE_SELECTION_20260826.json"
)


class ProtocolA41CandidateValidationError(ValueError):
    pass


def validate_a41_payload(payload: Mapping[str, Any]) -> None:
    if payload.get("status") != "frozen_for_single_metadata_only_source_selection":
        raise ProtocolA41CandidateValidationError("A41 status drifted")
    if payload.get("parent_protocol_id") != "LIFETWIN_Q1_V2_1_A35R1_20260825":
        raise ProtocolA41CandidateValidationError("A41 parent protocol drifted")
    if payload.get("run_id") != "D_LFPDATA_SOURCE_SELECTION_V2_1_A1":
        raise ProtocolA41CandidateValidationError("A41 run id drifted")
    if payload.get("source_family_id") != "NASA_AMES_18650":
        raise ProtocolA41CandidateValidationError("A41 source family drifted")
    paths = payload.get("candidate_paths")
    if paths != [
        "D:/LFPData/11. Randomized Battery Usage Data Set",
        "D:/LFPData/5. Battery Data Set",
    ]:
        raise ProtocolA41CandidateValidationError("A41 candidate paths drifted")
    access = payload.get("allowed_access")
    if not isinstance(access, Mapping):
        raise ProtocolA41CandidateValidationError("A41 access contract missing")
    for key in (
        "raw_file_payload_bytes",
        "matlab_or_r_object_deserialization",
        "spreadsheet_cells",
        "capacity_values_endpoints_or_life_labels",
        "individual_rows",
    ):
        if access.get(key) is not False:
            raise ProtocolA41CandidateValidationError(f"A41 forbidden access drifted: {key}")
    required = payload.get("required_metadata_assertions")
    expected = {
        "random_walk_mat_count": 28,
        "random_walk_rda_mirror_count": 28,
        "random_walk_readme_group_count": 7,
        "ordinary_ageing_mat_path_count": 38,
        "ordinary_ageing_unique_battery_id_count": 34,
        "duplicate_b0025_b0028_paths_are_deduplicated": True,
    }
    if required != expected:
        raise ProtocolA41CandidateValidationError("A41 metadata assertions drifted")
    boundary = payload.get("qualification_boundary")
    if not isinstance(boundary, Mapping):
        raise ProtocolA41CandidateValidationError("A41 qualification boundary missing")
    for key in (
        "support_gate_evaluated",
        "measurement_comparability_evaluated",
        "endpoint_events_created",
        "training_authorized",
        "prediction_commitment_authorized",
        "holdout_scoring_authorized",
    ):
        if boundary.get(key) is not False:
            raise ProtocolA41CandidateValidationError(f"A41 boundary drifted: {key}")
    for key in (
        "analysis_eligible_comparable_family_increment",
        "model_ready_family_increment",
        "holdout_family_increment",
    ):
        if boundary.get(key) != 0:
            raise ProtocolA41CandidateValidationError(f"A41 count increment drifted: {key}")
    decision = payload.get("selection_decision_rule")
    if not isinstance(decision, Mapping) or decision.get("selected_candidate") != "NASA_AMES_18650":
        raise ProtocolA41CandidateValidationError("A41 selection decision drifted")
    if decision.get("result_driven_rescue") is not False:
        raise ProtocolA41CandidateValidationError("A41 result-driven rescue must stay false")


def validate_a41_file(root: Path = Path(".")) -> None:
    payload = json.loads((root / PROTOCOL).read_text(encoding="utf-8"))
    if not isinstance(payload, Mapping):
        raise ProtocolA41CandidateValidationError("A41 JSON must be an object")
    validate_a41_payload(payload)
