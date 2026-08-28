from __future__ import annotations

from dataclasses import replace
import math

import pytest

from lifetwin.evaluation.interval_survival_scoring import (
    ABSOLUTE_OBSERVATION_COORDINATE,
    INTERVAL_EVENT,
    REMAINING_AFTER_LANDMARK,
    RIGHT_CENSORED,
    IntervalSurvivalPredictionRow,
    aggregate_paired_interval_survival_scores,
    score_and_aggregate_paired_interval_survival_predictions,
    score_interval_survival_row,
    score_interval_survival_rows,
)


def _right_row(
    cell_id: str,
    family: str,
    seed: int,
    *,
    negative_log_likelihood: float,
    analysis_task_id: str = "p100_observation_defined_l80",
    landmark_coordinate: float = 100.0,
    time_scale: str = "recorded_cycle_position",
    coordinate_basis: str = ABSOLUTE_OBSERVATION_COORDINATE,
) -> IntervalSurvivalPredictionRow:
    return IntervalSurvivalPredictionRow(
        analysis_task_id=analysis_task_id,
        landmark_coordinate=landmark_coordinate,
        time_scale=time_scale,
        coordinate_basis=coordinate_basis,
        cell_id=cell_id,
        source_family=family,
        seed=seed,
        censoring_status=RIGHT_CENSORED,
        left_bound=150.0,
        right_bound=None,
        survival_at_left_bound=math.exp(-negative_log_likelihood),
        survival_at_right_bound=None,
    )


def _valid_interval_row() -> IntervalSurvivalPredictionRow:
    return IntervalSurvivalPredictionRow(
        analysis_task_id="p100_observation_defined_l80",
        landmark_coordinate=100.0,
        time_scale="recorded_cycle_position",
        coordinate_basis=ABSOLUTE_OBSERVATION_COORDINATE,
        cell_id="cell-1",
        source_family="family-a",
        seed=7,
        censoring_status=INTERVAL_EVENT,
        left_bound=101.0,
        right_bound=111.0,
        survival_at_left_bound=0.8,
        survival_at_right_bound=0.5,
    )


def test_per_row_interval_and_right_censor_likelihoods_are_explicit() -> None:
    event = score_interval_survival_row(_valid_interval_row())
    right = score_interval_survival_row(
        _right_row("cell-2", "family-a", 7, negative_log_likelihood=0.5)
    )

    assert event.unclipped_likelihood == pytest.approx(0.3)
    assert event.negative_log_likelihood == pytest.approx(-math.log(0.3))
    assert event.likelihood_was_clipped is False
    assert event.interval_width == pytest.approx(10.0)
    assert right.unclipped_likelihood == pytest.approx(math.exp(-0.5))
    assert right.negative_log_likelihood == pytest.approx(0.5)
    assert right.likelihood_was_clipped is False
    assert right.interval_width is None


def test_delayed_entry_conditions_event_and_right_censor_likelihoods() -> None:
    event_exact = score_interval_survival_row(
        replace(
            _valid_interval_row(),
            left_bound=120.0,
            right_bound=130.0,
            survival_at_left_bound=0.7,
            survival_at_right_bound=0.4,
        )
    )
    event_delayed = score_interval_survival_row(
        replace(
            _valid_interval_row(),
            left_bound=120.0,
            right_bound=130.0,
            survival_at_left_bound=0.7,
            survival_at_right_bound=0.4,
            entry_bound=110.0,
            survival_at_entry_bound=0.9,
        )
    )
    right_exact = score_interval_survival_row(
        replace(
            _right_row("cell-2", "family-a", 7, negative_log_likelihood=0.0),
            survival_at_left_bound=0.6,
        )
    )
    right_delayed = score_interval_survival_row(
        replace(
            _right_row("cell-2", "family-a", 7, negative_log_likelihood=0.0),
            survival_at_left_bound=0.6,
            entry_bound=120.0,
            survival_at_entry_bound=0.8,
        )
    )

    assert event_exact.unclipped_likelihood == pytest.approx(0.3)
    assert event_delayed.likelihood_numerator_before_entry_conditioning == (
        pytest.approx(0.3)
    )
    assert event_delayed.unclipped_likelihood == pytest.approx(0.3 / 0.9)
    assert right_exact.unclipped_likelihood == pytest.approx(0.6)
    assert right_delayed.unclipped_likelihood == pytest.approx(0.6 / 0.8)
    assert event_exact.delayed_entry_conditioning_applied is False
    assert event_delayed.delayed_entry_conditioning_applied is True


