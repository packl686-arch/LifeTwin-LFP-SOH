from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import numpy as np
import pandas as pd

from lifetwin.data.early_cycle_contract import (
    CELL_KEY_COLUMNS,
    IDENTITY_COLUMNS,
    MAIN_LANDMARK_CYCLES,
    EarlyCycleContractError,
    assert_same_cell_population,
    validate_early_cycle_rows,
    validate_l80_labels,
    validate_qref_rows,
)


L80_RULE_ID = "first_observed_soh_le_0p8_no_interpolation_v1"


@dataclass(frozen=True)
class LandmarkBundle:
    landmark_cycle: int
    prefix_rows: pd.DataFrame
    outcome_rows: pd.DataFrame
    qualification_summary: dict[str, int]


def derive_l80_labels(
    cycle_rows: pd.DataFrame,
    qref_rows: pd.DataFrame,
    *,
    threshold: float = 0.8,
    l80_rule_id: str = L80_RULE_ID,
) -> pd.DataFrame:
    """Derive first observed L80 crossing or a right-censored follow-up.

    The rule uses recorded cycle coordinates only: no interpolation, extrapolation,
    monotonic repair, or replacement of a censored observation by ``last + 1``.
    """

    validate_early_cycle_rows(cycle_rows)
    validate_qref_rows(qref_rows)
    assert_same_cell_population(cycle_rows, qref_rows)
    if not np.isclose(threshold, 0.8, rtol=0.0, atol=1e-12):
        raise EarlyCycleContractError("The V0 contract freezes the L80 threshold at 0.8")
    if not l80_rule_id.strip():
        raise EarlyCycleContractError("l80_rule_id must be explicit")

    qref_columns = [*IDENTITY_COLUMNS, "q_ref_ah", "q_ref_rule_id"]
    merged = cycle_rows.merge(
        qref_rows.loc[:, qref_columns],
        on=list(IDENTITY_COLUMNS),
        how="left",
        validate="many_to_one",
    )
    merged = merged.assign(
        cycle_index=pd.to_numeric(merged["cycle_index"]),
        discharge_capacity_ah=pd.to_numeric(merged["discharge_capacity_ah"]),
        q_ref_ah=pd.to_numeric(merged["q_ref_ah"]),
    )
    merged["soh"] = merged["discharge_capacity_ah"] / merged["q_ref_ah"]

    records: list[dict[str, Any]] = []
    for _, group in merged.groupby(list(CELL_KEY_COLUMNS), sort=True):
        ordered = group.sort_values("cycle_index", kind="mergesort")
        crossing = ordered.loc[ordered["soh"] <= threshold, "cycle_index"]
        event_observed = not crossing.empty
        first_crossing = int(crossing.iloc[0]) if event_observed else pd.NA
        first = ordered.iloc[0]
        records.append(
            {
                **{column: first[column] for column in IDENTITY_COLUMNS},
                "q_ref_ah": float(first["q_ref_ah"]),
                "q_ref_rule_id": str(first["q_ref_rule_id"]),
                "l80_cycle": first_crossing,
                "followup_cycle": int(ordered["cycle_index"].max()),
                "event_observed": bool(event_observed),
                "is_right_censored": bool(not event_observed),
                "l80_threshold": float(threshold),
                "l80_rule_id": l80_rule_id,
            }
        )

    labels = pd.DataFrame.from_records(records)
    labels["l80_cycle"] = pd.array(labels["l80_cycle"], dtype="Int64")
    labels["followup_cycle"] = pd.array(labels["followup_cycle"], dtype="Int64")
    validate_l80_labels(labels)
    return labels.sort_values(list(CELL_KEY_COLUMNS), kind="mergesort").reset_index(
        drop=True
    )


