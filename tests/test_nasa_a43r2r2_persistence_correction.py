from __future__ import annotations

import json
from pathlib import Path


def _rows() -> list[dict[str, object]]:
    path = Path("research/early_cycle_shift/q1_v2_outputs/nasa_a43r2r2r1a1/per_cell_persistence_status.json")
    return json.loads(path.read_text(encoding="utf-8"))["rows"]


def test_persistence_status_cross_tab_is_recomputed_from_rows() -> None:
    rows = _rows()
    counts: dict[str, int] = {}
    for row in rows:
        status = row["persistence_confirmation_status"]
        counts[status] = counts.get(status, 0) + 1
    assert len(rows) == 34
    assert counts == {
        "confirmed_low": 3,
        "no_next_valid_observation": 1,
        "not_applicable": 30,
    }
    assert counts.get("confirmed_recovery", 0) == 0
    crossing = [row for row in rows if row["any_first_crossing"]]
    assert {row["cell_id"] for row in crossing} == {"B0005", "B0007", "B0033", "B0054"}
    assert {row["cell_id"] for row in crossing if row["persistence_confirmation_status"] == "no_next_valid_observation"} == {"B0054"}
    assert {row["cell_id"] for row in crossing if row["recovery_after_single_crossing"]} == {"B0033"}


def test_correction_is_diagnostic_only() -> None:
    aggregate = json.loads(
        Path("research/early_cycle_shift/q1_v2_outputs/nasa_a43r2r2r1a1/persistence_status_aggregate.json")
        .read_text(encoding="utf-8")
    )
    assert aggregate["flow_conservation"] == (
        "34 = 4 first-crossing + 30 no-first-crossing; "
        "4 = 3 confirmed_low + 0 confirmed_recovery + 1 no_next_valid_observation"
    )
    assert aggregate["recovery_after_confirmed_crossing_count"] == 1
    assert aggregate["support_qualification_increment"] == 0
    assert aggregate["endpoint_events_created"] is False
