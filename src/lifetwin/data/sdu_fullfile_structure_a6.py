"""Outcome-free full-file SDU identity and clock-structure audit.

This module is intentionally unable to select capacity, current, voltage, energy,
resistance, temperature, or imported lifetime fields.  It explains the closed A6
execution failure without retrying the interval endpoint qualification.
"""

from __future__ import annotations

from collections import Counter
from dataclasses import asdict, dataclass
import csv
import hashlib
import math
from pathlib import Path
from typing import BinaryIO, Callable, Sequence
from zipfile import ZipFile

import numpy as np
import pandas as pd

from lifetwin.data.sdu_interval_qualification_v2 import (
    EXPECTED_MEMBERS,
    validate_sdu_archive_identity,
)


CROSSWALK_SHA256 = (
    "737bb69c1d71872f201cb70e73df7d02b96e26a1a18ab8a151de534ecfd9124a"
)
STRUCTURE_COLUMNS = (
    "Test_Time(s)",
    "Cycle_Index",
    "Battery_ID",
    "Protocol_ID",
)


class SDUFullFileStructureError(ValueError):
    """Raised when the frozen identity/clock structure contract is violated."""


@dataclass(frozen=True)
class SDUFullFileStructureRow:
    member_name: str
    battery_id: int
    protocol_id: str
    row_count: int
    test_time_reset_count: int
    cycle_index_reset_count: int
    joint_reset_count: int
    test_time_only_reset_count: int
    cycle_index_only_reset_count: int

    def to_dict(self) -> dict[str, object]:
        return asdict(self)


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def _normalize_battery_id(value: object) -> int:
    try:
        numeric = float(value)
    except (TypeError, ValueError) as exc:
        raise SDUFullFileStructureError("Battery_ID is not numeric") from exc
    if not math.isfinite(numeric) or not numeric.is_integer():
        raise SDUFullFileStructureError("Battery_ID is not integral")
    return int(numeric)


def _normalize_protocol_id(value: object) -> str:
    text = str(value).strip()
    if not text or text.lower() in {"nan", "none", "null"}:
        raise SDUFullFileStructureError("Protocol_ID is missing")
    return text


def load_frozen_crosswalk(path: str | Path) -> dict[str, tuple[int, str]]:
    source = Path(path)
    if _sha256(source) != CROSSWALK_SHA256:
        raise SDUFullFileStructureError("SDU crosswalk hash drifted")
    with source.open(encoding="utf-8", newline="") as stream:
        rows = list(csv.DictReader(stream))
    if len(rows) != 86:
        raise SDUFullFileStructureError("SDU crosswalk must contain 86 rows")
    mapping: dict[str, tuple[int, str]] = {}
    battery_ids: list[int] = []
    for row in rows:
        member = row["member_name"]
        battery_id = int(row["battery_id"])
        protocol_id = row["protocol_id"].strip()
        if member in mapping or not protocol_id:
            raise SDUFullFileStructureError("SDU crosswalk is invalid")
        mapping[member] = (battery_id, protocol_id)
        battery_ids.append(battery_id)
    if set(mapping) != set(EXPECTED_MEMBERS) or len(set(battery_ids)) != 86:
        raise SDUFullFileStructureError("SDU crosswalk identity set drifted")
    return mapping


def _numeric(series: pd.Series, *, name: str) -> np.ndarray:
    values = pd.to_numeric(series, errors="coerce").to_numpy(dtype=float)
    if not np.isfinite(values).all():
        raise SDUFullFileStructureError(f"{name} contains missing or nonnumeric values")
    return values


