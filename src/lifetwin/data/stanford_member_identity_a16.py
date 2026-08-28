"""Aggregate Stanford ZIP-member identity audit without payload access."""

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


class StanfordMemberIdentityA16Error(ValueError):
    """Raised when member metadata violates the exact A16 contract."""


def _digest(values: list[str]) -> str:
    return hashlib.sha256(
        json.dumps(values, ensure_ascii=True, separators=(",", ":")).encode()
    ).hexdigest()


def _normalized_name(name: str) -> tuple[str, tuple[str, ...]]:
    if not name or "\x00" in name or "\\" in name or name.startswith("/"):
        raise StanfordMemberIdentityA16Error("unsafe member path encoding")
    is_directory = name.endswith("/")
    trimmed = name[:-1] if is_directory else name
    segments = trimmed.split("/")
    if not trimmed or any(segment in ("", ".", "..") for segment in segments):
        raise StanfordMemberIdentityA16Error("unsafe member path")
    path = PurePosixPath(trimmed)
    if path.is_absolute() or ":" in path.parts[0]:
        raise StanfordMemberIdentityA16Error("unsafe drive-qualified member path")
    normalized = "/".join(path.parts) + ("/" if is_directory else "")
    return normalized, path.parts


def _inventory(path: Path) -> tuple[dict[str, object], set[str]]:
    container = validate_zip64_container_a11_without_member_names(path)
    central_directory_offset = int(container["central_directory_offset"])
    normalized_names: list[str] = []
    identity_tokens: set[str] = set()
    seen_names: set[str] = set()
    intervals: list[tuple[int, int]] = []
    compression_counts: Counter[str] = Counter()
    file_count = 0
    directory_count = 0
    pkl_file_count = 0
    encrypted_member_count = 0
    with ZipFile(path, "r") as archive, path.open("rb") as raw:
        infos = archive.infolist()
        if len(infos) != container["central_directory_entry_count"]:
            raise StanfordMemberIdentityA16Error(
                "ZIP parser and fixed central-directory entry counts differ"
            )
        for info in infos:
            normalized, parts = _normalized_name(info.filename)
            folded_name = normalized.casefold()
            if folded_name in seen_names:
                raise StanfordMemberIdentityA16Error(
                    "case-insensitive duplicate member path"
                )
            seen_names.add(folded_name)
            normalized_names.append(normalized)
            encrypted = bool(info.flag_bits & 0x1)
            encrypted_member_count += int(encrypted)
            if encrypted:
                raise StanfordMemberIdentityA16Error("encrypted ZIP member")
            compression_counts[str(info.compress_type)] += 1
            if info.is_dir():
                directory_count += 1
            else:
                file_count += 1
                suffix = PurePosixPath(normalized).suffix.casefold()
                if suffix == ".pkl":
                    pkl_file_count += 1
                    token = PurePosixPath(parts[-1]).stem.casefold()
                    if token in identity_tokens:
                        raise StanfordMemberIdentityA16Error(
                            "case-insensitive duplicate identity token"
                        )
                    identity_tokens.add(token)

            if info.header_offset < 0 or info.header_offset >= central_directory_offset:
                raise StanfordMemberIdentityA16Error(
                    "local-header offset is out of bounds"
                )
            raw.seek(info.header_offset)
            fixed = raw.read(30)
            if len(fixed) != 30 or fixed[:4] != LOCAL_FILE_SIGNATURE:
                raise StanfordMemberIdentityA16Error(
                    "local-header signature is invalid"
                )
            local_flags, local_method = struct.unpack_from("<HH", fixed, 6)
            name_length, extra_length = struct.unpack_from("<HH", fixed, 26)
            if local_flags & 0x1:
                raise StanfordMemberIdentityA16Error("encrypted local ZIP member")
            if local_method != info.compress_type:
                raise StanfordMemberIdentityA16Error(
                    "local and central compression methods differ"
                )
            data_start = info.header_offset + 30 + name_length + extra_length
            data_end = data_start + info.compress_size
            if data_start < info.header_offset or data_end > central_directory_offset:
                raise StanfordMemberIdentityA16Error(
                    "compressed member bounds exceed the data region"
                )
            intervals.append((data_start, data_end))
    intervals.sort()
    for previous, current in zip(intervals, intervals[1:]):
        if previous[1] > current[0]:
            raise StanfordMemberIdentityA16Error(
                "compressed member intervals overlap"
            )
    normalized_names.sort(key=str.casefold)
    sorted_tokens = sorted(identity_tokens)
    return (
        {
            "member_count": len(normalized_names),
            "file_count": file_count,
            "directory_count": directory_count,
            "pkl_file_count": pkl_file_count,
            "compression_method_counts": dict(sorted(compression_counts.items())),
            "encrypted_member_count": encrypted_member_count,
            "normalized_member_name_set_sha256": _digest(normalized_names),
            "unique_identity_token_count": len(sorted_tokens),
            "identity_token_set_sha256": _digest(sorted_tokens),
        },
        identity_tokens,
    )


def audit_stanford_member_identity_a16(
    primary_archive: str | Path, reference_41_archive: str | Path
) -> dict[str, object]:
    """Compare anonymous member identities without opening member payloads."""
    primary, primary_tokens = _inventory(Path(primary_archive))
    reference, reference_tokens = _inventory(Path(reference_41_archive))
    overlap = primary_tokens & reference_tokens
    reference_subset = reference_tokens <= primary_tokens
    representation_gate = (
        primary["file_count"] == 181
        and primary["pkl_file_count"] == 181
        and primary["unique_identity_token_count"] == 181
        and reference["file_count"] == 41
        and reference["pkl_file_count"] == 41
        and reference["unique_identity_token_count"] == 41
        and reference_subset
    )
    return {
        "computation_status": "completed",
        "primary_181_wrapper": primary,
        "reference_41_wrapper": reference,
        "anonymous_identity_overlap_count": len(overlap),
        "all_41_reference_tokens_present_in_181": reference_subset,
        "primary_tokens_not_in_reference_count": len(primary_tokens - reference_tokens),
        "first_party_activity_cell_count": 186,
        "processed_wrapper_advertised_cell_count": 181,
        "aggregate_first_party_minus_processed_count": 5,
        "representation_metadata_gate_status": (
            "supports_advertised_181_member_representation"
            if representation_gate
            else "failed_advertised_181_member_representation_gate"
        ),
        "selection_and_censoring_boundary_status": (
            "unresolved_five_first_party_cells_not_represented"
        ),
        "member_names_decoded_in_restricted_process": True,
        "individual_member_names_or_identity_tokens_exported": False,
        "member_payloads_decompressed_or_read": False,
        "pickletools_or_opcode_stream_inspected": False,
        "numeric_or_outcome_values_seen": False,
        "aggregate_L80_support_seen": False,
        "scientific_support_status": "not_evaluated",
        "measurement_comparability_status": "not_evaluated",
        "development_family_count_increment": 0,
        "training_authorized": False,
    }
