from __future__ import annotations

from io import BytesIO
import json

import pytest

from lifetwin.data.isu_ilcc_streaming_reader import (
    ISUILLCStreamingReaderError,
    project_double_encoded_json_fields,
)


def _double_encoded(value: object) -> bytes:
    return json.dumps(json.dumps(value, ensure_ascii=False)).encode("utf-8")


def test_streaming_projection_handles_tiny_chunks_escapes_and_unicode() -> None:
    payload = {
        "ignored": {"text": "braces {[]} and quote \" and emoji 🔋"},
        "capacity_discharge": [0.25, 0.24],
        "time_series_discharge": {
            "start": ["2024-01-01T00:00:00", "2024-01-02T00:00:00"],
            "stop": ["2024-01-01T01:00:00", "2024-01-02T01:00:00"],
        },
    }

    result, stats = project_double_encoded_json_fields(
        BytesIO(_double_encoded(payload)),
        selected_keys={"capacity_discharge", "time_series_discharge"},
        raw_chunk_size=64,
        max_projected_bytes=4096,
    )

    assert result["capacity_discharge"] == [0.25, 0.24]
    assert result["time_series_discharge"]["start"][0].startswith("2024")
    assert stats.source_drained_to_eof is True
    assert stats.selected_field_count == 2
    assert stats.top_level_field_count == 3
    assert stats.observed_top_level_keys == (
        "capacity_discharge",
        "ignored",
        "time_series_discharge",
    )
    assert stats.peak_raw_outer_buffer_bytes < 256


def test_large_unselected_value_is_not_materialized_in_projection() -> None:
    payload = {
        "QV_discharge": {"q": list(range(200_000))},
        "capacity_discharge": [0.25] * 100,
        "capacity_charge": [0.25] * 100,
    }
    raw = _double_encoded(payload)

    result, stats = project_double_encoded_json_fields(
        BytesIO(raw),
        selected_keys={"capacity_discharge", "capacity_charge"},
        raw_chunk_size=4096,
        max_projected_bytes=16_384,
    )

    assert set(result) == {"capacity_discharge", "capacity_charge"}
    assert len(result["capacity_discharge"]) == 100
    assert stats.projected_bytes < 4096
    assert stats.decoded_inner_bytes > 1_000_000
    assert stats.peak_inner_cursor_buffer_bytes < 16_384


def test_projection_limit_fails_closed() -> None:
    raw = _double_encoded({"wanted": list(range(1000)), "ignored": []})

    with pytest.raises(ISUILLCStreamingReaderError, match="byte limit"):
        project_double_encoded_json_fields(
            BytesIO(raw),
            selected_keys={"wanted"},
            raw_chunk_size=128,
            max_projected_bytes=100,
        )


def test_duplicate_or_missing_top_level_fields_fail_closed() -> None:
    duplicate_inner = '{"wanted":[1],"wanted":[2]}'
    duplicate_outer = json.dumps(duplicate_inner).encode("utf-8")
    with pytest.raises(ISUILLCStreamingReaderError, match="duplicate"):
        project_double_encoded_json_fields(
            BytesIO(duplicate_outer),
            selected_keys={"wanted"},
            raw_chunk_size=64,
        )

    with pytest.raises(ISUILLCStreamingReaderError, match="missing"):
        project_double_encoded_json_fields(
            BytesIO(_double_encoded({"other": [1]})),
            selected_keys={"wanted"},
            raw_chunk_size=64,
        )


def test_required_schema_keys_can_be_validated_without_projection() -> None:
    raw = _double_encoded(
        {
            "capacity_discharge": [0.25],
            "QV_discharge": {"huge": list(range(1000))},
        }
    )

    result, stats = project_double_encoded_json_fields(
        BytesIO(raw),
        selected_keys={"capacity_discharge"},
        required_keys={"capacity_discharge", "QV_discharge"},
        raw_chunk_size=128,
        max_projected_bytes=1024,
    )

    assert result == {"capacity_discharge": [0.25]}
    assert stats.selected_field_count == 1


def test_outer_value_must_be_exactly_one_json_string() -> None:
    with pytest.raises(ISUILLCStreamingReaderError, match="one encoded string"):
        project_double_encoded_json_fields(
            BytesIO(b'{"wanted": [1]}'),
            selected_keys={"wanted"},
            raw_chunk_size=64,
        )