def test_explicit_exact_entry_is_numerically_identical_to_omitted_entry() -> None:
    implicit = score_interval_survival_row(_valid_interval_row())
    explicit = score_interval_survival_row(
        replace(
            _valid_interval_row(),
            entry_bound=100.0,
            survival_at_entry_bound=1.0,
        )
    )
    assert explicit.unclipped_likelihood == implicit.unclipped_likelihood
    assert explicit.negative_log_likelihood == implicit.negative_log_likelihood


@pytest.mark.parametrize(
    "change",
    [
        {"entry_bound": 121.0, "survival_at_entry_bound": 0.9},
        {"entry_bound": 110.0, "survival_at_entry_bound": 0.6},
        {"entry_bound": 110.0},
    ],
)
def test_invalid_delayed_entry_order_probability_or_pairing_fails(
    change: dict[str, object],
) -> None:
    row = replace(
        _valid_interval_row(),
        left_bound=120.0,
        right_bound=130.0,
        survival_at_left_bound=0.7,
        survival_at_right_bound=0.4,
        **change,
    )
    with pytest.raises(ValueError, match="entry|increases"):
        score_interval_survival_row(row)


def test_zero_interval_mass_is_clipped_and_flagged_per_row() -> None:
    row = replace(
        _valid_interval_row(),
        survival_at_left_bound=0.5,
        survival_at_right_bound=0.5,
    )
    result = score_interval_survival_row(
        row,
        probability_clip_epsilon=1e-6,
    )
    assert result.unclipped_likelihood == 0.0
    assert result.clipped_likelihood == pytest.approx(1e-6)
    assert result.negative_log_likelihood == pytest.approx(-math.log(1e-6))
    assert result.likelihood_was_clipped is True


@pytest.mark.parametrize(
    ("change", "message"),
    [
        ({"analysis_task_id": ""}, "analysis_task_id"),
        ({"landmark_coordinate": 0.0}, "landmark_coordinate"),
        ({"time_scale": " recorded_cycle_position"}, "time_scale"),
        ({"coordinate_basis": "absolute_l80"}, "coordinate_basis"),
        ({"cell_id": ""}, "cell_id"),
        ({"source_family": " family-a"}, "source_family"),
        ({"seed": True}, "seed"),
        ({"censoring_status": "event"}, "censoring_status"),
        ({"left_bound": 0.0}, "left_bound"),
        ({"right_bound": 100.0}, "right_bound must exceed"),
        (
            {"survival_at_right_bound": 0.9},
            "increases across the event interval",
        ),
    ],
)
def test_invalid_identity_family_seed_status_and_bounds_fail_closed(
    change: dict[str, object],
    message: str,
) -> None:
    with pytest.raises(ValueError, match=message):
        score_interval_survival_row(replace(_valid_interval_row(), **change))


def test_right_censor_rejects_a_right_endpoint() -> None:
    row = replace(
        _valid_interval_row(),
        censoring_status=RIGHT_CENSORED,
        right_bound=110.0,
        survival_at_right_bound=None,
    )
    with pytest.raises(ValueError, match="cannot carry a right_bound"):
        score_interval_survival_row(row)


