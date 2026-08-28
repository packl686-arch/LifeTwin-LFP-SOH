import copy
import json
from pathlib import Path

import pytest

from lifetwin.experiments.q1_protocol_v2_a13 import (
    A13_JSON,
    ProtocolA13ValidationError,
    validate_a13_payload,
    validate_protocol_a13,
)


ROOT = Path(__file__).resolve().parents[1]


def _payload() -> dict:
    return json.loads((ROOT / A13_JSON).read_text(encoding="utf-8"))


def test_a13_allows_only_aggregate_member_metadata() -> None:
    result = validate_protocol_a13(ROOT)
    assert result["assertions"]["member_names_in_process_only"]
    assert result["assertions"]["member_payload_access_authorized"] is False
    assert result["assertions"]["source_count_increment"] == 0


def test_a13_cannot_open_parquet_or_output_names() -> None:
    payload = copy.deepcopy(_payload())
    payload["member_metadata_audit_contract"]["forbidden_reads_or_outputs"].remove(
        "open Parquet footer schema row group or row data"
    )
    with pytest.raises(ProtocolA13ValidationError, match="firewall"):
        validate_a13_payload(payload)


def test_a13_cannot_claim_crc_or_payload_integrity() -> None:
    payload = copy.deepcopy(_payload())
    payload["member_metadata_audit_contract"][
        "CRC_or_member_payload_integrity_claim_allowed"
    ] = True
    with pytest.raises(ProtocolA13ValidationError, match="payload integrity"):
        validate_a13_payload(payload)


def test_a13_cannot_promote_structure_pass_to_source_count() -> None:
    payload = copy.deepcopy(_payload())
    payload["post_audit_decision_rule"][
        "member_structure_pass_does_not_increment_source_count"
    ] = False
    with pytest.raises(ProtocolA13ValidationError, match="decision guard"):
        validate_a13_payload(payload)
