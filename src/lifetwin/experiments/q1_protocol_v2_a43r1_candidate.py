from __future__ import annotations

import json
from pathlib import Path
from typing import Any


class ProtocolA43R1ValidationError(ValueError):
    pass


PROTOCOL_ID = "LIFETWIN_Q1_V2_1_A43R1_NASA_ORDINARY_AGEING_NUMERIC_QUALIFICATION_20260826"
RUN_ID = "NASA_AMES_ORDINARY_AGEING_NUMERIC_QUALIFICATION_A43R1_V2_1_A1"
RUN_BASENAME = "nasa_a43r1a1"
PROTOCOL_RELATIVE = (
    "research/early_cycle_shift/q1_protocol_v2/"
    "PROTOCOL_V2_1_AMENDMENT_A43R1_NASA_ORDINARY_AGEING_NUMERIC_QUALIFICATION_20260826.json"
)


def _require(condition: bool, message: str) -> None:
    if not condition:
        raise ProtocolA43R1ValidationError(message)


def load_a43r1_protocol(workspace_root: Path) -> dict[str, Any]:
    path = workspace_root / PROTOCOL_RELATIVE
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ProtocolA43R1ValidationError(f"cannot read A43R1 protocol: {path}") from exc
    validate_a43r1_payload(payload)
    return payload


def validate_a43r1_payload(payload: dict[str, Any]) -> None:
    _require(payload.get("protocol_id") == PROTOCOL_ID, "protocol id drift")
    _require(payload.get("status") == "frozen_before_numeric_access", "protocol is not pre-access frozen")
    _require(payload.get("run_id") == RUN_ID, "run id drift")
    _require(payload.get("run_basename") == RUN_BASENAME, "run basename drift")
    _require(payload.get("source_campaign_id") == "NASA_AMES_ORDINARY_AGEING", "wrong campaign")
    _require(payload.get("source_family_id") == "NASA_AMES_18650", "wrong source family")
    identity = payload.get("identity_contract", {})
    _require(identity.get("expected_unique_cell_count") == 34, "identity count drift")
    _require(identity.get("random_walk_campaign_is_excluded") is True, "random walk not excluded")
    allowed = payload.get("allowed_access", {})
    _require(allowed.get("canonical_mat_payload_deserialization") is True, "MAT access not explicit")
    _require(allowed.get("individual_prefix_feature_export") is False, "individual prefix export must be closed")
    _require(allowed.get("individual_event_or_capacity_row_export") is False, "individual endpoint export must be closed")
    _require(allowed.get("rda_random_walk_payload") is False, "RDA route must remain closed")
    _require(allowed.get("imported_life_labels_or_external_l80") is False, "external life labels are forbidden")
    endpoint = payload.get("endpoint_estimand", {})
    _require(endpoint.get("landmark") == "sequence position 100", "landmark drift")
    _require(endpoint.get("reference_rule", "").startswith("median of first 10"), "reference rule drift")
    _require(endpoint.get("post_landmark_reference_forbidden") is True, "post-landmark reference is not forbidden")
    scientific = payload.get("scientific_gate", {})
    _require(scientific.get("support_qualification_increment_if_pass") == 1, "support increment drift")
    _require(scientific.get("analysis_eligible_comparable_increment_if_pass") == 0, "comparable increment must remain zero")
    _require(scientific.get("model_ready_family_increment_if_pass") == 0, "model-ready increment must remain zero")
    _require(scientific.get("holdout_family_increment") == 0, "holdout increment drift")
    _require(scientific.get("training_authorized") is False, "training must remain closed")
    flow = payload.get("flow_conservation", {})
    reasons = flow.get("terminal_reasons", [])
    expected = {
        "mat_or_schema_failure",
        "reference_incomplete",
        "already_failed_before_landmark",
        "landmark_unavailable",
        "no_post_landmark_followup",
        "interval_event",
        "right_censored",
    }
    _require(set(reasons) == expected, "terminal reason taxonomy drift")
    _require(flow.get("no_event_zero_is_not_physical_no_degradation") is True, "zero-event boundary missing")
    disclosure = payload.get("disclosure", {})
    _require(disclosure.get("prior_exposed_development_only") is True, "prior exposure boundary missing")
    _require(disclosure.get("a43r1_is_not_external_or_blinded_validation") is True, "validation boundary missing")

