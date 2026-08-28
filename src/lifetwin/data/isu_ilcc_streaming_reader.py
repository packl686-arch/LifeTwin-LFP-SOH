from __future__ import annotations

from dataclasses import dataclass
import io
import json
import re
from typing import BinaryIO, Iterable, Iterator

import ijson


_WHITESPACE = frozenset(b" \t\r\n")
_OUTSIDE_COMPOUND_TOKEN = re.compile(rb'["{}\[\]]')
_INSIDE_STRING_TOKEN = re.compile(rb'["\\]')
_SCALAR_DELIMITER = re.compile(rb"[,}]")


class ISUILLCStreamingReaderError(ValueError):
    """Raised when bounded streaming projection cannot validate a member."""


@dataclass
class ISUILLCStreamingReadStats:
    raw_source_bytes_read: int = 0
    decoded_inner_bytes: int = 0
    peak_raw_outer_buffer_bytes: int = 0
    peak_decoded_chunk_bytes: int = 0
    peak_inner_cursor_buffer_bytes: int = 0
    projected_bytes: int = 0
    top_level_field_count: int = 0
    selected_field_count: int = 0
    observed_top_level_keys: tuple[str, ...] = ()
    source_drained_to_eof: bool = False


def _decode_outer_fragment(fragment: bytes) -> bytes:
    try:
        value = json.loads(b'"' + fragment + b'"')
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise ISUILLCStreamingReaderError(
            "outer JSON string fragment is not independently decodable"
        ) from exc
    if not isinstance(value, str):
        raise ISUILLCStreamingReaderError("outer fragment did not decode to text")
    try:
        return value.encode("utf-8")
    except UnicodeEncodeError as exc:
        raise ISUILLCStreamingReaderError(
            "outer fragment ended inside a Unicode surrogate pair"
        ) from exc


def _safe_fragment(data: bytearray, target: int) -> tuple[int, bytes]:
    lower_bound = max(1, target - 32)
    for cut in range(target, lower_bound - 1, -1):
        try:
            return cut, _decode_outer_fragment(bytes(data[:cut]))
        except ISUILLCStreamingReaderError:
            continue
    raise ISUILLCStreamingReaderError(
        "could not find a bounded JSON-string escape boundary"
    )


def iter_decoded_outer_json_string(
    source: BinaryIO,
    *,
    stats: ISUILLCStreamingReadStats,
    raw_chunk_size: int = 8 * 1024 * 1024,
) -> Iterator[bytes]:
    """Decode a double-encoded JSON string in bounded C-backed fragments."""

    if raw_chunk_size < 64:
        raise ISUILLCStreamingReaderError("raw_chunk_size must be at least 64 bytes")
    raw_buffer = bytearray()
    started = False
    source_eof = False
    tail_reserve = 64

    while True:
        if not source_eof:
            block = source.read(raw_chunk_size)
            if not isinstance(block, bytes):
                raise ISUILLCStreamingReaderError("member stream must return bytes")
            if block:
                stats.raw_source_bytes_read += len(block)
                raw_buffer.extend(block)
                stats.peak_raw_outer_buffer_bytes = max(
                    stats.peak_raw_outer_buffer_bytes, len(raw_buffer)
                )
            else:
                source_eof = True

        if not started:
            if raw_buffer.startswith(b"\xef\xbb\xbf"):
                del raw_buffer[:3]
            while raw_buffer and raw_buffer[0] in _WHITESPACE:
                del raw_buffer[0]
            if not raw_buffer:
                if source_eof:
                    raise ISUILLCStreamingReaderError("empty outer JSON member")
                continue
            if raw_buffer[0] != ord('"'):
                raise ISUILLCStreamingReaderError(
                    "outer JSON member must be one encoded string"
                )
            del raw_buffer[0]
            started = True

        if source_eof:
            end = len(raw_buffer)
            while end and raw_buffer[end - 1] in _WHITESPACE:
                end -= 1
            if not end or raw_buffer[end - 1] != ord('"'):
                raise ISUILLCStreamingReaderError(
                    "outer JSON string has no closing quote"
                )
            backslash_count = 0
            cursor = end - 2
            while cursor >= 0 and raw_buffer[cursor] == ord("\\"):
                backslash_count += 1
                cursor -= 1
            if backslash_count % 2:
                raise ISUILLCStreamingReaderError(
                    "outer JSON closing quote is escaped"
                )
            content = bytes(raw_buffer[: end - 1])
            trailing = raw_buffer[end:]
            if any(byte not in _WHITESPACE for byte in trailing):
                raise ISUILLCStreamingReaderError(
                    "non-whitespace follows outer JSON string"
                )
            if content:
                decoded = _decode_outer_fragment(content)
                stats.decoded_inner_bytes += len(decoded)
                stats.peak_decoded_chunk_bytes = max(
                    stats.peak_decoded_chunk_bytes, len(decoded)
                )
                yield decoded
            stats.source_drained_to_eof = True
            return

        if len(raw_buffer) <= raw_chunk_size + tail_reserve:
            continue
        target = len(raw_buffer) - tail_reserve
        cut, decoded = _safe_fragment(raw_buffer, target)
        del raw_buffer[:cut]
        stats.decoded_inner_bytes += len(decoded)
        stats.peak_decoded_chunk_bytes = max(
            stats.peak_decoded_chunk_bytes, len(decoded)
        )
        if decoded:
            yield decoded


