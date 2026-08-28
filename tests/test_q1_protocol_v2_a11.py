import copy
import json
from pathlib import Path

import pytest

from lifetwin.experiments.q1_protocol_v2_a11 import (
    A11_JSON,
    ProtocolA11ValidationError,
    validate_a11_payload,
    validate_protocol_a11,
)


ROOT = Path(__file__).resolve().parents[1]


def _payload() -> dict:
    return json.loads((ROOT / A11_JSON).read_text(encoding="utf-8"))


def test_a11_preserves_failure_and_freezes_zip64_correction() -> None:
    result = validate_protocol_a11(ROOT)
    assert result["assertions"]["A10_failed_run_preserved"]
    assert result["assertions"]["ZIP64_parser_rule_frozen_before_implementation"]
    assert result["assertions"]["member_access_authorized"] is False


def test_a11_cannot_reuse_failed_run_id() -> None:
    payload = copy.deepcopy(_payload())
    payload["new_implementation_contract"]["same_A10_run_id_may_be_reused"] = True
    with pytest.raises(ProtocolA11ValidationError, match="same_A10"):
        validate_a11_payload(payload)


def test_a11_cannot_accept_zip64_sentinel_without_authoritative_single_disk() -> None:
    payload = copy.deepcopy(_payload())
    payload["forward_parser_rule"]["ZIP64_locator_requirements"]["disk_count"] = 2
    with pytest.raises(ProtocolA11ValidationError, match="locator"):
        validate_a11_payload(payload)


def test_a11_cannot_authorize_member_access_or_rwth_role_change() -> None:
    payload = copy.deepcopy(_payload())
    payload["forward_parser_rule"][
        "member_name_payload_header_row_or_numeric_access_allowed"
    ] = True
    with pytest.raises(ProtocolA11ValidationError, match="member boundary"):
        validate_a11_payload(payload)
