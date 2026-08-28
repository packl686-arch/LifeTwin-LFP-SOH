"""A47R6 strict input-contract correction for the non-current AFT candidate.

A47R6 is deliberately execution-disabled.  It repairs A47R5's distinction
between a predeclared member exclusion and a hard contract failure: malformed
identity/reference/endpoint rows and duplicate keys fail closed, while rows
outside the frozen primary-at-risk estimand are counted as explicit exclusions.
"""

from __future__ import annotations

import math
from pathlib import Path

from lifetwin.experiments.a46_source_within_family_interval_diagnostic import (
    _iter_json_objects,
)
from lifetwin.experiments.a47r5_source_within_aft_runner import (
    A47R5ContractError,
    PartialRow,
    _derive_partial_features,
)


PROTOCOL_ID = "LIFETWIN_Q1_V2_1_A47R6_SOURCE_WITHIN_AFT_LOCK_20260826"
RUN_ID = "A47R6_SOURCE_WITHIN_AFT_BASELINE_DIAGNOSTIC_20260826"


class A47R6ContractError(ValueError):
    pass


def _load_partial_rows_strict(
    prefix_path: Path, endpoint_path: Path, source: str
) -> tuple[list[PartialRow], dict[str, int]]:
    prefixes: dict[str, tuple[float | None, ...]] = {}
    excluded = {
        "non_primary_variant": 0,
        "not_at_risk": 0,
        "retained_partial_feature_rows": 0,
    }
    for record in _iter_json_objects(prefix_path):
        cell = record.get("anonymous_cell_key")
        if not isinstance(cell, str) or not cell:
            raise A47R6ContractError("prefix identity is missing or invalid")
        if cell in prefixes:
            raise A47R6ContractError("duplicate prefix cell key")
        try:
            features = _derive_partial_features(record)
        except A47R5ContractError as exc:
            raise A47R6ContractError(f"prefix hard contract failure: {exc}") from exc
        prefixes[cell] = features
        if any(value is None for value in features):
            excluded["retained_partial_feature_rows"] += 1
    endpoint_cells: set[str] = set()
    rows: list[PartialRow] = []
    for record in _iter_json_objects(endpoint_path):
        variant = record.get("endpoint_variant_id")
        if variant != "primary_80":
            excluded["non_primary_variant"] += 1
            continue
        if not record.get("at_risk"):
            excluded["not_at_risk"] += 1
            continue
        cell = record.get("anonymous_cell_key")
        if not isinstance(cell, str) or not cell:
            raise A47R6ContractError("endpoint identity is missing or invalid")
        if cell in endpoint_cells:
            raise A47R6ContractError("duplicate endpoint cell key")
        endpoint_cells.add(cell)
        if cell not in prefixes:
            raise A47R6ContractError("endpoint has no prefix identity")
        entry = record.get("entry_remaining_coordinate")
        if (
            isinstance(entry, bool)
            or not isinstance(entry, (int, float))
            or not math.isfinite(float(entry))
            or float(entry) < 0
        ):
            raise A47R6ContractError("endpoint entry is invalid")
        entry = float(entry)
        event = bool(record.get("event_observed"))
        if event:
            left, right = (
                record.get("left_bound_coordinate"),
                record.get("right_bound_coordinate"),
            )
            if not all(
                isinstance(value, (int, float))
                and not isinstance(value, bool)
                and math.isfinite(float(value))
                for value in (left, right)
            ):
                raise A47R6ContractError("event endpoint bounds are invalid")
            left, right = float(left) - 100.0, float(right) - 100.0
            if not entry <= left < right or left <= 0:
                raise A47R6ContractError("event endpoint ordering is invalid")
            rows.append(
                PartialRow(source, cell, prefixes[cell], entry, left, right, None, True)
            )
        else:
            censor = record.get("right_censor_bound")
            if (
                isinstance(censor, bool)
                or not isinstance(censor, (int, float))
                or not math.isfinite(float(censor))
            ):
                raise A47R6ContractError("right-censor bound is invalid")
            censor = float(censor) - 100.0
            if censor <= 0 or censor < entry:
                raise A47R6ContractError("right-censor ordering is invalid")
            rows.append(
                PartialRow(
                    source, cell, prefixes[cell], entry, None, None, censor, False
                )
            )
    if len(endpoint_cells) != len(rows):
        raise A47R6ContractError("endpoint key accounting is inconsistent")
    if not rows:
        raise A47R6ContractError("no retained primary at-risk rows")
    return rows, excluded


__all__ = ["A47R6ContractError", "_load_partial_rows_strict"]
