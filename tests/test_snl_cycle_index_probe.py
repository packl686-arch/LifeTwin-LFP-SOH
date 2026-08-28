from __future__ import annotations

from pathlib import Path

from lifetwin.data.snl_cycle_index_probe import probe_snl_cycle_indices
from lifetwin.data.snl_local_snapshot import build_snl_lfp_local_snapshot_manifest


def _make_snapshot(root: Path, *, with_gap: bool) -> None:
    for index in range(30):
        base = f"SNL_18650_LFP_25C_0-100_0.5-{index + 1}C_a"
        cycle_index = "1\n2\n4\n" if with_gap and index == 0 else "1\n2\n3\n"
        (root / f"{base}_cycle_data.csv").write_text(
            "Cycle_Index,value\n" + "\n".join(f"{item},0" for item in cycle_index.split()) + "\n",
            encoding="utf-8",
        )
        (root / f"{base}_timeseries.csv").write_text(
            "Cycle_Index,value\n1,0\n",
            encoding="utf-8",
        )


def test_cycle_index_probe_distinguishes_gaps_from_resets(tmp_path: Path) -> None:
    _make_snapshot(tmp_path, with_gap=True)
    manifest = build_snl_lfp_local_snapshot_manifest(tmp_path)

    report = probe_snl_cycle_indices(tmp_path, manifest)

    assert report["strictly_increasing_file_count"] == 30
    assert report["consecutive_file_count"] == 29
    assert report["gap_file_count"] == 1
    assert report["duplicate_index_file_count"] == 0
    assert report["nonincreasing_or_reset_file_count"] == 0
    assert report["total_missing_indices_inside_observed_spans"] == 1
    assert report["assertions"]["capacity_or_voltage_column_parse_count"] == 0
