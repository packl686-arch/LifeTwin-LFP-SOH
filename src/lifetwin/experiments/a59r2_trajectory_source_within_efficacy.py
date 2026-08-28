"""A59R2 forward correction for incomplete released prefix records.

The A59R1 run correctly failed closed when it encountered released records with
fewer than 100 observations.  A59R2 makes that outcome-free eligibility rule
explicit: incomplete prefixes are retained in an exclusion ledger and are not
silently converted into endpoint failures.  The fitted diagnostic remains the
same A59R1 source-within trajectory comparison on complete prefixes only.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

from lifetwin.experiments.a59_trajectory_source_within_efficacy import (
    A59ContractError,
    A59ModelError,
    EARLY_FEATURE_NAMES,
    TRAJECTORY_FEATURE_NAMES,
    Row,
    _prefix_features,
    _finite,
    iter_json_objects,
    run_source,
    sha256,
)


def feature_records(rows: list[Row]) -> list[dict[str, Any]]:
    """Export only anonymized prefix-derived feature metadata."""

    records = []
    for row in sorted(rows, key=lambda item: item.cell):
        records.append(
            {
                "source_family_id": row.source,
                "anonymous_cell_key": row.cell,
                "early10_feature_names": list(EARLY_FEATURE_NAMES),
                "early10_features": list(row.early_features),
                "trajectory_feature_names": list(TRAJECTORY_FEATURE_NAMES),
                "trajectory_features": list(row.trajectory_features),
                "prefix_positions_used": [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 50, 100],
                "endpoint_or_suffix_values_exported": False,
            }
        )
    return records


def load_rows(
    prefix_path: Path, endpoint_path: Path, source: str
) -> tuple[list[Row], dict[str, Any]]:
    """Load complete prefixes and emit explicit outcome-free exclusions."""

    prefixes: dict[str, tuple[tuple[float, ...], tuple[float, ...]]] = {}
    prefix_ids: set[str] = set()
    excluded: list[dict[str, Any]] = []
    for record_index, record in enumerate(iter_json_objects(prefix_path)):
        cell = record.get("anonymous_cell_key")
        if not isinstance(cell, str) or not cell or cell in prefix_ids:
            raise A59ContractError("prefix identity missing, invalid, or duplicated")
        if record.get("source_family_id") != source:
            raise A59ContractError("prefix source_family_id does not equal bound source")
        prefix_ids.add(cell)
        observations = record.get("prefix_observations")
        if not isinstance(observations, list):
            raise A59ContractError("prefix_observations must be a list")
        if len(observations) != 100:
            excluded.append(
                {
                    "anonymous_cell_key": cell,
                    "record_index": record_index,
                    "exclusion_reason": "prefix_incomplete_before_landmark",
                    "observed_prefix_length": len(observations),
                    "endpoint_or_suffix_values_exported": False,
                }
            )
            continue
        prefixes[cell] = _prefix_features(record, source=source)

    endpoints: dict[str, dict[str, Any]] = {}
    non_primary = 0
    for record_index, record in enumerate(iter_json_objects(endpoint_path)):
        if record.get("source_family_id") != source:
            raise A59ContractError("endpoint source_family_id does not equal bound source")
        if record.get("endpoint_variant_id") != "primary_80":
            non_primary += 1
            continue
        cell = record.get("anonymous_cell_key")
        if not isinstance(cell, str) or not cell or cell in endpoints:
            raise A59ContractError("primary endpoint identity missing, invalid, or duplicated")
        if not isinstance(record.get("at_risk"), bool) or not isinstance(record.get("event_observed"), bool):
            raise A59ContractError("endpoint booleans must be strict JSON booleans")
        endpoints[cell] = record
    if set(endpoints) != prefix_ids:
        raise A59ContractError("prefix and primary endpoint identity sets differ")

    rows: list[Row] = []
    excluded_not_risk = 0
    for cell, endpoint in endpoints.items():
        if cell not in prefixes:
            continue
        if endpoint["at_risk"] is not True:
            excluded_not_risk += 1
            continue
        entry = _finite(endpoint.get("entry_remaining_coordinate"), name="entry_remaining_coordinate")
        if entry < 0.0:
            raise A59ContractError("entry coordinate must be non-negative")
        if endpoint["event_observed"]:
            left_abs = _finite(endpoint.get("left_bound_coordinate"), name="left_bound_coordinate")
            right_abs = _finite(endpoint.get("right_bound_coordinate"), name="right_bound_coordinate")
            left = max(entry, left_abs - 100.0)
            right = right_abs - 100.0
            if not (right > left and right > 0.0):
                raise A59ContractError("event interval is not identifiable after entry")
            rows.append(Row(source, cell, *prefixes[cell], entry, left, right, None, True))
        else:
            censor_abs = _finite(endpoint.get("right_censor_bound"), name="right_censor_bound")
            censor = censor_abs - 100.0
            if not (censor >= entry and censor > 0.0):
                raise A59ContractError("right-censor bound is not after entry")
            rows.append(Row(source, cell, *prefixes[cell], entry, None, None, censor, False))
    if not rows:
        raise A59ContractError(f"{source} produced no complete-prefix at-risk rows")
    return rows, {
        "prefix_count_total": len(prefix_ids),
        "prefix_count_complete": len(prefixes),
        "prefix_incomplete_exclusion_count": len(excluded),
        "prefix_incomplete_exclusions": excluded,
        "primary_endpoint_count": len(endpoints),
        "non_primary_endpoint_count": non_primary,
        "not_at_risk_complete_prefix_count": excluded_not_risk,
        "at_risk_complete_prefix_count": len(rows),
    }


__all__ = [
    "A59ContractError",
    "A59ModelError",
    "EARLY_FEATURE_NAMES",
    "TRAJECTORY_FEATURE_NAMES",
    "Row",
    "iter_json_objects",
    "load_rows",
    "run_source",
    "feature_records",
    "sha256",
]
