from __future__ import annotations

from dataclasses import replace

import pytest

from lifetwin.data.multi_source_left_truncation import (
    DENSE_EXACT_P100,
    SPARSE_RPT_EXACT_OR_BRACKET,
    CapacityObservation,
    LeftTruncationError,
    aggregate_endpoint_flow,
    aggregate_standard_variant_flows,
    derive_left_truncated_endpoint,
    derive_standard_variants,
    validate_left_truncated_endpoint,
    validate_stage_denominators,
)


def _observations(values: dict[int, float]) -> list[CapacityObservation]:
    return [
        CapacityObservation(coordinate, capacity)
        for coordinate, capacity in values.items()
    ]


def _dense(
    values: dict[int, float],
    *,
    persistence: bool = False,
    threshold: float = 0.80,
    event_search_start: int = 1,
    source_family_id: str = "FAMILY_A",
    anonymous_cell_key: str = "cell-1",
    endpoint_variant_id: str = "fixture",
):
    return derive_left_truncated_endpoint(
        _observations(values),
        source_family_id=source_family_id,
        anonymous_cell_key=anonymous_cell_key,
        endpoint_variant_id=endpoint_variant_id,
        landmark_mode=DENSE_EXACT_P100,
        semantic_qc_pass=True,
        prefix_complete=True,
        reference_complete=True,
        reference_capacity_Ah=1.0,
        threshold_fraction=threshold,
        persistence_required=persistence,
        event_search_start_coordinate=event_search_start,
    )


def _sparse(
    values: dict[int, float],
    *,
    persistence: bool = False,
    source_family_id: str = "FAMILY_A",
    anonymous_cell_key: str = "cell-1",
    endpoint_variant_id: str = "fixture",
):
    return derive_left_truncated_endpoint(
        _observations(values),
        source_family_id=source_family_id,
        anonymous_cell_key=anonymous_cell_key,
        endpoint_variant_id=endpoint_variant_id,
        landmark_mode=SPARSE_RPT_EXACT_OR_BRACKET,
        semantic_qc_pass=True,
        prefix_complete=True,
        reference_complete=True,
        reference_capacity_Ah=1.0,
        persistence_required=persistence,
    )


def test_dense_early_crossing_then_recovery_is_excluded() -> None:
    endpoint = _dense({1: 1.0, 90: 0.79, 100: 0.90, 110: 0.89})
    assert endpoint.terminal_reason == "crossing_before_p100"
    assert endpoint.first_variant_event_coordinate == 90
    assert endpoint.first_raw_crossing_recovery_observed is True


def test_dense_crossing_at_p100_and_p101_are_distinct() -> None:
    at_landmark = _dense({1: 1.0, 99: 0.90, 100: 0.79, 101: 0.78})
    after_landmark = _dense({1: 1.0, 100: 0.90, 101: 0.79})
    assert at_landmark.terminal_reason == "crossing_at_p100"
    assert after_landmark.terminal_reason == "at_risk"
    assert after_landmark.left_bound_coordinate == 100
    assert after_landmark.right_bound_coordinate == 101
    assert after_landmark.entry_mode == "exact_p100_entry"
    assert after_landmark.entry_absolute_coordinate == 100
    assert after_landmark.entry_remaining_coordinate == 0


def test_dense_wide_interval_and_right_censor_are_strict() -> None:
    event = _dense({1: 1.0, 100: 0.90, 105: 0.86, 130: 0.79})
    censored = _dense({1: 1.0, 100: 0.90, 120: 0.85, 150: 0.82})
    assert event.left_bound_coordinate == 105
    assert event.right_bound_coordinate == 130
    assert event.event_interval_width == 25
    assert censored.censor_type == "right"
    assert censored.left_bound_coordinate == censored.right_censor_bound == 150


def test_persistence_requires_two_consecutive_low_observations() -> None:
    endpoint = _dense(
        {1: 1.0, 100: 0.90, 110: 0.79, 120: 0.85, 130: 0.78},
        persistence=True,
    )
    assert endpoint.terminal_reason == "at_risk"
    assert endpoint.event_observed is False
    assert endpoint.right_censor_bound == 120
    assert endpoint.first_raw_crossing_recovery_observed is True


