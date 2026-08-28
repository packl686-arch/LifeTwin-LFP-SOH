from __future__ import annotations

import json
from pathlib import Path

import pytest
from jsonschema import ValidationError

from lifetwin.experiments.q1_protocol_v2_a4 import (
    ProtocolA4ValidationError,
    validate_interval_endpoint_row,
    validate_protocol_a4,
)


ROOT = Path(__file__).resolve().parents[1]


def _interval_row() -> dict[str, object]:
    return {
        "source_family_id": "SYNTHETIC_TEST_ONLY",
        "campaign_id": "SYNTHETIC_CAMPAIGN",
        "internal_cell_key": "cell-1",
        "landmark_coordinate": 100,
        "at_risk_at_landmark": True,
        "reference_capacity": 2.0,
        "reference_observation_count": 10,
        "threshold_capacity": 1.6,
        "left_bound_coordinate": 120,
        "right_bound_coordinate": 130,
        "censor_type": "interval",
        "measurement_class": "routine_discharge_capacity",
        "coordinate_class": "raw_routine_cycle_index",
        "inspection_schedule_class": "every_10_cycles",
        "post_landmark_observation_count": 3,
        "event_interval_width": 10,
        "source_rule_sha256": "a" * 64,
    }


def test_a4_effective_chain_is_locked_and_training_closed() -> None:
    receipt = validate_protocol_a4(ROOT)
    assert receipt["assertions"]["interval_censoring_primary"] is True
    assert receipt["assertions"]["source_search_closed"] is True
    assert receipt["assertions"]["training_authorized"] is False
    assert receipt["a4_interval_recertified_counts_at_freeze"] == {
        "development": 0,
        "process_sealed_internal_holdout": 0,
    }


def test_interval_endpoint_schema_accepts_consistent_event_and_right_censor() -> None:
    validate_interval_endpoint_row(ROOT, _interval_row())
    right = _interval_row()
    right.update(
        {
            "right_bound_coordinate": None,
            "censor_type": "right",
            "event_interval_width": None,
        }
    )
    validate_interval_endpoint_row(ROOT, right)


def test_interval_endpoint_rejects_reversed_bounds() -> None:
    row = _interval_row()
    row["right_bound_coordinate"] = 110
    with pytest.raises(ProtocolA4ValidationError, match="right bound"):
        validate_interval_endpoint_row(ROOT, row)


def test_interval_endpoint_rejects_wrong_threshold() -> None:
    row = _interval_row()
    row["threshold_capacity"] = 1.5
    with pytest.raises(ProtocolA4ValidationError, match="0.8 reference"):
        validate_interval_endpoint_row(ROOT, row)


def test_right_censor_cannot_carry_event_bound() -> None:
    row = _interval_row()
    row["censor_type"] = "right"
    with pytest.raises(ValidationError):
        validate_interval_endpoint_row(ROOT, row)
