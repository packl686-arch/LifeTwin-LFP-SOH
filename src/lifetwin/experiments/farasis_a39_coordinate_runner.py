from __future__ import annotations

import json
import math
import os
from pathlib import Path
import re
import shutil
import tempfile
import zipfile
from typing import Any, Mapping, Sequence

from lifetwin.experiments.farasis_a37_source_lock import sha
from lifetwin.experiments.farasis_a39_coordinate_lock import (
    LOCK,
    LOCK_RECEIPT,
    RUN_BASENAME,
    RUN_ID,
    SOURCE_ARCHIVE,
)
from lifetwin.experiments.run_reservation import (
    finalize_run,
    reserve_run,
    verify_finalized_run,
)


class FarasisA39CoordinateError(RuntimeError):
    pass


_CELL_FILE = re.compile(
    r"^raw_data/(?P<cell_type>[^/]+)/(?P<rest>(?:[^/]+/)*)(?P<cell_index>\d+)_single_parquet_with_soc_and_corrections(?:_updated)?\.parquet$"
)


def _json_bytes(value: object) -> bytes:
    return (json.dumps(value, ensure_ascii=False, indent=2, sort_keys=True) + "\n").encode("utf-8")


def _write_exclusive(path: Path, payload: bytes) -> None:
    with path.open("xb") as stream:
        stream.write(payload)
        stream.flush()
        os.fsync(stream.fileno())


def _read_json(path: Path) -> Mapping[str, Any]:
    value = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(value, Mapping):
        raise FarasisA39CoordinateError(f"JSON object required: {path}")
    return value


def _member_match(name: str) -> re.Match[str] | None:
    parts = name.split("/")
    if any(part in {"", ".", ".."} for part in parts):
        return None
    return _CELL_FILE.fullmatch(name)


def _finite(value: Any) -> bool:
    return value is not None and isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(float(value))


