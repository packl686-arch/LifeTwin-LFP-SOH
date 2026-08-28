from __future__ import annotations

import pytest

from lifetwin.evaluation.inspection_schedule_sensitivity import InspectionSchedule
from lifetwin.evaluation.source_specific_endpoint_coarsening import (
    SourceEndpointCoarseningError,
    coarsen_source_endpoints,
    iter_json_objects,
)


SOURCE = "SOURCE_A"
SCHEDULE = InspectionSchedule("step_100", tuple(float(x) for x in range(0, 1001, 100)))


def _event(cell: str = "a") -> dict[str, object]:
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


def _censor(cell: str = "b") -> dict[str, object]:
    return {
        "anonymous_cell_key": cell,
        "source_family_id": SOURCE,
        "endpoint_variant_id": "primary_80",
        "at_risk": True,
        "terminal_reason": "at_risk",
        "landmark_coordinate": 100,
        "entry_absolute_coordinate": 100,
        "entry_remaining_coordinate": 0,
        "event_observed": False,
        "censor_type": "right",
        "left_bound_coordinate": 455,
        "right_bound_coordinate": None,
        "right_censor_bound": 455,
    }


def _nonrisk(cell: str = "c") -> dict[str, object]:
    return {
        "anonymous_cell_key": cell,
        "source_family_id": SOURCE,
        "endpoint_variant_id": "primary_80",
        "at_risk": False,
        "terminal_reason": "landmark_unavailable",
        "event_observed": False,
    }


def test_source_specific_coarsening_preserves_itt_and_event_censor_flow() -> None:
    result = coarsen_source_endpoints(
        [_event(), _censor(), _nonrisk()],
        source_family_id=SOURCE,
        target_schedule=SCHEDULE,
    )
    assert result["primary_endpoint_rows"] == 3
    assert result["at_risk"] == 2
    assert result["interval_events"] == 1
    assert result["right_censored"] == 1
    assert result["nonrisk_or_nonevaluable_rows"] == 1
    assert result["raw_L_lt_E_lt_R_count"] == 1
    assert result["coarsened_L_lt_E_lt_R_count"] == 1
    assert result["raw_event_interval_width"]["median"] == 60.0
    assert result["coarsened_event_interval_width"]["median"] == 100.0
    assert result["right_censor_backward_shift"]["median"] == 55.0
    assert result["event_censor_flow_preserved"] is True
    assert result["individual_rows_exported"] is False


def test_concatenated_json_objects_are_parsed_without_line_assumption() -> None:
    rows = list(iter_json_objects('{"a":1}\n{\n"b":2\n}'))
    assert rows == [{"a": 1}, {"b": 2}]


@pytest.mark.parametrize(
    "mutation",
    [
        {"at_risk": "true"},
        {"event_observed": "false"},
        {"source_family_id": "OTHER"},
        {"entry_remaining_coordinate": 149},
    ],
)
def test_contract_mutations_fail_closed(mutation: dict[str, object]) -> None:
    row = _event()
    row.update(mutation)
    with pytest.raises(SourceEndpointCoarseningError):
        coarsen_source_endpoints(
            [row], source_family_id=SOURCE, target_schedule=SCHEDULE
        )


def test_duplicate_primary_identity_fails_closed() -> None:
    with pytest.raises(SourceEndpointCoarseningError, match="duplicate"):
        coarsen_source_endpoints(
            [_event(), _event()], source_family_id=SOURCE, target_schedule=SCHEDULE
        )
