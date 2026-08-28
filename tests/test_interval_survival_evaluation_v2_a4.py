from __future__ import annotations

import math

import numpy as np
import pytest

from lifetwin.evaluation.interval_survival import (
    evaluate_interval_censored_log_loss,
    survival_at_individual_times,
)


def test_interval_and_right_censor_likelihoods_are_scored_exactly() -> None:
    result = evaluate_interval_censored_log_loss(
        left_bound_coordinate=[120, 150],
        right_bound_coordinate=[130, None],
        censor_type=["interval", "right"],
        survival_at_left_bound=[0.8, 0.6],
        survival_at_right_bound=[0.5, None],
    )
    expected = (-math.log(0.3) - math.log(0.6)) / 2
    assert result.mean_negative_log_likelihood == pytest.approx(expected)
    assert result.interval_event_count == 1
    assert result.right_censored_count == 1
    assert result.median_event_interval_width == pytest.approx(10)


def test_zero_interval_mass_is_clipped_and_disclosed() -> None:
    result = evaluate_interval_censored_log_loss(
        left_bound_coordinate=[120],
        right_bound_coordinate=[130],
        censor_type=["interval"],
        survival_at_left_bound=[0.5],
        survival_at_right_bound=[0.5],
        probability_clip_epsilon=1e-6,
    )
    assert result.mean_negative_log_likelihood == pytest.approx(-math.log(1e-6))
    assert result.clipped_likelihood_count == 1


def test_increasing_survival_across_interval_fails_closed() -> None:
    with pytest.raises(ValueError, match="increases"):
        evaluate_interval_censored_log_loss(
            left_bound_coordinate=[120],
            right_bound_coordinate=[130],
            censor_type=["interval"],
            survival_at_left_bound=[0.4],
            survival_at_right_bound=[0.5],
        )


def test_right_censor_cannot_carry_event_endpoint() -> None:
    with pytest.raises(ValueError, match="cannot carry a right bound"):
        evaluate_interval_censored_log_loss(
            left_bound_coordinate=[150],
            right_bound_coordinate=[160],
            censor_type=["right"],
            survival_at_left_bound=[0.6],
            survival_at_right_bound=[None],
        )


class _ExponentialModel:
    def predict_survival(self, features: np.ndarray, times: np.ndarray) -> np.ndarray:
        rates = features[:, 0]
        return np.exp(-rates[:, None] * times[None, :])


def test_individual_time_adapter_preserves_row_identity() -> None:
    result = survival_at_individual_times(
        _ExponentialModel(),
        [[0.1], [0.2], [0.3]],
        [2, 1, 2],
    )
    assert result == pytest.approx(
        [math.exp(-0.2), math.exp(-0.2), math.exp(-0.6)]
    )
