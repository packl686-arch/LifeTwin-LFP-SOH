"""Post-result mechanical A6 interval recertification of MATR development data."""

from __future__ import annotations

from collections import Counter
from pathlib import Path
from typing import Sequence

import numpy as np

from lifetwin.data.beep import BeepSummaryRecord, read_beep_summary
from lifetwin.data.interval_endpoint_variants_a5 import (
    CapacityVisit,
    derive_four_a5_variants,
)
from lifetwin.data.matr_prefix_release import (
    MATR_CAMPAIGN_ID,
    MATR_NOMINAL_CAPACITY_AH,
    MATR_SOURCE_FAMILY_ID,
    MatrExpectedCell,
    _capacities_from_segments,
    _load_expected_cells,
)


VARIANTS = ("primary_80", "persistence_80", "threshold_79", "threshold_81")


def derive_matr_a6_record(
    capacities: Sequence[float], *, physical_cell_id: str
) -> dict[str, object]:
    visits = [
        CapacityVisit(coordinate=index, capacity_Ah=float(capacity))
        for index, capacity in enumerate(capacities, start=1)
    ]
    variants = derive_four_a5_variants(
        visits,
        reference_capacity_Ah=MATR_NOMINAL_CAPACITY_AH,
        landmark_coordinate=100,
    )
    return {
        "source_family_id": MATR_SOURCE_FAMILY_ID,
        "campaign_id": MATR_CAMPAIGN_ID,
        "physical_cell_id": physical_cell_id,
        "measurement_class": "BEEP_summary_per_recorded_cycle_discharge_capacity_Ah",
        "coordinate_class": "one_based_chronological_concatenated_BEEP_summary_position",
        "reference_capacity_Ah": MATR_NOMINAL_CAPACITY_AH,
        "reference_rule": "published_fixed_nominal_1p1_Ah",
        "valid_capacity_visit_count": len(visits),
        "post_result_mechanical_recertification": True,
        "variants": {name: endpoint.to_dict() for name, endpoint in variants.items()},
    }


def load_matr_a6_records(
    source_directory: str | Path,
    assignment_path: str | Path,
) -> list[dict[str, object]]:
    source = Path(source_directory)
    expected_cells: Sequence[MatrExpectedCell] = _load_expected_cells(assignment_path)
    records: list[dict[str, object]] = []
    for expected in expected_cells:
        segments: list[BeepSummaryRecord] = []
        for filename in expected.source_files:
            path = source / filename
            if not path.is_file() or path.is_symlink():
                raise ValueError(f"MATR segment is missing or unsafe: {filename}")
            segments.append(read_beep_summary(path, hash_source=False))
        capacities = _capacities_from_segments(segments, expected=expected)
        records.append(
            derive_matr_a6_record(
                capacities,
                physical_cell_id=expected.physical_cell_id,
            )
        )
    if len(records) != 135:
        raise ValueError("MATR A6 recertification must conserve 135 physical cells")
    return records


def _summary(records: Sequence[dict[str, object]], variant: str) -> dict[str, object]:
    endpoints = [record["variants"][variant] for record in records]  # type: ignore[index]
    at_risk = [item for item in endpoints if item["at_risk"]]  # type: ignore[index]
    events = [item for item in at_risk if item["censor_type"] == "interval"]  # type: ignore[index]
    censored = [item for item in at_risk if item["censor_type"] == "right"]  # type: ignore[index]
    widths = np.asarray([item["event_interval_width"] for item in events], dtype=float)  # type: ignore[index]
    states = Counter(str(item["state"]) for item in endpoints)  # type: ignore[index]
    return {
        "p100_at_risk_count": len(at_risk),
        "p100_interval_event_count": len(events),
        "p100_right_censor_count": len(censored),
        "first_crossing_recovery_count": sum(
            bool(item["first_crossing_recovery_observed"]) for item in at_risk  # type: ignore[index]
        ),
        "qualification_state_counts": dict(sorted(states.items())),
        "qualification_state_count_sum": sum(states.values()),
        "interval_width_median": float(np.median(widths)) if widths.size else None,
        "interval_width_q90": float(np.quantile(widths, 0.9)) if widths.size else None,
        "interval_width_max": float(np.max(widths)) if widths.size else None,
        "support_status": (
            "sufficient_25_25"
            if len(at_risk) >= 25 and len(events) >= 25
            else "insufficient_25_25"
        ),
    }


def aggregate_matr_a6(records: Sequence[dict[str, object]]) -> dict[str, object]:
    if len(records) != 135:
        raise ValueError("MATR aggregate requires 135 records")
    variants = {name: _summary(records, name) for name in VARIANTS}
    for result in variants.values():
        if result["qualification_state_count_sum"] != 135:
            raise ValueError("MATR endpoint-state count conservation failed")
    primary = variants["primary_80"]
    support = str(primary["support_status"])
    return {
        "run_id": "MATR_INTERVAL_RECERTIFICATION_A6_A1",
        "execution_status": "completed",
        "computation_status": "completed",
        "scientific_gate_status": (
            "passed_support_gate"
            if support == "sufficient_25_25"
            else "failed_support_gate"
        ),
        "support_status": support,
        "source_family_id": MATR_SOURCE_FAMILY_ID,
        "role": "development_only",
        "physical_cell_count": len(records),
        "post_result_mechanical_recertification": True,
        "variants": variants,
        "training_authorized": False,
    }