def test_coordinate_basis_contracts_are_explicit_and_not_interconverted() -> None:
    absolute = score_interval_survival_row(_valid_interval_row())
    remaining = score_interval_survival_row(
        replace(
            _valid_interval_row(),
            coordinate_basis=REMAINING_AFTER_LANDMARK,
            left_bound=1.0,
            right_bound=11.0,
        )
    )
    assert absolute.coordinate_basis == ABSOLUTE_OBSERVATION_COORDINATE
    assert absolute.left_bound == 101.0
    assert remaining.coordinate_basis == REMAINING_AFTER_LANDMARK
    assert remaining.left_bound == 1.0
    assert remaining.landmark_coordinate == 100.0
    assert remaining.unclipped_likelihood == pytest.approx(
        absolute.unclipped_likelihood
    )

    with pytest.raises(ValueError, match="left_bound >= landmark_coordinate"):
        score_interval_survival_row(replace(_valid_interval_row(), left_bound=99.0))


def test_remaining_time_event_can_start_at_zero_with_s_zero_equal_one() -> None:
    event = score_interval_survival_row(
        replace(
            _valid_interval_row(),
            coordinate_basis=REMAINING_AFTER_LANDMARK,
            left_bound=0.0,
            right_bound=10.0,
            survival_at_left_bound=1.0,
            survival_at_right_bound=0.7,
        )
    )
    assert event.unclipped_likelihood == pytest.approx(0.3)
    assert event.negative_log_likelihood == pytest.approx(-math.log(0.3))
    assert event.interval_width == pytest.approx(10.0)


def test_conditional_survival_must_equal_one_at_either_coordinate_origin() -> None:
    with pytest.raises(ValueError, match="must equal 1 at the coordinate origin"):
        score_interval_survival_row(
            replace(
                _valid_interval_row(),
                coordinate_basis=REMAINING_AFTER_LANDMARK,
                left_bound=0.0,
                right_bound=10.0,
                survival_at_left_bound=0.9,
                survival_at_right_bound=0.7,
            )
        )
    with pytest.raises(ValueError, match="must equal 1 at the coordinate origin"):
        score_interval_survival_row(
            replace(
                _valid_interval_row(),
                left_bound=100.0,
                right_bound=110.0,
                survival_at_left_bound=0.9,
                survival_at_right_bound=0.7,
            )
        )


def test_remaining_time_right_censor_at_zero_is_mathematically_scoreable() -> None:
    right = score_interval_survival_row(
        replace(
            _right_row("cell-2", "family-a", 7, negative_log_likelihood=0.0),
            coordinate_basis=REMAINING_AFTER_LANDMARK,
            left_bound=0.0,
        )
    )
    assert right.unclipped_likelihood == 1.0
    assert right.negative_log_likelihood == 0.0
    assert right.interval_width is None


def test_remaining_time_rejects_negative_left_and_absolute_basis_is_not_relaxed() -> (
    None
):
    with pytest.raises(ValueError, match="left_bound must be non-negative"):
        score_interval_survival_row(
            replace(
                _valid_interval_row(),
                coordinate_basis=REMAINING_AFTER_LANDMARK,
                left_bound=-1.0,
            )
        )
    with pytest.raises(ValueError, match="left_bound must be positive"):
        score_interval_survival_row(replace(_valid_interval_row(), left_bound=0.0))
    with pytest.raises(ValueError, match="left_bound >= landmark_coordinate"):
        score_interval_survival_row(replace(_valid_interval_row(), left_bound=1.0))


def test_batch_scoring_rejects_duplicate_identity_family_seed_rows() -> None:
    row = _valid_interval_row()
    with pytest.raises(ValueError, match="duplicate"):
        score_interval_survival_rows([row, row])


