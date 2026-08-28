"""Aggregate ZIP member-layout audit without opening member payloads."""

from __future__ import annotations

import hashlib
import json
import struct
from collections import Counter
from pathlib import Path, PurePosixPath
from zipfile import ZipFile

from lifetwin.data.zip64_container_integrity_a11 import (
    validate_zip64_container_a11_without_member_names,
)


LOCAL_FILE_SIGNATURE = b"PK\x03\x04"


class ZipMemberStructureA13Error(ValueError):
    """Raised when member metadata violates the A13 fail-closed contract."""


def _digest_strings(values: list[str]) -> str:
    return hashlib.sha256(
        json.dumps(values, ensure_ascii=True, separators=(",", ":")).encode()
    ).hexdigest()


def _normalized_parts(name: str) -> tuple[str, ...]:
    if "\x00" in name or "\\" in name:
        raise ZipMemberStructureA13Error("unsafe member path encoding")
    path = PurePosixPath(name)
    if path.is_absolute() or any(part in ("", ".", "..") for part in path.parts):
        raise ZipMemberStructureA13Error("unsafe member path")
    if path.parts and ":" in path.parts[0]:
        raise ZipMemberStructureA13Error("drive-qualified member path")
    return path.parts


def audit_zip_member_structure_a13(path: str | Path) -> dict[str, object]:
    """Audit member paths and compressed bounds, exporting aggregates only."""
    source = Path(path)
    container = validate_zip64_container_a11_without_member_names(source)
    central_directory_offset = int(container["central_directory_offset"])
    normalized_names: list[str] = []
    top_levels: set[str] = set()
    extension_counts: Counter[str] = Counter()
    compression_counts: Counter[str] = Counter()
    intervals: list[tuple[int, int]] = []
    file_count = 0
    directory_count = 0
    encrypted_count = 0
    with ZipFile(source, "r") as archive, source.open("rb") as raw:
        infos = archive.infolist()
        if len(infos) != container["central_directory_entry_count"]:
            raise ZipMemberStructureA13Error(
                "ZIP parser and fixed central-directory entry counts differ"
            )
        seen_casefold: set[str] = set()
        for info in infos:
            parts = _normalized_parts(info.filename)
            normalized = "/".join(parts)
            folded = normalized.casefold()
            if folded in seen_casefold:
                raise ZipMemberStructureA13Error(
                    "case-insensitive duplicate member path"
                )
            seen_casefold.add(folded)
            normalized_names.append(normalized)
            top_levels.add(parts[0])
            encrypted = bool(info.flag_bits & 0x1)
            encrypted_count += int(encrypted)
            if encrypted:
                raise ZipMemberStructureA13Error("encrypted ZIP member")
            compression_counts[str(info.compress_type)] += 1
            if info.is_dir():
                directory_count += 1
                extension_counts["<directory>"] += 1
            else:
                file_count += 1
                suffix = PurePosixPath(normalized).suffix.casefold() or "<none>"
                extension_counts[suffix] += 1

            if info.header_offset < 0 or info.header_offset >= central_directory_offset:
                raise ZipMemberStructureA13Error("local-header offset is out of bounds")
            raw.seek(info.header_offset)
            fixed = raw.read(30)
            if len(fixed) != 30 or fixed[:4] != LOCAL_FILE_SIGNATURE:
                raise ZipMemberStructureA13Error("local-header signature is invalid")
            local_flags, local_method = struct.unpack_from("<HH", fixed, 6)
            name_length, extra_length = struct.unpack_from("<HH", fixed, 26)
            if local_flags & 0x1:
                raise ZipMemberStructureA13Error("encrypted local ZIP member")
            if local_method != info.compress_type:
                raise ZipMemberStructureA13Error(
                    "local and central compression methods differ"
                )
            data_start = info.header_offset + 30 + name_length + extra_length
            data_end = data_start + info.compress_size
            if data_start < info.header_offset or data_end > central_directory_offset:
                raise ZipMemberStructureA13Error(
                    "compressed member bounds exceed the data region"
                )
            intervals.append((data_start, data_end))
    intervals.sort()
    for previous, current in zip(intervals, intervals[1:]):
        if previous[1] > current[0]:
            raise ZipMemberStructureA13Error("compressed member intervals overlap")
    normalized_names.sort(key=str.casefold)
    top_level_values = sorted(top_levels, key=str.casefold)
    return {
        "computation_status": "completed",
        "scientific_gate_status": "not_evaluated",
        "container_type": container["container_type"],
        "container_metadata_scope": container["validation_scope"],
        "central_directory_entry_count": container[
            "central_directory_entry_count"
        ],
        "member_count": len(normalized_names),
        "file_count": file_count,
        "directory_count": directory_count,
        "extension_counts": dict(sorted(extension_counts.items())),
        "compression_method_counts": dict(sorted(compression_counts.items())),
        "top_level_component_count": len(top_level_values),
        "top_level_component_set_sha256": _digest_strings(top_level_values),
        "normalized_member_name_set_sha256": _digest_strings(normalized_names),
        "encrypted_member_count": encrypted_count,
        "unsafe_path_count": 0,
        "casefold_duplicate_count": 0,
        "local_header_or_compressed_bound_issue_count": 0,
        "member_names_decoded_in_restricted_process": True,
        "individual_member_names_exported": False,
        "member_payloads_decompressed_or_read": False,
        "Parquet_footer_schema_or_rows_read": False,
        "spreadsheet_XML_or_values_read": False,
        "CRC_verified": False,
        "numeric_or_outcome_values_seen": False,
        "aggregate_L80_support_seen": False,
        "development_family_count_increment": 0,
        "training_authorized": False,
    }
