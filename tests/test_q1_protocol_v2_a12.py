import copy
import json
from pathlib import Path

import pytest

from lifetwin.experiments.q1_protocol_v2_a12 import (
    A12_JSON,
    ProtocolA12ValidationError,
    validate_a12_preacquisition_filesystem_state,
    validate_a12_payload,
    validate_protocol_a12,
)


ROOT = Path(__file__).resolve().parents[1]


def _payload() -> dict:
    return json.loads((ROOT / A12_JSON).read_text(encoding="utf-8"))


def test_a12_allows_farasis_raw_bytes_only() -> None:
    result = validate_protocol_a12(ROOT)
    assert result["assertions"]["Farasis_development_role_frozen"]
    assert result["assertions"]["byte_custody_only"]
    assert result["assertions"]["numeric_access_authorized"] is False


def test_a12_cannot_open_imported_lifetime_or_numeric_rows() -> None:
    payload = copy.deepcopy(_payload())
    payload["next_step_after_success"]["imported_lifetime_labels_allowed"] = True
    with pytest.raises(ProtocolA12ValidationError, match="lifetime"):
        validate_a12_payload(payload)


def test_a12_cannot_split_protocol_groups_into_source_families() -> None:
    payload = copy.deepcopy(_payload())
    payload["source_registry"][
        "cell_types_or_protocol_groups_may_be_counted_as_independent_families"
    ] = True
    with pytest.raises(ProtocolA12ValidationError, match="pseudo-replication"):
        validate_a12_payload(payload)


@pytest.mark.parametrize(
    ("field", "value", "error"),
    [
        ("expected_md5", "0" * 32, "MD5"),
        ("expected_size_bytes", 1, "size"),
        ("leading_ZIP_magic_required", False, "magic"),
        ("completed_archive", "D:/wrong.zip", "path"),
        ("partial_archive", "D:/wrong.partial", "path"),
        ("target_directory", "D:/wrong", "path"),
    ],
)
def test_a12_rejects_mutated_transport_contract(
    field: str, value: object, error: str
) -> None:
    payload = copy.deepcopy(_payload())
    payload["raw_byte_custody_contract"][field] = value
    with pytest.raises(ProtocolA12ValidationError, match=error):
        validate_a12_payload(payload)


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("record_url", "https://example.invalid/record"),
        ("raw_archive_key", "other.zip"),
        ("raw_archive_url", "https://example.invalid/raw.zip"),
    ],
)
def test_a12_rejects_mutated_first_party_transport_identity(
    field: str, value: object
) -> None:
    payload = copy.deepcopy(_payload())
    payload["first_party_record"][field] = value
    with pytest.raises(ProtocolA12ValidationError, match="official record"):
        validate_a12_payload(payload)


def test_a12_preacquisition_receipt_fails_if_partial_exists() -> None:
    payload = _payload()
    partial = Path(payload["raw_byte_custody_contract"]["partial_archive"])
    with pytest.raises(ProtocolA12ValidationError, match="partial archive existed"):
        validate_a12_preacquisition_filesystem_state(
            payload, path_exists=lambda path: path == partial
        )


def test_a12_preacquisition_receipt_fails_if_completed_exists() -> None:
    payload = _payload()
    completed = Path(payload["raw_byte_custody_contract"]["completed_archive"])
    with pytest.raises(ProtocolA12ValidationError, match="completed archive existed"):
        validate_a12_preacquisition_filesystem_state(
            payload, path_exists=lambda path: path == completed
        )
