from __future__ import annotations

import inspect

import pytest

from lifetwin.evaluation.common_inspection_schedule import (
    CommonInspectionScheduleError,
    schedule_boundaries,
    select_common_schedule,
)


def test_boundaries_are_fixed_and_outcome_free() -> None:
    assert schedule_boundaries(0)[:3] == (50, 100, 150)
    assert schedule_boundaries(0)[-1] == 10_000
    assert schedule_boundaries(25)[:3] == (25, 75, 125)
    assert schedule_boundaries(25)[-1] == 10_000
    assert set(inspect.signature(select_common_schedule).parameters) == {
        "coordinates",
        "offset",
    }


def test_last_recorded_inspection_is_selected_in_each_window() -> None:
    result = select_common_schedule([1, 20, 49, 50, 51, 90, 101], offset=0)
    assert result.selected_indexes == (3, 5, 6)
    assert result.selected_coordinates == (50, 90, 101)
    assert result.window_end_coordinates == (50, 100, 150)


def test_capacity_or_endpoint_changes_cannot_change_selection() -> None:
    coordinates = [1, 25, 49, 75, 125]
    first = select_common_schedule(coordinates, offset=25)
    synthetic_capacities = [0.99, 0.1, 500.0, float("nan"), -1.0]
    synthetic_events = [False, True, False, True, True]
    assert synthetic_capacities and synthetic_events
    second = select_common_schedule(coordinates, offset=25)
    assert first == second


def test_missing_windows_are_not_imputed() -> None:
    result = select_common_schedule([10, 140], offset=0)
    assert result.selected_coordinates == (10, 140)
    assert result.window_end_coordinates == (50, 150)
    assert result.missing_window_count == 1


@pytest.mark.parametrize(
    "coordinates",
    [
        [],
        [1, 1],
        [2, 1],
        [True, 2],
        [0, 1],
        [1.5, 2],
        [1, float("nan")],
        [1, 10_001],
    ],
)
def test_invalid_or_off_support_coordinates_fail_closed(
    coordinates: list[object],
) -> None:
    with pytest.raises(CommonInspectionScheduleError):
        select_common_schedule(coordinates, offset=0)


def test_unfrozen_offset_fails_closed() -> None:
    with pytest.raises(CommonInspectionScheduleError):
        select_common_schedule([1, 2], offset=10)
