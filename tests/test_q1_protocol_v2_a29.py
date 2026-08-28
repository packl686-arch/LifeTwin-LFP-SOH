from __future__ import annotations

import copy
import json
from pathlib import Path

import pytest

from lifetwin.experiments.q1_protocol_v2_a29 import (
    A29_JSON,
    ProtocolA29ValidationError,
    validate_a29_payload,
    validate_protocol_a29,
)


ROOT = Path(__file__).resolve().parents[1]


def _payload() -> dict:
    return json.loads((ROOT / A29_JSON).read_text(encoding="utf-8"))


def test_a29_current_protocol_validates_and_binds_a26() -> None:
    result = validate_protocol_a29(ROOT)
    assert result["assertions"]["terminal_flow_is_mutually_exclusive"] is True
    assert result["assertions"]["main_coordinate_is_processed_sequence_position"]
    assert result["assertions"]["training_or_holdout_access_authorized"] is False


@pytest.mark.parametrize(
    ("section", "key", "mutated"),
    [
        ("known_at_freeze", "A28_implementation_lock_exists", True),
        ("known_at_freeze", "A28_or_A29_numeric_execution_started", True),
        (
            "known_at_freeze",
            "Stanford_numeric_values_endpoint_counts_or_already_spent_cycles_values_seen",
            True,
        ),
        ("A28_forward_corrections", "A28_run_id_may_be_executed", True),
        (
            "mutually_exclusive_flow_contract",
            "one_and_only_one_terminal_reason_per_physical_cell",
            False,
        ),
        (
            "mutually_exclusive_flow_contract",
            "a_cell_may_occupy_more_than_one_terminal_reason_within_one_variant",
            True,
        ),
        (
            "processed_sequence_coordinate_contract",
            "already_spent_cycles_added_to_main_coordinate",
            True,
        ),
        (
            "processed_sequence_coordinate_contract",
            "may_describe_position_100_as_physical_cycle_100",
            True,
        ),
        (
            "execution_and_authorization_boundary",
            "measurement_comparability_increment_under_A29",
            1,
        ),
        ("execution_and_authorization_boundary", "training_authorized", True),
        (
            "execution_and_authorization_boundary",
            "Tongji_individual_truth_or_scoring_authorized",
            True,
        ),
    ],
)
def test_a29_critical_mutations_fail(
    section: str, key: str, mutated: object
) -> None:
    payload = copy.deepcopy(_payload())
    payload[section][key] = mutated
    with pytest.raises(ProtocolA29ValidationError):
        validate_a29_payload(payload)


def test_a29_flow_priority_overlap_or_reordering_fails() -> None:
    payload = copy.deepcopy(_payload())
    priority = payload["mutually_exclusive_flow_contract"][
        "terminal_reason_priority"
    ]
    priority[3], priority[4] = priority[4], priority[3]
    with pytest.raises(ProtocolA29ValidationError):
        validate_a29_payload(payload)


def test_a29_flow_equation_drift_fails() -> None:
    payload = copy.deepcopy(_payload())
    payload["mutually_exclusive_flow_contract"][
        "terminal_reason_count_equation"
    ] = "total=at_risk"
    with pytest.raises(ProtocolA29ValidationError):
        validate_a29_payload(payload)


def test_a29_already_spent_attack_removal_fails() -> None:
    payload = copy.deepcopy(_payload())
    payload["processed_sequence_coordinate_contract"][
        "required_attack_fixtures"
    ].remove("already_spent_cycles_boolean")
    with pytest.raises(ProtocolA29ValidationError):
        validate_a29_payload(payload)
