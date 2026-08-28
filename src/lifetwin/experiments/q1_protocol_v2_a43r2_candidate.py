from __future__ import annotations

import json
from pathlib import Path
from typing import Any


class ProtocolA43R2ValidationError(ValueError):
    pass


PROTOCOL_ID = "LIFETWIN_Q1_V2_1_A43R2_NASA_OBSERVATION_SEQUENCE_DIAGNOSTIC_20260826"
RUN_ID = "NASA_AMES_ORDINARY_AGEING_OBSERVATION_DIAGNOSTIC_A43R2_V2_1_A1"
RUN_BASENAME = "nasa_a43r2a1"
PROTOCOL_RELATIVE = "research/early_cycle_shift/q1_protocol_v2/PROTOCOL_V2_1_AMENDMENT_A43R2_NASA_OBSERVATION_SEQUENCE_DIAGNOSTIC_20260826.json"


def _require(condition: bool, message: str) -> None:
    if not condition:
        raise ProtocolA43R2ValidationError(message)


def load_a43r2_protocol(workspace_root: Path) -> dict[str, Any]:
    path = workspace_root / PROTOCOL_RELATIVE
    payload = json.loads(path.read_text(encoding="utf-8"))
    validate_a43r2_payload(payload)
    return payload


def validate_a43r2_payload(payload: dict[str, Any]) -> None:
    _require(payload.get("protocol_id") == PROTOCOL_ID, "protocol id drift")
    _require(payload.get("status") == "frozen_before_numeric_access", "protocol not frozen before access")
    _require(payload.get("run_id") == RUN_ID, "run id drift")
    _require(payload.get("run_basename") == RUN_BASENAME, "basename drift")
    _require(payload.get("source_campaign_id") == "NASA_AMES_ORDINARY_AGEING", "campaign drift")
    boundary = payload.get("estimand_boundary", {})
    for key in ("not_physical_cycle_l80", "not_cross_source_p100_estimand"):
        _require(boundary.get(key) is True, f"{key} boundary missing")
    for key in ("support_qualification_increment_fixed", "analysis_comparable_increment_fixed", "model_ready_increment_fixed", "holdout_increment_fixed"):
        _require(boundary.get(key) == 0, f"{key} must be zero")
    coords = payload.get("coordinate_audit", {})
    for key in ("raw_operation_index", "discharge_observation_index", "official_cycle_number"):
        _require(key in coords, f"missing coordinate {key}")
    _require(coords.get("mapping_required_per_cell") is True, "per-cell coordinate mapping not required")
    _require(coords.get("physical_cycle_100_claim") is False, "physical cycle claim drift")
    endpoint = payload.get("reference_and_endpoint", {})
    _require(endpoint.get("post_reference_observations_forbidden") is True, "post-reference observations not forbidden")
    _require(endpoint.get("persistence_sensitivity"), "persistence sensitivity missing")
    _require(endpoint.get("single_crossing_recovery_sensitivity"), "recovery sensitivity missing")
    allowed = payload.get("allowed_access", {})
    _require(allowed.get("canonical_mat_payload_deserialization") is True, "MAT access not explicit")
    _require(allowed.get("random_walk_campaign_payload") is False, "random walk payload must remain closed")
    _require(allowed.get("rda_mirror_payload") is False, "RDA payload must remain closed")
    _require(allowed.get("individual_event_or_capacity_row_export") is False, "individual row export must remain closed")
    flow = payload.get("flow_and_disclosure", {})
    _require(flow.get("unique_cell_count_expected") == 34, "cell count drift")
    _require(flow.get("random_walk_excluded") is True, "random walk exclusion missing")
    _require(flow.get("zero_events_is_not_no_degradation") is True, "zero-event boundary missing")
    _require(flow.get("support_gate_is_not_evaluable_as_p100_support") is True, "support boundary missing")
    sensitivity = payload.get("sensitivity_boundary", {})
    _require(sensitivity.get("single_crossing_and_persistence_are_predeclared") is True, "sensitivity predeclaration missing")
    _require(sensitivity.get("sensitivity_does_not_change_source_or_model_count") is True, "sensitivity count boundary missing")
