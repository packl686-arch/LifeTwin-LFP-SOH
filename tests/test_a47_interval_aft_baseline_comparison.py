from __future__ import annotations

import math

from lifetwin.experiments.a46_source_within_family_interval_diagnostic import Row
from lifetwin.experiments.a47_interval_aft_baseline_comparison import (
    _log_survival,
    _row_log_probability,
)


def test_a47_survival_is_monotone_for_both_distributions() -> None:
    for kind in ("lognormal", "weibull"):
        first = _log_survival(kind, 10.0, 5.0, 1.0)
        second = _log_survival(kind, 20.0, 5.0, 1.0)
        assert first >= second


def test_a47_interval_probability_is_finite_and_conditional_on_entry() -> None:
    row = Row("source", "cell", (1, 0, 0, 1, 10), 2.0, 5.0, 8.0, None, True)
    for kind in ("lognormal", "weibull"):
        value = _row_log_probability(kind, [math.log(20.0), math.log(1.0)], row)
        assert math.isfinite(value)
        assert value <= 0.0
