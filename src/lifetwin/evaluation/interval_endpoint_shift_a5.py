"""Paired, post-result endpoint-shift audit for development cohorts."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any, Iterable

import numpy as np


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def read_endpoint_records(path: str | Path) -> list[dict[str, Any]]:
    source = Path(path)
    records: list[dict[str, Any]] = []
    with source.open(encoding="utf-8") as stream:
        for line_number, line in enumerate(stream, start=1):
            if not line.strip():
                continue
            value = json.loads(line)
            if not isinstance(value, dict) or not isinstance(value.get("variants"), dict):
                raise ValueError(f"invalid endpoint record at line {line_number}")
            records.append(value)
    if not records:
        raise ValueError("endpoint record input is empty")
    return records


def _distribution(values: Iterable[float]) -> dict[str, float | int | None]:
    array = np.asarray(list(values), dtype=float)
    if not array.size:
        return {"n": 0, "median": None, "q90_abs": None, "max_abs": None,
                "min_signed": None, "max_signed": None}
    return {
        "n": int(array.size),
        "median": float(np.median(array)),
        "q90_abs": float(np.quantile(np.abs(array), 0.9)),
        "max_abs": float(np.max(np.abs(array))),
        "min_signed": float(np.min(array)),
        "max_signed": float(np.max(array)),
    }


def _paired_comparison(
    records: list[dict[str, Any]],
    *,
    primary_name: str,
    comparator_name: str,
) -> dict[str, object]:
    primary_ids: set[str] = set()
    comparator_ids: set[str] = set()
    both_interval: list[tuple[dict[str, Any], dict[str, Any]]] = []
    classification_changes = 0
    for record in records:
        cell_id = str(record["cell_id"])
        variants = record["variants"]
        primary = variants[primary_name]
        comparator = variants[comparator_name]
        if primary["at_risk"]:
            primary_ids.add(cell_id)
        if comparator["at_risk"]:
            comparator_ids.add(cell_id)
        if primary["at_risk"] and comparator["at_risk"]:
            if primary["censor_type"] != comparator["censor_type"]:
                classification_changes += 1
            if primary["censor_type"] == comparator["censor_type"] == "interval":
                both_interval.append((primary, comparator))
    overlap = primary_ids & comparator_ids
    union = primary_ids | comparator_ids
    left_shifts = [
        float(comparator["left_bound_coordinate"] - primary["left_bound_coordinate"])
        for primary, comparator in both_interval
    ]
    right_shifts = [
        float(comparator["right_bound_coordinate"] - primary["right_bound_coordinate"])
        for primary, comparator in both_interval
    ]
    width_shifts = [
        float(comparator["event_interval_width"] - primary["event_interval_width"])
        for primary, comparator in both_interval
    ]
    changed = sum(
        primary["left_bound_coordinate"] != comparator["left_bound_coordinate"]
        or primary["right_bound_coordinate"] != comparator["right_bound_coordinate"]
        for primary, comparator in both_interval
    )
    return {
        "comparator": comparator_name,
        "primary_risk_set_count": len(primary_ids),
        "comparator_risk_set_count": len(comparator_ids),
        "risk_set_overlap_count": len(overlap),
        "risk_set_primary_only_count": len(primary_ids - comparator_ids),
        "risk_set_comparator_only_count": len(comparator_ids - primary_ids),
        "risk_set_jaccard": len(overlap) / len(union) if union else None,
        "censor_type_change_count_within_overlap": classification_changes,
        "both_interval_count": len(both_interval),
        "changed_interval_count": changed,
        "changed_interval_fraction": changed / len(both_interval) if both_interval else None,
        "left_bound_shift_comparator_minus_primary": _distribution(left_shifts),
        "right_bound_shift_comparator_minus_primary": _distribution(right_shifts),
        "interval_width_shift_comparator_minus_primary": _distribution(width_shifts),
    }


def audit_endpoint_shifts(
    records: list[dict[str, Any]],
    *,
    source_path: str | Path,
    primary_name: str = "primary_80",
    comparators: tuple[str, ...] = ("persistence_80", "threshold_79", "threshold_81"),
) -> dict[str, object]:
    source = Path(source_path)
    ids = [str(record["cell_id"]) for record in records]
    if len(ids) != len(set(ids)):
        raise ValueError("cell ids are not unique")
    variants = set(records[0]["variants"])
    if primary_name not in variants or any(name not in variants for name in comparators):
        raise ValueError("required endpoint variants are missing")
    return {
        "schema_version": "lifetwin.interval_endpoint_shift_audit.a5.v1",
        "analysis_role": "post_result_development_descriptive_sensitivity",
        "source_file": source.as_posix(),
        "source_file_sha256": _sha256(source),
        "cell_count": len(records),
        "primary_endpoint": primary_name,
        "comparisons": {
            name: _paired_comparison(
                records, primary_name=primary_name, comparator_name=name
            )
            for name in comparators
        },
        "model_loss_or_nll_impact_computed": False,
        "model_loss_or_nll_impact_pending_reason": (
            "no_A5_frozen_predictions_exist; endpoint labels cannot be fed back into selection"
        ),
        "training_authorized": False,
    }
