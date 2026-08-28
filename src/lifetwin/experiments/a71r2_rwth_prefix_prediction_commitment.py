"""A71R2: RWTH prefix commitment with the documented two-line CSV header."""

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
from lifetwin.experiments.a71r1_rwth_prefix_prediction_commitment import (
    select_first_five_sessions,
)


RUN_ID = "A71R2_RWTH_PREFIX_PREDICTION_COMMITMENT_A1_20260828"
RUN_BASENAME = "a71r2_rwth_prefix_prediction_commitment_a1"
PROTOCOL_ID = "LIFETWIN_Q1_V2_1_A71R2_RWTH_PREFIX_PREDICTION_COMMITMENT_20260828"
REQUIRED_COLUMNS = frozenset({"Zeit", "Zyklus", "AhEla", "Strom"})
UNITS = {"Zeit": "", "Zyklus": "", "AhEla": "AhDch", "Strom": "A"}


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
        if tuple(reader.fieldnames or ()) != tuple(selected.header.split(",")):
            raise a71.A71ContractError("RWTH CSV header differs from A70")
        if not REQUIRED_COLUMNS.issubset(set(reader.fieldnames or ())):
            raise a71.A71ContractError("RWTH CSV required columns are missing")
        first = next(reader, None)
        if first is None or any(
            first.get(key) != value for key, value in UNITS.items()
        ):
            raise a71.A71ContractError("RWTH CSV units row is missing or malformed")
        row_count = 0
        capacities: list[float] = []
        two_amp_capacities: list[float] = []
        for row in reader:
            row_count += 1
            if None in row:
                raise a71.A71ContractError("RWTH CSV row has extra columns")
            if not row.get("Zeit") or not row.get("Zyklus"):
                raise a71.A71ContractError(
                    "RWTH numeric row has missing coordinate fields"
                )
            _finite(row["Zyklus"], name="Zyklus")
            capacity = _finite(row.get("AhEla", ""), name="AhEla")
            current = _finite(row.get("Strom", ""), name="Strom")
            if capacity < 0.0:
                raise a71.A71ContractError("RWTH AhEla must be nonnegative")
            capacities.append(capacity)
            if 1.8 <= abs(current) <= 2.2:
                two_amp_capacities.append(capacity)
        if row_count == 0 or not capacities:
            raise a71.A71ContractError("RWTH selected CSV contains no numeric rows")
        capacity_ah = max(capacities)
        if not 0.5 <= capacity_ah <= 3.0:
            raise a71.A71ContractError(
                "RWTH selected capacity is outside the frozen physical range"
            )
        if not two_amp_capacities:
            raise a71.A71ContractError(
                "RWTH selected capacity session has no 2 A corroborating row"
            )
        return capacity_ah, {
            "numeric_row_count": row_count,
            "two_amp_row_count": len(two_amp_capacities),
            "maximum_two_amp_row_AhEla": max(two_amp_capacities),
            "capacity_rule": "maximum finite nonnegative AhEla after the exact units row with at least one abs(Strom) in [1.8,2.2] A",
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
    audit_rows = []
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
