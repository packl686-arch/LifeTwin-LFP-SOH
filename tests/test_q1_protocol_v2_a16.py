import copy
import json
from pathlib import Path

import pytest

from lifetwin.experiments.q1_protocol_v2_a16 import (
    A16_JSON,
    ProtocolA16ValidationError,
    validate_a16_payload,
    validate_protocol_a16,
)


ROOT = Path(__file__).resolve().parents[1]


def _payload() -> dict:
    return json.loads((ROOT / A16_JSON).read_text(encoding="utf-8"))


def test_a16_exact_permission_contract_is_effective() -> None:
    result = validate_protocol_a16(ROOT)
    assert result["assertions"]["exact_permission_sets_bound"]
    assert result["assertions"]["A15_preserved_and_superseded_pre_execution"]
    assert result["assertions"]["numeric_access_authorized"] is False


def test_a16_rejects_payload_decompression_added_to_allowed_reads() -> None:
    payload = copy.deepcopy(_payload())
    payload["member_identity_audit_contract"]["allowed_archive_reads"].append(
        "extract or decompress member payloads"
    )
    with pytest.raises(ProtocolA16ValidationError, match="contradictory"):
        validate_a16_payload(payload)


def test_a16_rejects_member_names_added_to_outputs() -> None:
    payload = copy.deepcopy(_payload())
    payload["member_identity_audit_contract"]["allowed_aggregate_outputs"].append(
        "individual member paths and identity tokens"
    )
    with pytest.raises(ProtocolA16ValidationError, match="allowed aggregate outputs"):
        validate_a16_payload(payload)


def test_a16_rejects_deleted_forbidden_operation() -> None:
    payload = copy.deepcopy(_payload())
    payload["member_identity_audit_contract"]["forbidden_reads_or_outputs"].pop()
    with pytest.raises(ProtocolA16ValidationError, match="forbidden operations"):
        validate_a16_payload(payload)


def test_a16_rejects_allow_forbid_conflict() -> None:
    payload = copy.deepcopy(_payload())
    payload["member_identity_audit_contract"]["forbidden_reads_or_outputs"].append(
        "read ZIP trailer central-directory and local-header metadata"
    )
    with pytest.raises(ProtocolA16ValidationError, match="contradictory"):
        validate_a16_payload(payload)


def test_a16_rejects_extra_allowed_read() -> None:
    payload = copy.deepcopy(_payload())
    payload["member_identity_audit_contract"]["allowed_archive_reads"].append(
        "read arbitrary member metadata"
    )
    with pytest.raises(ProtocolA16ValidationError, match="allowed archive reads"):
        validate_a16_payload(payload)


def test_a16_binds_classification_and_timing() -> None:
    payload = copy.deepcopy(_payload())
    payload["classification"] = "other"
    with pytest.raises(ProtocolA16ValidationError, match="classification"):
        validate_a16_payload(payload)


def test_a16_binds_a14_custody_paths_and_hashes() -> None:
    payload = copy.deepcopy(_payload())
    payload["frozen_A14_custody_evidence"]["completion_marker_sha256"] = "0" * 64
    with pytest.raises(ProtocolA16ValidationError, match="custody evidence"):
        validate_a16_payload(payload)
