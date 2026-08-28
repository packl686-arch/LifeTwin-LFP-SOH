from __future__ import annotations

import io
import json
from pathlib import Path
import zipfile

import pytest

from lifetwin.data.farasis_rpt_observation_a56 import (
    FarasisA56ContractError,
    _persistence_confirmed_variant,
    _variant,
    inventory_members,
    parse_rpt_workbook,
    qualify_archive,
    RPTObservation,
)


ROOT = Path(__file__).resolve().parents[1]
PROTOCOL = ROOT / "research/early_cycle_shift/q1_protocol_v2/PROTOCOL_V2_1_AMENDMENT_A56_FARASIS_RPT_OBSERVATION_QUALIFICATION_20260827.json"


def _xlsx_bytes(rows: list[tuple[object, object]], *, formula: bool = False) -> bytes:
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
        xml_rows = [
            '<row r="1"><c r="A1" t="inlineStr"><is><t>RPT number</t></is></c>'
            '<c r="B1" t="inlineStr"><is><t>Discharge capacity (Ah)</t></is></c></row>'
        ]
        for index, (coordinate, capacity) in enumerate(rows, start=2):
            capacity_cell = (
                f'<c r="B{index}"><f>1+1</f><v>{capacity}</v></c>'
                if formula and index == 2
                else f'<c r="B{index}"><v>{capacity}</v></c>'
            )
            xml_rows.append(
                f'<row r="{index}"><c r="A{index}"><v>{coordinate}</v></c>'
                f"{capacity_cell}</row>"
            )
        book.writestr(
            "xl/worksheets/sheet1.xml",
            '<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">'
            f"<sheetData>{''.join(xml_rows)}</sheetData></worksheet>",
        )
    return output.getvalue()


def test_protocol_freezes_non_p100_zero_promotion_boundary() -> None:
    payload = json.loads(PROTOCOL.read_text(encoding="utf-8"))
    assert payload["estimand"]["not_p100"] is True
    assert payload["estimand"]["landmark"] == "fifth_strictly_valid_RPT_observation"
    assert payload["qualification_gates"]["analysis_eligible_comparable_increment"] == 0
    assert payload["qualification_gates"]["model_ready_increment"] == 0
    assert payload["qualification_gates"]["Tongji_access_authorized"] is False


def test_restricted_xlsx_reader_parses_strict_coordinate_capacity_pair() -> None:
    sheet, rows = parse_rpt_workbook(
        _xlsx_bytes([(index, 1.1 - index * 0.01) for index in range(1, 8)])
    )
    assert sheet == "RPT"
    assert [row.coordinate for row in rows] == list(range(1, 8))
    assert rows[0].capacity_ah == pytest.approx(1.09)


@pytest.mark.parametrize(
    "rows,pattern",
    [
        ([(1, 1.0), (1, 0.9)], "strictly increasing"),
        ([(1, 1.0), (2, -0.1)], "strictly positive"),
        ([(1.5, 1.0), (2, 0.9)], "positive integer"),
    ],
)
def test_restricted_xlsx_reader_fails_closed_on_numeric_contract(
    rows: list[tuple[object, object]], pattern: str
) -> None:
    with pytest.raises(FarasisA56ContractError, match=pattern):
        parse_rpt_workbook(_xlsx_bytes(rows))


def test_restricted_xlsx_reader_rejects_formula_cells() -> None:
    with pytest.raises(FarasisA56ContractError, match="formula"):
        parse_rpt_workbook(_xlsx_bytes([(1, 1.0)], formula=True))


