"""A71R3 RWTH prefix commitment using CU/CUv2 2-A discharge-step capacity."""

from __future__ import annotations

import csv
import hashlib
import io
import math
from pathlib import Path
from typing import Any
import zipfile

from lifetwin.data import rwth_leaf_schema_a70 as a70
from lifetwin.experiments import a71_rwth_prefix_prediction_commitment as a71

RUN_ID = "A71R3_RWTH_PREFIX_PREDICTION_COMMITMENT_A1_20260828"
RUN_BASENAME = "a71r3_rwth_prefix_prediction_commitment_a1"
PROTOCOL_ID = "LIFETWIN_Q1_V2_1_A71R3_RWTH_PREFIX_PREDICTION_COMMITMENT_20260828"
ALLOWED_SESSION_TYPES = frozenset({"TBA_CU", "TBA_CUv2"})
REQUIRED_COLUMNS = frozenset({"Zeit", "Zyklus", "AhEla", "AhStep", "Strom"})
UNITS = {"Zeit": "", "Zyklus": "", "AhEla": "AhDch", "Strom": "A"}


def _filtered_inventory(a70_result: dict[str, Any]) -> dict[str, Any]:
    records = a70_result.get("session_records")
    if not isinstance(records, list):
        raise a71.A71ContractError("A70 session inventory is malformed")
    kept = []
    for row in records:
        if not isinstance(row, dict):
            raise a71.A71ContractError("A70 session inventory row is malformed")
        name = row.get("session_member_name")
        if not isinstance(name, str) or not name:
            raise a71.A71ContractError("A70 session name is missing")
        if any(f"={session_type}=" in name for session_type in ALLOWED_SESSION_TYPES):
            kept.append(row)
    return {**a70_result, "session_records": kept}


def select_first_five_sessions(a70_result: dict[str, Any]):
    return a71.select_first_five_sessions(_filtered_inventory(a70_result))


def _finite(value: str, *, name: str) -> float:
    try:
        result = float(value)
    except (TypeError, ValueError) as error:
        raise a71.A71ContractError(f"{name} must be numeric") from error
    if not math.isfinite(result):
        raise a71.A71ContractError(f"{name} must be finite")
    return result


def _capacity_from_csv(stream: Any, *, selected: Any) -> tuple[float, dict[str, Any]]:
    text = io.TextIOWrapper(stream, encoding=selected.encoding, newline="")
    try:
        reader = csv.DictReader(text)
        fields = tuple(reader.fieldnames or ())
        if fields != tuple(selected.header.split(",")) or not REQUIRED_COLUMNS.issubset(
            fields
        ):
            raise a71.A71ContractError(
                "RWTH CSV header differs from frozen capacity contract"
            )
        units = next(reader, None)
        if units is None or any(
            units.get(key) != value for key, value in UNITS.items()
        ):
            raise a71.A71ContractError("RWTH CSV units row is missing or malformed")
        row_count = 0
        two_amp_step_capacities: list[float] = []
        for row in reader:
            row_count += 1
            if None in row:
                raise a71.A71ContractError("RWTH CSV row has extra columns")
            if not row.get("Zeit") or not row.get("Zyklus"):
                raise a71.A71ContractError(
                    "RWTH numeric row has missing coordinate fields"
                )
            _finite(row["Zyklus"], name="Zyklus")
            ah_step = _finite(row.get("AhStep", ""), name="AhStep")
            current = _finite(row.get("Strom", ""), name="Strom")
            if ah_step < 0.0:
                raise a71.A71ContractError("RWTH AhStep must be nonnegative")
            if 1.8 <= abs(current) <= 2.2:
                two_amp_step_capacities.append(ah_step)
        if row_count == 0 or not two_amp_step_capacities:
            raise a71.A71ContractError(
                "RWTH session has no numeric 2-A discharge-step observations"
            )
        capacity_ah = max(two_amp_step_capacities)
        if not 0.5 <= capacity_ah <= 3.0:
            raise a71.A71ContractError(
                "RWTH 2-A AhStep capacity is outside the frozen physical range"
            )
        return capacity_ah, {
            "numeric_row_count": row_count,
            "two_amp_row_count": len(two_amp_step_capacities),
            "capacity_field": "AhStep",
            "capacity_rule": "maximum finite nonnegative AhStep among 1.8-2.2 A rows after the exact units row",
            "units_row_skipped": True,
        }
    finally:
        text.detach()


