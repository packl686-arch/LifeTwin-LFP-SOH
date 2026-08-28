from __future__ import annotations

from pathlib import Path

import pytest

from lifetwin.data.snl_local_snapshot import build_snl_lfp_local_snapshot_manifest
from lifetwin.data.snl_schema_probe import (
    SNLHeaderProbeError,
    probe_snl_lfp_headers,
    read_csv_header_only,
)


def _make_snapshot(root: Path) -> None:
    for index in range(30):
        base = f"SNL_18650_LFP_25C_0-100_0.5-{index + 1}C_a"
        (root / f"{base}_cycle_data.csv").write_bytes(
            b"Cycle_Index,Discharge_Capacity (Ah)\n999,0.1\n"
        )
        (root / f"{base}_timeseries.csv").write_bytes(
            b"Test_Time (s),Voltage (V)\n999,0.1\n"
        )


def test_header_reader_returns_only_first_record(tmp_path: Path) -> None:
    path = tmp_path / "file.csv"
    path.write_bytes(b"a,b\nsecret,999\n")

    assert read_csv_header_only(path) == ("a", "b")


def test_header_reader_rejects_oversized_or_duplicate_headers(
    tmp_path: Path,
) -> None:
    oversized = tmp_path / "oversized.csv"
    oversized.write_bytes(b"a,b,c\n")
    with pytest.raises(SNLHeaderProbeError, match="exceeds byte budget"):
        read_csv_header_only(oversized, max_header_bytes=3)

    duplicate = tmp_path / "duplicate.csv"
    duplicate.write_bytes(b"a,a\n1,2\n")
    with pytest.raises(SNLHeaderProbeError, match="duplicate columns"):
        read_csv_header_only(duplicate)


def test_probe_verifies_snapshot_and_aggregates_headers(tmp_path: Path) -> None:
    _make_snapshot(tmp_path)
    manifest = build_snl_lfp_local_snapshot_manifest(tmp_path)

    report = probe_snl_lfp_headers(tmp_path, manifest)

    assert report["physical_cell_count"] == 30
    assert report["file_count"] == 60
    assert report["header_variants"] == [
        {
            "file_kind": "cycle_data",
            "columns": ["Cycle_Index", "Discharge_Capacity (Ah)"],
            "file_count": 30,
        },
        {
            "file_kind": "timeseries",
            "columns": ["Test_Time (s)", "Voltage (V)"],
            "file_count": 30,
        },
    ]
    assert report["assertions"]["csv_data_row_parse_count"] == 0
    assert report["assertions"]["training_authorized"] is False


def test_probe_rejects_post_manifest_tampering(tmp_path: Path) -> None:
    _make_snapshot(tmp_path)
    manifest = build_snl_lfp_local_snapshot_manifest(tmp_path)
    target = next(tmp_path.glob("*_cycle_data.csv"))
    target.write_bytes(target.read_bytes() + b"tampered,1\n")

    with pytest.raises(ValueError, match="changed"):
        probe_snl_lfp_headers(tmp_path, manifest)