def test_primary_endpoint_is_post_RPT5_interval_or_right_censor() -> None:
    event = _variant(
        [
            RPTObservation(1, 1.00),
            RPTObservation(2, 1.01),
            RPTObservation(3, 1.00),
            RPTObservation(4, 0.99),
            RPTObservation(5, 1.00),
            RPTObservation(7, 0.90),
            RPTObservation(10, 0.79),
            RPTObservation(12, 0.78),
        ],
        0.80,
    )
    assert event["at_risk"] is True
    assert event["event_observed"] is True
    assert (event["left_coordinate"], event["right_coordinate"]) == (7, 10)
    assert event["persistence_confirmation_status"] == "confirmed_low"

    censored = _variant(
        [RPTObservation(index, 1.0 - 0.01 * index) for index in range(1, 9)],
        0.80,
    )
    assert censored["at_risk"] is True
    assert censored["event_observed"] is False
    assert censored["censor_coordinate"] == 8


def test_persistence_sensitivity_requires_two_consecutive_low_RPTs() -> None:
    observations = [
        RPTObservation(1, 1.00),
        RPTObservation(2, 1.01),
        RPTObservation(3, 1.00),
        RPTObservation(4, 0.99),
        RPTObservation(5, 1.00),
        RPTObservation(7, 0.79),
        RPTObservation(9, 0.90),
        RPTObservation(12, 0.78),
        RPTObservation(14, 0.77),
    ]
    result = _persistence_confirmed_variant(observations, 0.80)
    assert result["event_observed"] is True
    assert (result["left_coordinate"], result["right_coordinate"]) == (9, 12)
    assert result["confirmation_coordinate"] == 14


def test_unconfirmed_final_low_is_censored_at_last_above_RPT() -> None:
    observations = [
        RPTObservation(index, capacity)
        for index, capacity in enumerate(
            [1.0, 1.0, 1.0, 1.0, 1.0, 0.9, 0.79], start=1
        )
    ]
    result = _persistence_confirmed_variant(observations, 0.80)
    assert result["event_observed"] is False
    assert result["censor_coordinate"] == 6


def test_member_inventory_requires_exactly_one_workbook_per_001_to_123() -> None:
    payload = io.BytesIO()
    with zipfile.ZipFile(payload, "w") as archive:
        for index in range(1, 124):
            archive.writestr(
                f"rpt_data/PA-b1/{index:03d}_dchg_cap_rpt.xlsx", b"fixture"
            )
    payload.seek(0)
    with zipfile.ZipFile(payload) as archive:
        rows = inventory_members(archive)
    assert len(rows) == 123
    assert rows[0].cell_id == "001"
    assert rows[-1].cell_id == "123"


def test_member_inventory_rejects_missing_identity() -> None:
    payload = io.BytesIO()
    with zipfile.ZipFile(payload, "w") as archive:
        for index in range(1, 123):
            archive.writestr(
                f"rpt_data/PA-b1/{index:03d}_dchg_cap_rpt.xlsx", b"fixture"
            )
    payload.seek(0)
    with zipfile.ZipFile(payload) as archive:
        with pytest.raises(FarasisA56ContractError, match="expected 123"):
            inventory_members(archive)


def test_full_archive_qualification_conserves_123_cells_without_raw_values(
    tmp_path: Path,
) -> None:
    archive_path = tmp_path / "rpt_data.zip"
    workbook = _xlsx_bytes(
        [(1, 1.0), (2, 1.0), (3, 1.0), (4, 1.0), (5, 1.0), (6, 0.9), (7, 0.79), (8, 0.78)]
    )
    with zipfile.ZipFile(archive_path, "w") as archive:
        for index in range(1, 124):
            archive.writestr(
                f"rpt_data/PA-b1/{index:03d}_dchg_cap_rpt.xlsx", workbook
            )
    aggregate, ledger = qualify_archive(str(archive_path))
    assert aggregate["primary_flow"] == {
        "total": 123,
        "workbook_contract_failure": 0,
        "reference_incomplete": 0,
        "already_failed_at_or_before_RPT5": 0,
        "no_post_landmark_followup": 0,
        "at_risk": 123,
        "interval_event": 123,
        "right_censored": 0,
    }
    assert aggregate["variants"]["persistence_confirmed_80"]["interval_event"] == 123
    assert all("capacity" not in key for key in ledger[0])
    assert "cell_id" not in ledger[0]