def extract_prefix_cells(
    outer_path: Path, *, nested_member_name: str, a70_result: dict[str, Any]
):
    selected = select_first_five_sessions(a70_result)
    selected_by_name = {row.session_name: row for row in selected}
    middle_view = a70._outer_nested_view(
        outer_path, nested_member_name=nested_member_name
    )
    capacities_by_cell = {cell: [] for cell in a71.EXPECTED_CELL_TOKENS}
    sessions_by_cell = {cell: [] for cell in a71.EXPECTED_CELL_TOKENS}
    audit_rows: list[dict[str, Any]] = []
    opened_sessions: set[str] = set()
    try:
        with zipfile.ZipFile(middle_view) as middle:
            info_by_name = {
                info.filename.replace("\\", "/"): info for info in middle.infolist()
            }
            for name in sorted(selected_by_name):
                selected_row = selected_by_name[name]
                info = info_by_name.get(name)
                if info is None:
                    raise a71.A71ContractError(
                        "selected session disappeared from raw archive"
                    )
                session_stream, access_mode = a70._session_stream(
                    outer_path,
                    middle_archive_offset=middle_view.offset,
                    middle=middle,
                    info=info,
                )
                try:
                    with zipfile.ZipFile(session_stream) as session:
                        infos = [
                            item for item in session.infolist() if not item.is_dir()
                        ]
                        if len(infos) != 1:
                            raise a71.A71ContractError(
                                "selected session must contain exactly one file"
                            )
                        leaf_info = infos[0]
                        if (
                            leaf_info.filename.replace("\\", "/")
                            != selected_row.leaf_name
                        ):
                            raise a71.A71ContractError("selected leaf identity drift")
                        with session.open(leaf_info, "r") as stream:
                            capacity, qc = _capacity_from_csv(
                                stream, selected=selected_row
                            )
                finally:
                    session_stream.close()
                opened_sessions.add(name)
                cell = selected_row.raw_cell_token
                capacities_by_cell[cell].append(capacity)
                sessions_by_cell[cell].append(selected_row)
                audit_rows.append(
                    {
                        "anonymous_cell_key": selected_row.anonymous_cell_key,
                        "prefix_position": len(capacities_by_cell[cell]),
                        "session_name_sha256": hashlib.sha256(
                            name.encode()
                        ).hexdigest(),
                        "leaf_name_sha256": hashlib.sha256(
                            selected_row.leaf_name.encode()
                        ).hexdigest(),
                        "timestamp": selected_row.timestamp,
                        "session_type": selected_row.session_type,
                        "access_mode": access_mode,
                        "capacity_Ah": capacity,
                        "endpoint_or_truth_accessed": False,
                        **qc,
                    }
                )
    finally:
        middle_view.close()
    if opened_sessions != set(selected_by_name):
        raise a71.A71ContractError(
            "RWTH opened-session set differs from frozen selection"
        )
    cells = []
    for cell in a71.EXPECTED_CELL_TOKENS:
        values = tuple(capacities_by_cell[cell])
        if len(values) != 5:
            raise a71.A71ContractError(
                "RWTH extracted prefix is not exactly five observations"
            )
        cells.append(
            a71.PrefixCell(
                anonymous_cell_key=a71.anonymous_cell_key(cell),
                capacities_ah=values,
                features=a71.common_first5_features(values),
                session_types=tuple(
                    item.session_type for item in sessions_by_cell[cell]
                ),
                session_name_hashes=tuple(
                    hashlib.sha256(item.session_name.encode()).hexdigest()
                    for item in sessions_by_cell[cell]
                ),
            )
        )
    return (
        cells,
        audit_rows,
        {
            "declared_cell_count": 48,
            "selected_session_count": 240,
            "opened_session_count": len(opened_sessions),
            "unselected_session_payloads_opened": False,
            "later_capacity_sessions_opened": False,
            "endpoint_or_truth_accessed": False,
            "units_rows_skipped": 240,
            "capacity_field": "AhStep",
            "selected_session_digest": a71.selected_session_digest(selected),
        },
    )


create_prediction_commitment = a71.create_prediction_commitment
A71ContractError = a71.A71ContractError

__all__ = [
    "A71ContractError",
    "PROTOCOL_ID",
    "RUN_ID",
    "RUN_BASENAME",
    "extract_prefix_cells",
    "select_first_five_sessions",
    "create_prediction_commitment",
]
