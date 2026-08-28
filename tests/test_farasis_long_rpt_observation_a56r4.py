from __future__ import annotations

import io
from pathlib import Path
import zipfile

from lifetwin.data.farasis_long_rpt_observation_a56r4 import (
    parse_long_rpt_workbook,
    qualify_long_archive,
)


def _long_workbook(
    capacities: list[float],
    *,
    coordinate_header: str = "RPT number",
    capacity_header: str = "discharge_ah",
    coordinate_column: str = "F",
    capacity_column: str = "B",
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
        rows = [
            '<row r="1">'
            f'<c r="{coordinate_column}1" t="inlineStr"><is><t>{coordinate_header}</t></is></c>'
            f'<c r="{capacity_column}1" t="inlineStr"><is><t>{capacity_header}</t></is></c>'
            "</row>"
        ]
        for row_index, (ordinal, capacity) in enumerate(zip(coordinates, capacities), start=2):
            rows.append(
                f'<row r="{row_index}">'
                f'<c r="{coordinate_column}{row_index}" t="inlineStr"><is><t>RPT{ordinal}</t></is></c>'
                f'<c r="{capacity_column}{row_index}"><v>{capacity}</v></c></row>'
            )
        book.writestr(
            "xl/worksheets/sheet1.xml",
            '<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">'
            f"<sheetData>{''.join(rows)}</sheetData></worksheet>",
        )
    return output.getvalue()


def test_long_parser_accepts_both_observed_layout_variants() -> None:
    schema, rows = parse_long_rpt_workbook(
        _long_workbook([1.0, 0.99, 0.98, 0.97, 0.96, 0.9])
    )
    assert schema.endswith("|discharge_ah")
    assert [row.coordinate for row in rows] == list(range(6))
    schema, rows = parse_long_rpt_workbook(
        _long_workbook(
            [1.0, 0.99, 0.98],
            coordinate_header="RPT",
            capacity_header="discharge_cap",
            coordinate_column="B",
            capacity_column="D",
            ordinals=[0, 2, 5],
        )
    )
    assert schema.endswith("|discharge_cap")
    assert [row.coordinate for row in rows] == [0, 2, 5]


def test_full_long_archive_conserves_123_cells(tmp_path: Path) -> None:
    archive_path = tmp_path / "rpt_data.zip"
    workbook = _long_workbook([1.0, 1.0, 1.0, 1.0, 1.0, 0.9, 0.79, 0.78])
    with zipfile.ZipFile(archive_path, "w") as archive:
        for index in range(1, 124):
            archive.writestr(
                f"rpt_data/PA-b1/{index:03d}_dchg_cap_rpt.xlsx", workbook
            )
    aggregate, ledger = qualify_long_archive(str(archive_path))
    assert aggregate["primary_flow"]["at_risk"] == 123
    assert aggregate["primary_flow"]["interval_event"] == 123
    assert aggregate["variants"]["persistence_confirmed_80"]["interval_event"] == 123
    assert "cell_id" not in ledger[0]
