from __future__ import annotations

import copy
import json
from pathlib import Path

import pytest

from lifetwin.experiments.q1_protocol_v2_a5 import (
    A5_JSON,
    ProtocolA5ValidationError,
    validate_a5_payload,
    validate_protocol_a5,
)


ROOT = Path(__file__).resolve().parents[1]


def _payload() -> dict:
    return json.loads((ROOT / A5_JSON).read_text(encoding="utf-8"))


def test_current_a5_is_pre_result_and_training_closed() -> None:
    result = validate_protocol_a5(ROOT)
    assert result["assertions"]["xjtu_55_cell_itt_primary"]
    assert result["assertions"]["xjtu_aggregate_unseen_at_freeze"]
    assert result["assertions"]["training_authorized"] is False


def test_a5_cannot_make_54_cell_exclusion_primary() -> None:
    payload = copy.deepcopy(_payload())
    payload["xjtu_cohort_erratum"]["exclusion_sensitivity_is_primary"] = True
    with pytest.raises(ProtocolA5ValidationError, match="cannot become primary"):
        validate_a5_payload(payload)


def test_a5_cannot_remove_persistence_sensitivity() -> None:
    payload = copy.deepcopy(_payload())
    payload["event_definition"]["persistence_confirmed_sensitivity"][
        "threshold_fraction"
    ] = 0.79
    with pytest.raises(ProtocolA5ValidationError, match="persistence"):
        validate_a5_payload(payload)


def test_a5_cannot_open_sdu_outcome_access() -> None:
    payload = copy.deepcopy(_payload())
    payload["sdu_identity_audit"][
        "capacity_current_voltage_cycle_or_L80_access_allowed"
    ] = True
    with pytest.raises(ProtocolA5ValidationError, match="outcome boundary"):
        validate_a5_payload(payload)
