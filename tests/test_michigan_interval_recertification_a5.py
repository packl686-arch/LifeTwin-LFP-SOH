from __future__ import annotations

import csv
from pathlib import Path

from lifetwin.data.michigan_interval_recertification_a5 import (
    load_michigan_a5_records,
)


def test_michigan_recertification_uses_stored_visits_and_exact_p100(
    tmp_path: Path,
) -> None:
    cell_path = tmp_path / "cells.csv"
    with cell_path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(
            stream,
            fieldnames=["cell_id", "campaign_id", "reference_capacity_ah"],
        )
        writer.writeheader()
        writer.writerow({"cell_id": "cell-1", "campaign_id": "campaign", "reference_capacity_ah": 2.0})
    capacity_path = tmp_path / "capacity.csv"
    with capacity_path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(
            stream,
            fieldnames=[
                "cell_id",
                "stored_cycle_number",
                "capacity_eligible",
                "published_capacity_ah",
            ],
        )
        writer.writeheader()
        values = {cycle: 2.0 for cycle in range(1, 11)}
        values.update({100: 1.9, 110: 1.5, 120: 1.4})
        for cycle, capacity in values.items():
            writer.writerow(
                {
                    "cell_id": "cell-1",
                    "stored_cycle_number": cycle,
                    "capacity_eligible": True,
                    "published_capacity_ah": capacity,
                }
            )
    records = load_michigan_a5_records(
        capacity_path, cell_path, expected_cell_count=1
    )
    primary = records[0]["variants"]["primary_80"]
    assert primary["left_bound_coordinate"] == 100
    assert primary["right_bound_coordinate"] == 110
