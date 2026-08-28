from __future__ import annotations

import io

from lifetwin.data.sdu_fullfile_structure_a6 import (
    SDUFullFileStructureError,
    audit_sdu_member_identity_clock,
)
from lifetwin.data.sdu_interval_qualification_v2 import EXPECTED_HEADER


def _payload(rows: list[tuple[float, int, int, str]]) -> io.BytesIO:
    lines = [",".join(EXPECTED_HEADER)]
    for test_time, cycle, battery, protocol in rows:
        values = ["0"] * len(EXPECTED_HEADER)
        values[EXPECTED_HEADER.index("Test_Time(s)")] = str(test_time)
        values[EXPECTED_HEADER.index("Cycle_Index")] = str(cycle)
        values[EXPECTED_HEADER.index("Battery_ID")] = str(battery)
        values[EXPECTED_HEADER.index("Protocol_ID")] = protocol
        lines.append(",".join(values))
    return io.BytesIO(("\n".join(lines) + "\n").encode())


def test_identity_clock_audit_counts_resets_across_chunks() -> None:
    stream = _payload(
        [
            (0, 1, 9, "2"),
            (10, 1, 9, "2"),
            (20, 2, 9, "2"),
            (0, 1, 9, "2"),
            (5, 1, 9, "2"),
            (4, 2, 9, "2"),
        ]
    )
    result = audit_sdu_member_identity_clock(
        stream,
        member_name="1.csv",
        expected_battery_id=9,
        expected_protocol_id="2",
        chunksize=3,
    )
    assert result.row_count == 6
    assert result.test_time_reset_count == 2
    assert result.cycle_index_reset_count == 1
    assert result.joint_reset_count == 1
    assert result.test_time_only_reset_count == 1
    assert result.cycle_index_only_reset_count == 0


def test_identity_clock_audit_rejects_identity_change() -> None:
    stream = _payload([(0, 1, 9, "2"), (1, 1, 10, "2")])
    try:
        audit_sdu_member_identity_clock(
            stream,
            member_name="1.csv",
            expected_battery_id=9,
            expected_protocol_id="2",
        )
    except SDUFullFileStructureError as exc:
        assert "Battery_ID" in str(exc)
    else:
        raise AssertionError("within-file Battery_ID change was accepted")

