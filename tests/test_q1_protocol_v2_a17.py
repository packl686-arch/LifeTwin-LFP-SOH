import copy
import json
from pathlib import Path

import pytest

from lifetwin.experiments.q1_protocol_v2_a17 import (
    A17_JSON,
    ProtocolA17ValidationError,
    validate_a17_payload,
    validate_protocol_a17,
)


ROOT = Path(__file__).resolve().parents[1]


def _payload() -> dict:
    return json.loads((ROOT / A17_JSON).read_text(encoding="utf-8"))


def test_a17_exact_public_crosswalk_contract() -> None:
    result = validate_protocol_a17(ROOT)
    assert result["assertions"]["A16_failure_immutable"]
    assert result["assertions"]["additional_blob_fetch_authorized"] is False
    assert result["assertions"]["payload_or_numeric_access_authorized"] is False


def test_a17_rejects_additional_blob_fetch_permission() -> None:
    payload = copy.deepcopy(_payload())
    payload["crosswalk_audit_contract"]["allowed_reads"].append(
        "fetch arbitrary Git blobs"
    )
    with pytest.raises(ProtocolA17ValidationError, match="allowed reads"):
        validate_a17_payload(payload)


def test_a17_rejects_individual_filename_output() -> None:
    payload = copy.deepcopy(_payload())
    payload["crosswalk_audit_contract"]["allowed_aggregate_outputs"].append(
        "individual public filenames"
    )
    with pytest.raises(ProtocolA17ValidationError, match="allowed outputs"):
        validate_a17_payload(payload)


def test_a17_rejects_deleted_forbidden_operation() -> None:
    payload = copy.deepcopy(_payload())
    payload["crosswalk_audit_contract"]["forbidden_reads_or_outputs"].pop()
    with pytest.raises(ProtocolA17ValidationError, match="forbidden operations"):
        validate_a17_payload(payload)


def test_a17_rejects_permission_conflict() -> None:
    payload = copy.deepcopy(_payload())
    payload["crosswalk_audit_contract"]["allowed_reads"].append(
        "run pickletools or deserialize local members"
    )
    with pytest.raises(ProtocolA17ValidationError, match="contradictory"):
        validate_a17_payload(payload)


def test_a17_cannot_rewrite_a16_failure() -> None:
    payload = copy.deepcopy(_payload())
    payload["post_audit_decision_rule"]["A16_failure_is_immutable"] = False
    with pytest.raises(ProtocolA17ValidationError, match="decision"):
        validate_a17_payload(payload)


def test_a17_binds_public_commit_and_urls() -> None:
    payload = copy.deepcopy(_payload())
    payload["public_source_lock"]["commit"] = "main"
    with pytest.raises(ProtocolA17ValidationError, match="public source"):
        validate_a17_payload(payload)
