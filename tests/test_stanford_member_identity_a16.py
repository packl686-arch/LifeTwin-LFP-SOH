from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

import pytest

from lifetwin.data.stanford_member_identity_a16 import (
    StanfordMemberIdentityA16Error,
    audit_stanford_member_identity_a16,
)


def _write_cells(path: Path, count: int, *, prefix: str = "Stanford_Cell") -> None:
    with ZipFile(path, "w", compression=ZIP_DEFLATED) as archive:
        for index in range(count):
            archive.writestr(f"wrapper/{prefix}_{index:03d}.pkl", b"opaque")


def test_a16_supports_181_structure_and_41_subset_without_exporting_names(
    tmp_path: Path,
) -> None:
    primary = tmp_path / "primary.zip"
    reference = tmp_path / "reference.zip"
    _write_cells(primary, 181)
    _write_cells(reference, 41)
    result = audit_stanford_member_identity_a16(primary, reference)
    assert result["representation_metadata_gate_status"] == (
        "supports_advertised_181_member_representation"
    )
    assert result["anonymous_identity_overlap_count"] == 41
    assert result["all_41_reference_tokens_present_in_181"] is True
    assert result["aggregate_first_party_minus_processed_count"] == 5
    assert result["individual_member_names_or_identity_tokens_exported"] is False
    assert "Stanford_Cell" not in repr(result)


def test_a16_small_fixture_completes_but_fails_advertised_count(tmp_path: Path) -> None:
    primary = tmp_path / "primary.zip"
    reference = tmp_path / "reference.zip"
    _write_cells(primary, 3)
    _write_cells(reference, 2)
    result = audit_stanford_member_identity_a16(primary, reference)
    assert result["representation_metadata_gate_status"].startswith("failed")
    assert result["anonymous_identity_overlap_count"] == 2
    assert result["member_payloads_decompressed_or_read"] is False


def test_a16_rejects_path_traversal(tmp_path: Path) -> None:
    primary = tmp_path / "primary.zip"
    reference = tmp_path / "reference.zip"
    with ZipFile(primary, "w") as archive:
        archive.writestr("../escape.pkl", b"opaque")
    _write_cells(reference, 1)
    with pytest.raises(StanfordMemberIdentityA16Error, match="unsafe"):
        audit_stanford_member_identity_a16(primary, reference)


def test_a16_rejects_duplicate_identity_tokens(tmp_path: Path) -> None:
    primary = tmp_path / "primary.zip"
    reference = tmp_path / "reference.zip"
    with ZipFile(primary, "w") as archive:
        archive.writestr("A/Cell_001.pkl", b"opaque")
        archive.writestr("B/cell_001.PKL", b"opaque")
    _write_cells(reference, 1)
    with pytest.raises(StanfordMemberIdentityA16Error, match="identity token"):
        audit_stanford_member_identity_a16(primary, reference)


def test_a16_non_pickle_member_fails_gate_without_payload_access(tmp_path: Path) -> None:
    primary = tmp_path / "primary.zip"
    reference = tmp_path / "reference.zip"
    with ZipFile(primary, "w") as archive:
        archive.writestr("wrapper/Cell_001.txt", b"opaque")
    _write_cells(reference, 1)
    result = audit_stanford_member_identity_a16(primary, reference)
    assert result["representation_metadata_gate_status"].startswith("failed")
    assert result["primary_181_wrapper"]["pkl_file_count"] == 0
    assert result["numeric_or_outcome_values_seen"] is False
