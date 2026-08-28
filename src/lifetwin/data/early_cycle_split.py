from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable

import pandas as pd

from lifetwin.data.early_cycle_contract import CELL_KEY_COLUMNS


class EarlyCycleSplitError(ValueError):
    """Raised when a family-aware LODO split is ambiguous or leaking."""


@dataclass(frozen=True)
class FamilyLodoSummary:
    target_campaign_id: str
    held_out_source_family_id: str
    train_cells: int
    validation_cells: int
    test_cells: int


def family_lodo_split(
    cell_rows: pd.DataFrame,
    *,
    target_campaign_id: str,
    validation_source_family_ids: Iterable[str] = (),
) -> pd.Series:
    """Hold out the target campaign's entire source family.

    This is intentionally more conservative than campaign-only LODO: campaigns that
    share raw ancestry, laboratory provenance, or a declared source family stay in
    the same fold.
    """

    required = {"source_family_id", "campaign_id", "physical_cell_id"}
    missing = sorted(required - set(cell_rows.columns))
    if missing:
        raise EarlyCycleSplitError(f"Missing LODO columns: {missing}")
    if cell_rows.empty:
        raise EarlyCycleSplitError("Cannot split an empty cell table")
    if cell_rows[list(required)].isna().any().any():
        raise EarlyCycleSplitError("LODO identity columns cannot contain nulls")
    if not target_campaign_id.strip():
        raise EarlyCycleSplitError("target_campaign_id must be explicit")

    campaign_families = set(
        cell_rows.loc[
            cell_rows["campaign_id"] == target_campaign_id, "source_family_id"
        ].astype(str)
    )
    if not campaign_families:
        raise EarlyCycleSplitError(
            f"Target campaign is absent: {target_campaign_id}"
        )
    if len(campaign_families) != 1:
        raise EarlyCycleSplitError(
            "A target campaign must map to exactly one source family"
        )
    target_family = next(iter(campaign_families))

    validation_families = {str(value) for value in validation_source_family_ids}
    if target_family in validation_families:
        raise EarlyCycleSplitError(
            "The held-out target family cannot also be a validation family"
        )
    present_families = set(cell_rows["source_family_id"].astype(str))
    absent_validation = validation_families - present_families
    if absent_validation:
        raise EarlyCycleSplitError(
            f"Validation source families are absent: {sorted(absent_validation)}"
        )

    assignments = pd.Series(
        "train", index=cell_rows.index, dtype="string", name="split"
    )
    assignments.loc[
        cell_rows["source_family_id"].astype(str).isin(validation_families)
    ] = "validation"
    assignments.loc[
        cell_rows["source_family_id"].astype(str) == target_family
    ] = "test"

    if not assignments.eq("train").any():
        raise EarlyCycleSplitError("Family holdout leaves no source-training cells")
    assert_family_lodo_isolation(cell_rows.assign(split=assignments))
    return assignments


def assert_family_lodo_isolation(
    split_rows: pd.DataFrame, *, split_column: str = "split"
) -> None:
    required = {*CELL_KEY_COLUMNS, "campaign_id", split_column}
    missing = sorted(required - set(split_rows.columns))
    if missing:
        raise EarlyCycleSplitError(f"Missing isolation columns: {missing}")
    allowed = {"train", "validation", "test"}
    observed = set(split_rows[split_column].dropna().astype(str))
    if not observed <= allowed or split_rows[split_column].isna().any():
        raise EarlyCycleSplitError(f"Invalid split labels: {sorted(observed - allowed)}")

    family_counts = split_rows.groupby("source_family_id", dropna=False)[
        split_column
    ].nunique()
    if (family_counts > 1).any():
        raise EarlyCycleSplitError("A source family spans multiple folds")

    cell_counts = split_rows.groupby(list(CELL_KEY_COLUMNS), dropna=False)[
        split_column
    ].nunique()
    if (cell_counts > 1).any():
        raise EarlyCycleSplitError("A physical cell spans multiple folds")

    cell_campaign_counts = split_rows.groupby(list(CELL_KEY_COLUMNS), dropna=False)[
        "campaign_id"
    ].nunique()
    if (cell_campaign_counts > 1).any():
        raise EarlyCycleSplitError(
            "A canonical physical cell is duplicated across campaigns"
        )

    campaign_counts = split_rows.groupby("campaign_id", dropna=False)[
        "source_family_id"
    ].nunique()
    if (campaign_counts > 1).any():
        raise EarlyCycleSplitError("A campaign maps to multiple source families")


def summarize_family_lodo(
    split_rows: pd.DataFrame,
    *,
    target_campaign_id: str,
    split_column: str = "split",
) -> FamilyLodoSummary:
    assert_family_lodo_isolation(split_rows, split_column=split_column)
    target_families = split_rows.loc[
        split_rows["campaign_id"] == target_campaign_id, "source_family_id"
    ].unique()
    if len(target_families) != 1:
        raise EarlyCycleSplitError("Target campaign is absent or ambiguous")
    cell_roles = split_rows.loc[:, [*CELL_KEY_COLUMNS, split_column]].drop_duplicates()
    counts = cell_roles[split_column].value_counts()
    return FamilyLodoSummary(
        target_campaign_id=target_campaign_id,
        held_out_source_family_id=str(target_families[0]),
        train_cells=int(counts.get("train", 0)),
        validation_cells=int(counts.get("validation", 0)),
        test_cells=int(counts.get("test", 0)),
    )
