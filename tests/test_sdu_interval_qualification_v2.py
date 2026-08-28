from __future__ import annotations

from io import BytesIO

import pytest

from lifetwin.data.sdu_interval_qualification_v2 import (
    EXPECTED_HEADER,
    SDUCycleObservation,
    SDUIntervalQualificationError,
    _read_header,
    qualify_sdu_cell,
    summarize_sdu_member,
)


def _csv_bytes(cycles: list[tuple[int, float, float]]) -> bytes:
    rows = [",".join(EXPECTED_HEADER)]
    test_time = 0
    for cycle, capacity, negative_current in cycles:
        for row_in_cycle, (current, fraction) in enumerate(
            ((negative_current, 0.0), (negative_current, 0.5), (0.0, 1.0)),
            start=1,
        ):
            test_time += 1
            values = [
                str(test_time),
                str(test_time),
                str(row_in_cycle),
                str(cycle),
                str(row_in_cycle),
                str(current),
                "3.5",
                "0",
                str(capacity * fraction),
                "0",
                "0",
                "0.01",
                "25",
                "1",
                "P-A",
            ]
            rows.append(",".join(values))
    return ("\n".join(rows) + "\n").encode()


def test_stream_reader_preserves_raw_gaps_and_labels_diagnostic_current() -> None:
    stream = BytesIO(
        _csv_bytes([(1, 2.4, -1.0), (3, 2.3, -0.48), (4, 2.2, -1.0)])
    )
    observations, protocol, raw_count = summarize_sdu_member(
        stream, expected_cell_id=1, chunksize=4
    )
    assert [item.raw_cycle_index for item in observations] == [1, 3, 4]
    assert observations[1].measurement_class == "reference_performance_test_capacity"
    assert observations[0].measurement_class == "routine_discharge_capacity"
    assert protocol == "P-A"
    assert raw_count == 3


def test_unsorted_raw_cycle_fails_without_sorting_or_renumbering() -> None:
    stream = BytesIO(_csv_bytes([(2, 2.4, -1.0), (1, 2.3, -1.0)]))
    with pytest.raises(SDUIntervalQualificationError, match="nondecreasing"):
        summarize_sdu_member(stream, expected_cell_id=1, chunksize=4)


def test_header_contract_rejects_drift() -> None:
    header = list(EXPECTED_HEADER)
    header[3] = "Renumbered_Cycle"
    with pytest.raises(SDUIntervalQualificationError, match="header mismatch"):
        _read_header(BytesIO((",".join(header) + "\n").encode()))


def _observation(cycle: int, capacity: float) -> SDUCycleObservation:
    return SDUCycleObservation(
        raw_cycle_index=cycle,
        discharge_capacity_Ah=capacity,
        mean_negative_current_A=-1.0,
        measurement_class="routine_discharge_capacity",
        row_count=3,
        finite_capacity_row_count=3,
        negative_current_row_count=2,
    )


def test_cell_endpoint_uses_last_above_and_first_at_or_below() -> None:
    observations = [_observation(index, 2.4) for index in range(1, 11)]
    observations.extend(
        [
            _observation(100, 2.2),
            _observation(110, 2.0),
            _observation(120, 1.90),
            _observation(130, 2.0),
        ]
    )
    result = qualify_sdu_cell(
        observations,
        cell_id=1,
        member_name="1.csv",
        protocol_id="P-A",
        raw_cycle_count=len(observations),
        source_rule_sha256="a" * 64,
    )
    assert result.at_risk_p100 is True
    assert result.censor_type == "interval"
    assert result.left_bound_coordinate == 110
    assert result.right_bound_coordinate == 120
    assert result.event_interval_width == 10
    assert result.post_event_recovery_observed is True


def test_exact_p100_and_followup_are_required() -> None:
    reference = [_observation(index, 2.4) for index in range(1, 11)]
    missing = qualify_sdu_cell(
        [*reference, _observation(101, 2.2)],
        cell_id=1,
        member_name="1.csv",
        protocol_id="P-A",
        raw_cycle_count=11,
        source_rule_sha256="a" * 64,
    )
    no_followup = qualify_sdu_cell(
        [*reference, _observation(100, 2.2)],
        cell_id=1,
        member_name="1.csv",
        protocol_id="P-A",
        raw_cycle_count=11,
        source_rule_sha256="a" * 64,
    )
    assert missing.qualification_state == "exact_p100_routine_missing"
    assert no_followup.qualification_state == "no_primary_routine_followup_after_p100"