def test_persistence_event_at_p100_uses_first_low_of_confirming_pair() -> None:
    endpoint = _dense(
        {1: 1.0, 99: 0.90, 100: 0.79, 101: 0.78},
        persistence=True,
    )
    assert endpoint.terminal_reason == "crossing_at_p100"
    assert endpoint.first_variant_event_coordinate == 100
    assert endpoint.first_variant_event_confirmation_coordinate == 101


def test_empirical_reference_window_can_be_excluded_from_event_search() -> None:
    endpoint = _dense(
        {1: 0.79, 10: 1.0, 100: 0.90, 110: 0.85},
        event_search_start=11,
    )
    assert endpoint.terminal_reason == "at_risk"
    assert endpoint.first_variant_event_coordinate is None


def test_sparse_two_sided_above_confirms_risk_without_synthetic_p100() -> None:
    endpoint = _sparse({80: 0.92, 120: 0.90, 150: 0.79})
    assert endpoint.exact_landmark_observed is False
    assert endpoint.landmark_confirmation_class == ("sparse_two_sided_above_threshold")
    assert endpoint.left_risk_confirmation_anchor_coordinate == 80
    assert endpoint.right_risk_confirmation_anchor_coordinate == 120
    assert endpoint.entry_mode == "sparse_two_sided_delayed_entry"
    assert endpoint.entry_absolute_coordinate == 120
    assert endpoint.entry_remaining_coordinate == 20
    assert endpoint.left_bound_coordinate == 120
    assert endpoint.right_bound_coordinate == 150
    assert endpoint.landmark_capacity_Ah is None


def test_delayed_entry_fields_fail_closed_if_the_sparse_anchor_is_rewritten() -> None:
    endpoint = _sparse({80: 0.92, 120: 0.90, 150: 0.79})
    with pytest.raises(LeftTruncationError, match="post-landmark risk anchor"):
        validate_left_truncated_endpoint(
            replace(
                endpoint, entry_absolute_coordinate=100, entry_remaining_coordinate=0
            )
        )
    with pytest.raises(LeftTruncationError, match="remaining entry"):
        validate_left_truncated_endpoint(
            replace(endpoint, entry_remaining_coordinate=0)
        )


def test_sparse_cross_landmark_primary_event_is_ambiguous() -> None:
    endpoint = _sparse({80: 0.92, 120: 0.79, 150: 0.78})
    assert endpoint.terminal_reason == "landmark_unavailable_or_ambiguous"
    assert endpoint.terminal_detail == (
        "sparse_landmark_bracket_not_above_on_both_sides"
    )
    assert endpoint.at_risk is False


def test_sparse_persistence_confirmation_straddling_landmark_is_ambiguous() -> None:
    endpoint = _sparse({90: 0.79, 110: 0.78, 130: 0.90}, persistence=True)
    assert endpoint.terminal_reason == "landmark_unavailable_or_ambiguous"
    assert endpoint.terminal_detail == ("variant_event_confirmation_straddles_landmark")


def test_sparse_transient_low_does_not_confirm_persistence() -> None:
    endpoint = _sparse(
        {70: 0.90, 80: 0.79, 90: 0.91, 120: 0.92, 150: 0.88},
        persistence=True,
    )
    assert endpoint.terminal_reason == "at_risk"
    assert endpoint.event_observed is False
    assert endpoint.first_variant_event_coordinate is None


@pytest.mark.parametrize(
    "observations",
    [
        [CapacityObservation(1, 1.0), CapacityObservation(1, 0.9)],
        [CapacityObservation(2, 1.0), CapacityObservation(1, 0.9)],
    ],
)
def test_duplicate_or_decreasing_coordinates_fail_closed(
    observations: list[CapacityObservation],
) -> None:
    with pytest.raises(LeftTruncationError):
        derive_left_truncated_endpoint(
            observations,
            source_family_id="FAMILY_A",
            anonymous_cell_key="bad-coordinate",
            endpoint_variant_id="primary_80",
            landmark_mode=DENSE_EXACT_P100,
            semantic_qc_pass=True,
            prefix_complete=True,
            reference_complete=True,
            reference_capacity_Ah=1.0,
        )


