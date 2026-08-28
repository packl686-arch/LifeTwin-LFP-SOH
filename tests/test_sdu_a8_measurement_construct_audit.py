from io import BytesIO

import pytest

from lifetwin.data.sdu_a8_measurement_construct_audit import (
    audit_sdu_member_measurement_construct,
)


HEADER = (
    "Cycle_Index,Step_Index,Current(A),Discharge_Capacity(Ah),Battery_ID,Protocol_ID\n"
)


def _stream(rows: list[str]) -> BytesIO:
    return BytesIO((HEADER + "".join(rows)).encode())


def test_capacity_step_classification_can_disagree_with_cycle_mean() -> None:
    audit, protocol = audit_sdu_member_measurement_construct(
        _stream(
            [
                "1,1,-1.00,1.00,9,2\n",
                "1,1,-1.00,1.50,9,2\n",
                "1,2,-0.48,2.30,9,2\n",
                "1,2,-0.48,2.40,9,2\n",
            ]
        ),
        expected_cell_id=9,
        chunksize=2,
    )
    assert protocol == "2"
    assert audit.a8_routine_cycle_count == 1
    assert audit.linked_rpt_cycle_count == 1
    assert audit.classification_cross_counts["routine_to_rpt"] == 1


def test_capacity_max_at_rest_has_unresolved_linked_current() -> None:
    audit, _ = audit_sdu_member_measurement_construct(
        _stream(
            [
                "1,1,-1.00,2.30,9,2\n",
                "1,2,0.00,2.40,9,2\n",
            ]
        ),
        expected_cell_id=9,
    )
    assert audit.a8_routine_cycle_count == 1
    assert audit.linked_unresolved_cycle_count == 1
    assert audit.max_capacity_row_current_A == (0.0,)


def test_mixed_current_cycle_uses_frozen_range_rule() -> None:
    audit, _ = audit_sdu_member_measurement_construct(
        _stream(
            [
                "1,1,-0.20,1.00,9,2\n",
                "1,1,-1.00,2.40,9,2\n",
            ]
        ),
        expected_cell_id=9,
    )
    assert audit.mixed_negative_current_cycle_count == 1
    assert audit.cycle_negative_range_A[0] == pytest.approx(0.8)
