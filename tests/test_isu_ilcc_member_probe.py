from __future__ import annotations

import json
from pathlib import Path
import zipfile

from lifetwin.data.isu_ilcc_member_probe import probe_smallest_paired_member


def _double_encoded(value: object) -> bytes:
    return json.dumps(json.dumps(value)).encode("utf-8")


def _cycling(cycle_count: int) -> dict[str, object]:
    starts = [f"2024-01-{(index % 28) + 1:02d}T00:00:00" for index in range(cycle_count)]
    stops = [f"2024-01-{(index % 28) + 1:02d}T01:00:00" for index in range(cycle_count)]
    return {
        "capacity_discharge": [0.25] * cycle_count,
        "capacity_charge": [0.25] * cycle_count,
        "QV_discharge": {"large_ignored": list(range(1000))},
        "QV_charge": {},
        "start_stop_time": {},
        "time_series_discharge": {"start": starts, "stop": stops},
        "time_series_charge": {"start": starts, "stop": stops},
    }


def _rpt() -> dict[str, object]:
    starts = ["2023-12-31T00:00:00", "2024-02-01T00:00:00"]
    stops = ["2023-12-31T01:00:00", "2024-02-01T01:00:00"]
    return {
        "capacity_discharge_C_5": [0.25, 0.19],
        "capacity_charge_C_5": [0.25, 0.19],
        "capacity_discharge_C_2": [0.25, 0.19],
        "capacity_charge_C_2": [0.25, 0.19],
        "QV_discharge_C_5": {},
        "QV_charge_C_5": {},
        "QV_discharge_C_2": {},
        "QV_charge_C_2": {},
        "start_stop_time": {"start": starts, "stop": stops},
    }


def _write_archive(path: Path, payloads: dict[str, object], *, supplement: bool) -> None:
    with zipfile.ZipFile(path, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        for name, value in payloads.items():
            archive.writestr(name, _double_encoded(value))
        if supplement:
            archive.writestr("closed.m", "never execute")


def test_probe_selects_one_pair_and_never_opens_supplement(tmp_path: Path) -> None:
    _write_archive(
        tmp_path / "Cycling_json.zip",
        {"larger.json": _cycling(120), "smaller.json": _cycling(100)},
        supplement=False,
    )
    _write_archive(
        tmp_path / "RPT_json.zip",
        {"larger.json": _rpt(), "smaller.json": _rpt()},
        supplement=True,
    )

    opened: list[str] = []
    with (
        zipfile.ZipFile(tmp_path / "Cycling_json.zip") as cycling_archive,
        zipfile.ZipFile(tmp_path / "RPT_json.zip") as rpt_archive,
    ):
        original_cycling_open = cycling_archive.open
        original_rpt_open = rpt_archive.open

        def cycling_open(name, *args, **kwargs):
            opened.append(name.filename if isinstance(name, zipfile.ZipInfo) else name)
            return original_cycling_open(name, *args, **kwargs)

        def rpt_open(name, *args, **kwargs):
            opened.append(name.filename if isinstance(name, zipfile.ZipInfo) else name)
            return original_rpt_open(name, *args, **kwargs)

        cycling_archive.open = cycling_open
        rpt_archive.open = rpt_open
        report = probe_smallest_paired_member(
            cycling_archive,
            rpt_archive,
            raw_chunk_size=128,
            max_projected_bytes=64 * 1024,
        )

    assert report["selected_pair_count"] == 1
    assert report["selected_identity_exported"] is False
    assert report["source_specific_evaluator_completed_landmark_count"] == 2
    assert report["supplemental_member_opened"] is False
    assert len(opened) == 2
    assert all(name.endswith("smaller.json") for name in opened)
    assert not any(name.endswith(".m") for name in opened)
    assert report["cycling_stream"]["source_drained_to_eof"] is True


def test_probe_does_not_accept_unpaired_identity_sets(tmp_path: Path) -> None:
    _write_archive(
        tmp_path / "Cycling_json.zip",
        {"cycling_only.json": _cycling(100)},
        supplement=False,
    )
    _write_archive(
        tmp_path / "RPT_json.zip",
        {"rpt_only.json": _rpt()},
        supplement=False,
    )

    with (
        zipfile.ZipFile(tmp_path / "Cycling_json.zip") as cycling_archive,
        zipfile.ZipFile(tmp_path / "RPT_json.zip") as rpt_archive,
    ):
        try:
            probe_smallest_paired_member(
                cycling_archive,
                rpt_archive,
                raw_chunk_size=128,
            )
        except ValueError as exc:
            assert "do not match" in str(exc)
        else:
            raise AssertionError("unpaired archive identity sets must fail")
