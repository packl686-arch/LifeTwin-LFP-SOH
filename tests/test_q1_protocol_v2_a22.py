import copy
import json
from pathlib import Path

import pytest

from lifetwin.experiments.q1_protocol_v2_a22 import (
    A22_JSON,
    ProtocolA22ValidationError,
    validate_a22_payload,
    validate_protocol_a22,
)


ROOT = Path(__file__).resolve().parents[1]


def _payload() -> dict:
    return json.loads((ROOT / A22_JSON).read_text(encoding="utf-8"))


def test_a22_protocol_validates_before_a21_final() -> None:
    result = validate_protocol_a22(ROOT)
    assert result["assertions"]["frozen_before_A21_final_aggregate"]
    assert result["assertions"]["A21_inventory_only"]


def test_a22_rejects_required_optional_reclassification() -> None:
    payload = copy.deepcopy(_payload())
    payload["corrected_static_contract"]["required_core_mapping_keys"].append("description")
    with pytest.raises(ProtocolA22ValidationError, match="required"):
        validate_a22_payload(payload)


def test_a22_rejects_global_allowlist_expansion() -> None:
    payload = copy.deepcopy(_payload())
    payload["corrected_static_contract"]["known_reconstruction_globals"].append("unknown.Evil")
    with pytest.raises(ProtocolA22ValidationError, match="allowlist"):
        validate_a22_payload(payload)


def test_a22_rejects_reinterpreting_a21_as_schema_pass() -> None:
    payload = copy.deepcopy(_payload())
    payload["post_audit_rule"]["A21_output_is_inventory_only_regardless_of_its_internal_gate_label"] = False
    with pytest.raises(ProtocolA22ValidationError, match="post-audit"):
        validate_a22_payload(payload)
