import copy
import json
from pathlib import Path

import pytest

from lifetwin.experiments.q1_protocol_v2_a10 import (
    A10_JSON,
    ProtocolA10ValidationError,
    validate_a10_payload,
    validate_protocol_a10,
)


ROOT = Path(__file__).resolve().parents[1]


def _payload() -> dict:
    return json.loads((ROOT / A10_JSON).read_text(encoding="utf-8"))


def test_a10_allows_container_integrity_but_not_member_or_numeric_access() -> None:
    result = validate_protocol_a10(ROOT)
    assert result["assertions"]["member_names_or_payloads_authorized"] is False
    assert result["assertions"][
        "fourth_development_family_required_before_RWTH_qualification"
    ]
    assert result["assertions"][
        "model_lock_required_before_RWTH_qualification_aggregate"
    ]
    assert result["assertions"]["training_authorized"] is False


def test_a10_cannot_restore_qualification_before_development_model_lock() -> None:
    payload = copy.deepcopy(_payload())
    stages = payload["prospective_sequence_lock"]["ordered_stages"]
    stages[2], stages[5] = stages[5], stages[2]
    with pytest.raises(ProtocolA10ValidationError, match="stage order"):
        validate_a10_payload(payload)


def test_a10_cannot_change_rwth_to_development() -> None:
    payload = copy.deepcopy(_payload())
    payload["source_role_lock"]["role_change_to_development_allowed"] = True
    with pytest.raises(ProtocolA10ValidationError, match="role guard"):
        validate_a10_payload(payload)


def test_a10_cannot_decode_member_names() -> None:
    payload = copy.deepcopy(_payload())
    payload["byte_and_container_integrity_contract"][
        "forbidden_reads_or_outputs"
    ].remove("decode or return ZIP member names")
    with pytest.raises(ProtocolA10ValidationError, match="container boundary"):
        validate_a10_payload(payload)


def test_a10_cannot_count_sdu_routine_or_rwth_as_fourth_development_family() -> None:
    payload = copy.deepcopy(_payload())
    payload["prospective_sequence_lock"]["RWTH_may_supply_fourth_development_family"] = True
    with pytest.raises(ProtocolA10ValidationError, match="RWTH_may_supply"):
        validate_a10_payload(payload)
