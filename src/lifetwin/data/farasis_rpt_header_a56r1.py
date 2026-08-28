from __future__ import annotations

from collections import Counter
import io
import math
import re
from typing import Any
import xml.etree.ElementTree as ET
import zipfile

from lifetwin.data.farasis_rpt_observation_a56 import (
    FarasisA56ContractError,
    _column_index,
    _workbook_sheet_paths,
    inventory_members,
)


NS_MAIN = "http://schemas.openxmlformats.org/spreadsheetml/2006/main"


def _normalize(value: str) -> str:
    return re.sub(r"\s+", " ", value.strip().casefold())


def _is_numeric_string(value: str) -> bool:
    try:
        return math.isfinite(float(value))
    except ValueError:
        return False


def _shared_strings(book: zipfile.ZipFile) -> list[str]:
    path = "xl/sharedStrings.xml"
    if path not in book.namelist():
        return []
    root = ET.fromstring(book.read(path))
    return [
        "".join(node.text or "" for node in item.iter(f"{{{NS_MAIN}}}t"))
        for item in root.findall(f"{{{NS_MAIN}}}si")
    ]


def _string_cell(cell: ET.Element, shared: list[str]) -> str | None:
    if cell.find(f"{{{NS_MAIN}}}f") is not None:
        raise FarasisA56ContractError("formula cells are forbidden in A56R1")
    cell_type = cell.attrib.get("t")
    if cell_type == "inlineStr":
        return "".join(node.text or "" for node in cell.iter(f"{{{NS_MAIN}}}t"))
    value = cell.find(f"{{{NS_MAIN}}}v")
    if value is None or value.text is None:
        return None
    if cell_type == "s":
        try:
            return shared[int(value.text)]
        except (IndexError, ValueError) as error:
            raise FarasisA56ContractError("invalid shared-string reference") from error
    if cell_type == "str":
        return value.text
    return None


def workbook_header_tokens(payload: bytes) -> set[str]:
    """Read only string cells in the first 20 worksheet rows."""

    try:
        with zipfile.ZipFile(io.BytesIO(payload)) as book:
            names = set(book.namelist())
            if any(
                "externallinks" in name.casefold() or "vbaproject" in name.casefold()
                for name in names
            ):
                raise FarasisA56ContractError("external links or VBA are forbidden")
            shared = _shared_strings(book)
            tokens: set[str] = set()
            for _sheet_name, sheet_path in _workbook_sheet_paths(book):
                root = ET.fromstring(book.read(sheet_path))
                rows = root.findall(
                    f".//{{{NS_MAIN}}}sheetData/{{{NS_MAIN}}}row"
                )[:20]
                for row in rows:
                    for cell in row.findall(f"{{{NS_MAIN}}}c"):
                        _column_index(cell.attrib.get("r", ""))
                        value = _string_cell(cell, shared)
                        if value is None:
                            continue
                        token = _normalize(value)
                        if (
                            token
                            and len(token) <= 128
                            and not _is_numeric_string(token)
                        ):
                            tokens.add(token)
            return tokens
    except zipfile.BadZipFile as error:
        raise FarasisA56ContractError("xlsx member is not a ZIP container") from error


def inventory_header_tokens(archive_path: str) -> dict[str, Any]:
    with zipfile.ZipFile(archive_path) as archive:
        identities = inventory_members(archive)
        frequency: Counter[str] = Counter()
        token_set_frequency: Counter[tuple[str, ...]] = Counter()
        for identity in identities:
            tokens = workbook_header_tokens(archive.read(identity.member_name))
            frequency.update(tokens)
            token_set_frequency[tuple(sorted(tokens))] += 1
    return {
        "schema_version": "lifetwin.farasis_a56r1.header_inventory.aggregate.v1",
        "run_scope": "outcome_free_first_20_rows_string_cells_only",
        "workbook_count": len(identities),
        "normalized_token_workbook_frequency": dict(sorted(frequency.items())),
        "normalized_token_set_frequency": [
            {"tokens": list(tokens), "workbook_count": count}
            for tokens, count in sorted(
                token_set_frequency.items(), key=lambda item: (-item[1], item[0])
            )
        ],
        "numeric_cell_values_read": False,
        "capacity_endpoint_or_label_values_read": False,
        "raw_cell_ids_or_member_paths_exported": False,
        "scientific_evidence_increment": 0,
    }


__all__ = ["inventory_header_tokens", "workbook_header_tokens"]
