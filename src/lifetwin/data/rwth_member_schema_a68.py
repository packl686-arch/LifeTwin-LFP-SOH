"""Outcome-free RWTH member, container, and header inventory after model lock."""

from __future__ import annotations

import hashlib
from pathlib import Path, PurePosixPath
from typing import Any
import zipfile


MAX_TEXT_HEADER_BYTES = 65536
TEXT_SUFFIXES = {".csv", ".txt", ".tsv"}


class A68ContractError(ValueError):
    """Raised when the frozen outcome-free inventory contract is violated."""


def _safe_name(name: str) -> PurePosixPath:
    normalized = name.replace("\\", "/")
    path = PurePosixPath(normalized)
    if not normalized or path.is_absolute() or ".." in path.parts:
        raise A68ContractError("unsafe or empty RWTH member name")
    return path


def _decode_header(raw: bytes) -> tuple[str, str]:
    for encoding in ("utf-8-sig", "utf-8", "latin-1"):
        try:
            return raw.decode(encoding).rstrip("\r\n"), encoding
        except UnicodeDecodeError:
            continue
    raise A68ContractError("text header encoding is not decodable")


def inventory_rwth_archive(path: Path) -> dict[str, Any]:
    """List members and read at most one text header line or 16 magic bytes."""

    records = []
    with zipfile.ZipFile(path) as archive:
        infos = archive.infolist()
        if not infos:
            raise A68ContractError("RWTH archive contains no members")
        seen_names: set[str] = set()
        for info in infos:
            safe = _safe_name(info.filename)
            normalized = safe.as_posix()
            if normalized in seen_names:
                raise A68ContractError("duplicate RWTH member name")
            seen_names.add(normalized)
            suffix = safe.suffix.lower()
            record: dict[str, Any] = {
                "member_name": normalized,
                "member_name_sha256": hashlib.sha256(normalized.encode("utf-8")).hexdigest(),
                "basename": safe.name,
                "suffix": suffix,
                "is_directory": info.is_dir(),
                "uncompressed_size_bytes": info.file_size,
                "compressed_size_bytes": info.compress_size,
                "compression_method": info.compress_type,
                "crc32_hex_from_central_directory": f"{info.CRC:08x}",
                "header_offset": info.header_offset,
                "flag_bits": info.flag_bits,
                "payload_bytes_exposed_to_inventory": 0,
                "text_header": None,
                "text_header_encoding": None,
                "magic_hex": None,
            }
            if not info.is_dir():
                with archive.open(info, "r") as stream:
                    if suffix in TEXT_SUFFIXES:
                        raw = stream.readline(MAX_TEXT_HEADER_BYTES + 1)
                        if len(raw) > MAX_TEXT_HEADER_BYTES or not raw.endswith((b"\n", b"\r")):
                            raise A68ContractError("text member lacks a bounded first header line")
                        header, encoding = _decode_header(raw)
                        if not header:
                            raise A68ContractError("text member header is empty")
                        record["payload_bytes_exposed_to_inventory"] = len(raw)
                        record["text_header"] = header
                        record["text_header_encoding"] = encoding
                    else:
                        raw = stream.read(16)
                        record["payload_bytes_exposed_to_inventory"] = len(raw)
                        record["magic_hex"] = raw.hex()
            records.append(record)
    return {
        "member_count": len(records),
        "file_count": sum(not record["is_directory"] for record in records),
        "directory_count": sum(record["is_directory"] for record in records),
        "members": records,
        "total_uncompressed_size_bytes": sum(
            record["uncompressed_size_bytes"] for record in records
        ),
        "total_compressed_size_bytes": sum(record["compressed_size_bytes"] for record in records),
        "numeric_rows_read": False,
        "capacity_values_read": False,
        "endpoint_or_lifetime_values_read": False,
        "qualification_counts_computed": False,
        "full_member_CRC_verified": False,
        "inventory_scope": "central-directory member identity plus one bounded text header line or 16 magic bytes per file",
    }


__all__ = ["A68ContractError", "inventory_rwth_archive"]
