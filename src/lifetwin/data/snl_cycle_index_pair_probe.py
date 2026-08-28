from __future__ import annotations

from pathlib import Path
from typing import Any, Iterable, Mapping

import numpy as np
import pandas as pd

from lifetwin.data.snl_local_snapshot import inventory_snl_lfp_pairs
from lifetwin.data.snapshot_manifest import verify_snapshot_manifest


SNL_CYCLE_INDEX_PAIR_PROBE_SCHEMA_VERSION = (
    "lifetwin.snl_cycle_index_pair_probe.v0.1"
)


class SNLCycleIndexPairProbeError(ValueError):
    """Raised when a cycle-index-only pair probe cannot fail closed."""


def _validated_integer_values(values: Iterable[Any], *, context: str) -> np.ndarray:
    numeric = pd.to_numeric(pd.Series(values), errors="coerce")
    if numeric.isna().any() or (~np.isfinite(numeric)).any():
        raise SNLCycleIndexPairProbeError(
            f"{context} Cycle_Index contains non-finite values"
        )
    array = numeric.to_numpy(dtype=float)
    if not np.allclose(array, np.round(array), rtol=0.0, atol=0.0):
        raise SNLCycleIndexPairProbeError(
            f"{context} Cycle_Index contains non-integral values"
        )
    return array.astype(np.int64)


def _read_cycle_data_sequence(path: Path) -> tuple[list[int], int]:
    frame = pd.read_csv(
        path,
        usecols=["Cycle_Index"],
        encoding="utf-8-sig",
    )
    integer = _validated_integer_values(
        frame["Cycle_Index"], context=path.name
    )
    if not len(integer):
        raise SNLCycleIndexPairProbeError(f"{path.name} is empty")
    return integer.tolist(), len(integer)


def _read_timeseries_block_sequence(
    path: Path, *, chunksize: int
) -> tuple[list[int], int]:
    if chunksize <= 0:
        raise SNLCycleIndexPairProbeError("chunksize must be positive")
    blocks: list[int] = []
    row_count = 0
    previous: int | None = None
    for chunk in pd.read_csv(
        path,
        usecols=["Cycle_Index"],
        encoding="utf-8-sig",
        chunksize=chunksize,
    ):
        integer = _validated_integer_values(
            chunk["Cycle_Index"], context=path.name
        )
        row_count += len(integer)
        for current_value in integer:
            current = int(current_value)
            if previous is None or current != previous:
                blocks.append(current)
                previous = current
    if row_count == 0:
        raise SNLCycleIndexPairProbeError(f"{path.name} is empty")
    return blocks, row_count


def probe_snl_cycle_index_pairs(
    root: str | Path,
    manifest: Mapping[str, Any],
    *,
    chunksize: int = 500_000,
) -> dict[str, Any]:
    """Compare cycle-summary rows with timeseries Cycle_Index blocks only."""

    source_root = Path(root)
    verify_snapshot_manifest(source_root, manifest)
    identities = inventory_snl_lfp_pairs(source_root)
    by_cell: dict[str, dict[str, Path]] = {}
    for identity in identities:
        by_cell.setdefault(identity.physical_cell_id, {})[identity.file_kind] = (
            source_root / identity.relative_path
        )

    cells: list[dict[str, Any]] = []
    total_cycle_data_rows = 0
    total_timeseries_rows = 0
    exact_sequence_match_count = 0
    exact_unique_set_match_count = 0
    for cell_id, paths in sorted(by_cell.items()):
        cycle_sequence, cycle_row_count = _read_cycle_data_sequence(
            paths["cycle_data"]
        )
        block_sequence, timeseries_row_count = _read_timeseries_block_sequence(
            paths["timeseries"], chunksize=chunksize
        )
        sequence_matches = cycle_sequence == block_sequence
        unique_sets_match = set(cycle_sequence) == set(block_sequence)
        total_cycle_data_rows += cycle_row_count
        total_timeseries_rows += timeseries_row_count
        exact_sequence_match_count += int(sequence_matches)
        exact_unique_set_match_count += int(unique_sets_match)
        cells.append(
            {
                "physical_cell_id": cell_id,
                "cycle_data_row_count": cycle_row_count,
                "timeseries_row_count": timeseries_row_count,
                "timeseries_cycle_block_count": len(block_sequence),
                "cycle_data_unique_index_count": len(set(cycle_sequence)),
                "timeseries_unique_index_count": len(set(block_sequence)),
                "exact_ordered_sequence_match": sequence_matches,
                "exact_unique_index_set_match": unique_sets_match,
                "cycle_data_repeated_block_count": (
                    cycle_row_count - len(set(cycle_sequence))
                ),
                "timeseries_repeated_block_count": (
                    len(block_sequence) - len(set(block_sequence))
                ),
            }
        )

    cell_count = len(cells)
    return {
        "schema_version": SNL_CYCLE_INDEX_PAIR_PROBE_SCHEMA_VERSION,
        "snapshot_id": manifest["snapshot_id"],
        "campaign_id": manifest["campaign_id"],
        "source_family_id": manifest["source_family_id"],
        "physical_cell_count": cell_count,
        "exact_ordered_sequence_match_count": exact_sequence_match_count,
        "exact_unique_index_set_match_count": exact_unique_set_match_count,
        "all_ordered_sequences_match": exact_sequence_match_count == cell_count,
        "all_unique_index_sets_match": exact_unique_set_match_count == cell_count,
        "total_cycle_data_rows": total_cycle_data_rows,
        "total_timeseries_rows": total_timeseries_rows,
        "cells": cells,
        "assertions": {
            "snapshot_verified_before_probe": True,
            "only_cycle_index_column_parsed": True,
            "cycle_data_capacity_or_voltage_column_parse_count": 0,
            "timeseries_capacity_voltage_current_or_time_column_parse_count": 0,
            "individual_l80_or_followup_materialized": False,
            "model_training_performed": False,
            "training_authorized": False,
        },
    }
