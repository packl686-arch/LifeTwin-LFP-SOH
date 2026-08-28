from __future__ import annotations

import math

import numpy as np
import pytest

from lifetwin.evaluation.selective import (
    SelectiveEvaluationError,
    absolute_log_lifetime_error,
    campaign_macro_selective_summary,
    hashed_tie_breakers,
    prediction_interval_metrics,
    random_rejection_reference,
    selective_risk_curve,
    target_accept_count,
)


def test_absolute_log_error_is_scale_relative() -> None:
    error = absolute_log_lifetime_error([100.0, 200.0], [110.0, 180.0])

    assert np.allclose(error, [abs(math.log(1.1)), abs(math.log(0.9))])


def test_selective_curve_uses_lower_scores_first_and_floor_coverage() -> None:
    errors = [0.1, 0.4, 0.2, 0.8, 0.3]
    scores = [1.0, 4.0, 2.0, 5.0, 3.0]
    ties = hashed_tie_breakers(["a", "b", "c", "d", "e"], seed=17)

    report = selective_risk_curve(
        errors, scores, tie_breakers=ties, target_coverage=0.8
    )

    assert report["target_accepted_count"] == 4
    assert report["target_coverage_realized"] == 0.8
    assert report["target_accepted_risk"] == pytest.approx(0.25)
    assert report["full_coverage_risk"] == pytest.approx(0.36)
    assert report["aurc"] == pytest.approx(
        np.mean([0.1, 0.15, 0.2, 0.25, 0.36])
    )


def test_tie_breaking_is_seeded_and_not_input_order_dependent() -> None:
    ids = ["cell_a", "cell_b", "cell_c"]
    first = hashed_tie_breakers(ids, seed=20260823)
    second_map = dict(
        zip(reversed(ids), hashed_tie_breakers(list(reversed(ids)), seed=20260823))
    )

    assert list(first) == [second_map[item] for item in ids]


def test_campaign_macro_is_equal_weight_not_cell_pooled() -> None:
    report = campaign_macro_selective_summary(
        {
            "small": {
                "errors": [0.1, 0.2],
                "risk_scores": [0.1, 0.2],
                "tie_breakers": [1, 2],
            },
            "large": {
                "errors": [0.8, 0.9, 1.0, 1.1],
                "risk_scores": [0.1, 0.2, 0.3, 0.4],
                "tie_breakers": [3, 4, 5, 6],
            },
        },
        target_coverage=0.5,
    )

    assert report["campaign_count"] == 2
    assert report["campaign_macro_target_risk"] == pytest.approx((0.1 + 0.85) / 2)
    assert report["worst_campaign_target_risk"] == pytest.approx(0.85)


def test_random_rejection_reference_is_reproducible() -> None:
    first = random_rejection_reference(
        [0.1, 0.2, 0.3, 0.4],
        n_permutations=100,
        random_seed=29,
    )
    second = random_rejection_reference(
        [0.1, 0.2, 0.3, 0.4],
        n_permutations=100,
        random_seed=29,
    )

    assert first == second
    assert first["target_accepted_count"] == 3


def test_interval_metrics_separate_coverage_and_log_width() -> None:
    report = prediction_interval_metrics(
        [100.0, 200.0, 300.0],
        [90.0, 210.0, 250.0],
        [110.0, 250.0, 350.0],
        nominal_coverage=0.9,
    )

    assert report["empirical_interval_coverage"] == pytest.approx(2 / 3)
    assert report["absolute_interval_coverage_error"] == pytest.approx(0.9 - 2 / 3)
    assert report["mean_log_interval_width"] > 0


@pytest.mark.parametrize(
    ("sample_count", "coverage"), [(0, 0.8), (10, 0.0), (10, 1.1)]
)
def test_invalid_target_coverage_fails_closed(
    sample_count: int, coverage: float
) -> None:
    with pytest.raises(SelectiveEvaluationError):
        target_accept_count(sample_count, target_coverage=coverage)


def test_duplicate_sample_ids_cannot_define_ties() -> None:
    with pytest.raises(SelectiveEvaluationError, match="unique"):
        hashed_tie_breakers(["same", "same"], seed=1)
