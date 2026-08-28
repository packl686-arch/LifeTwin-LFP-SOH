from __future__ import annotations

import io
from pathlib import Path
import zipfile

from lifetwin.data.farasis_grouped_rpt_a56r6 import (
    parse_grouped_rpt_workbook,
    qualify_grouped_archive,
)


def _workbook(rows: list[tuple[int, float]]) -> bytes:
    output = io.BytesIO()
    with zipfile.ZipFile(output, "w") as book:
        book.writestr("xl/workbook.xml", """<workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"><sheets><sheet name="S" sheetId="1" r:id="rId1"/></sheets></workbook>""")
        book.writestr("xl/_rels/workbook.xml.rels", """<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Target="worksheets/sheet1.xml"/></Relationships>""")
        xml_rows = ['<row r="1"><c r="B1" t="inlineStr"><is><t>discharge_ah</t></is></c><c r="F1" t="inlineStr"><is><t>RPT number</t></is></c></row>']
        for index, (ordinal, capacity) in enumerate(rows, start=2):
            xml_rows.append(f'<row r="{index}"><c r="B{index}"><v>{capacity}</v></c><c r="F{index}" t="inlineStr"><is><t>RPT{ordinal}</t></is></c></row>')
        book.writestr("xl/worksheets/sheet1.xml", '<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"><sheetData>' + ''.join(xml_rows) + '</sheetData></worksheet>')
    return output.getvalue()


def test_grouped_parser_sorts_ordinals_and_uses_median_and_mean() -> None:
    schema, median_rows, mean_rows, qc = parse_grouped_rpt_workbook(
        _workbook([(0, 1.0), (0, 1.2), (1, 0.9), (0, 0.8), (2, 0.7)])
    )
    assert schema == "discharge_ah"
    assert [row.coordinate for row in median_rows] == [0, 1, 2]
    assert median_rows[0].capacity_ah == 1.0
    assert mean_rows[0].capacity_ah == 1.0
    assert qc["duplicate_row_count"] == 2
    assert qc["raw_order_reversal_count"] == 1


def test_full_grouped_archive_conserves_123_cells(tmp_path: Path) -> None:
    archive_path = tmp_path / "rpt_data.zip"
    workbook = _workbook([(0, 1.0), (0, 1.0), (1, 1.0), (2, 1.0), (3, 1.0), (4, 1.0), (5, 0.9), (6, 0.79), (6, 0.78), (7, 0.77)])
    with zipfile.ZipFile(archive_path, "w") as archive:
        for index in range(1, 124):
            archive.writestr(f"rpt_data/PA-b1/{index:03d}_dchg_cap_rpt.xlsx", workbook)
    aggregate, ledger = qualify_grouped_archive(str(archive_path))
    assert aggregate["primary_flow"]["at_risk"] == 123
    assert aggregate["primary_flow"]["interval_event"] == 123
    assert aggregate["variant_flows"]["mean_first_crossing_80"]["interval_event"] == 123
    assert "cell_id" not in ledger[0]
