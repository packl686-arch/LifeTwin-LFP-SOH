from __future__ import annotations

from collections import Counter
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
COORDINATE_LABELS = {"rpt number", "rpt"}
CAPACITY_LABELS = {"discharge_ah", "discharge_cap"}


def _normal(value: str) -> str:
    return re.sub(r"\s+", " ", value.strip().casefold())


def workbook_string_layout(payload: bytes) -> dict[str, Any]:
    try:
        with zipfile.ZipFile(io.BytesIO(payload)) as book:
            shared = _shared_strings(book)
            coordinate_labels: list[tuple[int, int, int, str]] = []
            capacity_labels: list[tuple[int, int, int, str]] = []
            rpt_tokens: list[tuple[int, int, int, int]] = []
            for sheet_index, (_name, sheet_path) in enumerate(
                _workbook_sheet_paths(book), start=1
            ):
                root = ET.fromstring(book.read(sheet_path))
                rows = root.findall(
                    f".//{{{NS_MAIN}}}sheetData/{{{NS_MAIN}}}row"
                )[:20]
                for logical_row, row in enumerate(rows, start=1):
                    for cell in row.findall(f"{{{NS_MAIN}}}c"):
                        column = _column_index(cell.attrib.get("r", "")) + 1
                        value = _string_cell(cell, shared)
                        if value is None:
                            continue
                        token = _normal(value)
                        position = (sheet_index, logical_row, column, token)
                        if token in COORDINATE_LABELS:
                            coordinate_labels.append(position)
                        if token in CAPACITY_LABELS:
                            capacity_labels.append(position)
                        match = re.fullmatch(r"rpt\s*(\d+)", token)
                        if match is not None:
                            rpt_tokens.append(
                                (sheet_index, logical_row, column, int(match.group(1)))
                            )
    except zipfile.BadZipFile as error:
        raise FarasisA56ContractError("xlsx member is not a ZIP container") from error
    if len(coordinate_labels) != 1 or len(capacity_labels) != 1:
        raise FarasisA56ContractError("layout requires one coordinate and capacity label")
    coordinate = coordinate_labels[0]
    capacity = capacity_labels[0]
    rpt_rows = Counter((sheet, row) for sheet, row, _column, _ordinal in rpt_tokens)
    return {
        "coordinate_label": coordinate[3],
        "coordinate_sheet": coordinate[0],
        "coordinate_row": coordinate[1],
        "coordinate_column": coordinate[2],
        "capacity_label": capacity[3],
        "capacity_sheet": capacity[0],
        "capacity_row": capacity[1],
        "capacity_column": capacity[2],
        "same_sheet": coordinate[0] == capacity[0],
        "same_row": coordinate[1] == capacity[1],
        "same_column": coordinate[2] == capacity[2],
        "RPT_token_row_counts": sorted(
            (
                {"sheet": sheet, "row": row, "count": count}
                for (sheet, row), count in rpt_rows.items()
            ),
            key=lambda item: (item["sheet"], item["row"]),
        ),
    }


def inventory_layouts(archive_path: str) -> dict[str, Any]:
    with zipfile.ZipFile(archive_path) as archive:
        identities = inventory_members(archive)
        patterns: Counter[str] = Counter()
        for identity in identities:
            layout = workbook_string_layout(archive.read(identity.member_name))
            key = repr(sorted(layout.items()))
            patterns[key] += 1
    return {
        "schema_version": "lifetwin.farasis_a56r3.layout_inventory.aggregate.v1",
        "workbook_count": len(identities),
        "layout_pattern_frequency": [
            {"layout_repr": pattern, "workbook_count": count}
            for pattern, count in sorted(patterns.items(), key=lambda item: (-item[1], item[0]))
        ],
        "numeric_cell_values_read": False,
        "capacity_endpoint_or_label_values_read": False,
        "raw_identity_or_member_path_exported": False,
        "scientific_evidence_increment": 0,
    }


__all__ = ["inventory_layouts", "workbook_string_layout"]
