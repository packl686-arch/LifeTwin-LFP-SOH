from __future__ import annotations

from collections import Counter
import hashlib
import io
import re
from typing import Any
import xml.etree.ElementTree as ET
import zipfile

from lifetwin.data.farasis_rpt_header_a56r1 import _shared_strings, _string_cell
from lifetwin.data.farasis_rpt_observation_a56 import (
    FarasisA56ContractError,
    _column_index,
    _workbook_sheet_paths,
    inventory_members,
)


NS_MAIN = "http://schemas.openxmlformats.org/spreadsheetml/2006/main"
COORDINATE_HEADERS = {"rpt number", "rpt"}
CAPACITY_HEADERS = {"discharge_ah", "discharge_cap"}


def _normal(value: str) -> str:
    return re.sub(r"\s+", " ", value.strip().casefold())


def coordinate_sequence(payload: bytes) -> tuple[str, tuple[int, ...]]:
    try:
        with zipfile.ZipFile(io.BytesIO(payload)) as book:
            shared = _shared_strings(book)
            candidates: list[tuple[str, int, int, str]] = []
            sheet_roots: dict[str, ET.Element] = {}
            for sheet_name, sheet_path in _workbook_sheet_paths(book):
                root = ET.fromstring(book.read(sheet_path))
                sheet_roots[sheet_name] = root
                rows = root.findall(
                    f".//{{{NS_MAIN}}}sheetData/{{{NS_MAIN}}}row"
                )
                for logical_row, row in enumerate(rows[:20], start=1):
                    coordinate_columns: list[int] = []
                    capacity_labels: list[str] = []
                    for cell in row.findall(f"{{{NS_MAIN}}}c"):
                        value = _string_cell(cell, shared)
                        if value is None:
                            continue
                        token = _normal(value)
                        if token in COORDINATE_HEADERS:
                            coordinate_columns.append(
                                _column_index(cell.attrib.get("r", "")) + 1
                            )
                        if token in CAPACITY_HEADERS:
                            capacity_labels.append(token)
                    if coordinate_columns or capacity_labels:
                        if len(coordinate_columns) != 1 or len(capacity_labels) != 1:
                            raise FarasisA56ContractError(
                                "coordinate audit requires one frozen header pair"
                            )
                        candidates.append(
                            (
                                sheet_name,
                                logical_row,
                                coordinate_columns[0],
                                capacity_labels[0],
                            )
                        )
                        break
            if len(candidates) != 1:
                raise FarasisA56ContractError("coordinate audit header pair is ambiguous")
            sheet_name, header_row, coordinate_column, capacity_label = candidates[0]
            sequence: list[int] = []
            rows = sheet_roots[sheet_name].findall(
                f".//{{{NS_MAIN}}}sheetData/{{{NS_MAIN}}}row"
            )
            for logical_row, row in enumerate(rows, start=1):
                if logical_row <= header_row:
                    continue
                for cell in row.findall(f"{{{NS_MAIN}}}c"):
                    column = _column_index(cell.attrib.get("r", "")) + 1
                    if column != coordinate_column:
                        continue
                    value = _string_cell(cell, shared)
                    if value is None:
                        continue
                    match = re.fullmatch(r"rpt\s*(\d+)", _normal(value))
                    if match is None:
                        raise FarasisA56ContractError(
                            "non-RPT string in frozen coordinate column"
                        )
                    sequence.append(int(match.group(1)))
    except zipfile.BadZipFile as error:
        raise FarasisA56ContractError("xlsx member is not a ZIP container") from error
    if not sequence:
        raise FarasisA56ContractError("coordinate column has no RPT string tokens")
    return capacity_label, tuple(sequence)


def audit_coordinate_sequences(archive_path: str) -> dict[str, Any]:
    with zipfile.ZipFile(archive_path) as archive:
        identities = inventory_members(archive)
        patterns: Counter[tuple[str, tuple[int, ...]]] = Counter()
        workbook_rows: list[dict[str, Any]] = []
        for identity in identities:
            capacity_label, sequence = coordinate_sequence(
                archive.read(identity.member_name)
            )
            duplicate_count = len(sequence) - len(set(sequence))
            reversal_count = sum(
                right < left for left, right in zip(sequence, sequence[1:])
            )
            equal_adjacent_count = sum(
                right == left for left, right in zip(sequence, sequence[1:])
            )
            patterns[(capacity_label, sequence)] += 1
            workbook_rows.append(
                {
                    "anonymous_coordinate_record": hashlib.sha256(
                        f"farasis-a56r5|{identity.cell_id}".encode()
                    ).hexdigest()[:20],
                    "capacity_schema_variant": capacity_label,
                    "coordinate_count": len(sequence),
                    "unique_coordinate_count": len(set(sequence)),
                    "duplicate_count": duplicate_count,
                    "reversal_count": reversal_count,
                    "equal_adjacent_count": equal_adjacent_count,
                    "minimum_ordinal": min(sequence),
                    "maximum_ordinal": max(sequence),
                    "sequence_sha256": hashlib.sha256(repr(sequence).encode()).hexdigest(),
                }
            )
    return {
        "schema_version": "lifetwin.farasis_a56r5.coordinate_sequence_audit.v1",
        "workbook_count": len(workbook_rows),
        "workbooks_with_duplicates": sum(row["duplicate_count"] > 0 for row in workbook_rows),
        "workbooks_with_reversals": sum(row["reversal_count"] > 0 for row in workbook_rows),
        "workbooks_with_equal_adjacent": sum(
            row["equal_adjacent_count"] > 0 for row in workbook_rows
        ),
        "maximum_duplicate_count": max(row["duplicate_count"] for row in workbook_rows),
        "maximum_reversal_count": max(row["reversal_count"] for row in workbook_rows),
        "sequence_pattern_frequency": [
            {
                "capacity_schema_variant": capacity_label,
                "coordinate_sequence": list(sequence),
                "workbook_count": count,
            }
            for (capacity_label, sequence), count in sorted(
                patterns.items(), key=lambda item: (-item[1], item[0])
            )
        ],
        "anonymous_per_workbook_coordinate_QC": workbook_rows,
        "numeric_capacity_or_other_numeric_values_read": False,
        "raw_identity_or_member_path_exported": False,
        "scientific_evidence_increment": 0,
    }


__all__ = ["audit_coordinate_sequences", "coordinate_sequence"]