def test_family_equal_aggregation_differs_from_cell_pooling_when_sizes_differ() -> None:
    candidate: list[IntervalSurvivalPredictionRow] = []
    comparator: list[IntervalSurvivalPredictionRow] = []
    for seed in (11, 29):
        candidate.append(
            _right_row("a-1", "small-family", seed, negative_log_likelihood=0.1)
        )
        comparator.append(
            _right_row("a-1", "small-family", seed, negative_log_likelihood=1.0)
        )
        for index in range(9):
            cell_id = f"b-{index + 1}"
            candidate.append(
                _right_row(
                    cell_id,
                    "large-family",
                    seed,
                    negative_log_likelihood=1.2,
                )
            )
            comparator.append(
                _right_row(
                    cell_id,
                    "large-family",
                    seed,
                    negative_log_likelihood=1.0,
                )
            )

    result = score_and_aggregate_paired_interval_survival_predictions(
        candidate,
        comparator,
    )

    assert result.paired_row_count == 20
    assert result.unique_family_cell_count == 10
    assert result.family_count == 2
    assert result.seed_family_group_count == 4
    assert result.candidate_minus_comparator_cell_pooled_mean_nll == pytest.approx(0.09)
    assert result.candidate_minus_comparator_family_equal_mean_nll == pytest.approx(
        -0.35
    )
    assert result.candidate_minus_comparator_cell_pooled_mean_nll > 0
    assert result.candidate_minus_comparator_family_equal_mean_nll < 0
    assert result.worst_source_family == "large-family"
    assert result.worst_family_candidate_minus_comparator_mean_nll == pytest.approx(0.2)
    assert result.catastrophic_harm_threshold_nats == pytest.approx(0.05)
    assert result.probability_clip_epsilon == pytest.approx(1e-12)
    assert result.harmful_family_count == 1
    assert result.harmful_source_families == ("large-family",)

    family = {row.source_family: row for row in result.family_contrasts}
    assert family["small-family"].seed_count == 2
    assert family["small-family"].unique_cell_count == 1
    assert family["small-family"].candidate_minus_comparator_mean_nll == pytest.approx(
        -0.9
    )
    assert family["large-family"].unique_cell_count == 9
    assert family["large-family"].candidate_minus_comparator_mean_nll == pytest.approx(
        0.2
    )

    leave_one_out = {
        row.omitted_source_family: row for row in result.leave_one_family_out
    }
    assert leave_one_out[
        "small-family"
    ].candidate_minus_comparator_family_equal_mean_nll == pytest.approx(0.2)
    assert leave_one_out[
        "large-family"
    ].candidate_minus_comparator_family_equal_mean_nll == pytest.approx(-0.9)

    higher_harm_threshold = score_and_aggregate_paired_interval_survival_predictions(
        candidate,
        comparator,
        catastrophic_harm_threshold_nats=0.25,
    )
    assert higher_harm_threshold.harmful_family_count == 0
    assert higher_harm_threshold.harmful_source_families == ()


def test_family_report_includes_endpoint_clip_and_interval_width_audit() -> None:
    candidate_predictions = [
        replace(
            _valid_interval_row(),
            cell_id="a-1",
            source_family="family-a",
            seed=1,
            right_bound=111.0,
            survival_at_left_bound=0.5,
            survival_at_right_bound=0.5,
        ),
        replace(
            _valid_interval_row(),
            cell_id="a-2",
            source_family="family-a",
            seed=1,
            right_bound=131.0,
            survival_at_left_bound=0.8,
            survival_at_right_bound=0.4,
        ),
        _right_row("a-3", "family-a", 1, negative_log_likelihood=0.5),
        _right_row("b-1", "family-b", 1, negative_log_likelihood=0.5),
    ]
    comparator_predictions = [
        replace(
            candidate_predictions[0],
            survival_at_left_bound=0.8,
            survival_at_right_bound=0.5,
        ),
        candidate_predictions[1],
        candidate_predictions[2],
        candidate_predictions[3],
    ]
    result = score_and_aggregate_paired_interval_survival_predictions(
        candidate_predictions,
        comparator_predictions,
        probability_clip_epsilon=1e-6,
    )
    family = {row.source_family: row for row in result.family_contrasts}["family-a"]
    assert family.paired_endpoint_count == 3
    assert family.interval_event_count == 2
    assert family.right_censored_count == 1
    assert family.candidate_clipped_row_count == 1
    assert family.comparator_clipped_row_count == 0
    assert family.candidate_clipped_endpoint_count == 1
    assert family.comparator_clipped_endpoint_count == 0
    assert family.mean_interval_width == pytest.approx(20.0)
    assert family.median_interval_width == pytest.approx(20.0)
    assert family.q90_interval_width == pytest.approx(28.0)
    assert family.maximum_interval_width == pytest.approx(30.0)


