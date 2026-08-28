from __future__ import annotations

import json
import os
from pathlib import Path
import re
import shutil
import tempfile
import zipfile
from typing import Any, Mapping, Sequence

from lifetwin.experiments.farasis_a37_source_lock import sha
from lifetwin.experiments.farasis_a38_pilot_lock import (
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


class FarasisA38PilotError(RuntimeError):
    pass


_CELL_FILE = re.compile(
    r"^raw_data/(?P<cell_type>[^/]+)/(?P<rest>(?:[^/]+/)*)(?P<cell_index>\d+)_single_parquet_with_soc_and_corrections(?:_updated)?\.parquet$"
)


def _json_bytes(value: object) -> bytes:
    return (
        json.dumps(value, ensure_ascii=False, indent=2, sort_keys=True) + "\n"
    ).encode("utf-8")


def _write_exclusive(path: Path, payload: bytes) -> None:
    with path.open("xb") as stream:
        stream.write(payload)
        stream.flush()
        os.fsync(stream.fileno())


def _read_json(path: Path) -> Mapping[str, Any]:
    value = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(value, Mapping):
        raise FarasisA38PilotError(f"JSON object required: {path}")
    return value


def _member_match(name: str) -> re.Match[str] | None:
    parts = name.split("/")
    if any(part in {"", ".", ".."} for part in parts):
        return None
    return _CELL_FILE.fullmatch(name)


def _aggregate(path: Path) -> dict[str, Any]:
    try:
        import duckdb
    except ImportError as error:  # pragma: no cover
        raise FarasisA38PilotError("duckdb is required") from error
    escaped = str(path).replace("'", "''")
    connection = duckdb.connect(database=":memory:")
    description = connection.execute(
        f"DESCRIBE SELECT * FROM read_parquet('{escaped}')"
    ).fetchall()
    columns = {str(row[0]) for row in description}
    required = {
        "current (A)",
        "voltage (V)",
        "step_no",
        "rpt",
        "soc",
        "time_stamp",
        "temp",
        "net_thrgh_ah",
        "del_time",
    }
    missing = sorted(required - columns)
    if missing:
        raise FarasisA38PilotError(
            f"representative Parquet missing required fields: {missing}"
        )

    def q(name: str) -> str:
        return '"' + name.replace('"', '""') + '"'

    values = connection.execute(
        f"SELECT COUNT(*)::BIGINT, COUNT({q('rpt')})::BIGINT, COUNT(DISTINCT {q('rpt')})::BIGINT, COUNT(DISTINCT {q('step_no')})::BIGINT, SUM(CASE WHEN {q('current (A)')} < 0 THEN 1 ELSE 0 END)::BIGINT, SUM(CASE WHEN {q('current (A)')} > 0 THEN 1 ELSE 0 END)::BIGINT, SUM(CASE WHEN {q('current (A)')} = 0 THEN 1 ELSE 0 END)::BIGINT FROM read_parquet('{escaped}')"
    ).fetchone()
    return {
        "column_names": sorted(columns),
        "row_count": int(values[0]),
        "rpt_nonnull_row_count": int(values[1]),
        "rpt_distinct_count": int(values[2]),
        "step_distinct_count": int(values[3]),
        "negative_current_row_count": int(values[4] or 0),
        "positive_current_row_count": int(values[5] or 0),
        "zero_current_row_count": int(values[6] or 0),
    }


def execute_farasis_a38_pilot(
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
    if (
        lock.get("run_id") != RUN_ID
        or lock.get("status") != "locked_for_single_numeric_semantics_pilot"
    ):
        raise FarasisA38PilotError("A38 lock identity/status drifted")
    if receipt.get("source_implementation_lock_sha256") != sha(root / LOCK):
        raise FarasisA38PilotError("A38 receipt does not bind lock")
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
                    raise FarasisA38PilotError(
                        f"unexpected member path: {info.filename}"
                    )
                grouped.setdefault(match.group("cell_type"), []).append(info)
            if (
                len(grouped) != 8
                or sum(len(items) for items in grouped.values()) != 123
            ):
                raise FarasisA38PilotError("A38 representative inventory is not 8/123")
            temp_root = Path(
                tempfile.mkdtemp(
                    prefix="farasis38a1-", dir=r"D:\LFPData\_lifetwin_pytest"
                )
            )
            aggregates: dict[str, Any] = {}
            try:
                for cell_type, candidates in sorted(grouped.items()):
                    info = sorted(candidates, key=lambda item: item.filename)[0]
                    target = temp_root / info.filename.replace("/", "__")
                    with (
                        archive.open(info, "r") as source,
                        target.open("wb") as destination,
                    ):
                        shutil.copyfileobj(source, destination, length=1024 * 1024)
                    aggregates[cell_type] = _aggregate(target)
            finally:
                shutil.rmtree(temp_root, ignore_errors=True)
        payload = {
            "schema_version": "lifetwin.farasis_a38.raw_semantics_pilot.aggregate.v0.1",
            "run_id": RUN_ID,
            "source_family_id": "FARASIS_COMMERCIAL_NMC",
            "computation_status": "completed",
            "representative_count": 8,
            "cell_type_aggregate": aggregates,
            "individual_rows_persisted": False,
            "raw_row_values_exported": False,
            "endpoint_events_created": False,
            "support_or_model_count_increment": 0,
            "training_authorized": False,
            "interpretation": "aggregate semantic pilot only; not a qualification, comparability, or model result",
        }
        _write_exclusive(
            reservation.inprogress_directory / "pilot_semantics_aggregate.json",
            _json_bytes(payload),
        )
        _write_exclusive(
            reservation.inprogress_directory / "pilot_report.md",
            b"# Farasis A38 raw semantics pilot\n\nAggregate field/segment counts for eight path-selected representatives. Individual raw rows and endpoint events were not persisted; no support or model increment.\n",
        )
        terminal = finalize_run(
            reservation,
            status="COMPLETE",
            details={
                "computation_status": "completed",
                "scientific_support_gate_status": "not_evaluated_semantics_pilot",
                "support_or_model_count_increment": 0,
                "individual_rows_persisted": False,
                "training_authorized": False,
            },
        )
        verify_finalized_run(terminal.parent)
        return terminal
    except Exception as error:
        if not reservation.final_directory.exists() and not any(
            (reservation.inprogress_directory / name).exists()
            for name in ("FINALIZE_STARTED.json", "PAYLOAD_MANIFEST.json")
        ):
            _write_exclusive(
                reservation.inprogress_directory / "failure_report.json",
                _json_bytes(
                    {
                        "schema_version": "lifetwin.farasis_a38.pilot.failure.v0.1",
                        "run_id": RUN_ID,
                        "source_family_id": "FARASIS_COMMERCIAL_NMC",
                        "computation_status": "failed",
                        "scientific_support_gate_status": "not_evaluable_execution_failure",
                        "failure_stage": type(error).__name__,
                        "exception_message": str(error),
                        "individual_rows_persisted": False,
                        "support_or_model_count_increment": 0,
                    }
                ),
            )
            finalize_run(
                reservation,
                status="FAILED",
                details={
                    "computation_status": "failed",
                    "scientific_support_gate_status": "not_evaluable_execution_failure",
                    "support_or_model_count_increment": 0,
                },
            )
        raise
