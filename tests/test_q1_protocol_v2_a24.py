import copy
import json
from pathlib import Path

import pytest

from lifetwin.experiments.q1_protocol_v2_a24 import (
    A24_JSON,
    ProtocolA24ValidationError,
    validate_a24_payload,
    validate_protocol_a24,
)


ROOT = Path(__file__).resolve().parents[1]


def _payload() -> dict:
    return json.loads((ROOT / A24_JSON).read_text(encoding="utf-8"))


def test_a24_protocol_validates_before_a23_final() -> None:
    result = validate_protocol_a24(ROOT)
    assert result["assertions"]["frozen_before_A23_final_aggregate"]
    assert result["assertions"]["each_reconstruction_callsite_requires_resolved_provenance"]


@pytest.mark.parametrize(
    ("group", "field"),
    [
        ("known_global_references", "unknown.Evil"),
        ("allowlisted_reduce_callables", "builtins.list"),
        ("allowlisted_newobj_classes", "numpy.ndarray"),
        ("allowlisted_build_receiver_producers", "builtins.object"),
    ],
)
def test_a24_rejects_allowlist_expansion(group: str, field: str) -> None:
    payload = copy.deepcopy(_payload())
    payload["callsite_static_contract"][group].append(field)
    with pytest.raises(ProtocolA24ValidationError, match="exact set"):
        validate_a24_payload(payload)


def test_a24_rejects_not_malicious_wording_permission() -> None:
    payload = copy.deepcopy(_payload())
    payload["callsite_static_contract"]["not_malicious_wording_forbidden"] = False
    with pytest.raises(ProtocolA24ValidationError, match="scalar"):
        validate_a24_payload(payload)


def test_a24_rejects_reinterpreting_a23_dependency_as_pass() -> None:
    payload = copy.deepcopy(_payload())
    payload["post_audit_rule"][
        "A23_reconstruction_dependency_result_is_inventory_only_regardless_of_internal_label"
    ] = False
    with pytest.raises(ProtocolA24ValidationError, match="interpretation"):
        validate_a24_payload(payload)
