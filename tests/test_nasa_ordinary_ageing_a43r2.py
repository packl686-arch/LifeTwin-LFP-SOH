from __future__ import annotations

from pathlib import Path

import pytest

from lifetwin.data.nasa_ordinary_ageing_a43r2 import derive_observation_summary, summarize_observation_flow
from lifetwin.experiments.q1_protocol_v2_a43r2_candidate import ProtocolA43R2ValidationError, load_a43r2_protocol, validate_a43r2_payload


def _ops(values: list[float]) -> list[dict[str, object]]:
    return [{"type": "discharge", "capacity": value} for value in values]


def test_a43r2_is_observation_only_and_all_counts_zero() -> None:
    payload = load_a43r2_protocol(Path.cwd())
    assert payload["estimand_boundary"]["support_qualification_increment_fixed"] == 0
    assert payload["coordinate_audit"]["physical_cycle_100_claim"] is False


def test_a43r2_rejects_physical_cycle_claim_mutation() -> None:
    payload = load_a43r2_protocol(Path.cwd())
    payload["coordinate_audit"]["physical_cycle_100_claim"] = True
    with pytest.raises(ProtocolA43R2ValidationError):
        validate_a43r2_payload(payload)


def test_persistence_and_recovery_are_separate_diagnostics() -> None:
    values = [1.0] * 100 + [0.7, 0.9]
    row = derive_observation_summary("B0001", _ops(values))
    assert row.single_crossing is True
    assert row.persistence_confirmed is False
    assert row.recovery_after_single_crossing is True
    assert row.terminal_reason == "single_crossing_event"


def test_two_consecutive_low_observations_are_persistence_event() -> None:
    row = derive_observation_summary("B0001", _ops([1.0] * 100 + [0.7, 0.7, 0.9]))
    assert row.persistence_confirmed is True
    assert row.terminal_reason == "persistence_confirmed_event"


def test_coordinate_flow_is_aggregate_only() -> None:
    row = derive_observation_summary("B0001", _ops([1.0] * 120))
    aggregate = summarize_observation_flow([row])
    assert aggregate["unique_cell_count"] == 1
    assert aggregate["coordinate_mapping"]["raw_operation_count"] == 120
    assert aggregate["coordinate_mapping"]["discharge_observation_count"] == 120

