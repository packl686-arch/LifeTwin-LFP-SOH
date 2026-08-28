from __future__ import annotations

import math

import numpy as np
import pytest

from lifetwin.evaluation.interval_survival_v3 import (
    evaluate_interval_censored_log_loss,
    survival_at_individual_times,
)
from lifetwin.models.survival_baselines_v2 import (
    IntervalLogNormalAFTBaseline,
    IntervalWeibullAFTBaseline,
)


class _ExponentialModel:
    def __init__(self) -> None:
        self.call_count = 0

    def predict_survival(self, features: np.ndarray, times: np.ndarray) -> np.ndarray:
        self.call_count += 1
        rates = features[:, 0]
        return np.exp(-rates[:, None] * times[None, :])


def test_all_zero_times_return_one_without_calling_model() -> None:
    model = _ExponentialModel()
    result = survival_at_individual_times(model, [[0.1], [0.2]], [0.0, 0.0])
    assert result.tolist() == [1.0, 1.0]
    assert model.call_count == 0

    with pytest.raises(TypeError, match="must provide predict_survival"):
        survival_at_individual_times(object(), [[0.1]], [0.0])


def test_mixed_zero_and_positive_times_preserve_row_identity() -> None:
    model = _ExponentialModel()
    result = survival_at_individual_times(
        model,
        [[0.1], [0.2], [0.3]],
        [0.0, 1.0, 2.0],
    )
    assert result == pytest.approx([1.0, math.exp(-0.2), math.exp(-0.6)])
    assert model.call_count == 1


def test_negative_time_and_nonfinite_features_fail_closed() -> None:
    with pytest.raises(ValueError, match="non-negative"):
        survival_at_individual_times(_ExponentialModel(), [[0.1]], [-1.0])
    with pytest.raises(ValueError, match="features must be a matrix"):
        survival_at_individual_times(_ExponentialModel(), [[float("nan")]], [0.0])


def test_zero_left_interval_scores_with_exact_survival_limit() -> None:
    result = evaluate_interval_censored_log_loss(
        left_bound_coordinate=[0.0, 20.0],
        right_bound_coordinate=[5.0, None],
        censor_type=["interval", "right"],
        survival_at_left_bound=[1.0, 0.7],
        survival_at_right_bound=[0.8, None],
    )
    assert result.mean_negative_log_likelihood == pytest.approx(
        (-math.log(0.2) - math.log(0.7)) / 2
    )


@pytest.mark.parametrize(
    "model_class",
    [IntervalWeibullAFTBaseline, IntervalLogNormalAFTBaseline],
)
def test_interval_aft_scores_event_interval_starting_at_zero(model_class) -> None:
    features = np.asarray([[0.0], [0.2], [0.4], [0.6], [0.8], [1.0]])
    left = np.asarray([0.0, 10.0, 20.0, 30.0, 50.0, 60.0])
    right: list[float | None] = [5.0, 15.0, 25.0, 35.0, None, None]
    censor_type = np.asarray(["interval"] * 4 + ["right"] * 2)
    model = model_class(l2_penalty=1e-3).fit(
        features,
        left,
        right_bound_coordinate=right,
        censor_type=censor_type,
    )

    survival_left = survival_at_individual_times(model, features, left)
    assert survival_left[0] == 1.0
    interval = censor_type == "interval"
    survival_right_values = survival_at_individual_times(
        model,
        features[interval],
        np.asarray([value for value in right if value is not None]),
    )
    survival_right: list[float | None] = [None] * len(features)
    for index, value in zip(
        np.flatnonzero(interval), survival_right_values, strict=True
    ):
        survival_right[int(index)] = float(value)

    result = evaluate_interval_censored_log_loss(
        left,
        right,
        censor_type,
        survival_left,
        survival_right,
    )
    assert result.interval_event_count == 4
    assert result.right_censored_count == 2
    assert np.isfinite(result.mean_negative_log_likelihood)
