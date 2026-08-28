from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from lifetwin.data.snl_prefix_release import (
    SNLPrefixReleaseError,
    evaluate_snl_cycle_frame,
)


def _frame(
    *,
    final_cycle: int = 120,
    partial_window: bool = False,
    event_cycle: int | None = None,
) -> pd.DataFrame:
    cycles = np.arange(1, final_cycle + 1)
    capacity = np.full(final_cycle, 1.0)
    minimum = np.full(final_cycle, 2.0)
    maximum = np.full(final_cycle, 3.6)
    if partial_window:
        capacity[:] = 0.6
        minimum[:] = 2.5
        maximum[:] = 3.4
        checks = np.array([1, 40, 80, 120]) - 1
        capacity[checks] = [1.05, 1.0, 0.87, 0.84]
        minimum[checks] = 2.0
        maximum[checks] = 3.6
    elif event_cycle is not None:
        capacity[event_cycle - 1 :] = 0.87
    return pd.DataFrame(
        {
            "Cycle_Index": cycles,
            "Min_Voltage (V)": minimum,
            "Max_Voltage (V)": maximum,
            "Discharge_Capacity (Ah)": capacity,
        }
    )


def test_partial_window_cycles_do_not_manufacture_early_l80() -> None:
    result = evaluate_snl_cycle_frame(
        _frame(partial_window=True),
        physical_cell_id="partial-window",
        landmark_cycle=50,
    )

    assert result.at_risk_at_landmark is True
    assert result.l80_cycle == 80
    assert result.outcome_status == "observed_l80_after_landmark"
    assert len(result.released_prefix) == 50
    assert sum(row[-1] for row in result.released_prefix) == 2


def test_full_window_event_and_right_censor_are_separated() -> None:
    event = evaluate_snl_cycle_frame(
        _frame(event_cycle=80),
        physical_cell_id="event",
        landmark_cycle=50,
    )
    censored = evaluate_snl_cycle_frame(
        _frame(),
        physical_cell_id="censored",
        landmark_cycle=50,
    )

    assert event.outcome_status == "observed_l80_after_landmark"
    assert event.l80_cycle == 80
    assert censored.outcome_status == "right_censored"
    assert censored.l80_cycle is None


def test_no_post_landmark_capacity_check_is_outcome_missing() -> None:
    frame = _frame(final_cycle=50)
    result = evaluate_snl_cycle_frame(
        frame,
        physical_cell_id="no-followup",
        landmark_cycle=50,
    )

    assert result.at_risk_at_landmark is True
    assert result.outcome_status == "outcome_missing"
    assert result.released_prefix == ()


def test_cycle_index_gap_fails_closed() -> None:
    frame = _frame()
    frame.loc[20:, "Cycle_Index"] += 1

    with pytest.raises(SNLPrefixReleaseError, match="consecutive"):
        evaluate_snl_cycle_frame(
            frame,
            physical_cell_id="gap",
            landmark_cycle=50,
        )


def test_nonpositive_selected_capacity_fails_closed() -> None:
    frame = _frame()
    frame.loc[0, "Discharge_Capacity (Ah)"] = 0.0

    with pytest.raises(SNLPrefixReleaseError, match="must be positive"):
        evaluate_snl_cycle_frame(
            frame,
            physical_cell_id="zero",
            landmark_cycle=50,
        )
