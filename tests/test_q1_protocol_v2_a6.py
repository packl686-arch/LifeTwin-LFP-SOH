import copy
import json
from pathlib import Path

import pytest

from lifetwin.experiments.q1_protocol_v2_a6 import (
    A6_JSON,
    ProtocolA6ValidationError,
    validate_a6_payload,
    validate_protocol_a6,
)


ROOT = Path(__file__).resolve().parents[1]


def _payload() -> dict:
    return json.loads((ROOT / A6_JSON).read_text(encoding="utf-8"))


def test_a6_preserves_failure_and_keeps_training_closed() -> None:
    result = validate_protocol_a6(ROOT)
    assert result["assertions"]["SDU_A1_failure_preserved"]
    assert result["assertions"]["new_run_id_not_A1_retry"]
    assert result["assertions"]["training_authorized"] is False


def test_a6_cannot_lower_25_25_gate() -> None:
    payload = copy.deepcopy(_payload())
    payload["new_numeric_attempt"]["minimum_p100_interval_events"] = 24
    with pytest.raises(ProtocolA6ValidationError, match="minimum_p100_interval_events"):
        validate_a6_payload(payload)


def test_a6_cannot_restore_filename_identity() -> None:
    payload = copy.deepcopy(_payload())
    payload["SDU_identity_erratum"]["member_name_is_physical_Battery_ID"] = True
    with pytest.raises(ProtocolA6ValidationError, match="filename identity"):
        validate_a6_payload(payload)
