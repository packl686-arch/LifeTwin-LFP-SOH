import copy
import json
from pathlib import Path

import pytest

from lifetwin.experiments.q1_protocol_v2_a15 import (
    A15_JSON,
    ProtocolA15ValidationError,
    validate_a15_payload,
    validate_protocol_a15,
)


ROOT = Path(__file__).resolve().parents[1]


def _payload() -> dict:
    return json.loads((ROOT / A15_JSON).read_text(encoding="utf-8"))


def test_a15_allows_only_aggregate_member_identity() -> None:
    result = validate_protocol_a15(ROOT)
    assert result["assertions"]["individual_member_names_export_authorized"] is False
    assert result["assertions"]["pickle_payload_or_opcode_access_authorized"] is False
    assert result["assertions"]["source_count_increment"] == 0


def test_a15_cannot_run_pickletools_or_export_names() -> None:
    payload = copy.deepcopy(_payload())
    payload["member_identity_audit_contract"]["forbidden_reads_or_outputs"].remove(
        "run pickletools or inspect Pickle opcode streams"
    )
    with pytest.raises(ProtocolA15ValidationError, match="firewall"):
        validate_a15_payload(payload)


def test_a15_cannot_claim_crc_or_payload_integrity() -> None:
    payload = copy.deepcopy(_payload())
    payload["member_identity_audit_contract"][
        "CRC_or_member_payload_integrity_claim_allowed"
    ] = True
    with pytest.raises(ProtocolA15ValidationError, match="payload integrity"):
        validate_a15_payload(payload)


def test_a15_cannot_promote_identity_pass_to_source_count() -> None:
    payload = copy.deepcopy(_payload())
    payload["post_audit_decision_rule"][
        "member_identity_pass_does_not_increment_source_count"
    ] = False
    with pytest.raises(ProtocolA15ValidationError, match="decision guard"):
        validate_a15_payload(payload)


def test_a15_cannot_split_stanford_representations() -> None:
    payload = copy.deepcopy(_payload())
    payload["post_audit_decision_rule"][
        "Stanford_41_181_186_may_count_as_separate_families"
    ] = True
    with pytest.raises(ProtocolA15ValidationError, match="scientific boundary"):
        validate_a15_payload(payload)


def test_a15_keeps_five_cell_exclusion_boundary() -> None:
    payload = copy.deepcopy(_payload())
    payload["post_audit_decision_rule"][
        "five_unrepresented_first_party_cells_require_exclusion_crosswalk_or_selection_sensitivity"
    ] = False
    with pytest.raises(ProtocolA15ValidationError, match="decision guard"):
        validate_a15_payload(payload)