@pytest.mark.parametrize(
    "threshold",
    [0.0, -0.1, math.inf, math.nan, True],
)
def test_catastrophic_harm_threshold_must_be_finite_and_positive(
    threshold: object,
) -> None:
    predictions = [
        _right_row("a", "family-a", 1, negative_log_likelihood=1.0),
        _right_row("b", "family-b", 1, negative_log_likelihood=1.0),
    ]
    scores = score_interval_survival_rows(predictions)
    with pytest.raises(ValueError, match="catastrophic_harm_threshold_nats"):
        aggregate_paired_interval_survival_scores(
            scores,
            scores,
            catastrophic_harm_threshold_nats=threshold,  # type: ignore[arg-type]
        )


def test_harm_gate_is_strictly_above_not_equal_to_threshold() -> None:
    candidate = [
        _right_row("a", "family-a", 1, negative_log_likelihood=1.05),
        _right_row("b", "family-b", 1, negative_log_likelihood=0.9),
    ]
    comparator = [
        _right_row("a", "family-a", 1, negative_log_likelihood=1.0),
        _right_row("b", "family-b", 1, negative_log_likelihood=1.0),
    ]
    initial = score_and_aggregate_paired_interval_survival_predictions(
        candidate,
        comparator,
    )
    family_a_delta = {
        row.source_family: row.candidate_minus_comparator_mean_nll
        for row in initial.family_contrasts
    }["family-a"]
    assert family_a_delta == pytest.approx(0.05)

    at_boundary = score_and_aggregate_paired_interval_survival_predictions(
        candidate,
        comparator,
        catastrophic_harm_threshold_nats=family_a_delta,
    )
    assert at_boundary.harmful_family_count == 0
    assert at_boundary.harmful_source_families == ()

    strictly_below = score_and_aggregate_paired_interval_survival_predictions(
        candidate,
        comparator,
        catastrophic_harm_threshold_nats=math.nextafter(
            family_a_delta,
            0.0,
        ),
    )
    assert strictly_below.harmful_source_families == ("family-a",)


def test_probability_clip_epsilon_is_single_frozen_batch_contract() -> None:
    predictions = [
        _right_row("a", "family-a", 1, negative_log_likelihood=1.0),
        _right_row("b", "family-b", 1, negative_log_likelihood=1.0),
    ]
    mixed_epsilon_scores = (
        score_interval_survival_row(
            predictions[0],
            probability_clip_epsilon=1e-6,
        ),
        score_interval_survival_row(
            predictions[1],
            probability_clip_epsilon=1e-5,
        ),
    )
    with pytest.raises(ValueError, match="probability_clip_epsilon"):
        aggregate_paired_interval_survival_scores(
            mixed_epsilon_scores,
            mixed_epsilon_scores,
        )


def test_mixed_p50_and_p100_rows_fail_before_scoring_batch() -> None:
    p100 = _right_row("a", "family-a", 1, negative_log_likelihood=1.0)
    p50 = replace(
        p100,
        analysis_task_id="p50_observation_defined_l80",
        landmark_coordinate=50.0,
    )
    with pytest.raises(ValueError, match="must share one analysis_task_id"):
        score_interval_survival_rows([p100, p50])


@pytest.mark.parametrize(
    "contract_change",
    [
        {"landmark_coordinate": 50.0},
        {
            "coordinate_basis": REMAINING_AFTER_LANDMARK,
            "left_bound": 50.0,
        },
        {"time_scale": "equivalent_full_cycle"},
    ],
)
def test_candidate_comparator_landmark_basis_or_time_scale_mismatch_fails(
    contract_change: dict[str, object],
) -> None:
    candidate = [
        _right_row("a", "family-a", 1, negative_log_likelihood=1.0),
        _right_row("b", "family-b", 1, negative_log_likelihood=1.0),
    ]
    comparator = [replace(row, **contract_change) for row in candidate]
    with pytest.raises(ValueError, match="analysis task, landmark, time scale"):
        score_and_aggregate_paired_interval_survival_predictions(
            candidate,
            comparator,
        )


