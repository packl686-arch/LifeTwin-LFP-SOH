from __future__ import annotations

import math

import numpy as np
import pytest

from lifetwin.evaluation.ipcw import (
    IPCWUnavailableError,
    ReverseKaplanMeierCensoring,
)
from lifetwin.evaluation.survival import (
    evaluate_discrete_time_log_loss,
    evaluate_ipcw_survival_calibration,
    evaluate_uno_concordance,
)


def _censoring_reference() -> ReverseKaplanMeierCensoring:
    return ReverseKaplanMeierCensoring.fit(
        [2, 3, 4, 5, 6, 7, 8, 9],
        np.array([False, True, False, True, False, False, True, False]),
        reference_ids=[f"r{index}" for index in range(8)],
        source_splits=["train"] * 4 + ["validation"] * 4,
    )


def test_discrete_time_log_loss_includes_censored_survival_likelihood() -> None:
    result = evaluate_discrete_time_log_loss(
        observed_time=[2, 2, 3],
        is_censored=np.array([False, True, False]),
        hazard_probabilities=[
            [0.2, 0.5, 0.5],
            [0.2, 0.5, 0.5],
            [0.2, 0.3, 0.4],
        ],
        interval_end_times=[1, 2, 3],
    )
    expected = (
        (-math.log(0.8) - math.log(0.5))
        + (-math.log(0.8) - math.log(0.5))
        + (-math.log(0.8) - math.log(0.7) - math.log(0.4))
    ) / 3
    assert result.mean_negative_log_likelihood == pytest.approx(expected)
    assert result.event_count == 2
    assert result.censored_count == 1


def test_discrete_time_event_beyond_grid_fails_closed() -> None:
    with pytest.raises(ValueError, match="event lies beyond"):
        evaluate_discrete_time_log_loss(
            observed_time=[4],
            is_censored=np.array([False]),
            hazard_probabilities=[[0.2, 0.3, 0.4]],
            interval_end_times=[1, 2, 3],
        )


def test_uno_concordance_is_one_zero_and_half_for_known_rankings() -> None:
    model = _censoring_reference()
    time = [1, 2, 3, 4, 5]
    censored = np.array([False, False, False, False, True])
    perfect = evaluate_uno_concordance(
        time,
        censored,
        [5, 4, 3, 2, 1],
        model,
        horizon=4,
        minimum_comparable_pairs=5,
    )
    reverse = evaluate_uno_concordance(
        time,
        censored,
        [1, 2, 3, 4, 5],
        model,
        horizon=4,
        minimum_comparable_pairs=5,
    )
    tied = evaluate_uno_concordance(
        time,
        censored,
        [1, 1, 1, 1, 1],
        model,
        horizon=4,
        minimum_comparable_pairs=5,
    )
    assert perfect.uno_c == pytest.approx(1.0)
    assert reverse.uno_c == pytest.approx(0.0)
    assert tied.uno_c == pytest.approx(0.5)


def test_ipcw_calibration_uses_zero_weight_for_early_censoring() -> None:
    model = ReverseKaplanMeierCensoring.fit(
        [2, 3, 4, 5, 6, 7, 8, 9],
        np.zeros(8, dtype=bool),
        reference_ids=[f"uncensored-{index}" for index in range(8)],
        source_splits=["train"] * 8,
    )
    predicted_event_probability: list[float] = []
    event_by_five: list[bool] = []
    for probability, event_count in ((0.2, 2), (0.4, 4), (0.6, 6), (0.8, 8)):
        predicted_event_probability.extend([probability] * 10)
        event_by_five.extend([True] * event_count + [False] * (10 - event_count))
    # Four early-censored rows have arbitrary predictions and must receive zero
    # evaluation weight rather than being treated as event-free survivors.
    predicted_event_probability.extend([0.1, 0.3, 0.7, 0.9])
    event_by_five.extend([False] * 4)
    event_array = np.asarray(event_by_five, dtype=bool)
    censored = np.zeros(44, dtype=bool)
    censored[-4:] = True
    time = np.where(event_array, 2.0, 9.0)
    time[-4:] = 3.0
    survival = 1.0 - np.asarray(predicted_event_probability)
    result = evaluate_ipcw_survival_calibration(
        time,
        censored,
        survival,
        model,
        horizon=5,
        bin_count=4,
        minimum_active_rows=20,
        minimum_events=5,
        minimum_alive=5,
    )
    assert result.censored_before_or_at_horizon_count == 4
    assert result.mean_prediction_minus_observed == pytest.approx(0.0)
    assert result.calibration_in_the_large == pytest.approx(0.0, abs=1e-10)
    assert result.calibration_intercept == pytest.approx(0.0, abs=1e-10)
    assert result.calibration_slope == pytest.approx(1.0, abs=1e-10)
    assert result.expected_absolute_calibration_error == pytest.approx(0.0)


def test_calibration_separation_fails_closed() -> None:
    model = ReverseKaplanMeierCensoring.fit(
        [2, 3, 4, 5, 6, 7, 8, 9],
        np.zeros(8, dtype=bool),
        reference_ids=[f"uncensored-{index}" for index in range(8)],
        source_splits=["train"] * 8,
    )
    with pytest.raises(IPCWUnavailableError, match="separation|identifiable|singular"):
        evaluate_ipcw_survival_calibration(
            observed_time=[2] * 10 + [9] * 10,
            is_censored=np.zeros(20, dtype=bool),
            survival_probability=[0.0] * 10 + [1.0] * 10,
            censoring_model=model,
            horizon=5,
            minimum_active_rows=20,
            minimum_events=5,
            minimum_alive=5,
        )


def test_calibration_fails_when_active_support_is_too_small() -> None:
    with pytest.raises(IPCWUnavailableError, match="active rows"):
        evaluate_ipcw_survival_calibration(
            observed_time=[1, 2, 3],
            is_censored=np.array([False, True, False]),
            survival_probability=[0.2, 0.5, 0.8],
            censoring_model=_censoring_reference(),
            horizon=2,
            minimum_active_rows=10,
        )
