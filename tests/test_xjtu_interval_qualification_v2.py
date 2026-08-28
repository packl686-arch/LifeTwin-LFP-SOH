from __future__ import annotations

import io

import numpy as np
from scipy.io import savemat

from lifetwin.data.xjtu_interval_qualification_v2 import (
    EXPOSED_MEMBER,
    XJTUTestCapacityObservation,
    excluded_xjtu_cell,
    parse_xjtu_member_bytes,
    qualify_xjtu_cell,
)


def _synthetic_mat(*, cycles: int = 120) -> bytes:
    data_dtype = [(f"f{index}", object) for index in range(8)]
    summary_dtype = [(f"s{index}", object) for index in range(10)]
    data = np.empty((1, cycles), dtype=data_dtype)
    capacity = np.linspace(2.1, 1.65, cycles)
    for index in range(cycles):
        for field in range(8):
            data[0, index][field] = np.asarray([[0.0]])
        data[0, index][2] = np.linspace(4.2, 2.5, 12)
        data[0, index][3] = np.asarray([1.0, 0.0, *([-1.0] * 10)])
        data[0, index][7] = np.asarray(["test capacity"])
    summary = np.empty((1, 1), dtype=summary_dtype)
    for field in range(10):
        summary[0, 0][field] = np.asarray([[0.0]])
    summary[0, 0][1] = capacity.reshape(1, -1)
    summary[0, 0][8] = np.asarray([[999_999.0]])
    output = io.BytesIO()
    savemat(output, {"data": data, "summary": summary})
    return output.getvalue()


def _observations(event_cycle: int | None = 130) -> list[XJTUTestCapacityObservation]:
    values = []
    for cycle in range(1, 151):
        capacity = 2.0
        if event_cycle is not None and cycle >= event_cycle:
            capacity = 1.55
        values.append(
            XJTUTestCapacityObservation(
                raw_outer_cycle_index=cycle,
                capacity_Ah=capacity,
                description_class="observed_full_test_capacity",
                voltage_min_V=2.5,
                voltage_max_V=4.2,
                negative_current_sample_count=10,
            )
        )
    return values


def test_parse_member_uses_observed_test_capacity_without_imported_life() -> None:
    observations, raw_count = parse_xjtu_member_bytes(_synthetic_mat())
    assert raw_count == 120
    assert len(observations) == 120
    assert observations[0].capacity_Ah == 2.1
    assert observations[-1].capacity_Ah == 1.65


def test_interval_event_uses_adjacent_observed_visits() -> None:
    result = qualify_xjtu_cell(
        _observations(event_cycle=130),
        member_name="Battery Dataset/Batch-2/3C_battery-1.mat",
        raw_outer_cycle_count=150,
        source_rule_sha256="rule",
    )
    assert result.at_risk_p100
    assert result.censor_type == "interval"
    assert result.left_bound_coordinate == 129
    assert result.right_bound_coordinate == 130
    assert result.event_interval_width == 1


def test_right_censor_is_last_observed_above_threshold() -> None:
    result = qualify_xjtu_cell(
        _observations(event_cycle=None),
        member_name="Battery Dataset/Batch-3/R2.5_battery-2.mat",
        raw_outer_cycle_count=150,
        source_rule_sha256="rule",
    )
    assert result.at_risk_p100
    assert result.censor_type == "right"
    assert result.left_bound_coordinate == 150
    assert result.right_bound_coordinate is None


def test_exact_p100_is_not_imputed_from_nearby_visit() -> None:
    observations = [item for item in _observations() if item.raw_outer_cycle_index != 100]
    result = qualify_xjtu_cell(
        observations,
        member_name="Battery Dataset/Batch-6/Sim_satellite_battery-2.mat",
        raw_outer_cycle_count=150,
        source_rule_sha256="rule",
    )
    assert not result.at_risk_p100
    assert result.qualification_state == "exact_p100_test_capacity_missing"


def test_recorded_exposed_member_is_excluded_without_numeric_fields() -> None:
    result = excluded_xjtu_cell(EXPOSED_MEMBER, source_rule_sha256="rule")
    assert result.custody_excluded
    assert result.raw_outer_cycle_count is None
    assert not result.at_risk_p100
    assert result.qualification_state.startswith("custody_excluded")
