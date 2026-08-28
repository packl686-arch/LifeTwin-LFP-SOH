from __future__ import annotations

from lifetwin.data.xjtu_interval_qualification_a5 import derive_xjtu_a5_endpoint
from lifetwin.data.xjtu_interval_qualification_v2 import XJTUTestCapacityObservation


def _observations(values: dict[int, float]) -> list[XJTUTestCapacityObservation]:
    return [
        XJTUTestCapacityObservation(
            raw_outer_cycle_index=cycle,
            capacity_Ah=capacity,
            description_class="observed_full_test_capacity",
            voltage_min_V=2.5,
            voltage_max_V=4.2,
            negative_current_sample_count=10,
        )
        for cycle, capacity in sorted(values.items())
    ]


def _base() -> dict[int, float]:
    values = {cycle: 2.0 for cycle in range(1, 11)}
    values.update({100: 1.9, 110: 1.5, 120: 1.9, 130: 1.5, 140: 1.4})
    return values


def test_primary_retains_first_crossing_even_if_capacity_recovers() -> None:
    endpoint = derive_xjtu_a5_endpoint(
        _observations(_base()),
        threshold_fraction=0.8,
        persistence_required=False,
        endpoint_id="primary",
    )
    assert endpoint.left_bound_coordinate == 100
    assert endpoint.right_bound_coordinate == 110
    assert endpoint.first_crossing_recovery_observed


def test_persistence_sensitivity_skips_unconfirmed_first_crossing() -> None:
    endpoint = derive_xjtu_a5_endpoint(
        _observations(_base()),
        threshold_fraction=0.8,
        persistence_required=True,
        endpoint_id="persistence",
    )
    assert endpoint.left_bound_coordinate == 120
    assert endpoint.right_bound_coordinate == 130
    assert endpoint.qualification_state == "persistence_confirmed_interval_event"


def test_unconfirmed_last_crossing_is_right_censored() -> None:
    values = {cycle: 2.0 for cycle in range(1, 11)}
    values.update({100: 1.9, 110: 1.5})
    endpoint = derive_xjtu_a5_endpoint(
        _observations(values),
        threshold_fraction=0.8,
        persistence_required=True,
        endpoint_id="persistence",
    )
    assert endpoint.censor_type == "right"
    assert endpoint.left_bound_coordinate == 100


def test_threshold_band_changes_only_frozen_threshold() -> None:
    values = {cycle: 2.0 for cycle in range(1, 11)}
    values.update({100: 1.9, 110: 1.60, 120: 1.57})
    endpoint_79 = derive_xjtu_a5_endpoint(
        _observations(values),
        threshold_fraction=0.79,
        persistence_required=False,
        endpoint_id="79",
    )
    endpoint_81 = derive_xjtu_a5_endpoint(
        _observations(values),
        threshold_fraction=0.81,
        persistence_required=False,
        endpoint_id="81",
    )
    assert endpoint_79.right_bound_coordinate == 120
    assert endpoint_81.right_bound_coordinate == 110
