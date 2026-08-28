from __future__ import annotations

from collections import Counter
from pathlib import Path
from typing import Any, Mapping

import numpy as np
import pandas as pd

from lifetwin.data.snl_local_snapshot import inventory_snl_lfp_pairs
from lifetwin.data.snapshot_manifest import verify_snapshot_manifest


SNL_CYCLE_INDEX_PROBE_SCHEMA_VERSION = "lifetwin.snl_cycle_index_probe.v0.1"


class SNLCycleIndexProbeError(ValueError):
    """Raised when a cycle-index-only structural probe cannot fail closed."""


def probe_snl_cycle_indices(
    root: str | Path,
    manifest: Mapping[str, Any],
) -> dict[str, Any]:
    """Inspect only Cycle_Index structure after a qualification attempt fails."""

    source_root = Path(root)
    verify_snapshot_manifest(source_root, manifest)
    identities = inventory_snl_lfp_pairs(source_root)
    cycle_files = [item for item in identities if item.file_kind == "cycle_data"]

    start_counts: Counter[int] = Counter()
    row_count_counts: Counter[int] = Counter()
    strict_count = 0
    consecutive_count = 0
    duplicate_file_count = 0
    nonincreasing_file_count = 0
    gap_file_count = 0
    total_missing_indices_inside_span = 0
    maximum_forward_gap = 0
    for identity in cycle_files:
        frame = pd.read_csv(
            source_root / identity.relative_path,
            usecols=["Cycle_Index"],
            encoding="utf-8-sig",
        )
        numeric = pd.to_numeric(frame["Cycle_Index"], errors="coerce")
        if numeric.isna().any() or (~np.isfinite(numeric)).any():
            raise SNLCycleIndexProbeError("Cycle_Index contains non-finite values")
        values = numeric.to_numpy(dtype=float)
        if not np.allclose(values, np.round(values), rtol=0.0, atol=0.0):
            raise SNLCycleIndexProbeError("Cycle_Index contains non-integral values")
        integer = values.astype(np.int64)
        if not len(integer):
            raise SNLCycleIndexProbeError("Cycle_Index file is empty")
        differences = np.diff(integer)
        start_counts[int(integer[0])] += 1
        row_count_counts[len(integer)] += 1
        if (differences > 0).all():
            strict_count += 1
        else:
            nonincreasing_file_count += 1
        if len(set(integer.tolist())) != len(integer):
            duplicate_file_count += 1
        if (differences == 1).all():
            consecutive_count += 1
        forward_gaps = differences[differences > 1]
        if len(forward_gaps):
            gap_file_count += 1
            total_missing_indices_inside_span += int((forward_gaps - 1).sum())
            maximum_forward_gap = max(maximum_forward_gap, int(forward_gaps.max()))

    return {
        "schema_version": SNL_CYCLE_INDEX_PROBE_SCHEMA_VERSION,
        "snapshot_id": manifest["snapshot_id"],
        "campaign_id": manifest["campaign_id"],
        "source_family_id": manifest["source_family_id"],
        "cycle_data_file_count": len(cycle_files),
        "start_index_file_counts": [
            {"start_index": key, "file_count": count}
            for key, count in sorted(start_counts.items())
        ],
        "row_count_file_counts": [
            {"row_count": key, "file_count": count}
            for key, count in sorted(row_count_counts.items())
        ],
        "strictly_increasing_file_count": strict_count,
        "consecutive_file_count": consecutive_count,
        "gap_file_count": gap_file_count,
        "duplicate_index_file_count": duplicate_file_count,
        "nonincreasing_or_reset_file_count": nonincreasing_file_count,
        "total_missing_indices_inside_observed_spans": (
            total_missing_indices_inside_span
        ),
        "maximum_forward_index_step": maximum_forward_gap,
        "assertions": {
            "snapshot_verified_before_probe": True,
            "only_cycle_index_column_parsed": True,
            "capacity_or_voltage_column_parse_count": 0,
            "timeseries_numeric_file_parse_count": 0,
            "individual_l80_or_followup_materialized": False,
            "model_training_performed": False,
            "training_authorized": False,
        },
    }
