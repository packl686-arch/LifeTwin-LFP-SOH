from __future__ import annotations

import zipfile
from pathlib import Path

import duckdb
import pytest

from lifetwin.data.farasis_raw_coordinate_a57 import (
    FarasisA57ContractError,
    audit_raw_archive,
    inspect_parquet_path,
)


def _parquet(path: Path, *, include_cycle: bool = False, rows: list[tuple[float, float]] | None = None) -> None:
    values = [(1.0, 1.0), (1.0, 2.0), (2.0, 3.0)] if rows is None else rows
    conn = duckdb.connect(database=":memory:")
    try:
        conn.execute("CREATE TABLE t(rpt DOUBLE, step_no DOUBLE, \"current (A)\" DOUBLE, \"voltage (V)\" DOUBLE, soc DOUBLE)")
        conn.executemany("INSERT INTO t VALUES (?, ?, 1.0, 3.6, 0.5)", values)
        if include_cycle:
            conn.execute("ALTER TABLE t ADD COLUMN cycle_number DOUBLE")
            conn.execute("UPDATE t SET cycle_number = rpt")
        conn.execute("COPY t TO ? (FORMAT PARQUET)", [str(path)])
    finally:
        conn.close()


def test_inspect_parquet_reports_raw_order_reversal_and_schema(tmp_path: Path) -> None:
    path = tmp_path / "one.parquet"
    _parquet(path, rows=[(1.0, 1.0), (2.0, 2.0), (1.0, 3.0)])
    result = inspect_parquet_path(str(path))
    assert result["raw_row_count"] == 3
    assert result["rpt_unique_count"] == 2
    assert result["rpt_raw_order_reversal_count"] == 1
    assert result["official_cycle_field_present"] is False
    assert result["mapping_hash"]


def test_inspect_parquet_detects_cycle_field_but_does_not_accept_mapping(tmp_path: Path) -> None:
    path = tmp_path / "one.parquet"
    _parquet(path, include_cycle=True)
    result = inspect_parquet_path(str(path))
    assert result["official_cycle_field_present"] is True
    assert result["candidate_official_cycle_fields"] == ["cycle_number"]


def test_inspect_parquet_rejects_missing_rpt_or_step(tmp_path: Path) -> None:
    path = tmp_path / "bad.parquet"
    conn = duckdb.connect(database=":memory:")
    try:
        conn.execute("CREATE TABLE t(current DOUBLE)")
        conn.execute("COPY t TO ? (FORMAT PARQUET)", [str(path)])
    finally:
        conn.close()
    with pytest.raises(FarasisA57ContractError):
        inspect_parquet_path(str(path))


def test_archive_requires_123_unique_cells(tmp_path: Path) -> None:
    archive = tmp_path / "raw.zip"
    fixture = tmp_path / "one.parquet"
    _parquet(fixture)
    with zipfile.ZipFile(archive, "w") as book:
        book.write(fixture, "raw_data/PA-b1/001_single_parquet_with_soc_and_corrections.parquet")
    with pytest.raises(FarasisA57ContractError):
        audit_raw_archive(str(archive))
