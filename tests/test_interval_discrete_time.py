from __future__ import annotations

import builtins
import math
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest

from lifetwin.models import interval_discrete_time
from lifetwin.models.interval_discrete_time import (
    IntervalDiscreteTimeLinearSurvival,
    discrete_time_observation_log_likelihood,
)


GRID = np.asarray([1.0, 2.0, 3.0, 4.0])


def _synthetic_rows():
    features = np.asarray(
        [[-1.4], [-1.0], [-0.7], [-0.3], [0.0], [0.2], [0.5], [0.8], [1.1], [1.4]]
    )
    left = np.asarray([0, 0, 1, 1, 2, 0, 1, 2, 2, 3], dtype=float)
    right = np.asarray([1, 2, 2, 3, 4, None, None, None, 4, None], dtype=object)
    event = np.asarray([True, True, True, True, True, False, False, False, True, False])
    return features, left, right, event


def _fit(**kwargs) -> IntervalDiscreteTimeLinearSurvival:
    features, left, right, event = _synthetic_rows()
    return IntervalDiscreteTimeLinearSurvival(GRID, **kwargs).fit(
        features,
        left,
        right,
        event,
    )


def test_hand_calculated_likelihood_helper() -> None:
    hazards = [0.2, 0.3, 0.4]

    left_zero = discrete_time_observation_log_likelihood(
        hazards,
        left_bin_index=0,
        right_bin_index=1,
        event=True,
    )
    wide_interval = discrete_time_observation_log_likelihood(
        hazards,
        left_bin_index=1,
        right_bin_index=3,
        event=True,
    )
    right_censored = discrete_time_observation_log_likelihood(
        hazards,
        left_bin_index=2,
        right_bin_index=None,
        event=False,
    )

    assert math.exp(left_zero) == pytest.approx(0.2)
    assert math.exp(wide_interval) == pytest.approx(0.8 * 0.3 + 0.8 * 0.7 * 0.4)
    assert math.exp(right_censored) == pytest.approx(0.8 * 0.7)


def test_hand_calculated_delayed_entry_likelihoods_divide_by_survival_at_entry() -> (
    None
):
    hazards = [0.2, 0.3, 0.4]
    event = discrete_time_observation_log_likelihood(
        hazards,
        entry_bin_index=1,
        left_bin_index=1,
        right_bin_index=3,
        event=True,
    )
    right = discrete_time_observation_log_likelihood(
        hazards,
        entry_bin_index=1,
        left_bin_index=2,
        right_bin_index=None,
        event=False,
    )
    numerator = 0.8 * 0.3 + 0.8 * 0.7 * 0.4
    assert math.exp(event) == pytest.approx(numerator / 0.8)
    assert math.exp(right) == pytest.approx((0.8 * 0.7) / 0.8)


@pytest.mark.parametrize("entry", [2, -1, True])
def test_likelihood_helper_rejects_entry_after_left_or_invalid(entry: object) -> None:
    with pytest.raises(ValueError, match="entry_bin_index"):
        discrete_time_observation_log_likelihood(
            [0.2, 0.3],
            entry_bin_index=entry,  # type: ignore[arg-type]
            left_bin_index=1,
            right_bin_index=2,
            event=True,
        )


def test_fit_supports_left_zero_wide_intervals_and_right_censoring() -> None:
    model = _fit()

    assert model.fit_diagnostic_.success is True
    assert model.fit_diagnostic_.event_count == 6
    assert model.fit_diagnostic_.right_censored_count == 4
    assert model.fit_diagnostic_.left_zero_event_count == 2
    assert model.fit_diagnostic_.attempted_start_count == 5
    assert np.isfinite(model.fit_diagnostic_.gradient_infinity_norm)
    assert isinstance(model.fit_diagnostic_.boundary_hit, bool)
    assert model.fit_diagnostic_.delayed_entry_count == 0
    assert model.fit_diagnostic_.maximum_entry_coordinate == 0.0


