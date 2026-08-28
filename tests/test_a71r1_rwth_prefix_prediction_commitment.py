from __future__ import annotations

import pytest

from lifetwin.experiments.a71r1_rwth_prefix_prediction_commitment import (
    A71ContractError,
    EXPECTED_CELL_TOKENS,
    select_first_five_sessions,
)


def _metadata(*, add_unknown: bool = False, malformed_tba: bool = False) -> dict:
    sessions = []
    leaves = []
    for cell in EXPECTED_CELL_TOKENS:
        for position in range(5):
            if malformed_tba and cell == "002" and position == 0:
                name = f"Rohdaten/ep sanyo {cell}=ZYK=Massenalterung=missing=TBA_CU=bad.zip"
            else:
                stamp = f"2013-01-{position + 1:02d} 120000"
                name = f"Rohdaten/ep sanyo {cell}=ZYK=Massenalterung={stamp}=TBA_CUv2=TS{cell}{position}.zip"
            leaf = f"leaf_{cell}_{position}.csv"
            sessions.append({"session_member_name": name, "status": "completed_header_or_magic_only"})
            leaves.append({"session_member_name": name, "leaf_member_name": leaf, "leaf_suffix": ".csv", "text_header": "Zeit,Zyklus,AhEla,Strom", "text_header_encoding": "utf-8"})
    if add_unknown:
        name = "Rohdaten/ep sanyo 031=ZYK=Massenalterung=2013-06-19 101045=hundekuchen=TS019153.zip"
        sessions.append({"session_member_name": name, "status": "completed_header_or_magic_only"})
        leaves.append({"session_member_name": name, "leaf_member_name": "ignored.csv", "leaf_suffix": ".csv", "text_header": "bad", "text_header_encoding": "utf-8"})
    return {"numeric_rows_read": False, "session_records": sessions, "leaf_records": leaves}


def test_non_tba_unknown_session_is_excluded_before_identity_parse() -> None:
    selected = select_first_five_sessions(_metadata(add_unknown=True))
    assert len(selected) == 240


def test_malformed_tba_candidate_fails_closed() -> None:
    with pytest.raises(A71ContractError, match="identity"):
        select_first_five_sessions(_metadata(malformed_tba=True))