def audit_sdu_member_identity_clock(
    stream: BinaryIO,
    *,
    member_name: str,
    expected_battery_id: int,
    expected_protocol_id: str,
    chunksize: int = 250_000,
) -> SDUFullFileStructureRow:
    """Read only the four frozen structural columns across one complete member."""

    if chunksize < 1:
        raise ValueError("chunksize must be positive")
    row_count = 0
    time_resets = 0
    cycle_resets = 0
    joint_resets = 0
    previous_time: float | None = None
    previous_cycle: int | None = None
    for chunk in pd.read_csv(
        stream,
        usecols=list(STRUCTURE_COLUMNS),
        chunksize=chunksize,
        low_memory=False,
    ):
        if chunk.empty:
            continue
        time = _numeric(chunk["Test_Time(s)"], name="Test_Time(s)")
        cycle = _numeric(chunk["Cycle_Index"], name="Cycle_Index")
        if (time < 0).any():
            raise SDUFullFileStructureError("Test_Time(s) is negative")
        rounded_cycle = np.rint(cycle)
        if not np.array_equal(cycle, rounded_cycle) or (rounded_cycle <= 0).any():
            raise SDUFullFileStructureError("Cycle_Index is not positive integral")
        cycle_int = rounded_cycle.astype(np.int64)

        battery_ids = {
            _normalize_battery_id(value) for value in chunk["Battery_ID"].unique()
        }
        protocols = {
            _normalize_protocol_id(value) for value in chunk["Protocol_ID"].unique()
        }
        if battery_ids != {expected_battery_id}:
            raise SDUFullFileStructureError(
                f"{member_name} Battery_ID is not constant at the frozen value"
            )
        if protocols != {expected_protocol_id}:
            raise SDUFullFileStructureError(
                f"{member_name} Protocol_ID is not constant at the frozen value"
            )

        if previous_time is None:
            time_previous = np.concatenate(([time[0]], time[:-1]))
            cycle_previous = np.concatenate(([cycle_int[0]], cycle_int[:-1]))
            valid_adjacency = np.ones(time.size, dtype=bool)
            valid_adjacency[0] = False
        else:
            time_previous = np.concatenate(([previous_time], time[:-1]))
            cycle_previous = np.concatenate(([previous_cycle], cycle_int[:-1]))
            valid_adjacency = np.ones(time.size, dtype=bool)
        time_decrease = (time < time_previous) & valid_adjacency
        cycle_decrease = (cycle_int < cycle_previous) & valid_adjacency
        time_resets += int(time_decrease.sum())
        cycle_resets += int(cycle_decrease.sum())
        joint_resets += int((time_decrease & cycle_decrease).sum())
        previous_time = float(time[-1])
        previous_cycle = int(cycle_int[-1])
        row_count += len(chunk)

    if row_count == 0:
        raise SDUFullFileStructureError(f"{member_name} has no data rows")
    return SDUFullFileStructureRow(
        member_name=member_name,
        battery_id=expected_battery_id,
        protocol_id=expected_protocol_id,
        row_count=row_count,
        test_time_reset_count=time_resets,
        cycle_index_reset_count=cycle_resets,
        joint_reset_count=joint_resets,
        test_time_only_reset_count=time_resets - joint_resets,
        cycle_index_only_reset_count=cycle_resets - joint_resets,
    )


def aggregate_sdu_identity_clock(
    rows: Sequence[SDUFullFileStructureRow],
) -> dict[str, object]:
    if len(rows) != 86:
        raise SDUFullFileStructureError("all 86 SDU members are required")
    if len({row.member_name for row in rows}) != 86:
        raise SDUFullFileStructureError("SDU member names are not unique")
    if len({row.battery_id for row in rows}) != 86:
        raise SDUFullFileStructureError("SDU Battery_ID values are not unique")
    protocol_counts = Counter(row.protocol_id for row in rows)
    return {
        "run_id": "SDU_FULLFILE_IDENTITY_CLOCK_A6_POSTCLOSE_A1",
        "execution_status": "completed",
        "computation_status": "completed",
        "scientific_gate_status": "not_evaluated_structure_only",
        "member_count": len(rows),
        "full_file_identity_constancy_passed_count": len(rows),
        "unique_battery_id_count": len({row.battery_id for row in rows}),
        "unique_protocol_id_count": len(protocol_counts),
        "protocol_member_counts": dict(sorted(protocol_counts.items())),
        "members_with_test_time_resets": sum(
            row.test_time_reset_count > 0 for row in rows
        ),
        "members_with_cycle_index_resets": sum(
            row.cycle_index_reset_count > 0 for row in rows
        ),
        "members_with_joint_resets": sum(row.joint_reset_count > 0 for row in rows),
        "total_test_time_reset_boundaries": sum(
            row.test_time_reset_count for row in rows
        ),
        "total_cycle_index_reset_boundaries": sum(
            row.cycle_index_reset_count for row in rows
        ),
        "total_joint_reset_boundaries": sum(row.joint_reset_count for row in rows),
        "capacity_current_voltage_or_L80_columns_selected": False,
        "historical_A6_retried_or_overwritten": False,
        "numeric_endpoint_qualification_authorized": False,
        "source_family_count_increment": 0,
        "training_authorized": False,
    }


def audit_sdu_archive_identity_clock(
    archive_path: str | Path,
    crosswalk_path: str | Path,
    *,
    chunksize: int = 250_000,
    progress: Callable[[int, int], None] | None = None,
) -> tuple[list[SDUFullFileStructureRow], dict[str, object]]:
    archive = Path(archive_path)
    archive_identity = validate_sdu_archive_identity(archive)
    crosswalk = load_frozen_crosswalk(crosswalk_path)
    rows: list[SDUFullFileStructureRow] = []
    with ZipFile(archive) as source:
        for ordinal, member in enumerate(EXPECTED_MEMBERS, start=1):
            expected_battery, expected_protocol = crosswalk[member]
            with source.open(member) as stream:
                row = audit_sdu_member_identity_clock(
                    stream,
                    member_name=member,
                    expected_battery_id=expected_battery,
                    expected_protocol_id=expected_protocol,
                    chunksize=chunksize,
                )
            rows.append(row)
            if progress is not None:
                progress(ordinal, len(EXPECTED_MEMBERS))
    aggregate = aggregate_sdu_identity_clock(rows)
    aggregate["archive_identity"] = archive_identity
    return rows, aggregate
