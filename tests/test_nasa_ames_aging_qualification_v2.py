from __future__ import annotations

import math
from pathlib import Path

from lifetwin.data.nasa_ames_aging_qualification_v2 import (
    derive_landmark_outcome,
    standardized_capacity_to_cutoff,
    validate_nasa_ames_aging_rule,
)


ROOT = Path(__file__).resolve().parents[1]
PROTOCOL_DIR = ROOT / "research" / "early_cycle_shift" / "q1_protocol_v2"


def test_frozen_nasa_ageing_rule_preserves_development_and_endpoint_boundaries() -> None:
    receipt = validate_nasa_ames_aging_rule(PROTOCOL_DIR)
    assert receipt["assertions"]["nasa_development_only"] is True
    assert receipt["assertions"]["ordinary_ageing_numeric_unopened_at_rule_freeze"] is True
    assert receipt["assertions"]["common_2p7v_raw_trace_endpoint"] is True
    assert receipt["assertions"]["no_crossing_interpolation"] is True
    assert receipt["assertions"]["random_walk_excluded_from_this_rule"] is True


def test_capacity_includes_first_observed_crossing_without_interpolation() -> None:
    result = standardized_capacity_to_cutoff(
        [0.0, 100.0, 200.0],
        [2.0, 2.0, 2.0],
        [4.2, 2.8, 2.6],
    )
    assert result["eligible"] is True
    assert result["crossing_index"] == 2
    assert math.isclose(result["capacity_ah"], 400.0 / 3600.0)


def test_capacity_gate_never_repairs_decreasing_time_or_missing_cutoff() -> None:
    decreasing = standardized_capacity_to_cutoff(
        [0.0, 2.0, 1.0],
        [1.0, 1.0, 1.0],
        [4.2, 3.0, 2.6],
    )
    no_crossing = standardized_capacity_to_cutoff(
        [0.0, 1.0, 2.0],
        [1.0, 1.0, 1.0],
        [4.2, 3.5, 3.0],
    )
    assert decreasing == {"eligible": False, "reason": "time_decreases"}
    assert no_crossing == {"eligible": False, "reason": "cutoff_not_observed"}


def test_p100_event_is_first_raw_post_landmark_crossing() -> None:
    capacities = {cycle: 2.0 for cycle in range(1, 121)}
    capacities[120] = 1.5
    outcome = derive_landmark_outcome(capacities, landmark=100)
    assert outcome["reference_capacity_ah"] == 2.0
    assert outcome["at_risk"] is True
    assert outcome["evaluable_after_landmark"] is True
    assert outcome["event_observed"] is True
    assert outcome["event_or_censor_cycle"] == 120


def test_cell_already_below_l80_at_p100_is_not_at_risk() -> None:
    capacities = {cycle: 2.0 for cycle in range(1, 121)}
    capacities[80] = 1.5
    outcome = derive_landmark_outcome(capacities, landmark=100)
    assert outcome["at_risk"] is False
    assert outcome["evaluable_after_landmark"] is False
    assert outcome["reason"] == "threshold_crossed_by_landmark"
    assert outcome["event_or_censor_cycle"] == 80


def test_no_post_landmark_crossing_is_right_censored_at_last_observation() -> None:
    capacities = {cycle: 2.0 for cycle in range(1, 131)}
    outcome = derive_landmark_outcome(capacities, landmark=100)
    assert outcome["at_risk"] is True
    assert outcome["evaluable_after_landmark"] is True
    assert outcome["event_observed"] is False
    assert outcome["event_or_censor_cycle"] == 130
    assert outcome["reason"] == "right_censored"


def test_rejected_raw_operation_is_not_silently_renumbered_in_rule() -> None:
    receipt = validate_nasa_ames_aging_rule(PROTOCOL_DIR)
    assert receipt["assertions"]["raw_cycle_index_preserved"] is True
