from __future__ import annotations

from datetime import datetime, timedelta

import pytest

from lifetwin.data.isu_ilcc_qualification import (
    ISUILLCQualificationError,
    evaluate_isu_ilcc_cell,
)


def _timestamp(day: int, hour: int = 0) -> str:
    value = datetime(2024, 1, 1) + timedelta(days=day, hours=hour)
    return value.isoformat()


def _cycling(cycle_count: int = 150) -> dict[str, object]:
    starts = [_timestamp(index, 0) for index in range(1, cycle_count + 1)]
    stops = [_timestamp(index, 1) for index in range(1, cycle_count + 1)]
    return {
        "capacity_discharge": [0.2] * cycle_count,
        "capacity_charge": [0.2] * cycle_count,
        "QV_discharge": {},
        "QV_charge": {},
        "start_stop_time": {},
        "time_series_discharge": {"start": starts, "stop": stops},
        "time_series_charge": {"start": starts, "stop": stops},
    }


def _rpt(*, crossing_cycle: int | None) -> dict[str, object]:
    mapped_cycles = [0, 40, 80, 120, 150]
    capacities = [0.25] * len(mapped_cycles)
    if crossing_cycle is not None:
        crossing_index = mapped_cycles.index(crossing_cycle)
        for index in range(crossing_index, len(capacities)):
            capacities[index] = 0.20
    starts = [
        _timestamp(0, 0) if cycle == 0 else _timestamp(cycle, 2)
        for cycle in mapped_cycles
    ]
    stops = [
        _timestamp(0, 1) if cycle == 0 else _timestamp(cycle, 3)
        for cycle in mapped_cycles
    ]
    return {
        "capacity_discharge_C_5": capacities,
        "capacity_charge_C_5": capacities,
        "capacity_discharge_C_2": capacities,
        "capacity_charge_C_2": capacities,
        "QV_discharge_C_5": {},
        "QV_charge_C_5": {},
        "QV_discharge_C_2": {},
        "QV_charge_C_2": {},
        "start_stop_time": {"start": starts, "stop": stops},
    }


def test_observed_l80_uses_raw_rpt_and_inclusive_threshold() -> None:
    evaluation = evaluate_isu_ilcc_cell(
        _cycling(),
        _rpt(crossing_cycle=120),
        physical_cell_id="opaque-cell",
        landmark_cycle=100,
    )

    assert evaluation.prefix_complete is True
    assert evaluation.at_risk_at_landmark is True
    assert evaluation.outcome_status == "observed_l80_after_landmark"
    assert evaluation.l80_cycle == 120
    assert len(evaluation.released_prefix) == 100


def test_no_crossing_with_post_landmark_rpt_is_right_censored() -> None:
    evaluation = evaluate_isu_ilcc_cell(
        _cycling(),
        _rpt(crossing_cycle=None),
        physical_cell_id="opaque-cell",
        landmark_cycle=100,
    )

    assert evaluation.outcome_status == "right_censored"
    assert evaluation.followup_cycle == 150
    assert evaluation.l80_cycle is None


def test_missing_required_prefix_value_does_not_renumber() -> None:
    cycling = _cycling()
    cycling["capacity_discharge"][74] = []

    p50 = evaluate_isu_ilcc_cell(
        cycling,
        _rpt(crossing_cycle=120),
        physical_cell_id="opaque-cell",
        landmark_cycle=50,
    )
    p100 = evaluate_isu_ilcc_cell(
        cycling,
        _rpt(crossing_cycle=120),
        physical_cell_id="opaque-cell",
        landmark_cycle=100,
    )

    assert p50.prefix_complete is True
    assert p100.outcome_status == "prefix_incomplete"


def test_no_rpt_at_or_before_landmark_is_excluded() -> None:
    rpt = _rpt(crossing_cycle=None)
    rpt["start_stop_time"]["start"] = [_timestamp(102 + i) for i in range(5)]
    rpt["start_stop_time"]["stop"] = [
        _timestamp(102 + i, 1) for i in range(5)
    ]

    evaluation = evaluate_isu_ilcc_cell(
        _cycling(),
        rpt,
        physical_cell_id="opaque-cell",
        landmark_cycle=100,
    )

    assert evaluation.outcome_status == "other_excluded_after_prefix"
    assert evaluation.released_prefix == ()


def test_required_raw_schema_fails_closed() -> None:
    cycling = _cycling()
    del cycling["QV_charge"]

    with pytest.raises(ISUILLCQualificationError, match="required raw fields"):
        evaluate_isu_ilcc_cell(
            cycling,
            _rpt(crossing_cycle=None),
            physical_cell_id="opaque-cell",
            landmark_cycle=50,
        )
