from __future__ import annotations

import io
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

import pytest

from lifetwin.data.hust_snapshot import (
    HUST_EXPECTED_PHYSICAL_IDS,
    HUST_MENDELEY_ARCHIVE_BYTES,
    HUST_MENDELEY_ARCHIVE_MD5,
    HUST_MENDELEY_ARCHIVE_SHA256,
    HUST_ZENODO_ARCHIVE_BYTES,
    HustSnapshotError,
    audit_frozen_hust_zenodo_snapshot,
    audit_hust_archive_inventory,
    audit_hust_mendeley_original_archive_inventory,
    audit_hust_mendeley_original_remote_tail,
    audit_hust_mendeley_original_transport,
    parse_zip_central_directory_tail,
)


def _hust_zip_bytes(*, extra_name: str | None = None) -> bytes:
    buffer = io.BytesIO()
    with ZipFile(buffer, "w", compression=ZIP_DEFLATED) as archive:
        archive.writestr("HUST/", b"")
        for physical_id in HUST_EXPECTED_PHYSICAL_IDS:
            archive.writestr(f"HUST/HUST_{physical_id}.pkl", b"synthetic-not-pickle")
        if extra_name is not None:
            archive.writestr(extra_name, b"unexpected")
    return buffer.getvalue()


def _hust_mendeley_zip_bytes(*, extra_name: str | None = None) -> bytes:
    buffer = io.BytesIO()
    with ZipFile(buffer, "w", compression=ZIP_DEFLATED) as archive:
        archive.writestr("our_data/", b"")
        for physical_id in HUST_EXPECTED_PHYSICAL_IDS:
            archive.writestr(
                f"our_data/{physical_id}.pkl", b"synthetic-not-pickle"
            )
        if extra_name is not None:
            archive.writestr(extra_name, b"unexpected")
    return buffer.getvalue()


def test_hust_inventory_accepts_exact_77_cell_central_directory(
    tmp_path: Path,
) -> None:
    archive_path = tmp_path / "HUST.zip"
    archive_path.write_bytes(_hust_zip_bytes())

    inventory = audit_hust_archive_inventory(archive_path)

    assert inventory.archive_entry_count == 78
    assert inventory.pkl_entry_count == 77
    assert inventory.physical_cell_count == 77
    assert set(inventory.physical_cell_ids) == set(HUST_EXPECTED_PHYSICAL_IDS)
    assert inventory.semantic_content_read_count == 0
    assert inventory.pickle_deserialization_count == 0
    assert inventory.direct_prefix_capable is False


def test_hust_tail_parser_reconstructs_same_inventory() -> None:
    raw = _hust_zip_bytes()
    entries = parse_zip_central_directory_tail(
        raw[-131_072:], total_archive_bytes=len(raw)
    )

    assert len(entries) == 78
    assert sum(not entry.is_directory for entry in entries) == 77
    assert all(entry.filename.startswith("HUST/") for entry in entries)


def test_hust_mendeley_inventory_accepts_exact_original_identity_set(
    tmp_path: Path,
) -> None:
    archive_path = tmp_path / "our_data.zip"
    archive_path.write_bytes(_hust_mendeley_zip_bytes())

    inventory = audit_hust_mendeley_original_archive_inventory(archive_path)

    assert inventory.archive_entry_count == 78
    assert inventory.pkl_entry_count == 77
    assert inventory.physical_cell_count == 77
    assert set(inventory.physical_cell_ids) == set(HUST_EXPECTED_PHYSICAL_IDS)
    assert inventory.directory_entries == ("our_data/",)
    assert inventory.semantic_content_read_count == 0
    assert inventory.pickle_deserialization_count == 0


def test_hust_mendeley_tail_parser_reconstructs_original_inventory(
    tmp_path: Path,
) -> None:
    raw = _hust_mendeley_zip_bytes()
    tail_path = tmp_path / "mendeley-tail.bin"
    tail_path.write_bytes(raw[-131_072:])

    inventory = audit_hust_mendeley_original_remote_tail(
        tail_path, total_archive_bytes=len(raw)
    )

    assert inventory.archive_entry_count == 78
    assert inventory.total_uncompressed_entry_bytes > 0


def test_hust_mendeley_inventory_rejects_extra_sidecar_file(
    tmp_path: Path,
) -> None:
    archive_path = tmp_path / "our_data.zip"
    archive_path.write_bytes(
        _hust_mendeley_zip_bytes(extra_name="our_data/life_labels.csv")
    )

    with pytest.raises(HustSnapshotError, match="78 entries"):
        audit_hust_mendeley_original_archive_inventory(archive_path)


def test_hust_inventory_rejects_extra_sidecar_file(tmp_path: Path) -> None:
    archive_path = tmp_path / "HUST.zip"
    archive_path.write_bytes(_hust_zip_bytes(extra_name="HUST/life_labels.csv"))

    with pytest.raises(HustSnapshotError, match="78 entries"):
        audit_hust_archive_inventory(archive_path)


def test_hust_inventory_rejects_unsafe_archive_path(tmp_path: Path) -> None:
    raw = io.BytesIO()
    with ZipFile(raw, "w", compression=ZIP_DEFLATED) as archive:
        archive.writestr("HUST/", b"")
        for physical_id in HUST_EXPECTED_PHYSICAL_IDS:
            name = f"HUST/HUST_{physical_id}.pkl"
            if physical_id == HUST_EXPECTED_PHYSICAL_IDS[0]:
                name = "../HUST_1-1.pkl"
            archive.writestr(name, b"synthetic-not-pickle")
    archive_path = tmp_path / "HUST.zip"
    archive_path.write_bytes(raw.getvalue())

    with pytest.raises(HustSnapshotError, match="Unsafe archive"):
        audit_hust_archive_inventory(archive_path)


def test_frozen_hust_audit_rejects_partial_transport_before_hashing(
    tmp_path: Path,
) -> None:
    partial = tmp_path / "HUST.zip"
    partial.write_bytes(b"partial")

    with pytest.raises(HustSnapshotError, match="byte count differs"):
        audit_frozen_hust_zenodo_snapshot(partial)
    assert partial.stat().st_size < HUST_ZENODO_ARCHIVE_BYTES


def test_hust_mendeley_transport_rejects_partial_before_hashing(
    tmp_path: Path,
) -> None:
    partial = tmp_path / "our_data.zip"
    partial.write_bytes(b"partial")

    with pytest.raises(HustSnapshotError, match="byte count differs"):
        audit_hust_mendeley_original_transport(partial)
    assert partial.stat().st_size < HUST_MENDELEY_ARCHIVE_BYTES


def test_hust_mendeley_frozen_digests_have_expected_widths() -> None:
    assert len(HUST_MENDELEY_ARCHIVE_MD5) == 32
    assert len(HUST_MENDELEY_ARCHIVE_SHA256) == 64
