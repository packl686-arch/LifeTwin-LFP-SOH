from __future__ import annotations

import io

import pytest

from lifetwin.experiments import a71_rwth_prefix_prediction_commitment as a71
from lifetwin.experiments.a71r2_rwth_prefix_prediction_commitment import (
    _capacity_from_csv,
)


def _selected() -> a71.SelectedSession:
    return a71.SelectedSession(
        "002",
        "anon",
        "session",
        "leaf.csv",
        "2013-01-01 120000",
        "TBA_CUv2",
        "Schritt,Zustand,Zeit,Programmdauer,Schrittdauer,Zyklus,Zyklusebene,Prozedur,Prozedurebene,AhAkku,AhLad,AhEla,AhStep,Energie,WhStep,Spannung,Strom,Temp1",
        "cp1252",
    )


def test_two_line_units_record_is_skipped() -> None:
    header = _selected().header
    payload = (
        header
        + "\n"
            + ",,,,,,,,,Ah,AhCha,AhDch,AhStep,Wh,WhStep,V,A,TBAC1\n"
        + "6,PAU,2013-01-01 14:45:01.1,1,1,0,0,TBA_CUv2,0,0,0,1.2,0,0,0,3.6,-2.0,20\n"
    ).encode("cp1252")
    capacity, qc = _capacity_from_csv(io.BytesIO(payload), selected=_selected())
    assert capacity == pytest.approx(1.2)
    assert qc["units_row_skipped"] is True


def test_malformed_units_record_fails_closed() -> None:
    selected = _selected()
    payload = (selected.header + "\n,,,,,,,,,,,,,,,,,,\n").encode("cp1252")
    with pytest.raises(a71.A71ContractError, match="units row"):
        _capacity_from_csv(io.BytesIO(payload), selected=selected)