def test_all_families_must_use_the_same_seed_set() -> None:
    predictions = [
        _right_row("a", "family-a", 1, negative_log_likelihood=1.0),
        _right_row("b", "family-b", 1, negative_log_likelihood=1.0),
        _right_row("b", "family-b", 2, negative_log_likelihood=1.0),
    ]
    scores = score_interval_survival_rows(predictions)
    with pytest.raises(ValueError, match="same seed set"):
        aggregate_paired_interval_survival_scores(scores, scores)


def test_each_family_seed_must_have_the_same_cell_set() -> None:
    predictions = [
        _right_row("a-1", "family-a", 1, negative_log_likelihood=1.0),
        _right_row("a-2", "family-a", 1, negative_log_likelihood=1.0),
        _right_row("a-1", "family-a", 2, negative_log_likelihood=1.0),
        _right_row("b-1", "family-b", 1, negative_log_likelihood=1.0),
        _right_row("b-1", "family-b", 2, negative_log_likelihood=1.0),
    ]
    scores = score_interval_survival_rows(predictions)
    with pytest.raises(ValueError, match="same cell set"):
        aggregate_paired_interval_survival_scores(scores, scores)


@pytest.mark.parametrize(
    "changed_comparator",
    [
        {"cell_id": "different-cell"},
        {"source_family": "different-family"},
        {"seed": 999},
    ],
)
def test_candidate_comparator_identity_family_seed_mismatch_is_rejected(
    changed_comparator: dict[str, object],
) -> None:
    candidate_predictions = [
        _right_row("a", "family-a", 1, negative_log_likelihood=1.0),
        _right_row("b", "family-b", 1, negative_log_likelihood=1.0),
    ]
    comparator_predictions = [
        replace(candidate_predictions[0], **changed_comparator),
        candidate_predictions[1],
    ]
    candidate = score_interval_survival_rows(candidate_predictions)
    comparator = score_interval_survival_rows(comparator_predictions)

    with pytest.raises(ValueError, match="identities do not match"):
        aggregate_paired_interval_survival_scores(candidate, comparator)


def test_paired_aggregation_rejects_duplicates_and_endpoint_mismatch() -> None:
    predictions = [
        _right_row("a", "family-a", 1, negative_log_likelihood=1.0),
        _right_row("b", "family-b", 1, negative_log_likelihood=1.0),
    ]
    candidate = score_interval_survival_rows(predictions)
    comparator = score_interval_survival_rows(predictions)

    with pytest.raises(ValueError, match="duplicate"):
        aggregate_paired_interval_survival_scores(
            (*candidate, candidate[0]),
            comparator,
        )

    changed_endpoint = score_interval_survival_row(
        replace(predictions[0], left_bound=151.0)
    )
    with pytest.raises(ValueError, match="endpoint or clip epsilon mismatch"):
        aggregate_paired_interval_survival_scores(
            candidate,
            (changed_endpoint, comparator[1]),
        )


def test_tampered_score_row_fails_closed_before_aggregation() -> None:
    predictions = [
        _right_row("a", "family-a", 1, negative_log_likelihood=1.0),
        _right_row("b", "family-b", 1, negative_log_likelihood=1.0),
    ]
    scores = score_interval_survival_rows(predictions)
    tampered = replace(scores[0], negative_log_likelihood=999.0)
    with pytest.raises(ValueError, match="internally inconsistent"):
        aggregate_paired_interval_survival_scores(
            (tampered, scores[1]),
            scores,
        )


def test_leave_one_family_out_requires_at_least_two_families() -> None:
    predictions = [_right_row("a", "family-a", 1, negative_log_likelihood=1.0)]
    scores = score_interval_survival_rows(predictions)
    with pytest.raises(ValueError, match="at least two source families"):
        aggregate_paired_interval_survival_scores(scores, scores)
