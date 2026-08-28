from __future__ import annotations

import io

import pytest

from lifetwin.experiments import a71_rwth_prefix_prediction_commitment as a71
from lifetwin.experiments.a71r3_rwth_prefix_prediction_commitment import (
    _capacity_from_csv,
)


def _selected() -> a71.SelectedSession:
    return a71.SelectedSession(
        "002",
        "anon",
        "session",
        "leaf.csv",
        "2013-01-01 120000",
        "TBA_CU",
        "Schritt,Zustand,Zeit,Programmdauer,Schrittdauer,Zyklus,Zyklusebene,Prozedur,Prozedurebene,AhAkku,AhLad,AhEla,AhStep,Energie,WhStep,Spannung,Strom,Temp1",
        "cp1252",
    )


def test_uses_two_amp_ahstep_not_cumulative_ahdch() -> None:
    selected = _selected()
    payload = (
        selected.header
        + "\n"
        + ",,,,,,,,,Ah,AhCha,AhDch,AhStep,Wh,WhStep,V,A,TBAC1\n"
            + "6,PAU,2013-01-01 14:45:01.1,1,1,0,0,TBA_CU,0,0,0,0,1.7,0,0,3.6,-2.0,20\n"
        + "6,PAU,2013-01-01 14:45:02.1,1,1,0,0,TBA_CU,0,0,0,12.0,0,0,0,3.6,0.0,20\n"
    ).encode("cp1252")
    capacity, qc = _capacity_from_csv(io.BytesIO(payload), selected=selected)
    assert capacity == pytest.approx(1.7)
    assert qc["capacity_field"] == "AhStep"


def test_missing_two_amp_step_fails_closed() -> None:
    selected = _selected()
    payload = (
        selected.header
        + "\n"
        + ",,,,,,,,,Ah,AhCha,AhDch,AhStep,Wh,WhStep,V,A,TBAC1\n"
        + "6,PAU,2013-01-01 14:45:01.1,1,1,0,0,TBA_CU,0,0,0,1.7,0,0,0,3.6,0.0,20\n"
    ).encode("cp1252")
    with pytest.raises(a71.A71ContractError, match="2-A"):
        _capacity_from_csv(io.BytesIO(payload), selected=selected)
