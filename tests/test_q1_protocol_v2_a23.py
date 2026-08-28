import copy
import json
from pathlib import Path

import pytest

from lifetwin.experiments.q1_protocol_v2_a23 import (
    A23_JSON,
    ProtocolA23ValidationError,
    validate_a23_payload,
    validate_protocol_a23,
)


ROOT = Path(__file__).resolve().parents[1]


def _payload() -> dict:
    return json.loads((ROOT / A23_JSON).read_text(encoding="utf-8"))


def test_a23_protocol_validates_before_a22_final() -> None:
    result = validate_protocol_a23(ROOT)
    assert result["assertions"]["frozen_before_A22_final_aggregate"]
    assert result["assertions"]["root_and_cycle_record_layers_separate"]


@pytest.mark.parametrize(
    ("group", "field"),
    [
        ("root_required_mapping_keys", "description"),
        ("cycle_record_required_mapping_keys", "voltage_in_V"),
        ("known_reconstruction_globals", "unknown.Evil"),
    ],
)
def test_a23_rejects_exact_set_drift(group: str, field: str) -> None:
    payload = copy.deepcopy(_payload())
    payload["hierarchical_static_contract"][group].append(field)
    with pytest.raises(ProtocolA23ValidationError, match="exact set"):
        validate_a23_payload(payload)


def test_a23_rejects_empty_cycle_data_permission() -> None:
    payload = copy.deepcopy(_payload())
    payload["hierarchical_static_contract"]["cycle_data_must_be_nonempty"] = False
    with pytest.raises(ProtocolA23ValidationError, match="scalar"):
        validate_a23_payload(payload)


def test_a23_rejects_reinterpreting_a22_as_hierarchical_pass() -> None:
    payload = copy.deepcopy(_payload())
    payload["post_audit_rule"][
        "A22_output_is_pathless_mapping_key_and_reconstruction_inventory_regardless_of_internal_gate_label"
    ] = False
    with pytest.raises(ProtocolA23ValidationError, match="interpretation"):
        validate_a23_payload(payload)
