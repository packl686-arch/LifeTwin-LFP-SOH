from __future__ import annotations

import csv
import io

import pytest

from lifetwin.data.tongji_qualification import (
    TONGJI_EXPECTED_HEADER,
    TongjiQualificationError,
    evaluate_tongji_csv_member,
)


def _csv_payload(
    *,
    final_cycle: int = 150,
    crossing_cycle: int | None = 110,
    missing_cycle: int | None = None,
    nonintegral_cycle: int | None = None,
    header: tuple[str, ...] = TONGJI_EXPECTED_HEADER,
) -> bytes:
    stream = io.StringIO(newline="")
    writer = csv.writer(stream)
    writer.writerow(header)
    for cycle in range(1, final_cycle + 1):
        if cycle == missing_cycle:
            continue
        cycle_value = "5.5" if cycle == nonintegral_cycle else str(cycle)
        capacity = 2700.0 if crossing_cycle and cycle >= crossing_cycle else 3300.0
        writer.writerow(
            [
                "not-parsed",
                "not-parsed",
                "not-parsed",
                "not-parsed",
                "0",
                "not-parsed",
                "not-parsed",
                "not-parsed",
                cycle_value,
            ]
        )
        writer.writerow(
            [
                "still-not-parsed",
                "still-not-parsed",
                "still-not-parsed",
                "still-not-parsed",
                str(capacity),
                "still-not-parsed",
                "still-not-parsed",
                "still-not-parsed",
                cycle_value,
            ]
        )
    return stream.getvalue().encode("utf-8")


def _evaluate(payload: bytes, *, landmark: int = 100):
    return evaluate_tongji_csv_member(
        io.BytesIO(payload),
        physical_cell_id="opaque-cell",
        landmark_cycle=landmark,
        q_ref_mah=3500.0,
        l80_threshold_mah=2800.0,
    )


def test_observed_l80_uses_exact_raw_cycle_and_inclusive_threshold() -> None:
    evaluation = _evaluate(_csv_payload(crossing_cycle=110))

    assert evaluation.prefix_complete is True
    assert evaluation.at_risk_at_landmark is True
    assert evaluation.outcome_status == "observed_l80_after_landmark"
    assert evaluation.l80_cycle == 110
    assert evaluation.source_drained_to_eof is True


def test_maximum_within_cycle_ignores_zero_capacity_rows() -> None:
    payload = _csv_payload(crossing_cycle=110)
    evaluation = _evaluate(payload)

    assert evaluation.invalid_capacity_row_count == 150
    assert evaluation.valid_cycle_count == 150
    assert evaluation.l80_cycle == 110


def test_missing_required_raw_cycle_is_not_renumbered() -> None:
    payload = _csv_payload(missing_cycle=75)

    assert _evaluate(payload, landmark=50).prefix_complete is True
    p100 = _evaluate(payload, landmark=100)
    assert p100.outcome_status == "prefix_incomplete"
    assert p100.exclusion_reason == (
        "missing_valid_capacity_in_required_raw_cycle_1_to_p"
    )


def test_crossing_at_landmark_is_not_at_risk() -> None:
    evaluation = _evaluate(_csv_payload(crossing_cycle=100))

    assert evaluation.outcome_status == "not_at_risk_at_landmark"
    assert evaluation.at_risk_at_landmark is False
    assert evaluation.l80_cycle == 100


def test_no_crossing_with_post_landmark_data_is_right_censored() -> None:
    evaluation = _evaluate(_csv_payload(crossing_cycle=None))

    assert evaluation.outcome_status == "right_censored"
    assert evaluation.followup_cycle == 150


def test_no_post_landmark_capacity_is_outcome_missing() -> None:
    evaluation = _evaluate(
        _csv_payload(final_cycle=100, crossing_cycle=None), landmark=100
    )

    assert evaluation.outcome_status == "outcome_missing"
    assert evaluation.followup_cycle == 100


def test_nonintegral_cycle_marks_cell_structurally_invalid() -> None:
    evaluation = _evaluate(_csv_payload(nonintegral_cycle=25), landmark=50)

    assert evaluation.outcome_status == "prefix_incomplete"
    assert evaluation.exclusion_reason == "nonintegral_cycle_number"
    assert evaluation.invalid_cycle_number_row_count == 2


def test_wrong_header_fails_closed_after_full_stream_read() -> None:
    changed = list(TONGJI_EXPECTED_HEADER)
    changed[4] = "unexpected"
    evaluation = _evaluate(_csv_payload(header=tuple(changed)), landmark=50)

    assert evaluation.outcome_status == "prefix_incomplete"
    assert evaluation.exclusion_reason == "unexpected_csv_header"
    assert evaluation.source_drained_to_eof is True


def test_invalid_landmark_or_qref_is_rejected_before_stream_access() -> None:
    payload = io.BytesIO(_csv_payload())
    with pytest.raises(TongjiQualificationError, match="landmark"):
        evaluate_tongji_csv_member(
            payload,
            physical_cell_id="opaque-cell",
            landmark_cycle=75,
            q_ref_mah=3500.0,
            l80_threshold_mah=2800.0,
        )
    assert payload.tell() == 0
