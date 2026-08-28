from __future__ import annotations

from dataclasses import dataclass
import re
from typing import Iterable

import numpy as np
import pandas as pd


EARLY_CYCLE_SCHEMA_VERSION = "lifetwin.early_cycle.v0.1"
MAIN_LANDMARK_CYCLES = (50, 100)

CELL_KEY_COLUMNS = ("source_family_id", "physical_cell_id")
IDENTITY_COLUMNS = (
    "source_family_id",
    "campaign_id",
    "snapshot_id",
    "physical_cell_id",
)
CYCLE_REQUIRED_COLUMNS = (*IDENTITY_COLUMNS, "cycle_index", "discharge_capacity_ah")
QREF_REQUIRED_COLUMNS = (*IDENTITY_COLUMNS, "q_ref_ah", "q_ref_rule_id")
LABEL_REQUIRED_COLUMNS = (
    *IDENTITY_COLUMNS,
    "q_ref_ah",
    "q_ref_rule_id",
    "l80_cycle",
    "followup_cycle",
    "event_observed",
    "is_right_censored",
    "l80_threshold",
    "l80_rule_id",
)

_FORBIDDEN_CYCLE_COLUMN_NAMES = {
    "cycle_life",
    "cyclelife",
    "lifetime",
    "total_cycles",
    "max_cycle",
    "end_cycle",
    "l80",
    "l80_cycle",
    "rul",
    "remaining_life",
    "remaining_cycles",
    "target",
    "label",
    "outcome",
    "event_observed",
    "is_censored",
    "is_right_censored",
    "followup_cycle",
}


class EarlyCycleContractError(ValueError):
    """Raised when Week 5--6 canonical data violate a hard contract rule."""


@dataclass(frozen=True)
class EarlyCycleValidationReport:
    row_count: int
    physical_cell_count: int
    campaign_count: int
    source_family_count: int


def _missing_columns(frame: pd.DataFrame, required: Iterable[str]) -> list[str]:
    return sorted(set(required) - set(frame.columns))


def _normalise_column_name(name: object) -> str:
    return re.sub(r"[^a-z0-9]+", "_", str(name).strip().lower()).strip("_")


def _validate_identity(frame: pd.DataFrame, *, one_row_per_cell: bool) -> None:
    if frame[list(IDENTITY_COLUMNS)].isna().any().any():
        raise EarlyCycleContractError("Canonical identity columns cannot contain nulls")
    for column in IDENTITY_COLUMNS:
        empty = frame[column].astype("string").str.strip().eq("")
        if empty.any():
            raise EarlyCycleContractError(f"{column} cannot contain empty strings")

    mapping_columns = ["campaign_id", "snapshot_id"]
    mapping_counts = frame.groupby(list(CELL_KEY_COLUMNS), dropna=False)[
        mapping_columns
    ].nunique(dropna=False)
    if (mapping_counts > 1).any().any():
        raise EarlyCycleContractError(
            "Each physical cell must map to exactly one campaign and snapshot"
        )

    if one_row_per_cell and frame.duplicated(list(CELL_KEY_COLUMNS)).any():
        raise EarlyCycleContractError(
            "Cell-level tables must contain one row per canonical physical cell"
        )


def _validate_integer_series(
    series: pd.Series,
    *,
    name: str,
    minimum: int = 1,
    allow_null: bool = False,
) -> pd.Series:
    numeric = pd.to_numeric(series, errors="coerce")
    if not allow_null and numeric.isna().any():
        raise EarlyCycleContractError(f"{name} must contain finite integer values")
    finite = numeric.dropna()
    if (~np.isfinite(finite)).any() or not np.allclose(finite, np.round(finite)):
        raise EarlyCycleContractError(f"{name} must contain finite integer values")
    if (finite < minimum).any():
        raise EarlyCycleContractError(f"{name} must be at least {minimum}")
    return numeric


def _validate_boolean_series(series: pd.Series, *, name: str) -> pd.Series:
    if series.isna().any():
        raise EarlyCycleContractError(f"{name} cannot contain nulls")
    valid = series.map(lambda value: isinstance(value, (bool, np.bool_)))
    if not valid.all():
        raise EarlyCycleContractError(f"{name} must contain boolean values")
    return series.astype(bool)


def validate_early_cycle_rows(frame: pd.DataFrame) -> EarlyCycleValidationReport:
    """Validate the outcome-free canonical long table.

    The table may include measurements beyond a landmark for development use. A
    confirmation adapter must still enforce its own direct-read cap before this
    validator receives any rows.
    """

    missing = _missing_columns(frame, CYCLE_REQUIRED_COLUMNS)
    if missing:
        raise EarlyCycleContractError(f"Missing canonical cycle columns: {missing}")
    if frame.empty:
        raise EarlyCycleContractError("Canonical cycle table is empty")

    normalised = {_normalise_column_name(column) for column in frame.columns}
    forbidden = sorted(normalised & _FORBIDDEN_CYCLE_COLUMN_NAMES)
    if forbidden:
        raise EarlyCycleContractError(
            f"Outcome or future side-channel columns are forbidden: {forbidden}"
        )

    _validate_identity(frame, one_row_per_cell=False)
    cycle_index = _validate_integer_series(frame["cycle_index"], name="cycle_index")
    capacity = pd.to_numeric(frame["discharge_capacity_ah"], errors="coerce")
    if capacity.isna().any() or (~np.isfinite(capacity)).any():
        raise EarlyCycleContractError(
            "discharge_capacity_ah must contain finite numeric values"
        )
    if (capacity <= 0).any():
        raise EarlyCycleContractError("discharge_capacity_ah must be positive")

    key_columns = [*CELL_KEY_COLUMNS, "cycle_index"]
    if frame.assign(cycle_index=cycle_index).duplicated(key_columns).any():
        raise EarlyCycleContractError(
            "Canonical cycle table has duplicate physical-cell/cycle rows"
        )

    return _report(frame)


