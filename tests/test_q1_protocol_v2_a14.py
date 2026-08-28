import copy
import json
from pathlib import Path

import pytest

from lifetwin.experiments.q1_protocol_v2_a14 import (
    A14_JSON,
    ProtocolA14ValidationError,
    validate_a14_payload,
    validate_a14_preacquisition_filesystem_state,
    validate_protocol_a14,
)


ROOT = Path(__file__).resolve().parents[1]


def _payload() -> dict:
    return json.loads((ROOT / A14_JSON).read_text(encoding="utf-8"))


def test_a14_allows_only_fresh_stanford_181_byte_custody() -> None:
    result = validate_protocol_a14(ROOT)
    assert result["assertions"]["legacy_partial_resume_forbidden"]
    assert result["assertions"]["Stanford_representations_count_as_one_family"]
    assert result["assertions"]["numeric_access_authorized"] is False


def test_a14_cannot_split_stanford_representations() -> None:
    payload = copy.deepcopy(_payload())
    payload["source_registry"][
        "Stanford_41_181_186_representations_may_be_counted_as_independent_families"
    ] = True
    with pytest.raises(ProtocolA14ValidationError, match="pseudo-replication"):
        validate_a14_payload(payload)


def test_a14_cannot_resume_historical_partial() -> None:
    payload = copy.deepcopy(_payload())
    payload["legacy_partial_preservation"]["may_seed_the_A14_download"] = True
    with pytest.raises(ProtocolA14ValidationError, match="legacy partial"):
        validate_a14_payload(payload)


@pytest.mark.parametrize(
    ("field", "value", "error"),
    [
        ("expected_md5", "0" * 32, "MD5"),
        ("expected_size_bytes", 1, "size"),
        ("leading_ZIP_magic_required", False, "magic"),
        ("completed_archive", "D:/wrong.zip", "path"),
        ("partial_archive", "D:/wrong.partial", "path"),
        ("target_directory", "D:/wrong", "path"),
        ("minimum_free_bytes_before_start", 1, "free-space"),
    ],
)
def test_a14_rejects_mutated_transport_contract(
    field: str, value: object, error: str
) -> None:
    payload = copy.deepcopy(_payload())
    payload["processed_byte_custody_contract"][field] = value
    with pytest.raises(ProtocolA14ValidationError, match=error):
        validate_a14_payload(payload)


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("record_url", "https://example.invalid/record"),
        ("archive_key", "other.zip"),
        ("archive_url", "https://example.invalid/Stanford_2.zip"),
        ("archive_size_bytes", 1),
        ("archive_md5", "0" * 32),
    ],
)
def test_a14_rejects_mutated_official_identity(field: str, value: object) -> None:
    payload = copy.deepcopy(_payload())
    payload["processed_record"][field] = value
    with pytest.raises(ProtocolA14ValidationError, match="official record"):
        validate_a14_payload(payload)


def test_a14_filesystem_guard_accepts_only_preserved_legacy_and_absent_target() -> None:
    payload = _payload()
    legacy = Path(payload["legacy_partial_preservation"]["path"])
    result = validate_a14_preacquisition_filesystem_state(
        payload,
        path_exists=lambda path: path == legacy,
        path_size=lambda path: 5_890_048,
        path_sha256=lambda path: (
            "3cdd7b2d80f023cf65cde6d05849fd7bfc2c073dac19d267453f2b53c7b7cabf"
        ),
        free_bytes=lambda path: 40_000_000_000,
    )
    assert result["legacy_partial_preserved_with_frozen_identity"]


def test_a14_filesystem_guard_rejects_existing_new_target() -> None:
    payload = _payload()
    target = Path(payload["processed_byte_custody_contract"]["target_directory"])
    legacy = Path(payload["legacy_partial_preservation"]["path"])
    with pytest.raises(ProtocolA14ValidationError, match="target directory"):
        validate_a14_preacquisition_filesystem_state(
            payload,
            path_exists=lambda path: path in {target, legacy},
            path_size=lambda path: 5_890_048,
            path_sha256=lambda path: (
                "3cdd7b2d80f023cf65cde6d05849fd7bfc2c073dac19d267453f2b53c7b7cabf"
            ),
            free_bytes=lambda path: 40_000_000_000,
        )


def test_a14_filesystem_guard_rejects_changed_legacy_partial() -> None:
    payload = _payload()
    legacy = Path(payload["legacy_partial_preservation"]["path"])
    with pytest.raises(ProtocolA14ValidationError, match="hash"):
        validate_a14_preacquisition_filesystem_state(
            payload,
            path_exists=lambda path: path == legacy,
            path_size=lambda path: 5_890_048,
            path_sha256=lambda path: "0" * 64,
            free_bytes=lambda path: 40_000_000_000,
        )