def _aggregate(path: Path) -> dict[str, Any]:
    try:
        import duckdb
    except ImportError as error:  # pragma: no cover
        raise FarasisA39CoordinateError("duckdb is required") from error
    escaped = str(path).replace("'", "''")
    connection = duckdb.connect(database=":memory:")
    description = connection.execute(f"DESCRIBE SELECT * FROM read_parquet('{escaped}')").fetchall()
    columns = {str(row[0]) for row in description}
    required = {
        "current (A)", "voltage (V)", "step_no", "rpt", "soc",
        "time_stamp", "temp", "net_thrgh_ah", "del_time",
    }
    missing = sorted(required - columns)
    if missing:
        raise FarasisA39CoordinateError(f"representative Parquet missing required fields: {missing}")

    def q(name: str) -> str:
        return '"' + name.replace('"', '""') + '"'

    values = connection.execute(
        f"""
        WITH base AS (
            SELECT
                {q('net_thrgh_ah')} AS net_thrgh_ah,
                {q('step_no')} AS step_no,
                {q('time_stamp')} AS time_stamp,
                {q('rpt')} AS rpt,
                {q('del_time')} AS del_time,
                ROW_NUMBER() OVER () AS raw_row_number
            FROM read_parquet('{escaped}')
        ), diagnostics AS (
            SELECT *,
                LAG(net_thrgh_ah) OVER (ORDER BY raw_row_number) AS raw_prev_net_thrgh_ah,
                LAG(step_no) OVER (ORDER BY raw_row_number) AS raw_prev_step_no,
                LAG(time_stamp) OVER (ORDER BY raw_row_number) AS raw_prev_time_stamp,
                LAG(net_thrgh_ah) OVER (ORDER BY time_stamp NULLS LAST, step_no NULLS LAST, raw_row_number) AS sorted_prev_net_thrgh_ah,
                LAG(step_no) OVER (ORDER BY time_stamp NULLS LAST, step_no NULLS LAST, raw_row_number) AS sorted_prev_step_no,
                LAG(time_stamp) OVER (ORDER BY time_stamp NULLS LAST, step_no NULLS LAST, raw_row_number) AS sorted_prev_time_stamp
            FROM base
        )
        SELECT
            COUNT(*)::BIGINT,
            COUNT({q('net_thrgh_ah')})::BIGINT,
            COUNT(DISTINCT {q('net_thrgh_ah')})::BIGINT,
            MIN({q('net_thrgh_ah')}), MAX({q('net_thrgh_ah')}),
            COUNT(*) FILTER (WHERE {q('net_thrgh_ah')} IS NOT NULL AND NOT isfinite(CAST({q('net_thrgh_ah')} AS DOUBLE)))::BIGINT,
            COUNT({q('step_no')})::BIGINT,
            COUNT(DISTINCT {q('step_no')})::BIGINT,
            MIN({q('step_no')}), MAX({q('step_no')}),
            COUNT({q('time_stamp')})::BIGINT,
            COUNT(DISTINCT {q('time_stamp')})::BIGINT,
            MIN({q('time_stamp')}), MAX({q('time_stamp')}),
            COUNT({q('rpt')})::BIGINT,
            COUNT(DISTINCT {q('rpt')})::BIGINT,
            COUNT({q('del_time')})::BIGINT,
            COUNT(DISTINCT {q('del_time')})::BIGINT,
            MIN({q('del_time')}), MAX({q('del_time')}),
            SUM(CASE WHEN raw_prev_net_thrgh_ah IS NOT NULL AND net_thrgh_ah IS NOT NULL AND net_thrgh_ah < raw_prev_net_thrgh_ah THEN 1 ELSE 0 END)::BIGINT,
            SUM(CASE WHEN raw_prev_step_no IS NOT NULL AND step_no IS NOT NULL AND step_no < raw_prev_step_no THEN 1 ELSE 0 END)::BIGINT,
            SUM(CASE WHEN raw_prev_time_stamp IS NOT NULL AND time_stamp IS NOT NULL AND time_stamp < raw_prev_time_stamp THEN 1 ELSE 0 END)::BIGINT,
            SUM(CASE WHEN sorted_prev_net_thrgh_ah IS NOT NULL AND net_thrgh_ah IS NOT NULL AND net_thrgh_ah < sorted_prev_net_thrgh_ah THEN 1 ELSE 0 END)::BIGINT,
            SUM(CASE WHEN sorted_prev_step_no IS NOT NULL AND step_no IS NOT NULL AND step_no < sorted_prev_step_no THEN 1 ELSE 0 END)::BIGINT,
            SUM(CASE WHEN sorted_prev_time_stamp IS NOT NULL AND time_stamp IS NOT NULL AND time_stamp < sorted_prev_time_stamp THEN 1 ELSE 0 END)::BIGINT
        FROM diagnostics
        """
    ).fetchone()
    if values is None:
        raise FarasisA39CoordinateError("empty aggregate result")
    row_count = int(values[0] or 0)
    nonnull_coordinate = int(values[1] or 0)
    finite_failures = int(values[5] or 0)
    nonnull_step = int(values[6] or 0)
    nonnull_time = int(values[10] or 0)
    raw_net_decrease = int(values[20] or 0)
    raw_step_decrease = int(values[21] or 0)
    raw_time_decrease = int(values[22] or 0)
    sorted_net_decrease = int(values[23] or 0)
    sorted_step_decrease = int(values[24] or 0)
    sorted_time_decrease = int(values[25] or 0)
    monotonicity_status = (
        "candidate_monotonic_noninterpolated"
        if row_count > 0
        and nonnull_coordinate == row_count
        and finite_failures == 0
        and nonnull_step == row_count
        and nonnull_time == row_count
        and raw_net_decrease == 0
        and raw_step_decrease == 0
        and raw_time_decrease == 0
        else "blocked_nonmonotonic_or_missing"
    )
    return {
        "column_names": sorted(columns),
        "row_count": row_count,
        "net_thrgh_ah_nonnull_count": nonnull_coordinate,
        "net_thrgh_ah_distinct_count": int(values[2] or 0),
        "net_thrgh_ah_min": values[3],
        "net_thrgh_ah_max": values[4],
        "net_thrgh_ah_nonfinite_count": finite_failures,
        "step_no_nonnull_count": nonnull_step,
        "step_no_distinct_count": int(values[7] or 0),
        "step_no_min": values[8],
        "step_no_max": values[9],
        "time_stamp_nonnull_count": nonnull_time,
        "time_stamp_distinct_count": int(values[11] or 0),
        "time_stamp_min": values[12].isoformat() if values[12] is not None else None,
        "time_stamp_max": values[13].isoformat() if values[13] is not None else None,
        "rpt_nonnull_count": int(values[14] or 0),
        "rpt_distinct_count": int(values[15] or 0),
        "del_time_nonnull_count": int(values[16] or 0),
        "del_time_distinct_count": int(values[17] or 0),
        "del_time_min": values[18],
        "del_time_max": values[19],
        "raw_order_net_thrgh_ah_decrease_count": raw_net_decrease,
        "raw_order_step_no_decrease_count": raw_step_decrease,
        "raw_order_time_stamp_decrease_count": raw_time_decrease,
        "stable_sorted_net_thrgh_ah_decrease_count": sorted_net_decrease,
        "stable_sorted_step_no_decrease_count": sorted_step_decrease,
        "stable_sorted_time_stamp_decrease_count": sorted_time_decrease,
        "coordinate_candidate_status": monotonicity_status,
        "p100_or_l80_created": False,
    }


