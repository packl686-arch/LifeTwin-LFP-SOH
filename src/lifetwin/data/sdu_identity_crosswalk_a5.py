"""Outcome-free SDU member/Battery_ID/Protocol_ID crosswalk audit for A5."""

from __future__ import annotations

from dataclasses import asdict, dataclass
import csv
import io
import math
from pathlib import Path
from zipfile import ZipFile

from lifetwin.data.sdu_interval_qualification_v2 import (
    EXPECTED_HEADER,
    EXPECTED_MEMBERS,
    validate_sdu_archive_identity,
)


@dataclass(frozen=True)
class SDUIdentityRow:
    member_name: str
    filename_ordinal: int
    battery_id: int
    protocol_id: str
    filename_equals_battery_id: bool

    def to_dict(self) -> dict[str, object]:
        return asdict(self)


def _integral_identity(value: str) -> int:
    try:
        numeric = float(value)
    except ValueError as exc:
        raise ValueError("SDU first-row Battery_ID is not numeric") from exc
    if not math.isfinite(numeric) or not numeric.is_integer():
        raise ValueError("SDU first-row Battery_ID is not integral")
    return int(numeric)


def read_sdu_first_row_identity(stream: io.BufferedIOBase) -> tuple[int, str]:
    text = io.TextIOWrapper(stream, encoding="utf-8-sig", newline="")
    reader = csv.reader(text)
    try:
        header = tuple(next(reader))
        row = next(reader)
    except StopIteration as exc:
        raise ValueError("SDU member lacks header or first data row") from exc
    if header != EXPECTED_HEADER:
        raise ValueError("SDU member header drifted")
    if len(row) != len(EXPECTED_HEADER):
        raise ValueError("SDU first data row width drifted")
    battery_id = _integral_identity(row[EXPECTED_HEADER.index("Battery_ID")].strip())
    protocol_id = row[EXPECTED_HEADER.index("Protocol_ID")].strip()
    if not protocol_id:
        raise ValueError("SDU first-row Protocol_ID is empty")
    return battery_id, protocol_id


def audit_sdu_identity_crosswalk(
    archive_path: Path,
) -> tuple[list[SDUIdentityRow], dict[str, object]]:
    identity = validate_sdu_archive_identity(archive_path)
    rows: list[SDUIdentityRow] = []
    with ZipFile(archive_path) as archive:
        for member in EXPECTED_MEMBERS:
            ordinal = int(Path(member).stem)
            with archive.open(member) as stream:
                battery_id, protocol_id = read_sdu_first_row_identity(stream)
            rows.append(
                SDUIdentityRow(
                    member_name=member,
                    filename_ordinal=ordinal,
                    battery_id=battery_id,
                    protocol_id=protocol_id,
                    filename_equals_battery_id=ordinal == battery_id,
                )
            )
    battery_ids = [row.battery_id for row in rows]
    duplicate_ids = sorted(
        identity for identity in set(battery_ids) if battery_ids.count(identity) > 1
    )
    protocol_ids = sorted({row.protocol_id for row in rows})
    one_to_one = len(set(battery_ids)) == len(rows)
    return rows, {
        "run_id": "SDU_IDENTITY_CROSSWALK_A5_A1",
        "execution_status": "completed",
        "computation_status": "completed",
        "scientific_gate_status": "not_evaluated_identity_only",
        "archive_identity": identity,
        "member_count": len(rows),
        "unique_battery_id_count": len(set(battery_ids)),
        "duplicate_battery_ids": duplicate_ids,
        "member_to_battery_id_one_to_one": one_to_one,
        "filename_equals_battery_id_count": sum(
            row.filename_equals_battery_id for row in rows
        ),
        "filename_mismatch_count": sum(
            not row.filename_equals_battery_id for row in rows
        ),
        "unique_protocol_id_count": len(protocol_ids),
        "protocol_ids": protocol_ids,
        "capacity_or_L80_semantically_parsed": False,
        "first_record_other_fields_transiently_tokenized": True,
        "A1_retried_or_overwritten": False,
        "numeric_qualification_authorized": False,
        "training_authorized": False,
    }