def validate_qref_rows(frame: pd.DataFrame) -> EarlyCycleValidationReport:
    missing = _missing_columns(frame, QREF_REQUIRED_COLUMNS)
    if missing:
        raise EarlyCycleContractError(f"Missing Q_ref columns: {missing}")
    if frame.empty:
        raise EarlyCycleContractError("Q_ref table is empty")
    _validate_identity(frame, one_row_per_cell=True)

    q_ref = pd.to_numeric(frame["q_ref_ah"], errors="coerce")
    if q_ref.isna().any() or (~np.isfinite(q_ref)).any() or (q_ref <= 0).any():
        raise EarlyCycleContractError("q_ref_ah must contain finite positive values")
    if frame["q_ref_rule_id"].isna().any() or frame["q_ref_rule_id"].astype(
        "string"
    ).str.strip().eq("").any():
        raise EarlyCycleContractError("q_ref_rule_id must be explicit for every cell")
    return _report(frame)


def validate_l80_labels(frame: pd.DataFrame) -> EarlyCycleValidationReport:
    missing = _missing_columns(frame, LABEL_REQUIRED_COLUMNS)
    if missing:
        raise EarlyCycleContractError(f"Missing L80 label columns: {missing}")
    if frame.empty:
        raise EarlyCycleContractError("L80 label table is empty")
    _validate_identity(frame, one_row_per_cell=True)

    q_ref = pd.to_numeric(frame["q_ref_ah"], errors="coerce")
    if q_ref.isna().any() or (~np.isfinite(q_ref)).any() or (q_ref <= 0).any():
        raise EarlyCycleContractError("q_ref_ah must contain finite positive values")
    for rule_column in ("q_ref_rule_id", "l80_rule_id"):
        if frame[rule_column].isna().any() or frame[rule_column].astype(
            "string"
        ).str.strip().eq("").any():
            raise EarlyCycleContractError(f"{rule_column} must be explicit")

    event = _validate_boolean_series(frame["event_observed"], name="event_observed")
    censored = _validate_boolean_series(
        frame["is_right_censored"], name="is_right_censored"
    )
    if not (event == ~censored).all():
        raise EarlyCycleContractError(
            "event_observed and is_right_censored must be exact complements"
        )

    l80_cycle = _validate_integer_series(
        frame["l80_cycle"], name="l80_cycle", allow_null=True
    )
    followup = _validate_integer_series(frame["followup_cycle"], name="followup_cycle")
    if l80_cycle[event].isna().any() or l80_cycle[censored].notna().any():
        raise EarlyCycleContractError(
            "Observed events require l80_cycle; right-censored rows require it to be null"
        )
    if (l80_cycle[event] > followup[event]).any():
        raise EarlyCycleContractError("l80_cycle cannot exceed followup_cycle")

    threshold = pd.to_numeric(frame["l80_threshold"], errors="coerce")
    if threshold.isna().any() or (~np.isfinite(threshold)).any():
        raise EarlyCycleContractError("l80_threshold must be finite")
    if not np.allclose(threshold, 0.8, rtol=0.0, atol=1e-12):
        raise EarlyCycleContractError("This frozen contract requires l80_threshold=0.8")
    return _report(frame)


def _report(frame: pd.DataFrame) -> EarlyCycleValidationReport:
    return EarlyCycleValidationReport(
        row_count=int(len(frame)),
        physical_cell_count=int(
            frame[list(CELL_KEY_COLUMNS)].drop_duplicates().shape[0]
        ),
        campaign_count=int(frame["campaign_id"].nunique()),
        source_family_count=int(frame["source_family_id"].nunique()),
    )


def assert_same_cell_population(left: pd.DataFrame, right: pd.DataFrame) -> None:
    """Require exact physical-cell identity and metadata agreement."""

    left_cells = left.loc[:, list(IDENTITY_COLUMNS)].drop_duplicates()
    right_cells = right.loc[:, list(IDENTITY_COLUMNS)].drop_duplicates()
    left_records = set(left_cells.itertuples(index=False, name=None))
    right_records = set(right_cells.itertuples(index=False, name=None))
    if left_records != right_records:
        missing_right = len(left_records - right_records)
        missing_left = len(right_records - left_records)
        raise EarlyCycleContractError(
            "Cell populations or canonical metadata differ "
            f"(left_only={missing_right}, right_only={missing_left})"
        )