def execute_farasis_a39_coordinate_audit(
    workspace_root: Path,
    output_root: Path,
    *,
    stdout_path: Path,
    stderr_path: Path,
    argv: Sequence[str] | None = None,
) -> Path:
    root = workspace_root.resolve()
    output_root = output_root.resolve()
    lock = _read_json(root / LOCK)
    receipt = _read_json(root / LOCK_RECEIPT)
    if lock.get("run_id") != RUN_ID or lock.get("status") != "locked_for_single_aggregate_coordinate_audit":
        raise FarasisA39CoordinateError("A39 lock identity/status drifted")
    if receipt.get("source_implementation_lock_sha256") != sha(root / LOCK):
        raise FarasisA39CoordinateError("A39 receipt does not bind lock")
    reservation = reserve_run(
        output_root,
        basename=RUN_BASENAME,
        run_id=RUN_ID,
        implementation_sha256=str(lock["implementation_bundle_sha256"]),
        protocol_sha256=str(lock["overlay_manifest_sha256"]),
        stdout_path=stdout_path,
        stderr_path=stderr_path,
        argv=argv,
        cwd=root,
    )
    try:
        with zipfile.ZipFile(SOURCE_ARCHIVE) as archive:
            infos = [info for info in archive.infolist() if not info.is_dir()]
            grouped: dict[str, list[zipfile.ZipInfo]] = {}
            for info in infos:
                match = _member_match(info.filename)
                if match is None:
                    raise FarasisA39CoordinateError(f"unexpected member path: {info.filename}")
                grouped.setdefault(match.group("cell_type"), []).append(info)
            if len(grouped) != 8 or sum(len(items) for items in grouped.values()) != 123:
                raise FarasisA39CoordinateError("A39 representative inventory is not 8/123")
            temp_root = Path(tempfile.mkdtemp(prefix="farasis39a1-", dir=r"D:\LFPData\_lifetwin_pytest"))
            aggregates: dict[str, Any] = {}
            try:
                for cell_type, candidates in sorted(grouped.items()):
                    info = sorted(candidates, key=lambda item: item.filename)[0]
                    target = temp_root / info.filename.replace("/", "__")
                    with archive.open(info, "r") as source, target.open("wb") as destination:
                        shutil.copyfileobj(source, destination, length=1024 * 1024)
                    aggregates[cell_type] = _aggregate(target)
            finally:
                shutil.rmtree(temp_root, ignore_errors=True)
        payload = {
            "schema_version": "lifetwin.farasis_a39.coordinate_audit.aggregate.v0.1",
            "run_id": RUN_ID,
            "source_family_id": "FARASIS_COMMERCIAL_NMC",
            "computation_status": "completed",
            "representative_count": 8,
            "cell_type_aggregate": aggregates,
            "individual_rows_persisted": False,
            "raw_row_values_exported": False,
            "endpoint_events_created": False,
            "reference_capacity_or_risk_set_created": False,
            "support_or_model_count_increment": 0,
            "training_authorized": False,
            "interpretation": "aggregate coordinate diagnostics only; no p100/L80 endpoint or source qualification result",
        }
        _write_exclusive(reservation.inprogress_directory / "coordinate_audit_aggregate.json", _json_bytes(payload))
        _write_exclusive(reservation.inprogress_directory / "coordinate_audit_report.md", b"# Farasis A39 coordinate audit\n\nAggregate coordinate diagnostics for the eight A38 representatives. No individual rows, endpoints, or support counts were produced.\n")
        terminal = finalize_run(reservation, status="COMPLETE", details={"computation_status": "completed", "scientific_support_gate_status": "not_evaluated_coordinate_diagnostic", "support_or_model_count_increment": 0, "individual_rows_persisted": False, "training_authorized": False})
        verify_finalized_run(terminal.parent)
        return terminal
    except Exception as error:
        if not reservation.final_directory.exists() and not any((reservation.inprogress_directory / name).exists() for name in ("FINALIZE_STARTED.json", "PAYLOAD_MANIFEST.json")):
            _write_exclusive(reservation.inprogress_directory / "failure_report.json", _json_bytes({"schema_version": "lifetwin.farasis_a39.coordinate_audit.failure.v0.1", "run_id": RUN_ID, "source_family_id": "FARASIS_COMMERCIAL_NMC", "computation_status": "failed", "scientific_support_gate_status": "not_evaluable_execution_failure", "failure_stage": type(error).__name__, "exception_message": str(error), "individual_rows_persisted": False, "support_or_model_count_increment": 0}))
            finalize_run(reservation, status="FAILED", details={"computation_status": "failed", "scientific_support_gate_status": "not_evaluable_execution_failure", "support_or_model_count_increment": 0})
        raise
