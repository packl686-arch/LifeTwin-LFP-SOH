import copy
import json
from pathlib import Path

import pytest

from lifetwin.experiments.q1_protocol_v2_a21 import (
    A21_JSON,
    ProtocolA21ValidationError,
    validate_a21_payload,
    validate_protocol_a21,
)


ROOT = Path(__file__).resolve().parents[1]


def _payload() -> dict:
    return json.loads((ROOT / A21_JSON).read_text(encoding="utf-8"))


def test_a21_protocol_validates() -> None:
    result = validate_protocol_a21(ROOT)
    assert result["assertions"]["deserialization_authorized"] is False
    assert result["assertions"]["processed_selected_cohort_wording"]


def test_a21_rejects_pickle_load_permission() -> None:
    payload = copy.deepcopy(_payload())
    payload["static_audit_contract"]["allowed_reads"].append("pickle.loads")
    with pytest.raises(ProtocolA21ValidationError, match="allowed reads"):
        validate_a21_payload(payload)


def test_a21_rejects_individual_output_permission() -> None:
    payload = copy.deepcopy(_payload())
    payload["static_audit_contract"]["allowed_aggregate_outputs"].append("member rows")
    with pytest.raises(ProtocolA21ValidationError, match="allowed outputs"):
        validate_a21_payload(payload)


def test_a21_rejects_training() -> None:
    payload = copy.deepcopy(_payload())
    payload["training_authorized"] = True
    with pytest.raises(ProtocolA21ValidationError, match="authorization"):
        validate_a21_payload(payload)
