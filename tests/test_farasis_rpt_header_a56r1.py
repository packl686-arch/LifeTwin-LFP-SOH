from __future__ import annotations

import io
import zipfile

import pytest

from lifetwin.data.farasis_rpt_header_a56r1 import workbook_header_tokens
from lifetwin.data.farasis_rpt_observation_a56 import FarasisA56ContractError


def _workbook(*, formula: bool = False) -> bytes:
    output = io.BytesIO()
    with zipfile.ZipFile(output, "w") as book:
        book.writestr(
            "xl/workbook.xml",
            """<workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"
            xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships">
            <sheets><sheet name="RPT" sheetId="1" r:id="rId1"/></sheets></workbook>""",
        )
        book.writestr(
            "xl/_rels/workbook.xml.rels",
            """<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
            <Relationship Id="rId1" Target="worksheets/sheet1.xml"/></Relationships>""",
        )
        formula_xml = "<f>1+1</f>" if formula else ""
        book.writestr(
            "xl/worksheets/sheet1.xml",
            '<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">'
            '<sheetData><row r="1">'
            '<c r="A1" t="inlineStr"><is><t> RPT Number </t></is></c>'
            '<c r="B1" t="inlineStr"><is><t>Dchg. Cap.(Ah)</t></is></c>'
            f'</row><row r="2"><c r="A2"><v>1</v></c><c r="B2">{formula_xml}<v>1.0</v></c>'
            "</row></sheetData></worksheet>",
        )
    return output.getvalue()


def test_header_inventory_reads_string_tokens_but_not_numeric_cells() -> None:
    assert workbook_header_tokens(_workbook()) == {
        "rpt number",
        "dchg. cap.(ah)",
    }


def test_header_inventory_rejects_formula_even_in_first_20_rows() -> None:
    with pytest.raises(FarasisA56ContractError, match="formula"):
        workbook_header_tokens(_workbook(formula=True))
