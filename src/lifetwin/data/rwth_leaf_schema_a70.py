"""Outcome-free leaf-file inventory across RWTH session ZIP archives."""

from __future__ import annotations

import hashlib
import io
from pathlib import Path, PurePosixPath
import struct
from typing import Any, BinaryIO
import zipfile

from lifetwin.data.rwth_member_schema_a68 import MAX_TEXT_HEADER_BYTES, TEXT_SUFFIXES


LOCAL_HEADER = struct.Struct("<IHHHHHIIIHH")
LOCAL_HEADER_SIGNATURE = 0x04034B50
MAX_DEFLATED_SESSION_BYTES = 8 * 1024 * 1024


class A70ContractError(ValueError):
    """Raised when a session or leaf violates the frozen A70 contract."""


class FileWindow(io.RawIOBase):
    """Seekable read-only window over one absolute file segment."""

    def __init__(self, path: Path, *, offset: int, size: int) -> None:
        super().__init__()
        if offset < 0 or size < 0:
            raise A70ContractError("file window is invalid")
        self._stream = path.open("rb")
        self.offset = offset
        self.size = size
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
            target = self.size + offset
        else:
            raise ValueError("unsupported whence")
        if target < 0:
            raise ValueError("negative seek position")
        self._position = min(target, self.size)
        return self._position

    def read(self, size: int = -1) -> bytes:
        remaining = self.size - self._position
        if size is None or size < 0:
            size = remaining
        else:
            size = min(size, remaining)
        if size <= 0:
            return b""
        self._stream.seek(self.offset + self._position)
        payload = self._stream.read(size)
        self._position += len(payload)
        return payload

    def close(self) -> None:
        if not self.closed:
            self._stream.close()
        super().close()


def _safe_name(name: str, *, level: str) -> PurePosixPath:
    normalized = name.replace("\\", "/")
    path = PurePosixPath(normalized)
    if not normalized or path.is_absolute() or ".." in path.parts:
        raise A70ContractError(f"unsafe or empty {level} member name")
    return path


def _data_offset(
    path: Path,
    *,
    archive_offset: int,
    info: zipfile.ZipInfo,
) -> int:
    absolute_header = archive_offset + info.header_offset
    with path.open("rb") as stream:
        stream.seek(absolute_header)
        raw = stream.read(LOCAL_HEADER.size)
    if len(raw) != LOCAL_HEADER.size:
        raise A70ContractError("local ZIP header is truncated")
    fields = LOCAL_HEADER.unpack(raw)
    signature, flags, method = fields[0], fields[2], fields[3]
    filename_length, extra_length = fields[-2], fields[-1]
    if signature != LOCAL_HEADER_SIGNATURE:
        raise A70ContractError("local ZIP header signature drift")
    if flags & 0x1 or method != info.compress_type:
        raise A70ContractError("local ZIP header method or encryption drift")
    return absolute_header + LOCAL_HEADER.size + filename_length + extra_length


def _outer_nested_view(
    outer_path: Path,
    *,
    nested_member_name: str,
) -> FileWindow:
    with zipfile.ZipFile(outer_path) as outer:
        try:
            info = outer.getinfo(nested_member_name)
        except KeyError as error:
            raise A70ContractError("frozen outer nested member is missing") from error
        if (
            info.is_dir()
            or info.compress_type != zipfile.ZIP_STORED
            or info.file_size != info.compress_size
            or info.flag_bits & 0x1
        ):
            raise A70ContractError("outer nested member is not unencrypted ZIP_STORED")
    offset = _data_offset(outer_path, archive_offset=0, info=info)
    return FileWindow(outer_path, offset=offset, size=info.file_size)


def _decode_header(raw: bytes) -> tuple[str, str]:
    for encoding in ("utf-8-sig", "utf-8", "latin-1"):
        try:
            return raw.decode(encoding).rstrip("\r\n"), encoding
        except UnicodeDecodeError:
            continue
    raise A70ContractError("leaf text header encoding is not decodable")


def _leaf_records(session: zipfile.ZipFile, *, session_name: str) -> list[dict[str, Any]]:
    records: list[dict[str, Any]] = []
    infos = session.infolist()
    if not infos:
        raise A70ContractError("nonempty session ZIP has no members")
    seen: set[str] = set()
    for info in infos:
        safe = _safe_name(info.filename, level="leaf")
        name = safe.as_posix()
        if name in seen:
            raise A70ContractError("duplicate leaf member name within session")
        seen.add(name)
        suffix = safe.suffix.lower()
        row: dict[str, Any] = {
            "session_member_name": session_name,
            "session_member_name_sha256": hashlib.sha256(
                session_name.encode("utf-8")
            ).hexdigest(),
            "leaf_member_name": name,
            "leaf_member_name_sha256": hashlib.sha256(name.encode("utf-8")).hexdigest(),
            "leaf_basename": safe.name,
            "leaf_suffix": suffix,
            "is_directory": info.is_dir(),
            "uncompressed_size_bytes": info.file_size,
            "compressed_size_bytes": info.compress_size,
            "compression_method": info.compress_type,
            "crc32_hex_from_central_directory": f"{info.CRC:08x}",
            "payload_bytes_exposed_to_inventory": 0,
            "text_header": None,
            "text_header_encoding": None,
            "magic_hex": None,
        }
        if not info.is_dir():
            with session.open(info, "r") as stream:
                if suffix in TEXT_SUFFIXES:
                    raw = stream.readline(MAX_TEXT_HEADER_BYTES + 1)
                    if len(raw) > MAX_TEXT_HEADER_BYTES or not raw.endswith((b"\n", b"\r")):
                        raise A70ContractError("leaf text file lacks a bounded header line")
                    header, encoding = _decode_header(raw)
                    if not header:
                        raise A70ContractError("leaf text header is empty")
                    row["payload_bytes_exposed_to_inventory"] = len(raw)
                    row["text_header"] = header
                    row["text_header_encoding"] = encoding
                else:
                    raw = stream.read(16)
                    row["payload_bytes_exposed_to_inventory"] = len(raw)
                    row["magic_hex"] = raw.hex()
        records.append(row)
    return records