def test_79_80_81_and_persistence_have_independent_risk_sets() -> None:
    variants = derive_standard_variants(
        _observations({1: 1.0, 100: 0.805, 110: 0.795, 120: 0.795}),
        source_family_id="FAMILY_A",
        anonymous_cell_key="cell-1",
        landmark_mode=DENSE_EXACT_P100,
        semantic_qc_pass=True,
        prefix_complete=True,
        reference_complete=True,
        reference_capacity_Ah=1.0,
    )
    assert variants["threshold_81"].terminal_reason == "crossing_at_p100"
    assert variants["primary_80"].event_observed is True
    assert variants["threshold_79"].event_observed is False
    assert variants["persistence_80"].event_observed is True


def test_all_terminal_reasons_and_both_conservation_equations() -> None:
    common = {
        "source_family_id": "FAMILY_A",
        "endpoint_variant_id": "primary_80",
        "landmark_mode": DENSE_EXACT_P100,
        "reference_capacity_Ah": 1.0,
    }
    rows = [
        derive_left_truncated_endpoint(
            [],
            anonymous_cell_key="semantic",
            semantic_qc_pass=False,
            prefix_complete=False,
            reference_complete=False,
            **common,
        ),
        derive_left_truncated_endpoint(
            [],
            anonymous_cell_key="prefix",
            semantic_qc_pass=True,
            prefix_complete=False,
            reference_complete=False,
            **common,
        ),
        derive_left_truncated_endpoint(
            [],
            source_family_id="FAMILY_A",
            anonymous_cell_key="reference",
            endpoint_variant_id="primary_80",
            semantic_qc_pass=True,
            prefix_complete=True,
            reference_complete=False,
            reference_capacity_Ah=None,
            landmark_mode=DENSE_EXACT_P100,
        ),
        _dense(
            {1: 1.0, 99: 0.90, 101: 0.89},
            anonymous_cell_key="landmark",
            endpoint_variant_id="primary_80",
        ),
        _dense(
            {1: 1.0, 90: 0.79, 100: 0.90, 101: 0.89},
            anonymous_cell_key="before",
            endpoint_variant_id="primary_80",
        ),
        _dense(
            {1: 1.0, 100: 0.79, 101: 0.78},
            anonymous_cell_key="at",
            endpoint_variant_id="primary_80",
        ),
        _dense(
            {1: 1.0, 99: 0.90, 100: 0.79, 101: 0.90},
            persistence=True,
            anonymous_cell_key="low-p100",
            endpoint_variant_id="primary_80",
        ),
        _dense(
            {1: 1.0, 100: 0.90},
            anonymous_cell_key="no-followup",
            endpoint_variant_id="primary_80",
        ),
        _dense(
            {1: 1.0, 100: 0.90, 101: 0.79},
            anonymous_cell_key="event",
            endpoint_variant_id="primary_80",
        ),
        _dense(
            {1: 1.0, 100: 0.90, 101: 0.89},
            anonymous_cell_key="censored",
            endpoint_variant_id="primary_80",
        ),
    ]
    flow = aggregate_endpoint_flow(rows)
    assert flow["total"] == 10
    assert all(
        flow["terminal_reason_counts"][reason] >= 1
        for reason in flow["terminal_reason_counts"]
    )
    assert flow["interval_event"] == 1
    assert flow["right_censored"] == 1
    assert flow["total_terminal_reason_equation_passed"] is True
    assert flow["at_risk_event_censor_equation_passed"] is True
    assert flow["stage_denominators_nonincreasing"] is True
    assert list(flow["stage_denominators"].values()) == [
        10,
        9,
        8,
        7,
        6,
        5,
        4,
        3,
        2,
        2,
    ]


def test_standard_variant_aggregate_rejects_missing_variant() -> None:
    variants = derive_standard_variants(
        _observations({1: 1.0, 100: 0.90, 110: 0.79}),
        source_family_id="FAMILY_A",
        anonymous_cell_key="cell-1",
        landmark_mode=DENSE_EXACT_P100,
        semantic_qc_pass=True,
        prefix_complete=True,
        reference_complete=True,
        reference_capacity_Ah=1.0,
    )
    flows = aggregate_standard_variant_flows([variants])
    assert set(flows) == {
        "persistence_80",
        "primary_80",
        "threshold_79",
        "threshold_81",
    }
    variants.pop("threshold_81")
    with pytest.raises(LeftTruncationError):
        aggregate_standard_variant_flows([variants])


