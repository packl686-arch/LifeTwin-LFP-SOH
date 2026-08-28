from __future__ import annotations

import io
import zipfile

from lifetwin.data.farasis_rpt_coordinate_a56r5 import coordinate_sequence


def test_coordinate_sequence_preserves_duplicates_and_reversals() -> None:
    output = io.BytesIO()
    with zipfile.ZipFile(output, "w") as book:
        book.writestr("xl/workbook.xml", """<workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"><sheets><sheet name="S" sheetId="1" r:id="rId1"/></sheets></workbook>""")
        book.writestr("xl/_rels/workbook.xml.rels", """<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Target="worksheets/sheet1.xml"/></Relationships>""")
        book.writestr("xl/worksheets/sheet1.xml", '<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"><sheetData><row r="1"><c r="B1" t="inlineStr"><is><t>discharge_cap</t></is></c><c r="F1" t="inlineStr"><is><t>RPT number</t></is></c></row><row r="2"><c r="F2" t="inlineStr"><is><t>RPT0</t></is></c></row><row r="3"><c r="F3" t="inlineStr"><is><t>RPT2</t></is></c></row><row r="4"><c r="F4" t="inlineStr"><is><t>RPT1</t></is></c></row><row r="5"><c r="F5" t="inlineStr"><is><t>RPT1</t></is></c></row></sheetData></worksheet>')
    label, sequence = coordinate_sequence(output.getvalue())
    assert label == "discharge_cap"
    assert sequence == (0, 2, 1, 1)