def test_fit_explicit_zero_entry_is_identical_and_delayed_entry_changes_fit() -> None:
    features, left, right, event = _synthetic_rows()
    implicit = IntervalDiscreteTimeLinearSurvival(GRID).fit(
        features, left, right, event
    )
    exact = IntervalDiscreteTimeLinearSurvival(GRID).fit(
        features,
        left,
        right,
        event,
        entry=np.zeros(len(features)),
    )
    delayed_entry = np.where(left >= 1.0, 1.0, 0.0)
    delayed = IntervalDiscreteTimeLinearSurvival(GRID).fit(
        features,
        left,
        right,
        event,
        entry=delayed_entry,
    )
    assert exact.predict_survival(features, GRID) == pytest.approx(
        implicit.predict_survival(features, GRID), abs=1e-10
    )
    assert not np.allclose(
        delayed.predict_survival(features, GRID),
        implicit.predict_survival(features, GRID),
        rtol=1e-5,
        atol=1e-7,
    )
    assert delayed.fit_diagnostic_.delayed_entry_count == int(np.sum(delayed_entry > 0))
    assert delayed.fit_diagnostic_.maximum_entry_coordinate == 1.0


def test_fit_rejects_delayed_entry_after_left_or_off_grid() -> None:
    features, left, right, event = _synthetic_rows()
    after_left = np.zeros(len(features))
    after_left[0] = 1.0
    with pytest.raises(ValueError, match="entry.*L/C"):
        IntervalDiscreteTimeLinearSurvival(GRID).fit(
            features, left, right, event, entry=after_left
        )
    off_grid = np.zeros(len(features))
    off_grid[-1] = 0.5
    with pytest.raises(ValueError, match="align exactly"):
        IntervalDiscreteTimeLinearSurvival(GRID).fit(
            features, left, right, event, entry=off_grid
        )


