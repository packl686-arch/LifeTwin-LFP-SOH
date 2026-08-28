from io import BytesIO

import pytest

from lifetwin.data.sdu_interval_qualification_a8 import (
    SDUA8MemberAudit,
    aggregate_sdu_a8,
    derive_sdu_a8_record,
    summarize_sdu_member_a8,
)
from lifetwin.data.sdu_interval_qualification_v2 import SDUIntervalQualificationError


HEADER = (
    "Test_Time(s),Cycle_Index,Current(A),Discharge_Capacity(Ah),Battery_ID,Protocol_ID\n"
)


def _stream(rows: list[str]) -> BytesIO:
    return BytesIO((HEADER + "".join(rows)).encode())


def test_stage_time_reset_is_counted_without_reordering() -> None:
    observations, protocol, audit = summarize_sdu_member_a8(
        _stream(
            [
                "10,1,-1.0,2.40,9,2\n",
                "20,1,-1.0,2.42,9,2\n",
                "2,2,-1.0,2.39,9,2\n",
                "3,3,-1.0,2.38,9,2\n",
            ]
        ),
        expected_cell_id=9,
        chunksize=2,
    )
    assert protocol == "2"
    assert audit.test_time_reset_boundaries == 1
    assert audit.multiple_row_cycle_count == 1
    assert [item.raw_cycle_index for item in observations] == [1, 2, 3]
    assert observations[0].discharge_capacity_Ah == pytest.approx(2.42)


def test_raw_order_cycle_reset_is_still_forbidden() -> None:
    with pytest.raises(SDUIntervalQualificationError, match="raw record order"):
        summarize_sdu_member_a8(
            _stream(
                [
                    "1,2,-1.0,2.40,9,2\n",
                    "2,1,-1.0,2.39,9,2\n",
                ]
            ),
            expected_cell_id=9,
        )


def test_same_cycle_aggregation_controls_measurement_class() -> None:
    observations, _, _ = summarize_sdu_member_a8(
        _stream(
            [
                "1,1,-0.47,2.39,9,2\n",
                "2,1,-0.49,2.41,9,2\n",
            ]
        ),
        expected_cell_id=9,
    )
    assert observations[0].measurement_class == "reference_performance_test_capacity"
    assert observations[0].mean_negative_current_A == pytest.approx(-0.48)
    assert observations[0].discharge_capacity_Ah == pytest.approx(2.41)


def _routine_observation(cycle: int, capacity: float):
    from lifetwin.data.sdu_interval_qualification_v2 import SDUCycleObservation

    return SDUCycleObservation(
        raw_cycle_index=cycle,
        discharge_capacity_Ah=capacity,
        mean_negative_current_A=-1.0,
        measurement_class="routine_discharge_capacity",
        row_count=3,
        finite_capacity_row_count=3,
        negative_current_row_count=2,
    )


def test_exact_p100_rule_prevents_crossing_landmark_interval() -> None:
    observations = [_routine_observation(index, 2.4) for index in range(1, 11)]
    observations += [_routine_observation(100, 2.2), _routine_observation(110, 1.8)]
    record = derive_sdu_a8_record(
        observations,
        member_name="1.csv",
        battery_id=9,
        protocol_id="2",
        audit=SDUA8MemberAudit(
            raw_row_count=12,
            raw_cycle_count=12,
            test_time_reset_boundaries=0,
            multiple_row_cycle_count=0,
            maximum_rows_in_one_cycle=1,
        ),
    )
    endpoint = record["variants"]["primary_80"]
    assert endpoint["at_risk"] is True
    assert endpoint["left_bound_coordinate"] == 100
    assert endpoint["right_bound_coordinate"] == 110


def test_aggregate_requires_full_86_member_cohort() -> None:
    with pytest.raises(ValueError, match="86"):
        aggregate_sdu_a8([])
