from __future__ import annotations

import io
from pathlib import Path
import zipfile

from lifetwin.experiments.a71_rwth_prefix_prediction_commitment import (
    EXPECTED_CELL_TOKENS,
    extract_prefix_cells,
    select_first_five_sessions,
)


HEADER = "Zeit,Zyklus,AhEla,Strom"


def _csv(capacity: float) -> bytes:
    rows = [HEADER]
    for index in range(6):
        value = capacity * index / 5.0
        rows.append(f"{index},{index},{value},-2.0")
    return ("\n".join(rows) + "\n").encode("utf-8")


def _raw_fixture(path: Path, *, suffix_capacity: float) -> dict:
    middle_bytes = io.BytesIO()
    session_records = []
    leaf_records = []
    with zipfile.ZipFile(middle_bytes, "w") as middle:
        for cell in EXPECTED_CELL_TOKENS:
            for position in range(1, 7):
                timestamp = f"2013-01-{position:02d} 120000"
                session_type = "TBA_BOL_P1" if position == 1 else "TBA_CUv2"
                session_name = (
                    f"Rohdaten/e production=ep sanyo {cell}=ZYK=Massenalterung="
                    f"{timestamp}={session_type}=TS{cell}{position}  Format01=Kreis.zip"
                )
                leaf_name = Path(session_name).stem + ".csv"
                session_bytes = io.BytesIO()
                capacity = suffix_capacity if position == 6 else 2.0 - 0.01 * position
                with zipfile.ZipFile(session_bytes, "w") as session:
                    session.writestr(leaf_name, _csv(capacity))
                middle.writestr(session_name, session_bytes.getvalue())
                session_records.append(
                    {
                        "session_member_name": session_name,
                        "status": "completed_header_or_magic_only",
                    }
                )
                leaf_records.append(
                    {
                        "session_member_name": session_name,
                        "leaf_member_name": leaf_name,
                        "leaf_suffix": ".csv",
                        "text_header": HEADER,
                        "text_header_encoding": "utf-8",
                    }
                )
    with zipfile.ZipFile(path, "w") as outer:
        outer.writestr("container/Rawdata.zip", middle_bytes.getvalue())
    return {
        "numeric_rows_read": False,
        "session_records": session_records,
        "leaf_records": leaf_records,
    }


def test_selects_exact_declared_cells_and_first_five(tmp_path: Path) -> None:
    outer = tmp_path / "rwth.zip"
    metadata = _raw_fixture(outer, suffix_capacity=0.6)
    selected = select_first_five_sessions(metadata)
    assert len(selected) == 240
    assert len({row.anonymous_cell_key for row in selected}) == 48
    assert all("2013-01-06" not in row.timestamp for row in selected)


def test_suffix_capacity_does_not_change_prefix(tmp_path: Path) -> None:
    first = tmp_path / "first.zip"
    second = tmp_path / "second.zip"
    first_metadata = _raw_fixture(first, suffix_capacity=0.6)
    second_metadata = _raw_fixture(second, suffix_capacity=2.8)
    first_cells, _, first_qc = extract_prefix_cells(
        first,
        nested_member_name="container/Rawdata.zip",
        a70_result=first_metadata,
    )
    second_cells, _, second_qc = extract_prefix_cells(
        second,
        nested_member_name="container/Rawdata.zip",
        a70_result=second_metadata,
    )
    assert first_cells == second_cells
    assert first_qc["later_capacity_sessions_opened"] is False
    assert second_qc["later_capacity_sessions_opened"] is False


def test_prefix_capacity_has_two_amp_corroboration(tmp_path: Path) -> None:
    outer = tmp_path / "rwth.zip"
    metadata = _raw_fixture(outer, suffix_capacity=1.0)
    cells, audit, qc = extract_prefix_cells(
        outer,
        nested_member_name="container/Rawdata.zip",
        a70_result=metadata,
    )
    assert len(cells) == 48
    assert len(audit) == 240
    assert all(row["two_amp_row_count"] == 6 for row in audit)
    assert qc["unselected_session_payloads_opened"] is False
    assert qc["endpoint_or_truth_accessed"] is False
