from __future__ import annotations

import math

import pytest

from lifetwin.evaluation.a45r2_interval_baselines import (
    IntervalBaselineContractError,
    interval_ph_log_likelihood,
    piecewise_exponential_interval_log_likelihood,
)


def _exponential_hazard(time: float) -> float:
    return 0.01 * time


def test_interval_ph_full_likelihood_matches_analytic_exponential_interval() -> None:
    result = interval_ph_log_likelihood(
        _exponential_hazard,
        linear_predictor=0.0,
        entry=10.0,
        left=20.0,
        right_or_censor=30.0,
        event=True,
    )
    expected = math.log(math.exp(-0.2) - math.exp(-0.3)) - math.log(math.exp(-0.1))
    assert result == pytest.approx(expected)


def test_piecewise_exponential_handles_partial_bins_and_right_censoring() -> None:
    event = piecewise_exponential_interval_log_likelihood(
        [0.01, 0.02],
        [0.0, 10.0, 30.0],
        linear_predictor=0.0,
        entry=5.0,
        left=12.0,
        right_or_censor=27.0,
        event=True,
    )
    censor = piecewise_exponential_interval_log_likelihood(
        [0.01, 0.02],
        [0.0, 10.0, 30.0],
        linear_predictor=0.0,
        entry=5.0,
        left=27.0,
        right_or_censor=27.0,
        event=False,
    )
    assert math.isfinite(event)
    assert censor == pytest.approx(-(0.01 * 10 + 0.02 * 17) + 0.01 * 5)


@pytest.mark.parametrize(
    ("entry", "left", "right"),
    [(15.0, 10.0, 20.0), (20.0, 10.0, 20.0)],
)
def test_interval_baseline_rejects_entry_overlap_or_after_right(
    entry: float, left: float, right: float
) -> None:
    with pytest.raises(IntervalBaselineContractError, match="E <= L < R"):
        interval_ph_log_likelihood(
            _exponential_hazard,
            linear_predictor=0.0,
            entry=entry,
            left=left,
            right_or_censor=right,
            event=True,
        )
