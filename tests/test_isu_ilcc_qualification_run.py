from __future__ import annotations

from datetime import datetime, timedelta
import json
from pathlib import Path
import zipfile

from lifetwin.data.isu_ilcc_qualification_run import run_isu_ilcc_landmark_pass
from scripts.qualify_isu_ilcc_snapshot import build_summary_rows
from scripts.validate_early_cycle_qualification import EXPECTED_COLUMNS


def _double_encoded(value: object) -> bytes:
    return json.dumps(json.dumps(value)).encode("utf-8")


def _timestamp(day: int, hour: int = 0) -> str:
    return (datetime(2024, 1, 1) + timedelta(days=day, hours=hour)).isoformat()


def _cycling(*, cycles: int, missing_position: int | None = None) -> dict[str, object]:
    discharge = [0.25] * cycles
    if missing_position is not None:
        discharge[missing_position - 1] = []
    starts = [_timestamp(index) for index in range(1, cycles + 1)]
    stops = [_timestamp(index, 1) for index in range(1, cycles + 1)]
    return {
        "capacity_discharge": discharge,
        "capacity_charge": [0.25] * cycles,
        "QV_discharge": {"ignored": list(range(1000))},
        "QV_charge": {},
        "start_stop_time": {},
        "time_series_discharge": {"start": starts, "stop": stops},
        "time_series_charge": {"start": starts, "stop": stops},
    }


def _rpt(*, crossing: bool) -> dict[str, object]:
    mapped = [0, 40, 80, 120, 150]
    capacities = [0.25, 0.25, 0.25, 0.19 if crossing else 0.25, 0.19 if crossing else 0.25]
    starts = [_timestamp(0) if cycle == 0 else _timestamp(cycle, 2) for cycle in mapped]
    stops = [_timestamp(0, 1) if cycle == 0 else _timestamp(cycle, 3) for cycle in mapped]
    return {
        "capacity_discharge_C_5": capacities,
        "capacity_charge_C_5": capacities,
        "capacity_discharge_C_2": capacities,
        "capacity_charge_C_2": capacities,
        "QV_discharge_C_5": {},
        "QV_charge_C_5": {},
        "QV_discharge_C_2": {},
        "QV_charge_C_2": {},
        "start_stop_time": {"start": starts, "stop": stops},
    }


def _write_archives(root: Path) -> tuple[Path, Path]:
    cycling_path = root / "Cycling_json.zip"
    rpt_path = root / "RPT_json.zip"
    cycling_payloads = {
        "observed.json": _cycling(cycles=150),
        "censored.json": _cycling(cycles=150),
        "missing75.json": _cycling(cycles=150, missing_position=75),
    }
    rpt_payloads = {
        "observed.json": _rpt(crossing=True),
        "censored.json": _rpt(crossing=False),
        "missing75.json": _rpt(crossing=True),
    }
    with zipfile.ZipFile(cycling_path, "w", zipfile.ZIP_DEFLATED) as archive:
        for name, payload in cycling_payloads.items():
            archive.writestr(name, _double_encoded(payload))
    with zipfile.ZipFile(rpt_path, "w", zipfile.ZIP_DEFLATED) as archive:
        for name, payload in rpt_payloads.items():
            archive.writestr(name, _double_encoded(payload))
        archive.writestr("closed.m", "never execute")
    return cycling_path, rpt_path


def test_independent_landmark_passes_keep_counts_and_prefix_grids(tmp_path: Path) -> None:
    cycling_path, rpt_path = _write_archives(tmp_path)
    p50 = run_isu_ilcc_landmark_pass(
        cycling_path,
        rpt_path,
        landmark_cycle=50,
        expected_identity_count=3,
        raw_chunk_size=128,
    )
    p100 = run_isu_ilcc_landmark_pass(
        cycling_path,
        rpt_path,
        landmark_cycle=100,
        expected_identity_count=3,
        raw_chunk_size=128,
    )

    assert p50.physical_cells_total == 3
    assert p50.prefix_complete_count == 3
    assert p50.observed_l80_count == 2
    assert p50.right_censored_count == 1
    assert p50.released_prefix_row_count == 150
    assert p100.prefix_complete_count == 2
    assert p100.prefix_incomplete_count == 1
    assert p100.observed_l80_count == 1
    assert p100.right_censored_count == 1
    assert p100.released_prefix_row_count == 200
    assert len(p50.observed_l80_identities & p100.observed_l80_identities) == 1
    assert p50.cycling_stream["member_count"] == 3
    assert p100.rpt_stream["member_count"] == 3


def test_progress_callback_receives_only_ordinals(tmp_path: Path) -> None:
    cycling_path, rpt_path = _write_archives(tmp_path)
    progress: list[tuple[int, int]] = []
    run_isu_ilcc_landmark_pass(
        cycling_path,
        rpt_path,
        landmark_cycle=50,
        expected_identity_count=3,
        raw_chunk_size=128,
        progress=lambda ordinal, total: progress.append((ordinal, total)),
    )

    assert progress == [(1, 3), (2, 3), (3, 3)]


def test_summary_rows_follow_frozen_aggregate_schema(tmp_path: Path) -> None:
    cycling_path, rpt_path = _write_archives(tmp_path)
    passes = {
        landmark: run_isu_ilcc_landmark_pass(
            cycling_path,
            rpt_path,
            landmark_cycle=landmark,
            expected_identity_count=3,
            raw_chunk_size=128,
        )
        for landmark in (50, 100)
    }
    rows = build_summary_rows(
        passes,
        common_observed_count=1,
        qualification_pass=False,
        manifest_sha256="a" * 64,
        generated_at_utc="2026-08-22T00:00:00.000Z",
    )

    assert len(rows) == 2
    assert all(tuple(row) == EXPECTED_COLUMNS for row in rows)
    assert {row["prefix_p"] for row in rows} == {"50", "100"}
    assert all(row["qualification_pass"] == "false" for row in rows)
    assert all(
        row["common_p50_p100_observed_l80_count"] == "1" for row in rows
    )
