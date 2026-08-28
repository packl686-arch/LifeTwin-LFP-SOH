from __future__ import annotations

import pytest

from lifetwin.evaluation.inspection_schedule_sensitivity import InspectionSchedule
from lifetwin.evaluation.source_specific_endpoint_coarsening import (
    SourceEndpointCoarseningError,
)
from lifetwin.evaluation.source_specific_endpoint_coarsening_a55r1 import (
    coarsen_source_endpoints_r1,
)


SOURCE = "SOURCE_A"
SCHEDULE = InspectionSchedule("step_100", tuple(float(x) for x in range(0, 1001, 100)))


def _censor(cell: str, *, entry: int, censor: int) -> dict[str, object]:
    return {
        "anonymous_cell_key": cell,
        "source_family_id": SOURCE,
        "endpoint_variant_id": "primary_80",
        "at_risk": True,
        "terminal_reason": "at_risk",
        "landmark_coordinate": 100,
        "entry_absolute_coordinate": 100 + entry,
        "entry_remaining_coordinate": entry,
        "event_observed": False,
        "censor_type": "right",
        "left_bound_coordinate": 100 + censor,
        "right_bound_coordinate": None,
        "right_censor_bound": 100 + censor,
    }


def _event(cell: str) -> dict[str, object]:
    return {
        "anonymous_cell_key": cell,
        "source_family_id": SOURCE,
        "endpoint_variant_id": "primary_80",
        "at_risk": True,
        "terminal_reason": "at_risk",
        "landmark_coordinate": 100,
        "entry_absolute_coordinate": 250,
        "entry_remaining_coordinate": 150,
        "event_observed": True,
        "censor_type": "interval",
        "left_bound_coordinate": 220,
        "right_bound_coordinate": 280,
        "right_censor_bound": None,
    }


def test_no_grid_visit_after_entry_is_explicit_and_raw_flow_is_preserved() -> None:
    result = coarsen_source_endpoints_r1(
        [_event("event"), _censor("short", entry=150, censor=160), _censor("long", entry=0, censor=455)],
        source_family_id=SOURCE,
        target_schedule=SCHEDULE,
    )
    assert result["raw_at_risk"] == 3
    assert result["raw_interval_events"] == 1
    assert result["raw_right_censored"] == 2
    assert result["coarsened_evaluable_rows"] == 2
    assert result["coarsened_interval_events"] == 1
    assert result["coarsened_right_censored"] == 1
    assert result["coarsening_nonevaluable_no_post_entry_visit"] == 1
    assert result["raw_ITT_flow_conserved"] is True
    assert result["coarsening_evaluability_flow_conserved"] is True


def test_unexpected_event_outside_grid_fails_closed() -> None:
    row = _event("late")
    row["left_bound_coordinate"] = 10150
    row["right_bound_coordinate"] = 10200
    with pytest.raises(SourceEndpointCoarseningError, match="unexpected"):
        coarsen_source_endpoints_r1(
            [row], source_family_id=SOURCE, target_schedule=SCHEDULE
        )


@pytest.mark.parametrize("value", [None, "false", 0, 1])
def test_event_boolean_remains_strict(value: object) -> None:
    row = _event("bad")
    row["event_observed"] = value
    with pytest.raises(SourceEndpointCoarseningError, match="JSON boolean"):
        coarsen_source_endpoints_r1(
            [row], source_family_id=SOURCE, target_schedule=SCHEDULE
        )
