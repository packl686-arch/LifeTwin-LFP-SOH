"""ZIP/ZIP64 container validation without reading or returning member names."""

from __future__ import annotations

import struct
from pathlib import Path
from typing import BinaryIO


EOCD_SIGNATURE = b"PK\x05\x06"
ZIP64_EOCD_SIGNATURE = b"PK\x06\x06"
ZIP64_LOCATOR_SIGNATURE = b"PK\x06\x07"
CENTRAL_DIRECTORY_SIGNATURE = b"PK\x01\x02"
MAX_EOCD_SEARCH = 22 + 65535


class ZipContainerIntegrityError(ValueError):
    """Raised when ZIP container structure is incomplete or inconsistent."""


def _read_exact(stream: BinaryIO, size: int) -> bytes:
    value = stream.read(size)
    if len(value) != size:
        raise ZipContainerIntegrityError("unexpected end of ZIP container")
    return value


def _locate_eocd(stream: BinaryIO, size: int) -> tuple[int, bytes]:
    tail_size = min(size, MAX_EOCD_SEARCH)
    stream.seek(size - tail_size)
    tail = _read_exact(stream, tail_size)
    relative = tail.rfind(EOCD_SIGNATURE)
    if relative < 0:
        raise ZipContainerIntegrityError("ZIP EOCD signature not found")
    offset = size - tail_size + relative
    if len(tail) - relative < 22:
        raise ZipContainerIntegrityError("truncated ZIP EOCD")
    comment_length = struct.unpack_from("<H", tail, relative + 20)[0]
    if offset + 22 + comment_length != size:
        raise ZipContainerIntegrityError("ZIP EOCD does not terminate at file end")
    return offset, tail[relative : relative + 22]


def validate_zip_container_without_member_names(path: str | Path) -> dict[str, object]:
    """Validate central-directory bounds and count without decoding member names."""
    source = Path(path)
    size = source.stat().st_size
    if size < 22:
        raise ZipContainerIntegrityError("ZIP container is too small")
    with source.open("rb") as stream:
        eocd_offset, eocd = _locate_eocd(stream, size)
        (
            signature,
            disk_number,
            central_directory_disk,
            entries_on_disk_16,
            total_entries_16,
            central_directory_size_32,
            central_directory_offset_32,
            comment_length,
        ) = struct.unpack("<4s4H2LH", eocd)
        if signature != EOCD_SIGNATURE:
            raise ZipContainerIntegrityError("ZIP EOCD signature drifted")
        if disk_number != 0 or central_directory_disk != 0:
            raise ZipContainerIntegrityError("multi-disk ZIP is unsupported")
        if entries_on_disk_16 != total_entries_16:
            raise ZipContainerIntegrityError("split ZIP entry counts differ")

        zip64_required = (
            total_entries_16 == 0xFFFF
            or central_directory_size_32 == 0xFFFFFFFF
            or central_directory_offset_32 == 0xFFFFFFFF
        )
        structural_start = eocd_offset
        if zip64_required:
            locator_offset = eocd_offset - 20
            if locator_offset < 0:
                raise ZipContainerIntegrityError("ZIP64 locator is missing")
            stream.seek(locator_offset)
            locator = _read_exact(stream, 20)
            locator_signature, zip64_disk, zip64_offset, disk_count = struct.unpack(
                "<4sLQL", locator
            )
            if locator_signature != ZIP64_LOCATOR_SIGNATURE:
                raise ZipContainerIntegrityError("ZIP64 locator signature not found")
            if zip64_disk != 0 or disk_count != 1:
                raise ZipContainerIntegrityError("multi-disk ZIP64 is unsupported")
            stream.seek(zip64_offset)
            fixed = _read_exact(stream, 56)
            (
                zip64_signature,
                record_size,
                _version_made,
                _version_needed,
                zip64_disk_number,
                zip64_central_disk,
                entries_on_disk,
                total_entries,
                central_directory_size,
                central_directory_offset,
            ) = struct.unpack("<4sQ2H2L4Q", fixed)
            if zip64_signature != ZIP64_EOCD_SIGNATURE:
                raise ZipContainerIntegrityError("ZIP64 EOCD signature not found")
            if record_size < 44:
                raise ZipContainerIntegrityError("ZIP64 EOCD record is truncated")
            if zip64_disk_number != 0 or zip64_central_disk != 0:
                raise ZipContainerIntegrityError("multi-disk ZIP64 is unsupported")
            if entries_on_disk != total_entries:
                raise ZipContainerIntegrityError("split ZIP64 entry counts differ")
            if zip64_offset + 12 + record_size > locator_offset:
                raise ZipContainerIntegrityError("ZIP64 EOCD overlaps its locator")
            structural_start = zip64_offset
            container_type = "zip64"
        else:
            total_entries = total_entries_16
            central_directory_size = central_directory_size_32
            central_directory_offset = central_directory_offset_32
            container_type = "zip32"

        central_directory_end = central_directory_offset + central_directory_size
        if central_directory_end > structural_start:
            raise ZipContainerIntegrityError("central directory overlaps ZIP trailer")
        position = central_directory_offset
        observed_entries = 0
        while position < central_directory_end:
            stream.seek(position)
            fixed_header = _read_exact(stream, 46)
            if fixed_header[:4] != CENTRAL_DIRECTORY_SIGNATURE:
                raise ZipContainerIntegrityError(
                    "central-directory record signature is invalid"
                )
            name_length, extra_length, member_comment_length = struct.unpack_from(
                "<HHH", fixed_header, 28
            )
            next_position = (
                position + 46 + name_length + extra_length + member_comment_length
            )
            if next_position <= position or next_position > central_directory_end:
                raise ZipContainerIntegrityError(
                    "central-directory variable fields exceed declared bounds"
                )
            position = next_position
            observed_entries += 1
        if position != central_directory_end:
            raise ZipContainerIntegrityError("central-directory end is misaligned")
        if observed_entries != total_entries:
            raise ZipContainerIntegrityError("central-directory entry count differs")
    return {
        "container_type": container_type,
        "file_size_bytes": size,
        "eocd_offset": eocd_offset,
        "eocd_comment_length": comment_length,
        "central_directory_offset": central_directory_offset,
        "central_directory_size_bytes": central_directory_size,
        "central_directory_entry_count": observed_entries,
        "member_names_read_or_returned": False,
        "member_payloads_read": False,
        "zip_structure_integrity_verified": True,
    }
