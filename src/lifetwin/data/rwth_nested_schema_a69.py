"""Outcome-free inventory of the stored nested RWTH ZIP archive."""

from __future__ import annotations

import hashlib
import io
from pathlib import Path, PurePosixPath
import struct
from typing import Any
import zipfile

from lifetwin.data.rwth_member_schema_a68 import MAX_TEXT_HEADER_BYTES, TEXT_SUFFIXES


LOCAL_FILE_HEADER = struct.Struct("<IHHHHHIIIHH")
LOCAL_FILE_HEADER_SIGNATURE = 0x04034B50


class A69ContractError(ValueError):
    """Raised when nested archive access exceeds the frozen contract."""


class StoredZipMemberView(io.RawIOBase):
    """Seekable read-only window over a ZIP_STORED member without extraction."""

    def __init__(self, archive_path: Path, *, offset: int, size: int) -> None:
        super().__init__()
        if offset < 0 or size < 0:
            raise A69ContractError("stored member window is invalid")
        self._stream = archive_path.open("rb")
        self._offset = offset
        self._size = size
        self._position = 0

    def readable(self) -> bool:
        return True

    def seekable(self) -> bool:
        return True

    def tell(self) -> int:
        return self._position

    def seek(self, offset: int, whence: int = io.SEEK_SET) -> int:
        if whence == io.SEEK_SET:
            target = offset
        elif whence == io.SEEK_CUR:
            target = self._position + offset
        elif whence == io.SEEK_END:
            target = self._size + offset
        else:
            raise ValueError("unsupported whence")
        if target < 0:
            raise ValueError("negative seek position")
        self._position = min(target, self._size)
        return self._position

    def read(self, size: int = -1) -> bytes:
        remaining = self._size - self._position
        if size is None or size < 0:
            size = remaining
        else:
            size = min(size, remaining)
        if size <= 0:
            return b""
        self._stream.seek(self._offset + self._position)
        payload = self._stream.read(size)
        self._position += len(payload)
        return payload

    def close(self) -> None:
        if not self.closed:
            self._stream.close()
        super().close()


def _safe_name(name: str) -> PurePosixPath:
    normalized = name.replace("\\", "/")
    path = PurePosixPath(normalized)
    if not normalized or path.is_absolute() or ".." in path.parts:
        raise A69ContractError("unsafe or empty nested member name")
    return path


def _stored_member_view(
    outer_archive_path: Path,
    *,
    member_name: str,
) -> tuple[StoredZipMemberView, zipfile.ZipInfo]:
    with zipfile.ZipFile(outer_archive_path) as outer:
        try:
            info = outer.getinfo(member_name)
        except KeyError as error:
            raise A69ContractError("frozen nested member is missing") from error
        if info.is_dir() or info.compress_type != zipfile.ZIP_STORED:
            raise A69ContractError("nested member must be a regular ZIP_STORED file")
        if info.file_size != info.compress_size or info.flag_bits & 0x1:
            raise A69ContractError("nested member size or encryption contract drift")
        header_offset = info.header_offset
    with outer_archive_path.open("rb") as stream:
        stream.seek(header_offset)
        raw = stream.read(LOCAL_FILE_HEADER.size)
        if len(raw) != LOCAL_FILE_HEADER.size:
            raise A69ContractError("outer local header is truncated")
        fields = LOCAL_FILE_HEADER.unpack(raw)
        signature, flag_bits, method = fields[0], fields[2], fields[3]
        filename_length, extra_length = fields[-2], fields[-1]
        if signature != LOCAL_FILE_HEADER_SIGNATURE:
            raise A69ContractError("outer local header signature drift")
        if method != zipfile.ZIP_STORED or flag_bits & 0x1:
            raise A69ContractError("outer local header method or encryption drift")
        data_offset = header_offset + LOCAL_FILE_HEADER.size + filename_length + extra_length
    return (
        StoredZipMemberView(
            outer_archive_path,
            offset=data_offset,
            size=info.file_size,
        ),
        info,
    )


def _decode_header(raw: bytes) -> tuple[str, str]:
    for encoding in ("utf-8-sig", "utf-8", "latin-1"):
        try:
            return raw.decode(encoding).rstrip("\r\n"), encoding
        except UnicodeDecodeError:
            continue
    raise A69ContractError("nested text header encoding is not decodable")


def inventory_nested_rwth_archive(
    outer_archive_path: Path,
    *,
    nested_member_name: str,
) -> dict[str, Any]:
    """List the inner ZIP and probe only one header line or 16 magic bytes."""

    view, outer_info = _stored_member_view(
        outer_archive_path,
        member_name=nested_member_name,
    )
    records: list[dict[str, Any]] = []
    try:
        with zipfile.ZipFile(view) as nested:
            infos = nested.infolist()
            if not infos:
                raise A69ContractError("nested RWTH archive contains no members")
            seen_names: set[str] = set()
            for info in infos:
                safe = _safe_name(info.filename)
                normalized = safe.as_posix()
                if normalized in seen_names:
                    raise A69ContractError("duplicate nested RWTH member name")
                seen_names.add(normalized)
                suffix = safe.suffix.lower()
                record: dict[str, Any] = {
                    "member_name": normalized,
                    "member_name_sha256": hashlib.sha256(
                        normalized.encode("utf-8")
                    ).hexdigest(),
                    "basename": safe.name,
                    "suffix": suffix,
                    "is_directory": info.is_dir(),
                    "uncompressed_size_bytes": info.file_size,
                    "compressed_size_bytes": info.compress_size,
                    "compression_method": info.compress_type,
                    "crc32_hex_from_central_directory": f"{info.CRC:08x}",
                    "header_offset_within_nested_archive": info.header_offset,
                    "flag_bits": info.flag_bits,
                    "payload_bytes_exposed_to_inventory": 0,
                    "text_header": None,
                    "text_header_encoding": None,
                    "magic_hex": None,
                }
                if not info.is_dir():
                    with nested.open(info, "r") as stream:
                        if suffix in TEXT_SUFFIXES:
                            raw = stream.readline(MAX_TEXT_HEADER_BYTES + 1)
                            if len(raw) > MAX_TEXT_HEADER_BYTES or not raw.endswith(
                                (b"\n", b"\r")
                            ):
                                raise A69ContractError(
                                    "nested text member lacks a bounded header line"
                                )
                            header, encoding = _decode_header(raw)
                            if not header:
                                raise A69ContractError("nested text member header is empty")
                            record["payload_bytes_exposed_to_inventory"] = len(raw)
                            record["text_header"] = header
                            record["text_header_encoding"] = encoding
                        else:
                            raw = stream.read(16)
                            record["payload_bytes_exposed_to_inventory"] = len(raw)
                            record["magic_hex"] = raw.hex()
                records.append(record)
    finally:
        view.close()
    return {
        "outer_nested_member_name": nested_member_name,
        "outer_nested_member_size_bytes": outer_info.file_size,
        "nested_member_count": len(records),
        "nested_file_count": sum(not row["is_directory"] for row in records),
        "nested_directory_count": sum(row["is_directory"] for row in records),
        "nested_members": records,
        "numeric_rows_read": False,
        "capacity_values_read": False,
        "endpoint_or_lifetime_values_read": False,
        "qualification_counts_computed": False,
        "prediction_commitment_created": False,
        "full_nested_member_CRC_verified": False,
        "inventory_scope": (
            "nested central-directory identity plus one bounded text header line "
            "or 16 magic bytes per inner file"
        ),
    }


__all__ = ["A69ContractError", "StoredZipMemberView", "inventory_nested_rwth_archive"]