def build_landmark_bundle(
    cycle_rows: pd.DataFrame,
    qref_rows: pd.DataFrame,
    label_rows: pd.DataFrame,
    *,
    landmark_cycle: int,
) -> LandmarkBundle:
    """Build an outcome-free X table and a physically separate landmark outcome table.

    This development/qualification function may receive complete trajectories. It is
    not a confirmation-package reader; sealed confirmation adapters must enforce the
    read cap before calling any common validator.
    """

    if landmark_cycle not in MAIN_LANDMARK_CYCLES:
        raise EarlyCycleContractError(
            f"landmark_cycle must be one of {MAIN_LANDMARK_CYCLES}"
        )
    validate_early_cycle_rows(cycle_rows)
    validate_qref_rows(qref_rows)
    validate_l80_labels(label_rows)
    assert_same_cell_population(cycle_rows, qref_rows)
    assert_same_cell_population(cycle_rows, label_rows)
    assert_l80_labels_match_cycles(cycle_rows, qref_rows, label_rows)

    prefix = cycle_rows.loc[cycle_rows["cycle_index"] <= landmark_cycle].copy()
    expected = tuple(range(1, landmark_cycle + 1))
    observed_grids = prefix.groupby(list(CELL_KEY_COLUMNS), sort=False)[
        "cycle_index"
    ].agg(lambda values: tuple(sorted(int(value) for value in values)))
    complete_mask = observed_grids.map(lambda grid: grid == expected)
    complete_keys = set(observed_grids[complete_mask].index)

    qref_lookup = qref_rows.set_index(list(CELL_KEY_COLUMNS))["q_ref_ah"]
    prefix_at_landmark = prefix.loc[prefix["cycle_index"] == landmark_cycle].copy()
    prefix_at_landmark["q_ref_ah"] = [
        float(qref_lookup.loc[tuple(key)])
        for key in prefix_at_landmark[list(CELL_KEY_COLUMNS)].itertuples(
            index=False, name=None
        )
    ]
    prefix_at_landmark["soh_at_landmark"] = (
        pd.to_numeric(prefix_at_landmark["discharge_capacity_ah"])
        / prefix_at_landmark["q_ref_ah"]
    )
    soh_lookup = prefix_at_landmark.set_index(list(CELL_KEY_COLUMNS))[
        "soh_at_landmark"
    ]

    labels = label_rows.copy()
    label_keys = [
        tuple(key)
        for key in labels[list(CELL_KEY_COLUMNS)].itertuples(index=False, name=None)
    ]
    labels["complete_prefix"] = [key in complete_keys for key in label_keys]
    labels["soh_above_threshold_at_landmark"] = [
        bool(soh_lookup.get(key, -np.inf) > 0.8) for key in label_keys
    ]
    l80_numeric = pd.to_numeric(labels["l80_cycle"], errors="coerce")
    followup_numeric = pd.to_numeric(labels["followup_cycle"], errors="coerce")
    event = labels["event_observed"].astype(bool)
    labels["post_landmark_outcome"] = pd.Series(
        np.where(
            event,
            l80_numeric > landmark_cycle,
            followup_numeric > landmark_cycle,
        ),
        index=labels.index,
        dtype=bool,
    )
    labels["eligible"] = (
        labels["complete_prefix"]
        & labels["soh_above_threshold_at_landmark"]
        & labels["post_landmark_outcome"]
    )

    eligible_labels = labels.loc[labels["eligible"]].copy()
    eligible_keys = set(
        eligible_labels[list(CELL_KEY_COLUMNS)].itertuples(index=False, name=None)
    )
    prefix_keys = prefix[list(CELL_KEY_COLUMNS)].apply(tuple, axis=1)
    eligible_prefix = prefix.loc[prefix_keys.isin(eligible_keys)].copy()
    eligible_prefix = eligible_prefix.merge(
        qref_rows.loc[:, [*IDENTITY_COLUMNS, "q_ref_ah", "q_ref_rule_id"]],
        on=list(IDENTITY_COLUMNS),
        how="left",
        validate="many_to_one",
    )
    eligible_prefix["soh"] = (
        pd.to_numeric(eligible_prefix["discharge_capacity_ah"])
        / pd.to_numeric(eligible_prefix["q_ref_ah"])
    )
    eligible_prefix["landmark_cycle"] = landmark_cycle

    outcome_rows = eligible_labels.loc[
        :,
        [
            *IDENTITY_COLUMNS,
            "l80_cycle",
            "followup_cycle",
            "event_observed",
            "is_right_censored",
        ],
    ].copy()
    outcome_rows["landmark_cycle"] = landmark_cycle
    outcome_rows["time_to_event_or_censor"] = np.where(
        outcome_rows["event_observed"].astype(bool),
        pd.to_numeric(outcome_rows["l80_cycle"]),
        pd.to_numeric(outcome_rows["followup_cycle"]),
    ) - landmark_cycle

    total_cells = len(labels)
    complete_cells = int(labels["complete_prefix"].sum())
    eligible_cells = int(labels["eligible"].sum())
    summary = {
        "total_cells": total_cells,
        "complete_prefix_cells": complete_cells,
        "incomplete_prefix_cells": total_cells - complete_cells,
        "early_l80_or_not_at_risk_cells": int(
            (
                labels["complete_prefix"].astype(bool)
                & (
                    (event & (l80_numeric <= landmark_cycle))
                    | ~labels["soh_above_threshold_at_landmark"].astype(bool)
                )
            ).sum()
        ),
        "no_post_landmark_followup_cells": int(
            (
                labels["complete_prefix"].astype(bool)
                & labels["is_right_censored"].astype(bool)
                & (followup_numeric <= landmark_cycle)
            ).sum()
        ),
        "eligible_cells": eligible_cells,
        "eligible_observed_events": int(
            (eligible_labels["event_observed"].astype(bool)).sum()
        ),
        "eligible_right_censored": int(
            (eligible_labels["is_right_censored"].astype(bool)).sum()
        ),
    }

    sort_columns = [*CELL_KEY_COLUMNS, "cycle_index"]
    return LandmarkBundle(
        landmark_cycle=landmark_cycle,
        prefix_rows=eligible_prefix.sort_values(
            sort_columns, kind="mergesort"
        ).reset_index(drop=True),
        outcome_rows=outcome_rows.sort_values(
            list(CELL_KEY_COLUMNS), kind="mergesort"
        ).reset_index(drop=True),
        qualification_summary=summary,
    )


def assert_l80_labels_match_cycles(
    cycle_rows: pd.DataFrame,
    qref_rows: pd.DataFrame,
    label_rows: pd.DataFrame,
) -> None:
    """Reject a structurally valid outcome table that disagrees with raw cycles."""

    expected = derive_l80_labels(cycle_rows, qref_rows)
    columns = list(expected.columns)
    observed = label_rows.loc[:, columns].sort_values(
        list(CELL_KEY_COLUMNS), kind="mergesort"
    ).reset_index(drop=True)
    try:
        pd.testing.assert_frame_equal(
            expected,
            observed,
            check_dtype=False,
            check_exact=False,
            rtol=0.0,
            atol=1e-12,
        )
    except AssertionError as exc:
        raise EarlyCycleContractError(
            "L80 outcome table does not match the frozen cycle-derived rule"
        ) from exc
