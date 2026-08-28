from __future__ import annotations

import csv
import io
from pathlib import Path
import zipfile

from lifetwin.data.tongji_qualification import TONGJI_EXPECTED_HEADER
from lifetwin.data.tongji_qualification_run import run_tongji_landmark_pass
from scripts.qualify_tongji_snapshot import build_summary_rows
from scripts.validate_early_cycle_qualification import EXPECTED_COLUMNS


ARCHIVES = {
    "Dataset_1_NCA_battery.zip": ("nca", 3500.0, 2800.0),
    "Dataset_2_NCM_battery.zip": ("ncm", 3500.0, 2800.0),
    "Dataset_3_NCM_NCA_battery.zip": ("blend", 2500.0, 2000.0),
}


def _payload(
    *, q_ref: float, crossing_cycle: int | None, missing_cycle: int | None = None
) -> bytes:
    stream = io.StringIO(newline="")
    writer = csv.writer(stream)
    writer.writerow(TONGJI_EXPECTED_HEADER)
    threshold = 0.8 * q_ref
    for cycle in range(1, 151):
        if cycle == missing_cycle:
            continue
        capacity = threshold if crossing_cycle and cycle >= crossing_cycle else q_ref
        writer.writerow(
            ["x", "x", "x", "x", capacity, "x", "x", "x", cycle]
        )
    return stream.getvalue().encode("utf-8")


def _write_archives(root: Path) -> tuple[dict[str, Path], dict[str, dict[str, object]]]:
    paths: dict[str, Path] = {}
    rules: dict[str, dict[str, object]] = {}
    for name, (stratum, q_ref, threshold) in ARCHIVES.items():
        path = root / name
        with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as archive:
            archive.writestr(
                "nested/observed.csv",
                _payload(q_ref=q_ref, crossing_cycle=110),
            )
            archive.writestr(
                "nested/censored.csv",
                _payload(q_ref=q_ref, crossing_cycle=None),
            )
            archive.writestr(
                "nested/missing75.csv",
                _payload(q_ref=q_ref, crossing_cycle=110, missing_cycle=75),
            )
        paths[name] = path
        rules[name] = {
            "stratum_id": stratum,
            "q_ref_mah": q_ref,
            "l80_threshold_mah": threshold,
        }
    return paths, rules


def test_independent_landmark_passes_preserve_counts(tmp_path: Path) -> None:
    paths, rules = _write_archives(tmp_path)
    expected = {name: 3 for name in ARCHIVES}
    p50 = run_tongji_landmark_pass(
        paths,
        rules,
        landmark_cycle=50,
        expected_identity_counts=expected,
    )
    p100 = run_tongji_landmark_pass(
        paths,
        rules,
        landmark_cycle=100,
        expected_identity_counts=expected,
    )

    assert p50.physical_cells_total == 9
    assert p50.prefix_complete_count == 9
    assert p50.observed_l80_count == 6
    assert p50.right_censored_count == 3
    assert p100.prefix_complete_count == 6
    assert p100.prefix_incomplete_count == 3
    assert p100.observed_l80_count == 3
    assert p100.right_censored_count == 3
    assert len(p50.observed_l80_identities & p100.observed_l80_identities) == 3
    assert p50.stream_audit["members_drained_to_eof"] == 9
    assert p100.stream_audit["all_members_drained_to_eof"] is True


def test_progress_callback_receives_only_ordinals(tmp_path: Path) -> None:
    paths, rules = _write_archives(tmp_path)
    progress: list[tuple[int, int]] = []
    run_tongji_landmark_pass(
        paths,
        rules,
        landmark_cycle=50,
        expected_identity_counts={name: 3 for name in ARCHIVES},
        progress=lambda ordinal, total: progress.append((ordinal, total)),
    )

    assert progress == [(ordinal, 9) for ordinal in range(1, 10)]


def test_summary_rows_follow_frozen_aggregate_schema(tmp_path: Path) -> None:
    paths, rules = _write_archives(tmp_path)
    passes = {
        landmark: run_tongji_landmark_pass(
            paths,
            rules,
            landmark_cycle=landmark,
            expected_identity_counts={name: 3 for name in ARCHIVES},
        )
        for landmark in (50, 100)
    }
    rows = build_summary_rows(
        passes,
        common_observed_count=3,
        qualification_pass=False,
        manifest_sha256="a" * 64,
        generated_at_utc="2026-08-23T00:00:00.000Z",
    )

    assert len(rows) == 2
    assert all(tuple(row) == EXPECTED_COLUMNS for row in rows)
    assert {row["prefix_p"] for row in rows} == {"50", "100"}
    assert all(row["qualification_pass"] == "false" for row in rows)