def test_delayed_entry_analytic_gradient_matches_finite_difference(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    features, left, right, event = _synthetic_rows()
    entry = np.where(left >= 1.0, 1.0, 0.0)
    original_minimize = interval_discrete_time.minimize
    checked = False

    def checking_minimize(function, initial, *args, **kwargs):
        nonlocal checked
        if not checked:
            checked = True
            parameters = np.asarray(initial, dtype=float)
            objective, gradient = function(parameters)
            epsilon = 1e-6
            numerical = np.empty_like(parameters)
            for index in range(len(parameters)):
                upper = parameters.copy()
                lower = parameters.copy()
                upper[index] += epsilon
                lower[index] -= epsilon
                numerical[index] = (function(upper)[0] - function(lower)[0]) / (
                    2.0 * epsilon
                )
            assert math.isfinite(objective)
            assert gradient == pytest.approx(numerical, rel=2e-5, abs=2e-7)
        return original_minimize(function, initial, *args, **kwargs)

    monkeypatch.setattr(interval_discrete_time, "minimize", checking_minimize)
    model = IntervalDiscreteTimeLinearSurvival(GRID).fit(
        features,
        left,
        right,
        event,
        entry=entry,
    )
    assert checked is True
    assert model.fit_diagnostic_.success is True


@pytest.mark.parametrize(
    "grid",
    [[], [0.0, 1.0], [1.0, 1.0], [2.0, 1.0], [1.0, np.nan]],
)
def test_invalid_training_grid_is_rejected(grid: list[float]) -> None:
    with pytest.raises(ValueError, match="bin_end_grid"):
        IntervalDiscreteTimeLinearSurvival(grid)


def test_unaligned_and_invalid_intervals_are_rejected() -> None:
    features, left, right, event = _synthetic_rows()
    model = IntervalDiscreteTimeLinearSurvival(GRID)

    bad_left = left.copy()
    bad_left[0] = 0.5
    with pytest.raises(ValueError, match="align exactly"):
        model.fit(features, bad_left, right, event)

    bad_right = right.copy()
    bad_right[0] = 1.5
    with pytest.raises(ValueError, match="align exactly"):
        model.fit(features, left, bad_right, event)

    reversed_right = right.copy()
    reversed_right[0] = 0.0
    with pytest.raises(ValueError, match="R > L"):
        model.fit(features, left, reversed_right, event)

    censored_with_right = right.copy()
    censored_with_right[5] = 4.0
    with pytest.raises(ValueError, match="Right-censored"):
        model.fit(features, left, censored_with_right, event)


def test_source_families_receive_equal_total_weight() -> None:
    features, left, right, event = _synthetic_rows()
    sources = np.asarray(["large"] * 8 + ["small"] * 2)
    model = IntervalDiscreteTimeLinearSurvival(GRID).fit(
        features,
        left,
        right,
        event,
        source_ids=sources,
    )

    assert model.sample_weight_[sources == "large"].sum() == pytest.approx(5.0)
    assert model.sample_weight_[sources == "small"].sum() == pytest.approx(5.0)
    expected_family_equal_mean = np.mean(
        [features[sources == family].mean(axis=0) for family in ("large", "small")],
        axis=0,
    )
    assert model.feature_mean_ == pytest.approx(expected_family_equal_mean)


def test_explicit_weight_and_source_ids_are_mutually_exclusive() -> None:
    features, left, right, event = _synthetic_rows()

    with pytest.raises(ValueError, match="either sample_weight or source_ids"):
        IntervalDiscreteTimeLinearSurvival(GRID).fit(
            features,
            left,
            right,
            event,
            sample_weight=np.ones(len(features)),
            source_ids=["source"] * len(features),
        )
    with pytest.raises(ValueError, match="positive"):
        IntervalDiscreteTimeLinearSurvival(GRID).fit(
            features,
            left,
            right,
            event,
            sample_weight=[1.0] * (len(features) - 1) + [0.0],
        )

    with pytest.raises(ValueError, match="source_ids must be"):
        IntervalDiscreteTimeLinearSurvival(GRID).fit(
            features,
            left,
            right,
            event,
            source_ids=["family"] * (len(features) - 1) + [" family"],
        )


def test_fit_is_invariant_to_row_order() -> None:
    features, left, right, event = _synthetic_rows()
    direct = IntervalDiscreteTimeLinearSurvival(GRID).fit(features, left, right, event)
    order = np.asarray([7, 2, 9, 0, 5, 1, 8, 3, 6, 4])
    permuted = IntervalDiscreteTimeLinearSurvival(GRID).fit(
        features[order],
        left[order],
        right[order],
        event[order],
    )

    assert permuted.predict_survival(features, GRID) == pytest.approx(
        direct.predict_survival(features, GRID),
        abs=1e-10,
    )


def test_predictions_are_bounded_monotone_and_grid_aligned() -> None:
    features, *_ = _synthetic_rows()
    model = _fit()

    prediction = model.predict_survival(features[:4], [1.0, 3.0, 4.0])

    assert prediction.shape == (4, 3)
    assert ((prediction >= 0) & (prediction <= 1)).all()
    assert (np.diff(prediction, axis=1) <= 0).all()
    with pytest.raises(ValueError, match="training grid"):
        model.predict_survival(features[:2], [1.0, 2.5])
    with pytest.raises(ValueError, match="strictly increasing"):
        model.predict_survival(features[:2], [2.0, 1.0])


def test_all_deterministic_starts_failing_is_closed(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    features, left, right, event = _synthetic_rows()

    def fail_minimize(*_args, **_kwargs):
        return SimpleNamespace(
            success=False,
            x=np.zeros(len(GRID) + features.shape[1]),
            nit=1,
            message="synthetic optimizer failure",
        )

    monkeypatch.setattr(interval_discrete_time, "minimize", fail_minimize)

    with pytest.raises(RuntimeError, match="All deterministic multistart"):
        IntervalDiscreteTimeLinearSurvival(GRID).fit(features, left, right, event)


def test_fit_and_predict_do_not_access_files_or_future_data(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    features, left, right, event = _synthetic_rows()

    def forbidden_open(*_args, **_kwargs):
        raise AssertionError("unexpected file or future-data access")

    monkeypatch.setattr(builtins, "open", forbidden_open)
    model = IntervalDiscreteTimeLinearSurvival(GRID).fit(features, left, right, event)
    prediction = model.predict_survival(features[:2], GRID)

    assert prediction.shape == (2, len(GRID))
    assert not (tmp_path / "unexpected").exists()
