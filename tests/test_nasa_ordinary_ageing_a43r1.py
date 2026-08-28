from __future__ import annotations

from pathlib import Path

import pytest

from lifetwin.data.nasa_ordinary_ageing_a43r1 import derive_cell_summary, summarize_flow
from lifetwin.experiments.q1_protocol_v2_a43r1_candidate import (
    ProtocolA43R1ValidationError,
    load_a43r1_protocol,
    validate_a43r1_payload,
)


def _cycles(values: list[float | None]) -> list[dict[str, object]]:
    return [{"capacity": value} for value in values]


def test_protocol_is_frozen_and_keeps_comparability_zero() -> None:
    payload = load_a43r1_protocol(Path.cwd())
    assert payload["scientific_gate"]["analysis_eligible_comparable_increment_if_pass"] == 0
    assert payload["allowed_access"]["rda_random_walk_payload"] is False


def test_protocol_rejects_post_landmark_reference_rule_mutation() -> None:
    payload = load_a43r1_protocol(Path.cwd())
    payload["endpoint_estimand"]["post_landmark_reference_forbidden"] = False
    with pytest.raises(ProtocolA43R1ValidationError):
        validate_a43r1_payload(payload)


def test_reference_incomplete_is_not_already_failed() -> None:
    row = derive_cell_summary("B0001", _cycles([1.0] * 9 + [None] + [1.0] * 120))
    assert row.terminal_reason == "reference_incomplete"
    assert row.at_risk is False


def test_exact_landmark_crossing_and_recovery() -> None:
    values = [1.0] * 10 + [0.95] * 89 + [0.9] + [0.7] + [0.9] * 10
    row = derive_cell_summary("B0001", _cycles(values))
    assert row.terminal_reason == "interval_event"
    assert row.interval_event is True
    assert row.recovery_after_first_crossing is True


def test_right_censor_and_flow_conservation() -> None:
    row = derive_cell_summary("B0001", _cycles([1.0] * 120))
    assert row.terminal_reason == "right_censored"
    flow = summarize_flow([row])
    assert flow["unique_cell_count"] == 1
    assert flow["at_risk_count"] == flow["interval_event_count"] + flow["right_censored_count"]

