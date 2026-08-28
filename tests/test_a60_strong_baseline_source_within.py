from __future__ import annotations

import math

import numpy as np

from lifetwin.experiments import a60_strong_baseline_source_within as a60
from lifetwin.experiments.a59_trajectory_source_within_efficacy import Row


def _rows(n: int = 25) -> list[Row]:
    result = []
    for index in range(n):
        level = 0.96 - 0.002 * index
        result.append(
            Row(
                "SRC",
                f"cell-{index}",
                (level, level - 1.0, -0.001, 0.95, 10.0),
                (level, level - 0.04, level - 0.08, -0.001, 0.0),
                0.0,
                20.0 + index,
                21.0 + index,
                None,
                True,
            )
        )
    return result


def test_weibull_log_survival_is_nonincreasing() -> None:
    class Model:
        intercept_ = math.log(20.0)
        coef_ = np.zeros(1)
        shape_ = 1.5

    values = [a60._log_survival(Model(), np.zeros(1), time, "weibull") for time in (1.0, 10.0, 20.0, 40.0)]
    assert all(np.isfinite(values))
    assert all(left >= right for left, right in zip(values, values[1:]))


def test_strong_baseline_run_is_paired_and_finite() -> None:
    result = a60.run_source(_rows(), {"prefix_count": 25})
    assert set(result["models"]) == {f"{distribution}/{kind}" for distribution in a60.DISTRIBUTIONS for kind in a60.KINDS}
    assert len(result["paired_oof"]) == 25 * 2
    assert all(np.isfinite(item["oof_nll"]) for item in result["models"].values())