class _ChunkCursor:
    def __init__(
        self,
        chunks: Iterable[bytes],
        *,
        stats: ISUILLCStreamingReadStats,
        max_projected_bytes: int,
    ) -> None:
        self._chunks = iter(chunks)
        self._buffer = bytearray()
        self._offset = 0
        self._eof = False
        self._stats = stats
        self._max_projected_bytes = max_projected_bytes

    def _compact(self) -> None:
        if self._offset:
            del self._buffer[: self._offset]
            self._offset = 0

    def _read_more(self) -> bool:
        if self._eof:
            return False
        self._compact()
        try:
            chunk = next(self._chunks)
        except StopIteration:
            self._eof = True
            return False
        if not isinstance(chunk, bytes) or not chunk:
            raise ISUILLCStreamingReaderError(
                "decoded inner stream yielded a non-byte or empty chunk"
            )
        self._buffer.extend(chunk)
        self._stats.peak_inner_cursor_buffer_bytes = max(
            self._stats.peak_inner_cursor_buffer_bytes, len(self._buffer)
        )
        return True

    def available(self) -> bytes:
        while self._offset >= len(self._buffer) and self._read_more():
            pass
        return bytes(self._buffer[self._offset :])

    def consume(self, count: int, sink: bytearray | None = None) -> None:
        if count < 0 or self._offset + count > len(self._buffer):
            raise ISUILLCStreamingReaderError("inner cursor over-consumption")
        if sink is not None and count:
            if self._stats.projected_bytes + count > self._max_projected_bytes:
                raise ISUILLCStreamingReaderError(
                    "selected JSON projection exceeds the frozen byte limit"
                )
            sink.extend(self._buffer[self._offset : self._offset + count])
            self._stats.projected_bytes += count
        self._offset += count

    def peek(self) -> int | None:
        data = self.available()
        return data[0] if data else None

    def skip_whitespace(self) -> None:
        while True:
            data = self.available()
            if not data:
                return
            count = 0
            while count < len(data) and data[count] in _WHITESPACE:
                count += 1
            self.consume(count)
            if count < len(data):
                return

    def read_exact_byte(self, expected: int) -> None:
        value = self.peek()
        if value != expected:
            raise ISUILLCStreamingReaderError(
                f"expected inner JSON byte {chr(expected)!r}"
            )
        self.consume(1)

    def read_string(self, sink: bytearray | None = None) -> bytes:
        if self.peek() != ord('"'):
            raise ISUILLCStreamingReaderError("expected inner JSON string")
        local = bytearray()
        target = local if sink is None else sink
        self.consume(1, target)
        escaped = False
        while True:
            data = self.available()
            if not data:
                raise ISUILLCStreamingReaderError("unterminated inner JSON string")
            index = 0
            while index < len(data):
                byte = data[index]
                index += 1
                if escaped:
                    escaped = False
                    continue
                if byte == ord("\\"):
                    escaped = True
                elif byte == ord('"'):
                    self.consume(index, target)
                    return bytes(local) if sink is None else b""
                elif byte < 0x20:
                    raise ISUILLCStreamingReaderError(
                        "unescaped control character in inner JSON string"
                    )
            self.consume(index, target)

    def read_compound(self, sink: bytearray | None = None) -> None:
        opening = self.peek()
        if opening not in {ord("{"), ord("[")}:
            raise ISUILLCStreamingReaderError("expected compound JSON value")
        stack = [ord("}") if opening == ord("{") else ord("]")]
        self.consume(1, sink)
        in_string = False
        escape_next = False

        while stack:
            data = self.available()
            if not data:
                raise ISUILLCStreamingReaderError("unterminated compound JSON value")
            index = 0
            while index < len(data):
                if in_string:
                    if escape_next:
                        index += 1
                        escape_next = False
                        continue
                    match = _INSIDE_STRING_TOKEN.search(data, index)
                    if match is None:
                        index = len(data)
                        continue
                    index = match.end()
                    if match.group() == b"\\":
                        escape_next = True
                    else:
                        in_string = False
                    continue

                match = _OUTSIDE_COMPOUND_TOKEN.search(data, index)
                if match is None:
                    index = len(data)
                    continue
                token = match.group()[0]
                index = match.end()
                if token == ord('"'):
                    in_string = True
                elif token == ord("{"):
                    stack.append(ord("}"))
                elif token == ord("["):
                    stack.append(ord("]"))
                elif token in {ord("}"), ord("]")}:
                    if token != stack[-1]:
                        raise ISUILLCStreamingReaderError(
                            "mismatched compound JSON delimiter"
                        )
                    stack.pop()
                    if not stack:
                        self.consume(index, sink)
                        return
            self.consume(index, sink)

    def read_scalar(self, sink: bytearray | None = None) -> None:
        consumed = 0
        while True:
            data = self.available()
            if not data:
                if consumed == 0:
                    raise ISUILLCStreamingReaderError("missing scalar JSON value")
                return
            match = _SCALAR_DELIMITER.search(data)
            if match is None:
                consumed += len(data)
                self.consume(len(data), sink)
                continue
            if match.start() == 0 and consumed == 0:
                raise ISUILLCStreamingReaderError("missing scalar JSON value")
            consumed += match.start()
            self.consume(match.start(), sink)
            return

    def assert_only_whitespace_to_eof(self) -> None:
        self.skip_whitespace()
        if self.peek() is not None:
            raise ISUILLCStreamingReaderError(
                "non-whitespace follows inner top-level object"
            )


