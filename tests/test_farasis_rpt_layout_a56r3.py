from __future__ import annotations

import io
import zipfile

from lifetwin.data.farasis_rpt_layout_a56r3 import workbook_string_layout


def test_layout_inventory_reports_positions_without_numeric_values() -> None:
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
        book.writestr(
            "xl/worksheets/sheet1.xml",
            '<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">'
            '<sheetData><row r="1"><c r="A1" t="inlineStr"><is><t>RPT number</t></is></c>'
            '<c r="B1" t="inlineStr"><is><t>RPT0</t></is></c></row>'
            '<row r="2"><c r="D2" t="inlineStr"><is><t>discharge_ah</t></is></c>'
            '<c r="E2"><v>1.0</v></c></row></sheetData></worksheet>',
        )
    layout = workbook_string_layout(output.getvalue())
    assert layout["coordinate_column"] == 1
    assert layout["capacity_column"] == 4
    assert layout["same_column"] is False
    assert layout["RPT_token_row_counts"] == [{"sheet": 1, "row": 1, "count": 1}]
