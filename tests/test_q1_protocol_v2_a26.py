import copy
import json
from pathlib import Path

import pytest

from lifetwin.experiments.q1_protocol_v2_a26 import (
    A26_JSON,
    ProtocolA26ValidationError,
    validate_a26_payload,
    validate_protocol_a26,
)


ROOT = Path(__file__).resolve().parents[1]


def _payload() -> dict:
    return json.loads((ROOT / A26_JSON).read_text(encoding="utf-8"))


def test_a26_protocol_validates_before_a25_final() -> None:
    result = validate_protocol_a26(ROOT)
    assert result["assertions"]["frozen_before_A25_final_aggregate"]
    assert result["assertions"]["cross_role_alias_fail_closed"]


@pytest.mark.parametrize(
    ("section", "key", "value", "match"),
    [
        (
            "edge_path_role_contract",
            "role_assignment_unit",
            "container_ID_membership",
            "edge-path",
        ),
        (
            "edge_path_role_contract",
            "charge_and_discharge_may_share_the_same_protocol_list",
            False,
            "edge-path",
        ),
        (
            "interpreter_side_effect_contract",
            "A26_may_mutate_a24_module_globals",
            True,
            "side-effect",
        ),
        (
            "historical_interpretation",
            "A25_does_not_prove_absence_of_cross_role_alias",
            False,
            "historical",
        ),
    ],
)
def test_a26_rejects_contract_drift(
    section: str, key: str, value: object, match: str
) -> None:
    payload = copy.deepcopy(_payload())
    payload[section][key] = value
    with pytest.raises(ProtocolA26ValidationError, match=match):
        validate_a26_payload(payload)


def test_a26_rejects_numeric_authorization() -> None:
    payload = copy.deepcopy(_payload())
    payload["numeric_semantic_access_authorized"] = True
    with pytest.raises(ProtocolA26ValidationError, match="authorization"):
        validate_a26_payload(payload)