def _read_top_level_projection(
    chunks: Iterable[bytes],
    *,
    selected_keys: frozenset[str],
    required_keys: frozenset[str],
    stats: ISUILLCStreamingReadStats,
    max_projected_bytes: int,
) -> bytes:
    cursor = _ChunkCursor(
        chunks,
        stats=stats,
        max_projected_bytes=max_projected_bytes,
    )
    cursor.skip_whitespace()
    cursor.read_exact_byte(ord("{"))
    projected_entries: list[bytes] = []
    observed_keys: set[str] = set()

    while True:
        cursor.skip_whitespace()
        if cursor.peek() == ord("}"):
            cursor.consume(1)
            break
        key_raw = cursor.read_string()
        try:
            key = json.loads(key_raw)
        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
            raise ISUILLCStreamingReaderError("invalid top-level JSON key") from exc
        if not isinstance(key, str):
            raise ISUILLCStreamingReaderError("top-level JSON key is not text")
        if key in observed_keys:
            raise ISUILLCStreamingReaderError("duplicate top-level JSON key")
        observed_keys.add(key)
        stats.top_level_field_count += 1

        cursor.skip_whitespace()
        cursor.read_exact_byte(ord(":"))
        cursor.skip_whitespace()
        selected = key in selected_keys
        value_raw = bytearray() if selected else None
        first = cursor.peek()
        if first == ord('"'):
            cursor.read_string(value_raw)
        elif first in {ord("{"), ord("[")}:
            cursor.read_compound(value_raw)
        else:
            cursor.read_scalar(value_raw)

        if selected and value_raw is not None:
            key_encoded = json.dumps(
                key, ensure_ascii=False, separators=(",", ":")
            ).encode("utf-8")
            entry = key_encoded + b":" + bytes(value_raw).strip()
            if stats.projected_bytes + len(key_encoded) + 1 > max_projected_bytes:
                raise ISUILLCStreamingReaderError(
                    "selected JSON projection exceeds the frozen byte limit"
                )
            stats.projected_bytes += len(key_encoded) + 1
            projected_entries.append(entry)
            stats.selected_field_count += 1

        cursor.skip_whitespace()
        delimiter = cursor.peek()
        if delimiter == ord(","):
            cursor.consume(1)
            continue
        if delimiter == ord("}"):
            cursor.consume(1)
            break
        raise ISUILLCStreamingReaderError("invalid top-level JSON delimiter")

    cursor.assert_only_whitespace_to_eof()
    stats.observed_top_level_keys = tuple(sorted(observed_keys))
    missing = sorted(required_keys - observed_keys)
    if missing:
        raise ISUILLCStreamingReaderError(
            f"required top-level fields are missing: {missing}"
        )
    projection = b"{" + b",".join(projected_entries) + b"}"
    if len(projection) > max_projected_bytes:
        raise ISUILLCStreamingReaderError(
            "selected JSON projection exceeds the frozen byte limit"
        )
    return projection


