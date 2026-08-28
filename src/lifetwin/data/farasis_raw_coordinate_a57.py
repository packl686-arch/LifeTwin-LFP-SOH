from __future__ import annotations

from collections import Counter
import hashlib
import json
from pathlib import Path
import re
import shutil
import tempfile
from typing import Any
import zipfile

import duckdb


class FarasisA57ContractError(RuntimeError):
    """Raised when the frozen raw-coordinate audit contract is violated."""


ALLOWED_FIELDS = {
    "rpt",
    "step_no",
    "current (A)",
    "voltage (V)",
    "soc",
    "temperature (C)",
    "time (s)",
    "timestamp",
}
FORBIDDEN_FIELD_TOKENS = {
    "life",
    "rul",
    "l80",
    "capacity",
    "cycle_life",
    "cyclelife",
}


def _normal(value: object) -> str:
    return re.sub(r"\s+", " ", str(value).strip().casefold())


def _anonymous_key(cell_id: str) -> str:
    return hashlib.sha256(f"farasis-a57|{cell_id}".encode()).hexdigest()[:20]


def _cell_identity(member_name: str) -> tuple[str, str, str]:
    parts = member_name.replace("\\", "/").split("/")
    if len(parts) < 3 or parts[0] != "raw_data" or not parts[-1].endswith(".parquet"):
        raise FarasisA57ContractError(f"unexpected Parquet member path: {member_name}")
    match = re.match(r"(?P<cell>\d{3})_", parts[-1])
    if match is None:
        raise FarasisA57ContractError(f"Parquet basename has no three-digit cell id: {member_name}")
    return match.group("cell"), parts[1], "/".join(parts[2:-1]) or "direct"


def _quote_identifier(name: str) -> str:
    return '"' + name.replace('"', '""') + '"'


def _schema(conn: duckdb.DuckDBPyConnection, path: str) -> list[dict[str, str]]:
    rows = conn.execute("DESCRIBE SELECT * FROM read_parquet(?)", [path]).fetchall()
    schema = [{"name": str(row[0]), "logical_type": str(row[1])} for row in rows]
    names = {row["name"] for row in schema}
    forbidden = [name for name in names if any(token in _normal(name) for token in FORBIDDEN_FIELD_TOKENS)]
    if forbidden:
        raise FarasisA57ContractError(f"forbidden outcome-like Parquet field(s): {forbidden}")
    unknown = sorted(name for name in names if name not in ALLOWED_FIELDS)
    # Unknown raw sensor fields are recorded, but fields that can encode an outcome
    # are blocked. The audit never selects unknown columns.
    return schema + ([{"name": "__unknown_fields__", "logical_type": ",".join(unknown)}] if unknown else [])


def inspect_parquet_path(path: str) -> dict[str, Any]:
    """Read only aggregate coordinate diagnostics from one extracted Parquet file."""

    conn = duckdb.connect(database=":memory:")
    try:
        schema = _schema(conn, path)
        names = {row["name"] for row in schema if row["name"] != "__unknown_fields__"}
        required = {"rpt", "step_no"}
        if not required.issubset(names):
            missing = sorted(required - names)
            raise FarasisA57ContractError(f"raw Parquet is missing required coordinate fields: {missing}")
        rpt = _quote_identifier("rpt")
        step = _quote_identifier("step_no")
        query = f"""
            WITH raw AS (
                SELECT
                    row_number() OVER () AS raw_position,
                    try_cast({rpt} AS DOUBLE) AS rpt_value,
                    try_cast({step} AS DOUBLE) AS step_value
                FROM read_parquet(?)
            ), lagged AS (
                SELECT *,
                    lag(rpt_value) OVER (ORDER BY raw_position) AS previous_rpt,
                    lag(step_value) OVER (ORDER BY raw_position) AS previous_step
                FROM raw
            )
            SELECT
                count(*)::BIGINT AS raw_row_count,
                count(rpt_value)::BIGINT AS rpt_numeric_count,
                count(*) FILTER (WHERE rpt_value IS NULL)::BIGINT AS rpt_invalid_count,
                count(DISTINCT rpt_value)::BIGINT AS rpt_unique_count,
                min(rpt_value) AS rpt_min,
                max(rpt_value) AS rpt_max,
                sum(CASE WHEN previous_rpt IS NOT NULL AND rpt_value < previous_rpt THEN 1 ELSE 0 END)::BIGINT AS rpt_raw_order_reversal_count,
                sum(CASE WHEN previous_rpt IS NOT NULL AND rpt_value = previous_rpt THEN 1 ELSE 0 END)::BIGINT AS rpt_adjacent_duplicate_count,
                count(step_value)::BIGINT AS step_numeric_count,
                count(*) FILTER (WHERE step_value IS NULL)::BIGINT AS step_invalid_count,
                count(DISTINCT step_value)::BIGINT AS step_unique_count,
                min(step_value) AS step_min,
                max(step_value) AS step_max,
                sum(CASE WHEN previous_step IS NOT NULL AND step_value < previous_step THEN 1 ELSE 0 END)::BIGINT AS step_raw_order_reversal_count
            FROM lagged
        """
        values = conn.execute(query, [path]).fetchone()
        columns = [row[0] for row in conn.description]
        result = dict(zip(columns, values, strict=True))
        cycle_candidates = [
            row["name"]
            for row in schema
            if row["name"] != "__unknown_fields__"
            and _normal(row["name"]) in {"cycle", "cycle index", "cycle_index", "cycle number", "cycle_number"}
        ]
        result["schema_fields"] = schema
        result["candidate_official_cycle_fields"] = cycle_candidates
        result["official_cycle_field_present"] = bool(cycle_candidates)
        result["mapping_hash"] = hashlib.sha256(
            json.dumps(
                {
                    "schema": schema,
                    "rpt_unique_count": result["rpt_unique_count"],
                    "step_unique_count": result["step_unique_count"],
                    "rpt_reversal": result["rpt_raw_order_reversal_count"],
                    "step_reversal": result["step_raw_order_reversal_count"],
                },
                sort_keys=True,
                default=str,
            ).encode()
        ).hexdigest()
        return result
    finally:
        conn.close()


