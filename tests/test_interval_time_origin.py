from __future__ import annotations

from dataclasses import replace

import pytest

from lifetwin.evaluation.interval_time_origin import (
    COORDINATE_BASIS_REMAINING,
    AbsoluteIntervalEndpoint,
    IntervalTimeOriginError,
    absolute_row_digest,
    convert_absolute_endpoint,
    convert_absolute_endpoint_batch,
    restore_absolute_endpoint,
    validate_absolute_endpoint,
    validate_remaining_endpoint,
    validate_remaining_endpoint_batch,
)


def _row(
    *,
    task_id: str = "p100",
    cell: str = "anon-cell-1",
    variant: str = "primary_80",
    landmark: int | float = 100,
    censor_type: str = "interval",
    left: int | float = 100,
    right: int | float | None = 101,
    time_scale: str = "source_native_cycle",
    entry: int | float | None = None,
) -> AbsoluteIntervalEndpoint:
    return AbsoluteIntervalEndpoint(
        task_id=task_id,
        source_family_id="FAMILY_A",
        anonymous_cell_key=cell,
        endpoint_variant_id=variant,
        landmark_coordinate=landmark,
        censor_type=censor_type,
        absolute_left_bound=left,
        absolute_right_bound=right,
        time_scale=time_scale,
        absolute_entry_bound=entry,
    )


def test_p101_interval_becomes_zero_to_one_and_round_trips() -> None:
    absolute = _row(left=100, right=101)
    remaining = convert_absolute_endpoint(absolute)
    assert remaining.remaining_left_bound == 0
    assert remaining.remaining_right_bound == 1
    assert remaining.coordinate_basis == COORDINATE_BASIS_REMAINING
    assert restore_absolute_endpoint(remaining) == absolute
    assert remaining.absolute_row_digest_sha256 == absolute_row_digest(absolute)


def test_wide_interval_preserves_absolute_fields_and_width() -> None:
    remaining = convert_absolute_endpoint(_row(left=125, right=180))
    assert remaining.absolute_left_bound == 125
    assert remaining.absolute_right_bound == 180
    assert remaining.remaining_left_bound == 25
    assert remaining.remaining_right_bound == 80


def test_sparse_delayed_entry_converts_to_remaining_coordinate_and_round_trips() -> (
    None
):
    absolute = _row(left=120, right=150, entry=120)
    remaining = convert_absolute_endpoint(absolute)
    assert remaining.absolute_entry_bound == 120
    assert remaining.remaining_entry_bound == 20
    assert remaining.remaining_left_bound == 20
    assert remaining.remaining_right_bound == 50
    assert restore_absolute_endpoint(remaining) == absolute


def test_omitted_exact_entry_and_explicit_landmark_entry_are_equivalent_coordinates() -> (
    None
):
    implicit = convert_absolute_endpoint(_row(left=120, right=150))
    explicit = convert_absolute_endpoint(_row(left=120, right=150, entry=100))
    assert implicit.remaining_entry_bound == explicit.remaining_entry_bound == 0
    assert implicit.remaining_left_bound == explicit.remaining_left_bound == 20


def test_right_censor_requires_strict_post_landmark_bound() -> None:
    remaining = convert_absolute_endpoint(
        _row(censor_type="right", left=160, right=None)
    )
    assert remaining.remaining_left_bound == 60
    assert remaining.remaining_right_bound is None
    assert restore_absolute_endpoint(remaining).censor_type == "right"


@pytest.mark.parametrize(
    "row",
    [
        _row(left=99, right=101),
        _row(left=100, right=100),
        _row(censor_type="right", left=100, right=None),
        _row(censor_type="right", left=101, right=102),
        _row(left=True, right=101),
        _row(left=100, right=float("nan")),
        _row(left=120, right=150, entry=121),
        _row(censor_type="right", left=160, right=None, entry=161),
    ],
)
def test_invalid_or_cross_landmark_absolute_rows_fail(
    row: AbsoluteIntervalEndpoint,
) -> None:
    with pytest.raises(IntervalTimeOriginError):
        validate_absolute_endpoint(row)