def project_double_encoded_json_fields(
    source: BinaryIO,
    *,
    selected_keys: Iterable[str],
    required_keys: Iterable[str] | None = None,
    raw_chunk_size: int = 8 * 1024 * 1024,
    max_projected_bytes: int = 64 * 1024 * 1024,
) -> tuple[dict[str, object], ISUILLCStreamingReadStats]:
    """Project selected top-level values while draining and validating the member."""

    keys = frozenset(selected_keys)
    if not keys or any(not isinstance(key, str) or not key for key in keys):
        raise ISUILLCStreamingReaderError("selected_keys must contain nonempty strings")
    required = keys if required_keys is None else frozenset(required_keys)
    if not required or any(
        not isinstance(key, str) or not key for key in required
    ):
        raise ISUILLCStreamingReaderError("required_keys must contain nonempty strings")
    if not keys <= required:
        raise ISUILLCStreamingReaderError(
            "every selected key must also be a required key"
        )
    if max_projected_bytes <= 0:
        raise ISUILLCStreamingReaderError("max_projected_bytes must be positive")
    stats = ISUILLCStreamingReadStats()
    chunks = iter_decoded_outer_json_string(
        source,
        stats=stats,
        raw_chunk_size=raw_chunk_size,
    )
    projection = _read_top_level_projection(
        chunks,
        selected_keys=keys,
        required_keys=required,
        stats=stats,
        max_projected_bytes=max_projected_bytes,
    )
    result: dict[str, object] = {}
    try:
        for key, value in ijson.kvitems(
            io.BytesIO(projection), "", use_float=True
        ):
            if key in result:
                raise ISUILLCStreamingReaderError(
                    "projected JSON contains a duplicate key"
                )
            result[key] = value
    except ijson.JSONError as exc:
        raise ISUILLCStreamingReaderError(
            "selected JSON projection is invalid"
        ) from exc
    if set(result) != keys:
        raise ISUILLCStreamingReaderError(
            "parsed projection does not contain the selected key set"
        )
    return result, stats
