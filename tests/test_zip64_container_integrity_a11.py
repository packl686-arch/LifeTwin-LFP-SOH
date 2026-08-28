import struct
from pathlib import Path
from zipfile import ZipFile

import pytest

from lifetwin.data.zip64_container_integrity_a11 import (
    Zip64ContainerIntegrityA11Error,
    validate_zip64_container_a11_without_member_names,
)


def _synthetic_zip64(*, disk_pair: tuple[int, int] = (0xFFFF, 0xFFFF)) -> bytes:
    name = b"synthetic_private_cell.csv"
    central_directory = struct.pack(
        "<4s6H3L5H2L",
        b"PK\x01\x02",
        45,
        45,
        0,
        0,
        0,
        0,
        0,
        0,
        0,
        len(name),
        0,
        0,
        0,
        0,
        0,
        0,
    ) + name
    zip64_offset = len(central_directory)
    zip64_eocd = struct.pack(
        "<4sQ2H2L4Q",
        b"PK\x06\x06",
        44,
        45,
        45,
        0,
        0,
        1,
        1,
        len(central_directory),
        0,
    )
    locator = struct.pack("<4sLQL", b"PK\x06\x07", 0, zip64_offset, 1)
    eocd = struct.pack(
        "<4s4H2LH",
        b"PK\x05\x06",
        disk_pair[0],
        disk_pair[1],
        1,
        1,
        0xFFFFFFFF,
        0xFFFFFFFF,
        0,
    )
    return central_directory + zip64_eocd + locator + eocd


def test_a11_accepts_standard_zip32_without_returning_names(tmp_path: Path) -> None:
    archive = tmp_path / "standard.zip"
    with ZipFile(archive, "w") as target:
        target.writestr("private_cell.csv", "value\n1\n")
    result = validate_zip64_container_a11_without_member_names(archive)
    assert result["container_type"] == "zip32"
    assert result["central_directory_entry_count"] == 1
    assert result["member_names_read_or_returned"] is False
    assert "private_cell" not in repr(result)


def test_a11_accepts_paired_zip64_disk_sentinels(tmp_path: Path) -> None:
    archive = tmp_path / "sentinel.zip"
    archive.write_bytes(_synthetic_zip64())
    result = validate_zip64_container_a11_without_member_names(archive)
    assert result["container_type"] == "zip64"
    assert result["traditional_disk_fields"] == "zip64_sentinel_pair"
    assert result["central_directory_entry_count"] == 1
    assert "synthetic_private" not in repr(result)


def test_a11_rejects_inconsistent_zip64_disk_pair(tmp_path: Path) -> None:
    archive = tmp_path / "inconsistent.zip"
    archive.write_bytes(_synthetic_zip64(disk_pair=(0xFFFF, 0)))
    with pytest.raises(Zip64ContainerIntegrityA11Error, match="placeholders"):
        validate_zip64_container_a11_without_member_names(archive)


def test_a11_rejects_multidisk_zip64_locator(tmp_path: Path) -> None:
    archive = tmp_path / "multidisk.zip"
    payload = bytearray(_synthetic_zip64())
    locator_offset = len(payload) - 22 - 20
    struct.pack_into("<L", payload, locator_offset + 16, 2)
    archive.write_bytes(payload)
    with pytest.raises(Zip64ContainerIntegrityA11Error, match="multi-disk"):
        validate_zip64_container_a11_without_member_names(archive)


def test_a11_rejects_truncated_zip(tmp_path: Path) -> None:
    archive = tmp_path / "truncated.zip"
    archive.write_bytes(_synthetic_zip64()[:-8])
    with pytest.raises(Zip64ContainerIntegrityA11Error):
        validate_zip64_container_a11_without_member_names(archive)
