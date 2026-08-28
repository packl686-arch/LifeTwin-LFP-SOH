"""Mechanical A5 interval recertification of the disclosed Michigan source."""

from __future__ import annotations

import csv
import math
from pathlib import Path
from typing import Any

import numpy as np

from lifetwin.data.interval_endpoint_variants_a5 import (
    CapacityVisit,
    derive_four_a5_variants,
)


def _bool(value: str) -> bool:
    normalized = value.strip().lower()
    if normalized not in {"true", "false"}:
        raise ValueError(f"unexpected boolean: {value}")
    return normalized == "true"


def load_michigan_a5_records(
    capacity_path: Path,
    cell_path: Path,
    *,
    expected_cell_count: int = 40,
) -> list[dict[str, Any]]:
    with cell_path.open(encoding="utf-8", newline="") as stream:
        cell_rows = list(csv.DictReader(stream))
    if len(cell_rows) != expected_cell_count:
        raise ValueError("Michigan cell count drifted")
    metadata = {row["cell_id"]: row for row in cell_rows}
    if len(metadata) != len(cell_rows):
        raise ValueError("Michigan cell ids are not unique")
    visits_by_cell: dict[str, list[CapacityVisit]] = {cell_id: [] for cell_id in metadata}
    with capacity_path.open(encoding="utf-8", newline="") as stream:
        for row in csv.DictReader(stream):
            cell_id = row["cell_id"]
            if cell_id not in visits_by_cell:
                raise ValueError("Michigan capacity row has unknown cell")
            if not _bool(row["capacity_eligible"]):
                continue
            coordinate = int(row["stored_cycle_number"])
            capacity = float(row["published_capacity_ah"])
            if coordinate < 1 or not math.isfinite(capacity) or capacity <= 0:
                raise ValueError("Michigan eligible capacity row is invalid")
            visits_by_cell[cell_id].append(CapacityVisit(coordinate, capacity))
    records: list[dict[str, Any]] = []
    for cell_id in sorted(metadata):
        row = metadata[cell_id]
        visits = visits_by_cell[cell_id]
        by_cycle = {item.coordinate: item.capacity_Ah for item in visits}
        if len(by_cycle) != len(visits):
            raise ValueError("Michigan eligible cycle coordinate duplicated")
        reference_values = [by_cycle[index] for index in range(1, 11) if index in by_cycle]
        if len(reference_values) < 5:
            raise ValueError("Michigan reference observations below five")
        reference = float(np.median(reference_values))
        historical_reference = float(row["reference_capacity_ah"])
        if not math.isclose(reference, historical_reference, rel_tol=0.0, abs_tol=1e-12):
            raise ValueError("Michigan reference capacity differs from frozen A3 output")
        variants = derive_four_a5_variants(visits, reference_capacity_Ah=reference)
        records.append(
            {
                "source_family_id": "MICHIGAN_BATTERY_LAB_NMC",
                "campaign_id": row["campaign_id"],
                "cell_id": cell_id,
                "measurement_class": (
                    "BatteryLife_v11_published_standardized_discharge_capacity"
                ),
                "coordinate_class": (
                    "BatteryLife_v11_published_standardized_post_cleaning_cycle_coordinate"
                ),
                "post_result_recertification": True,
                "reference_capacity_Ah": reference,
                "valid_capacity_visit_count": len(visits),
                "variants": {
                    name: endpoint.to_dict() for name, endpoint in variants.items()
                },
            }
        )
    return records


def _summary(records: list[dict[str, Any]], variant: str) -> dict[str, object]:
    endpoints = [record["variants"][variant] for record in records]
    at_risk = [item for item in endpoints if item["at_risk"]]
    events = [item for item in at_risk if item["censor_type"] == "interval"]
    censored = [item for item in at_risk if item["censor_type"] == "right"]
    widths = np.asarray([item["event_interval_width"] for item in events], dtype=float)
    recovered = [item for item in at_risk if item["first_crossing_recovery_observed"]]
    return {
        "endpoint_id": endpoints[0]["endpoint_id"],
        "p100_at_risk_count": len(at_risk),
        "p100_interval_event_count": len(events),
        "p100_right_censor_count": len(censored),
        "first_crossing_recovery_count": len(recovered),
        "first_crossing_recovery_fraction_among_at_risk": (
            len(recovered) / len(at_risk) if at_risk else None
        ),
        "interval_width_median": float(np.median(widths)) if widths.size else None,
        "interval_width_q90": float(np.quantile(widths, 0.9)) if widths.size else None,
        "interval_width_max": float(np.max(widths)) if widths.size else None,
        "support_status": (
            "sufficient_25_25"
            if len(at_risk) >= 25 and len(events) >= 25
            else "insufficient_25_25"
        ),
    }


def aggregate_michigan_a5(records: list[dict[str, Any]]) -> dict[str, object]:
    variants = {
        name: _summary(records, name)
        for name in ("primary_80", "persistence_80", "threshold_79", "threshold_81")
    }
    primary_support = variants["primary_80"]["support_status"]
    return {
        "run_id": "MICHIGAN_INTERVAL_RECERTIFICATION_A5_A1",
        "execution_status": "completed",
        "computation_status": "completed",
        "scientific_gate_status": (
            "passed_support_gate"
            if primary_support == "sufficient_25_25"
            else "failed_support_gate"
        ),
        "support_status": primary_support,
        "source_family_id": "MICHIGAN_BATTERY_LAB_NMC",
        "role": "development_only",
        "cell_count": len(records),
        "post_result_mechanical_recertification": True,
        "variants": variants,
        "training_authorized": False,
    }
