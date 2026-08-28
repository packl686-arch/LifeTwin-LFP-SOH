from __future__ import annotations

from pathlib import Path

from lifetwin.data.snl_cycle_index_pair_probe import (
    probe_snl_cycle_index_pairs,
)
from lifetwin.data.snl_local_snapshot import (
    build_snl_lfp_local_snapshot_manifest,
)


def _make_snapshot(root: Path, *, mismatch: bool) -> None:
    for index in range(30):
        base = f"SNL_18650_LFP_25C_0-100_0.5-{index + 1}C_a"
        cycle_values = [1, 2, 4, 1, 2] if index == 0 else [1, 2, 4]
        timeseries_values = cycle_values.copy()
        if mismatch and index == 0:
            timeseries_values[-1] = 3
        (root / f"{base}_cycle_data.csv").write_text(
            "Cycle_Index,value\n"
            + "".join(f"{item},0\n" for item in cycle_values),
            encoding="utf-8",
        )
        (root / f"{base}_timeseries.csv").write_text(
            "Cycle_Index,value\n"
            + "".join(
                f"{item},0\n{item},0\n" for item in timeseries_values
            ),
            encoding="utf-8",
        )


def test_pair_probe_preserves_ordered_reset_blocks(tmp_path: Path) -> None:
    _make_snapshot(tmp_path, mismatch=False)
    manifest = build_snl_lfp_local_snapshot_manifest(tmp_path)

    report = probe_snl_cycle_index_pairs(tmp_path, manifest, chunksize=3)

    assert report["all_ordered_sequences_match"] is True
    assert report["exact_ordered_sequence_match_count"] == 30
    assert max(
        item["cycle_data_repeated_block_count"] for item in report["cells"]
    ) == 2
    assert report["assertions"]["only_cycle_index_column_parsed"] is True


def test_pair_probe_reports_sequence_mismatch(tmp_path: Path) -> None:
    _make_snapshot(tmp_path, mismatch=True)
    manifest = build_snl_lfp_local_snapshot_manifest(tmp_path)

    report = probe_snl_cycle_index_pairs(tmp_path, manifest, chunksize=4)

    assert report["all_ordered_sequences_match"] is False
    assert report["exact_ordered_sequence_match_count"] == 29
