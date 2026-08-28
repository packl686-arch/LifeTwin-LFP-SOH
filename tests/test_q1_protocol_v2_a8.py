import copy
import json
from pathlib import Path

import pytest

from lifetwin.experiments.q1_protocol_v2_a8 import (
    A8_JSON,
    ProtocolA8ValidationError,
    validate_a8_payload,
    validate_protocol_a8,
)


ROOT = Path(__file__).resolve().parents[1]


def _payload() -> dict:
    return json.loads((ROOT / A8_JSON).read_text(encoding="utf-8"))


def test_a8_freezes_raw_order_cycle_coordinate_and_training_no_go() -> None:
    result = validate_protocol_a8(ROOT)
    assert result["assertions"]["A1_and_A6_failures_preserved"]
    assert result["assertions"]["raw_order_and_Cycle_Index_coordinate_frozen"]
    assert result["assertions"]["Test_Time_stage_reset_only"]
    assert result["assertions"]["training_authorized"] is False


def test_a8_cannot_restore_global_test_time_contract() -> None:
    payload = copy.deepcopy(_payload())
    payload["SDU_identity_and_coordinate_contract"][
        "Test_Time_global_monotonicity_required"
    ] = True
    with pytest.raises(ProtocolA8ValidationError, match="Test_Time"):
        validate_a8_payload(payload)


def test_a8_cannot_sort_before_cycle_contract_check() -> None:
    payload = copy.deepcopy(_payload())
    payload["SDU_identity_and_coordinate_contract"][
        "sorting_by_Cycle_Index_before_contract_check_allowed"
    ] = True
    with pytest.raises(ProtocolA8ValidationError, match="sorting"):
        validate_a8_payload(payload)


def test_a8_cannot_split_protocols_into_source_families() -> None:
    payload = copy.deepcopy(_payload())
    payload["SDU_identity_and_coordinate_contract"]["source_family_count"] = 16
    with pytest.raises(ProtocolA8ValidationError, match="family accounting"):
        validate_a8_payload(payload)