def test_p_task_identifier_must_match_landmark() -> None:
    with pytest.raises(IntervalTimeOriginError, match="disagree"):
        validate_absolute_endpoint(_row(task_id="p50", landmark=100))


def test_batch_preserves_order_count_identity_and_digest() -> None:
    inputs = [
        _row(cell="anon-a", left=100, right=101),
        _row(cell="anon-b", left=120, right=150),
        _row(cell="anon-c", censor_type="right", left=175, right=None),
    ]
    first = convert_absolute_endpoint_batch(
        inputs,
        expected_task_id="p100",
        expected_landmark_coordinate=100,
        expected_time_scale="source_native_cycle",
    )
    second = convert_absolute_endpoint_batch(inputs)
    validate_remaining_endpoint_batch(first)
    assert first.row_count == len(inputs)
    assert [row.anonymous_cell_key for row in first.rows] == [
        row.anonymous_cell_key for row in inputs
    ]
    assert first.batch_digest_sha256 == second.batch_digest_sha256


def test_batch_rejects_duplicate_identity() -> None:
    row = _row()
    with pytest.raises(IntervalTimeOriginError, match="duplicate"):
        convert_absolute_endpoint_batch([row, row])


def test_batch_rejects_mixed_landmark() -> None:
    with pytest.raises(IntervalTimeOriginError, match="mix landmarks"):
        convert_absolute_endpoint_batch(
            [
                _row(task_id="audit", cell="a", landmark=100, left=100, right=101),
                _row(task_id="audit", cell="b", landmark=50, left=50, right=51),
            ]
        )


def test_batch_never_mixes_p50_and_p100_tasks() -> None:
    with pytest.raises(IntervalTimeOriginError, match="mix endpoint tasks"):
        convert_absolute_endpoint_batch(
            [
                _row(task_id="p100", cell="a", landmark=100, left=100, right=101),
                _row(task_id="p50", cell="b", landmark=50, left=50, right=51),
            ]
        )


def test_batch_rejects_mixed_time_scale() -> None:
    with pytest.raises(IntervalTimeOriginError, match="mix time scales"):
        convert_absolute_endpoint_batch(
            [
                _row(cell="a", time_scale="cycle", left=100, right=101),
                _row(cell="b", time_scale="EFC", left=110, right=120),
            ]
        )


def test_row_digest_and_round_trip_fail_after_tampering() -> None:
    remaining = convert_absolute_endpoint(_row(left=120, right=150))
    with pytest.raises(IntervalTimeOriginError, match="remaining L"):
        validate_remaining_endpoint(replace(remaining, remaining_left_bound=21))
    with pytest.raises(IntervalTimeOriginError, match="lineage digest"):
        restore_absolute_endpoint(
            replace(remaining, absolute_row_digest_sha256="0" * 64)
        )


def test_batch_digest_fails_after_row_reordering_without_rehash() -> None:
    batch = convert_absolute_endpoint_batch(
        [
            _row(cell="a", left=100, right=101),
            _row(cell="b", left=110, right=120),
        ]
    )
    tampered = replace(batch, rows=tuple(reversed(batch.rows)))
    with pytest.raises(IntervalTimeOriginError, match="batch lineage"):
        validate_remaining_endpoint_batch(tampered)


@pytest.mark.parametrize(
    ("field_name", "field_value"),
    [
        ("task_id", ""),
        ("source_family_id", " FAMILY"),
        ("anonymous_cell_key", "cell "),
        ("endpoint_variant_id", " primary_80"),
        ("time_scale", " cycle"),
    ],
)
def test_identifiers_reject_empty_or_surrounding_whitespace(
    field_name: str, field_value: str
) -> None:
    with pytest.raises(IntervalTimeOriginError):
        validate_absolute_endpoint(replace(_row(), **{field_name: field_value}))