def audit_raw_archive(archive_path: str) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    """Audit all 123 raw Parquet members without exporting numeric rows."""

    archive = Path(archive_path)
    if not archive.is_file():
        raise FarasisA57ContractError(f"raw archive not found: {archive}")
    with zipfile.ZipFile(archive) as book:
        members = [row for row in book.infolist() if not row.is_dir() and row.filename.endswith(".parquet")]
        if len(members) != 123:
            raise FarasisA57ContractError(f"expected 123 raw Parquet members, found {len(members)}")
        identities = [_cell_identity(row.filename) for row in members]
        cell_ids = [row[0] for row in identities]
        if len(set(cell_ids)) != 123 or set(cell_ids) != {f"{i:03d}" for i in range(1, 124)}:
            raise FarasisA57ContractError("raw Parquet physical-cell identity set is incomplete or duplicated")
        rows: list[dict[str, Any]] = []
        with tempfile.TemporaryDirectory(prefix="lifetwin_a57_") as temp_dir:
            temp_root = Path(temp_dir)
            for member, (cell_id, cell_type, protocol_stratum) in zip(members, identities, strict=True):
                destination = temp_root / f"{cell_id}.parquet"
                with book.open(member) as source, destination.open("wb") as target:
                    shutil.copyfileobj(source, target, length=8 * 1024 * 1024)
                diagnostics = inspect_parquet_path(str(destination))
                rows.append(
                    {
                        "anonymous_cell_key": _anonymous_key(cell_id),
                        "cell_type": cell_type,
                        "protocol_stratum": protocol_stratum,
                        "archive_member_size_bytes": member.file_size,
                        "raw_parquet_sha256": hashlib.sha256(destination.read_bytes()).hexdigest(),
                        "coordinate_diagnostics": diagnostics,
                    }
                )
                destination.unlink()
    rows.sort(key=lambda row: row["anonymous_cell_key"])
    all_schemas = Counter(
        tuple((field["name"], field["logical_type"]) for field in row["coordinate_diagnostics"]["schema_fields"])
        for row in rows
    )
    cycle_present = sum(row["coordinate_diagnostics"]["official_cycle_field_present"] for row in rows)
    aggregate = {
        "schema_version": "lifetwin.farasis.a57.raw_coordinate_schedule.aggregate.v1",
        "source_family_id": "FARASIS_COMMERCIAL_NMC",
        "total_parquet_members": len(rows),
        "unique_anonymous_cells": len(rows),
        "numeric_capacity_values_exported": False,
        "lifetime_or_imported_labels_accessed": False,
        "raw_curve_rows_exported": False,
        "official_cycle_field_present_cells": cycle_present,
        "official_cycle_field_absent_cells": len(rows) - cycle_present,
        "schema_variant_count": len(all_schemas),
        "schema_variant_member_counts": {str(index): count for index, count in enumerate(sorted(all_schemas.values()))},
        "rpt_raw_order_reversal_cells": sum(row["coordinate_diagnostics"]["rpt_raw_order_reversal_count"] > 0 for row in rows),
        "step_raw_order_reversal_cells": sum(row["coordinate_diagnostics"]["step_raw_order_reversal_count"] > 0 for row in rows),
        "coordinate_decision": "physical_cycle_accepted" if cycle_present == len(rows) else "EFC_time_or_observation_route_only",
        "physical_cycle_mapping_established": False if cycle_present != len(rows) else "requires_one_to_one_monotonicity_gate",
        "planned_vs_realized_RPT_schedule_established": False,
        "measurement_comparability_established": False,
        "current_scientific_increments": {
            "support_family": 0,
            "analysis_eligible_comparable_family": 0,
            "model_ready_family": 0,
            "interval_holdout_family": 0,
        },
        "training_authorized": False,
        "Tongji_accessed": False,
    }
    return aggregate, rows


__all__ = ["audit_raw_archive", "inspect_parquet_path", "FarasisA57ContractError"]
