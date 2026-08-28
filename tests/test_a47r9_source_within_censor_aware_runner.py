"""Contract tests for the A47R9 corrected likelihood adapter.

These tests are engineering checks only.  They do not authorize a model run or
upgrade the current source-gate state.
"""

from __future__ import annotations

import math

import numpy as np

from lifetwin.experiments.a46_source_within_family_interval_diagnostic import Row
from lifetwin.experiments.a47r9_source_within_censor_aware_runner import _fit


def _synthetic_rows(count: int = 12) -> list[Row]:
    rows: list[Row] = []
    for index in range(count):
        left = 8.0 + index
        right = left + 1.0
        features = tuple(0.1 * (index + 1) + 0.01 * column for column in range(10))
        rows.append(Row("SYNTHETIC", f"cell-{index:02d}", features, 0.0, left, right, None, True))
    return rows


def test_a47r9_fit_resolves_explicit_distribution_argument() -> None:
    rows = _synthetic_rows()
    for kind in ("lognormal", "weibull"):
        params, mean, scale, diagnostics, fit_ok = _fit(kind, rows, list(range(len(rows))), 0.01, columns=0)
        assert params.shape == (2,)
        assert mean.shape == (0,)
        assert scale.shape == (0,)
        assert diagnostics["initializations"]
        assert all("failure_reason" in item for item in diagnostics["initializations"])
        assert np.all(np.isfinite(params))
        assert math.isfinite(float(diagnostics["initializations"][0]["objective"])) or not fit_ok


def test_a47r9_feature_fit_has_ten_prefix_and_missing_indicator_columns() -> None:
    rows = _synthetic_rows()
    params, mean, scale, diagnostics, fit_ok = _fit("lognormal", rows, list(range(len(rows))), 0.1, columns=10)
    assert params.shape == (12,)
    assert mean.shape == (10,)
    assert scale.shape == (10,)
    assert len(diagnostics["initializations"]) == 3
    assert all("gradient_norm" in item and "scale_boundary_hit" in item for item in diagnostics["initializations"])
    assert np.all(np.isfinite(params))
    assert isinstance(fit_ok, bool)
