import shutil
import tempfile
from pathlib import Path

from lifetwin.experiments.farasis_a39_coordinate_runner import _aggregate, _member_match


def test_a39_member_selection_reuses_frozen_a38_path_contract() -> None:
    assert _member_match(
        "raw_data/PA-b1/001_single_parquet_with_soc_and_corrections.parquet"
    )
    assert _member_match(
        "raw_data/PB-b1/2_MP/029_single_parquet_with_soc_and_corrections_updated.parquet"
    )


def test_a39_rejects_traversal_or_unfrozen_member_name() -> None:
    assert _member_match("raw_data/../PA-b1/001_single_parquet_with_soc_and_corrections.parquet") is None
    assert _member_match("raw_data/PA-b1/001.parquet") is None


def test_a39_reports_raw_order_reversal_even_when_sorted_view_is_monotone() -> None:
    duckdb = __import__("duckdb")
    temp_root = Path(tempfile.mkdtemp(prefix="a39-fixture-", dir=r"D:\LFPData\_lifetwin_pytest"))
    path = temp_root / "reversal.parquet"
    connection = duckdb.connect(database=":memory:")
    try:
        connection.execute(
            """
            CREATE TABLE fixture AS SELECT * FROM (VALUES
              (2.0, 2, TIMESTAMP '2024-01-01 00:02:00', 1.0, 1.0, 1.0, 25.0, 2.0, 1),
              (1.0, 1, TIMESTAMP '2024-01-01 00:01:00', 1.0, 1.0, 1.0, 25.0, 1.0, 1)
            ) AS t("net_thrgh_ah", "step_no", "time_stamp", "rpt", "soc", "current (A)", "temp", "voltage (V)", "del_time")
            """
        )
        connection.execute(f"COPY fixture TO '{path.as_posix()}' (FORMAT PARQUET)")
        aggregate = _aggregate(path)
        assert aggregate["raw_order_time_stamp_decrease_count"] == 1
        assert aggregate["stable_sorted_time_stamp_decrease_count"] == 0
        assert aggregate["coordinate_candidate_status"] == "blocked_nonmonotonic_or_missing"
    finally:
        connection.close()
        shutil.rmtree(temp_root, ignore_errors=True)
