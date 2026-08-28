from __future__ import annotations

import numpy as np
import pandas as pd

from lifetwin.data.snl_prefix_release_v1 import evaluate_snl_cycle_frame_v1


def _frame(*, final_cycle: int = 130, event_cycle: int | None = 120) -> pd.DataFrame:
    cycles = np.arange(1, final_cycle + 1)
    capacity = np.full(final_cycle, 1.0)
    if event_cycle is not None:
        capacity[event_cycle - 1 :] = 0.87
    return pd.DataFrame(
        {
            "Cycle_Index": cycles,
            "Min_Voltage (V)": np.full(final_cycle, 2.0),
            "Max_Voltage (V)": np.full(final_cycle, 3.6),
            "Discharge_Capacity (Ah)": capacity,
        }
    )


def test_gap_after_landmark_is_retained_without_imputation() -> None:
    frame = _frame()
    frame = frame.loc[frame["Cycle_Index"] != 110].reset_index(drop=True)

    result = evaluate_snl_cycle_frame_v1(
        frame,
        physical_cell_id="gap-after-p100",
        landmark_cycle=100,
    )

    assert result.prefix_complete is True
    assert result.outcome_status == "observed_l80_after_landmark"
    assert result.l80_cycle == 120
    assert len(result.released_prefix) == 100


def test_gap_inside_landmark_makes_prefix_incomplete() -> None:
    frame = _frame()
    frame = frame.loc[frame["Cycle_Index"] != 40].reset_index(drop=True)

    result = evaluate_snl_cycle_frame_v1(
        frame,
        physical_cell_id="gap-before-p50",
        landmark_cycle=50,
    )

    assert result.prefix_complete is False
    assert result.exclusion_reason == "missing_raw_cycle_index_in_prefix"
    assert result.released_prefix == ()


def test_exact_duplicate_is_collapsed_but_conflict_is_ineligible() -> None:
    base = _frame()
    duplicate = pd.concat(
        [base.iloc[:20], base.iloc[[19]], base.iloc[20:]],
        ignore_index=True,
    )
    accepted = evaluate_snl_cycle_frame_v1(
        duplicate,
        physical_cell_id="exact-duplicate",
        landmark_cycle=50,
    )
    conflicting = duplicate.copy()
    duplicate_rows = conflicting.index[conflicting["Cycle_Index"] == 20].tolist()
    conflicting.loc[duplicate_rows[-1], "Discharge_Capacity (Ah)"] = 0.99
    rejected = evaluate_snl_cycle_frame_v1(
        conflicting,
        physical_cell_id="conflicting-duplicate",
        landmark_cycle=50,
    )

    assert accepted.prefix_complete is True
    assert rejected.prefix_complete is False
    assert rejected.exclusion_reason == "conflicting_duplicate_cycle_index"
