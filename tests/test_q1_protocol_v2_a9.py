import copy
import json
from pathlib import Path

import pytest

from lifetwin.experiments.q1_protocol_v2_a9 import (
    A9_JSON,
    ProtocolA9ValidationError,
    validate_a9_payload,
    validate_protocol_a9,
)


ROOT = Path(__file__).resolve().parents[1]


def _payload() -> dict:
    return json.loads((ROOT / A9_JSON).read_text(encoding="utf-8"))


def test_a9_allows_only_rwth_byte_custody() -> None:
    result = validate_protocol_a9(ROOT)
    assert result["assertions"]["RWTH_holdout_role_frozen"]
    assert result["assertions"]["byte_custody_only"]
    assert result["assertions"]["numeric_access_authorized"] is False
    assert result["assertions"]["training_authorized"] is False


def test_a9_cannot_read_rows_before_qualification_rule() -> None:
    payload = copy.deepcopy(_payload())
    payload["byte_custody_contract"]["forbidden_before_separate_qualification_rule"].remove(
        "read CSV headers or rows"
    )
    with pytest.raises(ProtocolA9ValidationError, match="boundary"):
        validate_a9_payload(payload)


def test_a9_cannot_call_rwth_external_or_blinded() -> None:
    payload = copy.deepcopy(_payload())
    payload["visibility_contract"]["source_may_be_called_external_or_blinded"] = True
    with pytest.raises(ProtocolA9ValidationError, match="external_or_blinded"):
        validate_a9_payload(payload)
