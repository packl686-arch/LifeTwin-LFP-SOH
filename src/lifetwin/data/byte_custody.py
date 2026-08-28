"""Streaming byte-custody helpers that do not inspect archive members."""

from __future__ import annotations

import hashlib
import os
from pathlib import Path
from typing import BinaryIO, Callable


class ByteCustodyError(ValueError):
    """Raised when downloaded bytes do not match the frozen identity."""


def stream_response_to_new_partial(
    response: BinaryIO,
    partial: Path,
    *,
    chunk_size: int = 8 * 1024 * 1024,
    progress: Callable[[int], None] | None = None,
) -> dict[str, object]:
    """Write a response once while computing byte identity and leading magic."""
    if partial.exists():
        raise FileExistsError(f"partial target already exists: {partial}")
    md5 = hashlib.md5(usedforsecurity=False)
    sha256 = hashlib.sha256()
    byte_count = 0
    leading = bytearray()
    with partial.open("xb") as target:
        while True:
            block = response.read(chunk_size)
            if not block:
                break
            target.write(block)
            md5.update(block)
            sha256.update(block)
            if len(leading) < 4:
                leading.extend(block[: 4 - len(leading)])
            byte_count += len(block)
            if progress is not None:
                progress(byte_count)
        target.flush()
        os.fsync(target.fileno())
    return {
        "size_bytes": byte_count,
        "md5": md5.hexdigest(),
        "sha256": sha256.hexdigest(),
        "leading_magic_hex": bytes(leading).hex(),
    }


def validate_byte_identity(
    actual: dict[str, object],
    *,
    expected_size: int,
    expected_md5: str,
    expected_magic_hex: str = "504b0304",
) -> None:
    """Fail closed unless all frozen transport-identity fields match."""
    if actual.get("size_bytes") != expected_size:
        raise ByteCustodyError("downloaded byte size differs from frozen identity")
    if actual.get("md5") != expected_md5:
        raise ByteCustodyError("downloaded MD5 differs from frozen identity")
    if actual.get("leading_magic_hex") != expected_magic_hex:
        raise ByteCustodyError("downloaded leading ZIP magic differs from frozen identity")