def _session_stream(
    outer_path: Path,
    *,
    middle_archive_offset: int,
    middle: zipfile.ZipFile,
    info: zipfile.ZipInfo,
) -> tuple[BinaryIO, str]:
    if info.compress_type == zipfile.ZIP_STORED:
        offset = _data_offset(
            outer_path,
            archive_offset=middle_archive_offset,
            info=info,
        )
        return FileWindow(outer_path, offset=offset, size=info.file_size), "direct_stored_window"
    if info.compress_type != zipfile.ZIP_DEFLATED:
        raise A70ContractError("unsupported middle-session compression method")
    if info.file_size > MAX_DEFLATED_SESSION_BYTES:
        raise A70ContractError("deflated session exceeds frozen materialization bound")
    with middle.open(info, "r") as stream:
        payload = stream.read(MAX_DEFLATED_SESSION_BYTES + 1)
    if len(payload) != info.file_size or len(payload) > MAX_DEFLATED_SESSION_BYTES:
        raise A70ContractError("deflated session size contract drift")
    return io.BytesIO(payload), "bounded_deflated_materialization"


def inventory_rwth_session_archives(
    outer_path: Path,
    *,
    nested_member_name: str,
) -> dict[str, Any]:
    """Inventory all session ZIP leaf names and bounded headers/magic only."""

    middle_view = _outer_nested_view(outer_path, nested_member_name=nested_member_name)
    session_records: list[dict[str, Any]] = []
    leaf_records: list[dict[str, Any]] = []
    try:
        with zipfile.ZipFile(middle_view) as middle:
            infos = middle.infolist()
            seen_sessions: set[str] = set()
            for info in infos:
                safe = _safe_name(info.filename, level="session")
                session_name = safe.as_posix()
                if session_name in seen_sessions:
                    raise A70ContractError("duplicate session member name")
                seen_sessions.add(session_name)
                if info.is_dir():
                    continue
                if safe.suffix.lower() != ".zip":
                    raise A70ContractError("middle archive contains a non-ZIP session file")
                base_record = {
                    "session_member_name": session_name,
                    "session_member_name_sha256": hashlib.sha256(
                        session_name.encode("utf-8")
                    ).hexdigest(),
                    "session_uncompressed_size_bytes": info.file_size,
                    "session_compressed_size_bytes": info.compress_size,
                    "middle_compression_method": info.compress_type,
                    "leaf_member_count": 0,
                    "access_mode": None,
                    "status": None,
                }
                if info.file_size == 0:
                    base_record["status"] = "known_empty_session_archive"
                    session_records.append(base_record)
                    continue
                session_stream, access_mode = _session_stream(
                    outer_path,
                    middle_archive_offset=middle_view.offset,
                    middle=middle,
                    info=info,
                )
                try:
                    with zipfile.ZipFile(session_stream) as session:
                        rows = _leaf_records(session, session_name=session_name)
                except zipfile.BadZipFile as error:
                    raise A70ContractError("nonempty session is not a valid ZIP") from error
                finally:
                    session_stream.close()
                base_record["leaf_member_count"] = len(rows)
                base_record["access_mode"] = access_mode
                base_record["status"] = "completed_header_or_magic_only"
                session_records.append(base_record)
                leaf_records.extend(rows)
    finally:
        middle_view.close()
    return {
        "session_archive_count": len(session_records),
        "completed_session_archive_count": sum(
            row["status"] == "completed_header_or_magic_only" for row in session_records
        ),
        "empty_session_archive_count": sum(
            row["status"] == "known_empty_session_archive" for row in session_records
        ),
        "session_records": session_records,
        "leaf_member_count": len(leaf_records),
        "leaf_records": leaf_records,
        "numeric_rows_read": False,
        "capacity_values_read": False,
        "endpoint_or_lifetime_values_read": False,
        "qualification_counts_computed": False,
        "prediction_commitment_created": False,
        "full_leaf_CRC_verified": False,
    }


__all__ = ["A70ContractError", "inventory_rwth_session_archives"]
