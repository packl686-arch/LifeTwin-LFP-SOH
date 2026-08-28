"""A11 ZIP/ZIP64 trailer validation without member-name or payload access."""

from __future__ import annotations

import struct
from pathlib import Path
from typing import BinaryIO


EOCD_SIGNATURE = b"PK\x05\x06"
ZIP64_EOCD_SIGNATURE = b"PK\x06\x06"
ZIP64_LOCATOR_SIGNATURE = b"PK\x06\x07"
CENTRAL_DIRECTORY_SIGNATURE = b"PK\x01\x02"
MAX_EOCD_SEARCH = 22 + 65_535


class Zip64ContainerIntegrityA11Error(ValueError):
    """Raised when the A11 ZIP/ZIP64 fixed structure is inconsistent."""


def _read_exact(stream: BinaryIO, size: int) -> bytes:
    value = stream.read(size)
    if len(value) != size:
        raise Zip64ContainerIntegrityA11Error("unexpected end of ZIP container")
    return value


def _locate_eocd(stream: BinaryIO, size: int) -> tuple[int, bytes]:
    tail_size = min(size, MAX_EOCD_SEARCH)
    stream.seek(size - tail_size)
    tail = _read_exact(stream, tail_size)
    relative = tail.rfind(EOCD_SIGNATURE)
    if relative < 0:
        raise Zip64ContainerIntegrityA11Error("ZIP EOCD signature not found")
    offset = size - tail_size + relative
    if len(tail) - relative < 22:
        raise Zip64ContainerIntegrityA11Error("truncated ZIP EOCD")
    comment_length = struct.unpack_from("<H", tail, relative + 20)[0]
    if offset + 22 + comment_length != size:
        raise Zip64ContainerIntegrityA11Error(
            "ZIP EOCD does not terminate at file end"
        )
    return offset, tail[relative : relative + 22]


def validate_zip64_container_a11_without_member_names(
    path: str | Path,
) -> dict[str, object]:
    """Validate EOCD and central-directory bounds without decoding names.

    This intentionally does not open member payloads or verify their CRC values.
    """
    source = Path(path)
    size = source.stat().st_size
    if size < 22:
        raise Zip64ContainerIntegrityA11Error("ZIP container is too small")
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
            raise Zip64ContainerIntegrityA11Error("ZIP EOCD signature drifted")
        if entries_on_disk_16 != total_entries_16:
            raise Zip64ContainerIntegrityA11Error("split ZIP entry counts differ")

        zip64_required = (
            disk_number == 0xFFFF
            or central_directory_disk == 0xFFFF
            or total_entries_16 == 0xFFFF
            or central_directory_size_32 == 0xFFFFFFFF
            or central_directory_offset_32 == 0xFFFFFFFF
        )
        structural_start = eocd_offset
        if zip64_required:
            if (disk_number, central_directory_disk) not in (
                (0, 0),
                (0xFFFF, 0xFFFF),
            ):
                raise Zip64ContainerIntegrityA11Error(
                    "inconsistent traditional ZIP64 disk placeholders"
                )
            locator_offset = eocd_offset - 20
            if locator_offset < 0:
                raise Zip64ContainerIntegrityA11Error("ZIP64 locator is missing")
            stream.seek(locator_offset)
            locator = _read_exact(stream, 20)
            locator_signature, zip64_disk, zip64_offset, disk_count = struct.unpack(
                "<4sLQL", locator
            )
            if locator_signature != ZIP64_LOCATOR_SIGNATURE:
                raise Zip64ContainerIntegrityA11Error(
                    "ZIP64 locator signature not found"
                )
            if zip64_disk != 0 or disk_count != 1:
                raise Zip64ContainerIntegrityA11Error(
                    "multi-disk ZIP64 is unsupported"
                )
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
                raise Zip64ContainerIntegrityA11Error(
                    "ZIP64 EOCD signature not found"
                )
            if record_size < 44:
                raise Zip64ContainerIntegrityA11Error(
                    "ZIP64 EOCD record is truncated"
                )
            if zip64_offset + 12 + record_size != locator_offset:
                raise Zip64ContainerIntegrityA11Error(
                    "ZIP64 EOCD does not terminate at its locator"
                )
            if zip64_disk_number != 0 or zip64_central_disk != 0:
                raise Zip64ContainerIntegrityA11Error(
                    "multi-disk ZIP64 is unsupported"
                )
            if entries_on_disk != total_entries:
                raise Zip64ContainerIntegrityA11Error(
                    "split ZIP64 entry counts differ"
                )
            structural_start = zip64_offset
            container_type = "zip64"
            traditional_disk_fields = "zip64_sentinel_pair" if disk_number else "zero_pair"
        else:
            if disk_number != 0 or central_directory_disk != 0:
                raise Zip64ContainerIntegrityA11Error(
                    "multi-disk ZIP32 is unsupported"
                )
            total_entries = total_entries_16
            central_directory_size = central_directory_size_32
            central_directory_offset = central_directory_offset_32
            container_type = "zip32"
            traditional_disk_fields = "zero_pair"

        central_directory_end = central_directory_offset + central_directory_size
        if central_directory_end > structural_start:
            raise Zip64ContainerIntegrityA11Error(
                "central directory overlaps ZIP trailer"
            )
        position = central_directory_offset
        observed_entries = 0
        while position < central_directory_end:
            stream.seek(position)
            fixed_header = _read_exact(stream, 46)
            if fixed_header[:4] != CENTRAL_DIRECTORY_SIGNATURE:
                raise Zip64ContainerIntegrityA11Error(
                    "central-directory record signature is invalid"
                )
            name_length, extra_length, member_comment_length = struct.unpack_from(
                "<HHH", fixed_header, 28
            )
            next_position = (
                position + 46 + name_length + extra_length + member_comment_length
            )
            if next_position <= position or next_position > central_directory_end:
                raise Zip64ContainerIntegrityA11Error(
                    "central-directory variable fields exceed declared bounds"
                )
            position = next_position
            observed_entries += 1
        if position != central_directory_end:
            raise Zip64ContainerIntegrityA11Error(
                "central-directory end is misaligned"
            )
        if observed_entries != total_entries:
            raise Zip64ContainerIntegrityA11Error(
                "central-directory entry count differs"
            )
    return {
        "container_type": container_type,
        "file_size_bytes": size,
        "eocd_offset": eocd_offset,
        "eocd_comment_length": comment_length,
        "traditional_disk_fields": traditional_disk_fields,
        "central_directory_offset": central_directory_offset,
        "central_directory_size_bytes": central_directory_size,
        "central_directory_entry_count": observed_entries,
        "validation_scope": (
            "EOCD_ZIP64_locator_ZIP64_EOCD_and_central_directory_fixed_structure; "
            "member_payload_CRC_and_local_header_consistency_not_tested"
        ),
        "member_names_read_or_returned": False,
        "member_payloads_read": False,
        "member_payload_CRC_verified": False,
        "zip_structure_integrity_verified": True,
    }
