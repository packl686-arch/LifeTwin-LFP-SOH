from io import BytesIO
from pathlib import Path

import pytest

from lifetwin.data.byte_custody import (
    ByteCustodyError,
    stream_response_to_new_partial,
    validate_byte_identity,
)


def test_stream_response_hashes_once_without_opening_archive(tmp_path: Path) -> None:
    payload = b"PK\x03\x04" + b"opaque-content"
    partial = tmp_path / "raw.zip.partial"
    result = stream_response_to_new_partial(
        BytesIO(payload), partial, chunk_size=3
    )
    assert result == {
        "size_bytes": len(payload),
        "md5": "4f4a97645a28e5ba8c8d19c247064b43",
        "sha256": "7adc793d10649cae259083f7d215c4a137fdeb48753a039706db31db3f553878",
        "leading_magic_hex": "504b0304",
    }
    assert partial.read_bytes() == payload
    validate_byte_identity(
        result,
        expected_size=len(payload),
        expected_md5=result["md5"],
    )


@pytest.mark.parametrize(
    ("field", "value", "message"),
    [
        ("size_bytes", 1, "size"),
        ("md5", "0" * 32, "MD5"),
        ("leading_magic_hex", "00000000", "magic"),
    ],
)
def test_byte_identity_mutations_fail(field: str, value: object, message: str) -> None:
    actual: dict[str, object] = {
        "size_bytes": 4,
        "md5": "abcd",
        "sha256": "efgh",
        "leading_magic_hex": "504b0304",
    }
    actual[field] = value
    expected_size = 4 if field != "size_bytes" else 4
    expected_md5 = "abcd" if field != "md5" else "abcd"
    with pytest.raises(ByteCustodyError, match=message):
        validate_byte_identity(
            actual,
            expected_size=expected_size,
            expected_md5=expected_md5,
        )


def test_stream_refuses_existing_partial(tmp_path: Path) -> None:
    partial = tmp_path / "raw.zip.partial"
    partial.write_bytes(b"existing")
    with pytest.raises(FileExistsError):
        stream_response_to_new_partial(BytesIO(b"new"), partial)
