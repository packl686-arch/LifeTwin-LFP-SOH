from io import BytesIO

from lifetwin.data.sdu_primary_diagnostic_schedule_audit import (
    audit_sdu_member_primary_schedule,
)


HEADER = (
    "Cycle_Index,Step_Index,Current(A),Discharge_Capacity(Ah),Battery_ID,Protocol_ID\n"
)


def _stream(rows: list[str]) -> BytesIO:
    return BytesIO((HEADER + "".join(rows)).encode())


def test_schedule_audit_recovers_modulo_one_rpt_pattern() -> None:
    rows: list[str] = []
    for cycle in range(1, 11):
        current = -0.48 if cycle % 5 == 1 else -2.40
        rows.extend(
            [
                f"{cycle},14,{current},1.00,9,2\n",
                f"{cycle},15,{current},2.40,9,2\n",
            ]
        )
    audit, protocol = audit_sdu_member_primary_schedule(
        _stream(rows), expected_cell_id=9, chunksize=3
    )
    assert protocol == "2"
    assert audit.raw_cycle_count == 10
    assert audit.residues[1]["a8_rpt_band_cycle_count"] == 2
    assert sum(
        int(audit.residues[value]["a8_rpt_band_cycle_count"]) for value in range(5)
    ) == 2
    assert audit.residues[1]["a8_rpt_step15_terminal_capacity_overlap_count"] == 2


def test_step15_capacity_binding_is_not_inferred_when_step_is_missing() -> None:
    audit, _ = audit_sdu_member_primary_schedule(
        _stream(
            [
                "1,14,-0.48,2.40,9,2\n",
                "2,15,-2.40,2.39,9,2\n",
            ]
        ),
        expected_cell_id=9,
    )
    assert audit.residues[1]["a8_rpt_band_cycle_count"] == 1
    assert audit.residues[1]["a8_rpt_step15_terminal_capacity_overlap_count"] == 0
