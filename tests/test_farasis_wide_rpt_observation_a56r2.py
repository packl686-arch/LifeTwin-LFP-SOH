from __future__ import annotations

import io
from pathlib import Path
import zipfile

import pytest

from lifetwin.data.farasis_rpt_observation_a56 import FarasisA56ContractError
from lifetwin.data.farasis_wide_rpt_observation_a56r2 import (
    parse_wide_rpt_workbook,
    qualify_wide_archive,
)


def _wide_workbook(
    capacities: list[float],
    *,
    coordinate_label: str = "RPT number",
    capacity_label: str = "discharge_ah",
    ordinals: list[int] | None = None,
) -> bytes:
    coordinates = list(range(len(capacities))) if ordinals is None else ordinals
    output = io.BytesIO()
    with zipfile.ZipFile(output, "w") as book:
        book.writestr(
            "xl/workbook.xml",
            """<workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"
            xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships">
            <sheets><sheet name="Summary" sheetId="1" r:id="rId1"/></sheets></workbook>""",
        )
        book.writestr(
            "xl/_rels/workbook.xml.rels",
            """<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
            <Relationship Id="rId1" Target="worksheets/sheet1.xml"/></Relationships>""",
        )
        coordinate_cells = [
            '<c r="A1" t="inlineStr"><is><t>'
            f"{coordinate_label}</t></is></c>"
        ]
        capacity_cells = [
            '<c r="A2" t="inlineStr"><is><t>'
            f"{capacity_label}</t></is></c>"
        ]
        for offset, (ordinal, capacity) in enumerate(zip(coordinates, capacities), start=2):
            column = chr(ord("A") + offset - 1)
            coordinate_cells.append(
                f'<c r="{column}1" t="inlineStr"><is><t>RPT{ordinal}</t></is></c>'
            )
            capacity_cells.append(f'<c r="{column}2"><v>{capacity}</v></c>')
        book.writestr(
            "xl/worksheets/sheet1.xml",
            '<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">'
            f'<sheetData><row r="1">{"".join(coordinate_cells)}</row>'
            f'<row r="2">{"".join(capacity_cells)}</row></sheetData></worksheet>',
        )
    return output.getvalue()


@pytest.mark.parametrize(
    "coordinate_label,capacity_label",
    [("RPT number", "discharge_ah"), ("RPT", "discharge_cap")],
)
def test_wide_parser_accepts_both_frozen_schema_variants(
    coordinate_label: str, capacity_label: str
) -> None:
    label, observations = parse_wide_rpt_workbook(
        _wide_workbook(
            [1.0, 0.99, 0.98, 0.97, 0.96, 0.9],
            coordinate_label=coordinate_label,
            capacity_label=capacity_label,
        )
    )
    assert label == capacity_label
    assert [row.coordinate for row in observations] == list(range(6))


def test_wide_parser_allows_missing_ordinals_but_not_reversal() -> None:
    _, observations = parse_wide_rpt_workbook(
        _wide_workbook([1.0, 0.99, 0.98], ordinals=[0, 2, 4])
    )
    assert [row.coordinate for row in observations] == [0, 2, 4]
    with pytest.raises(FarasisA56ContractError, match="strictly increasing"):
        parse_wide_rpt_workbook(
            _wide_workbook([1.0, 0.99, 0.98], ordinals=[0, 2, 1])
        )


def test_full_wide_archive_conserves_cells_and_exports_no_capacity(
    tmp_path: Path,
) -> None:
    archive_path = tmp_path / "rpt_data.zip"
    workbook = _wide_workbook([1.0, 1.0, 1.0, 1.0, 1.0, 0.9, 0.79, 0.78])
    with zipfile.ZipFile(archive_path, "w") as archive:
        for index in range(1, 124):
            archive.writestr(
                f"rpt_data/PA-b1/{index:03d}_dchg_cap_rpt.xlsx", workbook
            )
    aggregate, ledger = qualify_wide_archive(str(archive_path))
    assert aggregate["primary_flow"]["at_risk"] == 123
    assert aggregate["primary_flow"]["interval_event"] == 123
    assert aggregate["variants"]["persistence_confirmed_80"]["interval_event"] == 123
    assert all("capacity" not in key for key in ledger[0] if key != "capacity_schema_variant")
    assert "cell_id" not in ledger[0]
