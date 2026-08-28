import copy
import json
from pathlib import Path

import pytest

from lifetwin.experiments.q1_protocol_v2_a25 import (
    A25_JSON,
    HUST_SCHEMA,
    ProtocolA25ValidationError,
    validate_a25_payload,
    validate_protocol_a25,
)


ROOT = Path(__file__).resolve().parents[1]


def _payloads() -> tuple[dict, dict]:
    return (
        json.loads((ROOT / A25_JSON).read_text(encoding="utf-8")),
        json.loads((ROOT / HUST_SCHEMA).read_text(encoding="utf-8")),
    )


def test_a25_protocol_validates_pre_a23_result() -> None:
    result = validate_protocol_a25(ROOT)
    assert result["assertions"]["frozen_before_A23_final_aggregate"]
    assert result["assertions"]["six_hashes_match_preexisting_protocol_vocabulary"]


def test_a25_rejects_hash_vocabulary_drift() -> None:
    payload, hust = _payloads()
    payload = copy.deepcopy(payload)
    payload["anonymous_hash_to_preexisting_protocol_field_receipt"]["0" * 64] = "other"
    with pytest.raises(ProtocolA25ValidationError, match="hash mapping"):
        validate_a25_payload(payload, hust_payload=hust)


def test_a25_rejects_protocol_field_expansion() -> None:
    payload, hust = _payloads()
    payload = copy.deepcopy(payload)
    payload["protocol_entry_hierarchy_contract"]["protocol_entry_required_mapping_keys"].append("label")
    with pytest.raises(ProtocolA25ValidationError, match="fields"):
        validate_a25_payload(payload, hust_payload=hust)


def test_a25_rejects_reactivating_a24_run() -> None:
    payload, hust = _payloads()
    payload = copy.deepcopy(payload)
    payload["post_audit_rule"]["A24_run_must_not_execute"] = False
    with pytest.raises(ProtocolA25ValidationError, match="post-audit"):
        validate_a25_payload(payload, hust_payload=hust)
