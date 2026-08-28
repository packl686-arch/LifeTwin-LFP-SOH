from __future__ import annotations

import pytest

from lifetwin.data.interval_endpoint_left_truncation_a30 import (
    CapacityObservationA30,
    IntervalEndpointA30Error,
    aggregate_endpoint_flow_a30,
    derive_interval_endpoint_a30,
)


def _obs(values: dict[int, float]) -> list[CapacityObservationA30]:
    return [
        CapacityObservationA30(position, capacity)
        for position, capacity in sorted(values.items())
    ]


def _derive(
    values: dict[int, float],
    *,
    persistence: bool = False,
    threshold: float = 0.8,
) -> object:
    return derive_interval_endpoint_a30(
        _obs(values),
        endpoint_id="fixture",
        semantic_qc_pass=True,
        reference_complete=True,
        reference_capacity_Ah=1.0,
        threshold_fraction=threshold,
        persistence_required=persistence,
    )


def test_pre_p100_first_crossing_then_recovery_is_excluded() -> None:
    result = _derive({1: 1.0, 90: 0.79, 100: 0.9, 101: 0.89})
    assert result.terminal_reason == "crossing_before_p100"
    assert result.first_variant_event_coordinate == 90
    assert result.first_crossing_recovery_observed is True
    assert result.at_risk is False


def test_first_crossing_exactly_at_p100_has_unique_reason() -> None:
    result = _derive({1: 1.0, 99: 0.9, 100: 0.8, 101: 0.79})
    assert result.terminal_reason == "crossing_at_p100"
    assert result.first_variant_event_coordinate == 100


def test_first_crossing_at_p101_has_exact_interval() -> None:
    result = _derive({1: 1.0, 100: 0.9, 101: 0.79})
    assert result.terminal_reason == "at_risk"
    assert result.event_observed is True
    assert result.left_bound_coordinate == 100
    assert result.right_bound_coordinate == 101
    assert result.event_interval_width == 1


def test_multi_coordinate_gap_interval_is_not_interpolated() -> None:
    result = _derive({1: 1.0, 100: 0.9, 105: 0.85, 120: 0.79})
    assert result.left_bound_coordinate == 105
    assert result.right_bound_coordinate == 120
    assert result.event_interval_width == 15


def test_never_crossed_is_right_censored() -> None:
    result = _derive({1: 1.0, 100: 0.9, 110: 0.88, 130: 0.82})
    assert result.terminal_reason == "at_risk"
    assert result.event_observed is False
    assert result.right_censor_bound == 130


def test_persistence_distinguishes_transient_crossing() -> None:
    values = {1: 1.0, 100: 0.9, 110: 0.79, 120: 0.85, 130: 0.78, 140: 0.77}
    first = _derive(values)
    persistent = _derive(values, persistence=True)
    assert first.right_bound_coordinate == 110
    assert persistent.right_bound_coordinate == 130
    assert persistent.state == "persistence_confirmed_interval_event"


def test_low_p100_without_confirmed_persistence_has_distinct_reason() -> None:
    result = _derive({1: 1.0, 99: 0.9, 100: 0.79, 101: 0.9}, persistence=True)
    assert result.terminal_reason == ("p100_not_above_without_prior_variant_event")


def test_variants_have_independent_risk_sets() -> None:
    values = {1: 1.0, 100: 0.805, 110: 0.795}
    result79 = _derive(values, threshold=0.79)
    result80 = _derive(values, threshold=0.80)
    result81 = _derive(values, threshold=0.81)
    assert result79.event_observed is False
    assert result80.event_observed is True
    assert result81.terminal_reason == "crossing_at_p100"


def test_nominal_reference_sensitivity_is_independent() -> None:
    observations = _obs({1: 1.0, 100: 0.85, 110: 0.79})
    primary = derive_interval_endpoint_a30(
        observations,
        endpoint_id="primary",
        semantic_qc_pass=True,
        reference_complete=True,
        reference_capacity_Ah=1.0,
    )
    nominal = derive_interval_endpoint_a30(
        observations,
        endpoint_id="nominal",
        semantic_qc_pass=True,
        reference_complete=True,
        reference_capacity_Ah=1.1,
    )
    assert primary.terminal_reason == "at_risk"
    assert nominal.terminal_reason == "crossing_at_p100"


def test_missing_exact_p100_and_no_followup_are_separate() -> None:
    missing = _derive({1: 1.0, 99: 0.9, 101: 0.89})
    no_followup = _derive({1: 1.0, 100: 0.9})
    assert missing.terminal_reason == "missing_exact_p100"
    assert no_followup.terminal_reason == "no_post_p100_followup"


def test_semantic_and_reference_failures_take_priority() -> None:
    semantic = derive_interval_endpoint_a30(
        [],
        endpoint_id="semantic",
        semantic_qc_pass=False,
        reference_complete=False,
        reference_capacity_Ah=None,
    )
    reference = derive_interval_endpoint_a30(
        _obs({1: 1.0}),
        endpoint_id="reference",
        semantic_qc_pass=True,
        reference_complete=False,
        reference_capacity_Ah=None,
    )
    assert semantic.terminal_reason == "semantic_QC_fail"
    assert reference.terminal_reason == "reference_incomplete"


def test_flow_conservation_and_stage_denominators() -> None:
    outcomes = [
        derive_interval_endpoint_a30(
            [],
            endpoint_id="semantic",
            semantic_qc_pass=False,
            reference_complete=False,
            reference_capacity_Ah=None,
        ),
        derive_interval_endpoint_a30(
            _obs({1: 1.0}),
            endpoint_id="reference",
            semantic_qc_pass=True,
            reference_complete=False,
            reference_capacity_Ah=None,
        ),
        _derive({1: 1.0, 100: 0.9, 101: 0.79}),
        _derive({1: 1.0, 100: 0.9, 101: 0.89}),
    ]
    flow = aggregate_endpoint_flow_a30(outcomes)
    assert flow["terminal_reason_counts"]["semantic_QC_fail"] == 1
    assert flow["terminal_reason_counts"]["reference_incomplete"] == 1
    assert flow["terminal_reason_counts"]["at_risk"] == 2
    assert flow["interval_event"] == 1
    assert flow["right_censored"] == 1
    assert flow["total_terminal_reason_equation_passed"] is True
    assert flow["at_risk_event_censor_equation_passed"] is True
    assert flow["stage_denominators_nonincreasing"] is True


def test_duplicate_sequence_position_fails_closed() -> None:
    with pytest.raises(IntervalEndpointA30Error):
        derive_interval_endpoint_a30(
            [CapacityObservationA30(1, 1.0), CapacityObservationA30(1, 0.9)],
            endpoint_id="duplicate",
            semantic_qc_pass=True,
            reference_complete=True,
            reference_capacity_Ah=1.0,
        )