def test_row_validation_rejects_nonpositive_interval_width() -> None:
    endpoint = _dense({1: 1.0, 100: 0.90, 110: 0.79})
    invalid = replace(
        endpoint,
        left_bound_coordinate=110,
        right_bound_coordinate=110,
        event_interval_width=0,
    )
    with pytest.raises(LeftTruncationError):
        validate_left_truncated_endpoint(invalid)


@pytest.mark.parametrize(
    ("family", "cell", "variant"),
    [
        ("", "cell", "primary_80"),
        (" FAMILY", "cell", "primary_80"),
        ("FAMILY", "", "primary_80"),
        ("FAMILY", "cell ", "primary_80"),
        ("FAMILY", "cell", " primary_80"),
    ],
)
def test_row_identity_fields_are_strict(family: str, cell: str, variant: str) -> None:
    with pytest.raises(LeftTruncationError):
        derive_left_truncated_endpoint(
            _observations({1: 1.0, 100: 0.9, 110: 0.8}),
            source_family_id=family,
            anonymous_cell_key=cell,
            endpoint_variant_id=variant,
            landmark_mode=DENSE_EXACT_P100,
            semantic_qc_pass=True,
            prefix_complete=True,
            reference_complete=True,
            reference_capacity_Ah=1.0,
        )


def test_aggregate_rejects_duplicate_cell_variant_identity() -> None:
    endpoint = _dense(
        {1: 1.0, 100: 0.9, 110: 0.8},
        endpoint_variant_id="primary_80",
    )
    with pytest.raises(LeftTruncationError, match="duplicate"):
        aggregate_endpoint_flow([endpoint, endpoint])


def test_aggregate_rejects_mixed_variants() -> None:
    primary = _dense(
        {1: 1.0, 100: 0.9, 110: 0.8},
        anonymous_cell_key="cell-primary",
        endpoint_variant_id="primary_80",
    )
    threshold = _dense(
        {1: 1.0, 100: 0.9, 110: 0.8},
        anonymous_cell_key="cell-threshold",
        endpoint_variant_id="threshold_79",
        threshold=0.79,
    )
    with pytest.raises(LeftTruncationError, match="exactly one variant"):
        aggregate_endpoint_flow([primary, threshold])


def test_aggregate_enforces_expected_family_and_variant() -> None:
    endpoint = _dense(
        {1: 1.0, 100: 0.9, 110: 0.8},
        endpoint_variant_id="primary_80",
    )
    flow = aggregate_endpoint_flow(
        [endpoint],
        expected_source_family_id="FAMILY_A",
        expected_endpoint_variant_id="primary_80",
    )
    assert flow["source_family_ids"] == ["FAMILY_A"]
    with pytest.raises(LeftTruncationError, match="unexpected family"):
        aggregate_endpoint_flow([endpoint], expected_source_family_id="FAMILY_B")


def test_stage_denominator_counterexample_fails_closed() -> None:
    invalid = {
        "total_physical_cells": 4,
        "after_semantic_QC": 3,
        "after_prefix_complete": 4,
        "after_reference_complete": 2,
        "after_landmark_available": 2,
        "after_crossing_before_p100_exclusion": 2,
        "after_crossing_at_p100_exclusion": 2,
        "after_p100_above_requirement": 2,
        "after_post_p100_followup_requirement": 2,
        "at_risk": 2,
    }
    with pytest.raises(LeftTruncationError, match="nonincreasing"):
        validate_stage_denominators(invalid, expected_total=4)


def test_recovery_flag_and_key_outcome_fields_fail_closed() -> None:
    event = _dense({1: 1.0, 100: 0.9, 110: 0.79})
    with pytest.raises(LeftTruncationError, match="recovery flag"):
        validate_left_truncated_endpoint(
            replace(event, first_raw_crossing_recovery_observed=1)  # type: ignore[arg-type]
        )
    excluded = _dense({1: 1.0, 100: 0.9})
    with pytest.raises(LeftTruncationError, match="excluded endpoint"):
        validate_left_truncated_endpoint(
            replace(excluded, event_observed=True, censor_type="interval")
        )
    censored = _dense({1: 1.0, 100: 0.9, 110: 0.85})
    with pytest.raises(LeftTruncationError, match="confirmed event"):
        validate_left_truncated_endpoint(
            replace(
                censored,
                first_variant_event_coordinate=110,
                first_variant_event_confirmation_coordinate=110,
            )
        )
