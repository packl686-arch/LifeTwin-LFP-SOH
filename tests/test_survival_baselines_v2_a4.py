from __future__ import annotations

import math
from types import SimpleNamespace

import numpy as np
import pytest

from lifetwin.evaluation.interval_survival import (
    evaluate_interval_censored_log_loss,
    survival_at_individual_times,
)
from lifetwin.models.survival_baselines_v2 import (
    ElasticNetCoxBaseline,
    GradientBoostedDiscreteSurvivalBaseline,
    IntervalLogNormalAFTBaseline,
    IntervalWeibullAFTBaseline,
    LogNormalAFTBaseline,
    PooledIntervalWeibullBaseline,
    PooledKaplanMeierBaseline,
    RandomSurvivalForestBaseline,
    WeibullAFTBaseline,
    expand_person_period_rows,
    source_balanced_cell_weights,
    survival_to_discrete_hazard,
)
from lifetwin.models import survival_baselines_v2


def _right_censored_synthetic() -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    rng = np.random.default_rng(20260823)
    features = rng.normal(size=(100, 3))
    latent = np.exp(5.4 - 0.35 * features[:, 0] + rng.normal(scale=0.25, size=100))
    censor_limit = rng.uniform(180, 320, size=100)
    duration = np.minimum(latent, censor_limit)
    censored = latent > censor_limit
    return features, duration, censored


def _interval_synthetic() -> tuple[
    np.ndarray, np.ndarray, list[float | None], np.ndarray
]:
    rng = np.random.default_rng(20260824)
    features = rng.normal(size=(90, 2))
    latent = np.exp(5.45 - 0.30 * features[:, 0] + rng.normal(scale=0.22, size=90))
    inspection_width = np.where(np.arange(90) % 2 == 0, 10.0, 20.0)
    left = np.floor(latent / inspection_width) * inspection_width
    right = left + inspection_width
    administrative_limit = 300.0
    censored = latent > administrative_limit
    left[censored] = administrative_limit
    right_values: list[float | None] = [
        None if flag else float(value)
        for value, flag in zip(right, censored, strict=True)
    ]
    types = np.where(censored, "right", "interval")
    return features, left, right_values, types


def _assert_survival_matrix(matrix: np.ndarray, rows: int, columns: int) -> None:
    assert matrix.shape == (rows, columns)
    assert np.isfinite(matrix).all()
    assert ((matrix >= 0) & (matrix <= 1)).all()
    assert (np.diff(matrix, axis=1) <= 1e-10).all()


def test_common_right_censored_baselines_return_valid_survival() -> None:
    features, duration, censored = _right_censored_synthetic()
    grid = np.array([120, 180, 240, 300], dtype=float)
    models = [
        PooledKaplanMeierBaseline(),
        WeibullAFTBaseline(l2_penalty=1e-3),
        LogNormalAFTBaseline(l2_penalty=1e-3),
    ]
    for model in models:
        model.fit(features, duration, is_censored=censored)
        prediction = model.predict_survival(features[:7], grid)
        _assert_survival_matrix(prediction, 7, len(grid))


def test_interval_aft_baselines_fit_interval_likelihood_directly() -> None:
    features, left, right, types = _interval_synthetic()
    grid = np.array([120, 180, 240, 300], dtype=float)
    for model in (
        IntervalWeibullAFTBaseline(l2_penalty=1e-3),
        IntervalLogNormalAFTBaseline(l2_penalty=1e-3),
    ):
        model.fit(
            features,
            left,
            right_bound_coordinate=right,
            censor_type=types,
        )
        prediction = model.predict_survival(features[:8], grid)
        _assert_survival_matrix(prediction, 8, len(grid))
        left_survival = survival_at_individual_times(model, features, left)
        interval = types == "interval"
        right_survival: list[float | None] = [None] * len(features)
        right_matrix = survival_at_individual_times(
            model,
            features[interval],
            np.asarray([value for value in right if value is not None]),
        )
        for index, value in zip(np.flatnonzero(interval), right_matrix, strict=True):
            right_survival[int(index)] = float(value)
        result = evaluate_interval_censored_log_loss(
            left,
            right,
            types,
            left_survival,
            right_survival,
        )
        assert np.isfinite(result.mean_negative_log_likelihood)
        assert result.interval_event_count > 50
        assert model.fit_summary_.implementation_version == "v2.2_delayed_entry"
        details = model.fit_summary_.details
        assert details["deterministic_start_count"] == 3
        assert 1 <= details["successful_start_count"] <= 3
        successful_objectives = [
            objective
            for objective, success in zip(
                details["start_objectives"],
                details["start_success"],
                strict=True,
            )
            if success
        ]
        assert details["objective"] == pytest.approx(min(successful_objectives))
        assert details["optimizer_gradient_infinity_norm"] is not None
        assert details["optimizer_gradient_infinity_norm"] >= 0.0
        assert details["optimizer_diagnostics_are_not_identifiability_proof"] is True
        boundary_key = (
            "shape_at_optimizer_boundary"
            if isinstance(model, IntervalWeibullAFTBaseline)
            else "sigma_at_optimizer_boundary"
        )
        assert isinstance(details[boundary_key], bool)


@pytest.mark.parametrize(
    "model_class",
    [IntervalWeibullAFTBaseline, IntervalLogNormalAFTBaseline],
)
def test_interval_aft_accepts_zero_left_event_bound(model_class) -> None:
    features = np.asarray([[0.0], [0.2], [0.4], [0.6], [0.8], [1.0]])
    left = np.asarray([0.0, 10.0, 20.0, 30.0, 50.0, 60.0])
    right: list[float | None] = [5.0, 15.0, 25.0, 35.0, None, None]
    types = np.asarray(["interval"] * 4 + ["right"] * 2)

    model = model_class(l2_penalty=1e-3).fit(
        features,
        left,
        right_bound_coordinate=right,
        censor_type=types,
    )
    prediction = model.predict_survival(features, [1.0, 20.0, 70.0])
    _assert_survival_matrix(prediction, len(features), 3)
    assert np.isfinite(model.fit_summary_.details["objective"])


@pytest.mark.parametrize(
    "model_class",
    [IntervalWeibullAFTBaseline, IntervalLogNormalAFTBaseline],
)
def test_interval_aft_implicit_and_explicit_zero_entry_are_identical(
    model_class,
) -> None:
    features, left, right, types = _interval_synthetic()
    implicit = model_class(l2_penalty=1e-3).fit(
        features,
        left,
        right_bound_coordinate=right,
        censor_type=types,
    )
    explicit = model_class(l2_penalty=1e-3).fit(
        features,
        left,
        right_bound_coordinate=right,
        censor_type=types,
        entry_bound_coordinate=np.zeros(len(features)),
    )
    grid = np.asarray([120.0, 180.0, 240.0, 300.0])
    assert np.allclose(
        implicit.predict_survival(features[:12], grid),
        explicit.predict_survival(features[:12], grid),
        rtol=1e-10,
        atol=1e-12,
    )
    assert explicit.fit_summary_.details["delayed_entry_count"] == 0
    assert explicit.fit_summary_.details["maximum_entry_coordinate"] == 0.0


@pytest.mark.parametrize(
    "model_class",
    [IntervalWeibullAFTBaseline, IntervalLogNormalAFTBaseline],
)
def test_interval_aft_delayed_entry_changes_the_conditioned_fit(model_class) -> None:
    features, left, right, types = _interval_synthetic()
    entry = np.minimum(left, 80.0)
    exact = model_class(l2_penalty=1e-3).fit(
        features,
        left,
        right_bound_coordinate=right,
        censor_type=types,
    )
    delayed = model_class(l2_penalty=1e-3).fit(
        features,
        left,
        right_bound_coordinate=right,
        censor_type=types,
        entry_bound_coordinate=entry,
    )
    grid = np.asarray([120.0, 180.0, 240.0, 300.0])
    exact_prediction = exact.predict_survival(features[:12], grid)
    delayed_prediction = delayed.predict_survival(features[:12], grid)
    assert not np.allclose(exact_prediction, delayed_prediction, rtol=1e-5, atol=1e-7)
    details = delayed.fit_summary_.details
    assert details["delayed_entry_count"] == int(np.sum(entry > 0.0))
    assert details["maximum_entry_coordinate"] == pytest.approx(float(entry.max()))
    assert details["entry_conditioning"] == "subtract_log_survival_at_entry"


@pytest.mark.parametrize(
    "model_class",
    [IntervalWeibullAFTBaseline, IntervalLogNormalAFTBaseline],
)
def test_interval_aft_delayed_entry_must_not_exceed_left_or_censor(model_class) -> None:
    with pytest.raises(ValueError, match="entry.*L/C"):
        model_class().fit(
            [[0.0], [1.0], [2.0]],
            [10.0, 20.0, 30.0],
            right_bound_coordinate=[15.0, 25.0, None],
            censor_type=["interval", "interval", "right"],
            entry_bound_coordinate=[11.0, 0.0, 31.0],
        )


def test_weibull_training_objective_uses_exact_delayed_entry_ratio(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def evaluate_at_unit_weibull(objective, initial, **_kwargs):
        parameters = np.zeros_like(initial)
        return SimpleNamespace(
            success=True,
            x=parameters,
            fun=objective(parameters),
            nit=1,
            jac=np.zeros_like(parameters),
            message="synthetic fixed parameter evaluation",
        )

    monkeypatch.setattr(survival_baselines_v2, "minimize", evaluate_at_unit_weibull)
    model = IntervalWeibullAFTBaseline(
        l2_penalty=0.0,
        n_starts=1,
    ).fit(
        [[0.0], [0.0], [0.0]],
        [1.0, 2.0, 3.0],
        right_bound_coordinate=[2.0, 3.0, None],
        censor_type=["interval", "interval", "right"],
        entry_bound_coordinate=[0.0, 1.0, 2.0],
    )
    expected_probabilities = [
        math.exp(-1.0) - math.exp(-2.0),
        (math.exp(-2.0) - math.exp(-3.0)) / math.exp(-1.0),
        math.exp(-3.0) / math.exp(-2.0),
    ]
    expected_nll = -sum(math.log(value) for value in expected_probabilities)
    assert model.fit_summary_.details["objective"] == pytest.approx(expected_nll)


def test_interval_aft_rejects_zero_right_censor_followup() -> None:
    with pytest.raises(ValueError, match="positive observed follow-up"):
        IntervalWeibullAFTBaseline().fit(
            [[0.0], [1.0], [2.0]],
            [0.0, 10.0, 0.0],
            right_bound_coordinate=[5.0, 15.0, None],
            censor_type=["interval", "interval", "right"],
        )


def test_pooled_interval_weibull_is_feature_free_and_interval_aware() -> None:
    features, left, right, types = _interval_synthetic()
    model = PooledIntervalWeibullBaseline().fit(
        features,
        left,
        right_bound_coordinate=right,
        censor_type=types,
    )
    grid = np.asarray([120.0, 180.0, 240.0, 300.0])
    low = model.predict_survival(np.zeros((4, features.shape[1])), grid)
    high = model.predict_survival(np.full((4, features.shape[1]), 1e6), grid)

    _assert_survival_matrix(low, 4, len(grid))
    assert np.array_equal(low, high)
    summary = model.fit_summary_
    assert summary.feature_count == 0
    assert summary.event_count > 0
    assert summary.censored_count > 0
    assert summary.details["feature_free"] is True
    assert summary.details["nonparametric_turnbull"] is False
    assert summary.details["interval_likelihood"] == {
        "interval_event": "(S(left)-S(right))/S(entry)",
        "right_censor": "S(censor)/S(entry)",
    }
    assert summary.details["delegate_diagnostics"]["training_weight_mode"] == (
        "uniform_cells"
    )


def test_pooled_interval_weibull_supports_source_balancing() -> None:
    features = np.arange(180, dtype=float).reshape(90, 2)
    left = np.asarray([95.0] * 80 + [395.0] * 10)
    right: list[float | None] = [105.0] * 80 + [405.0] * 10
    types = np.asarray(["interval"] * 90)
    sources = np.asarray(["large-early"] * 80 + ["small-late"] * 10)

    unweighted = PooledIntervalWeibullBaseline().fit(
        features,
        left,
        right_bound_coordinate=right,
        censor_type=types,
    )
    balanced = PooledIntervalWeibullBaseline().fit(
        features,
        left,
        right_bound_coordinate=right,
        censor_type=types,
        source_ids=sources,
    )

    unweighted_survival = unweighted.predict_survival([[0.0, 0.0]], [180.0])[0, 0]
    balanced_survival = balanced.predict_survival([[9.0, -9.0]], [180.0])[0, 0]
    assert balanced_survival > unweighted_survival
    delegate = balanced.fit_summary_.details["delegate_diagnostics"]
    assert delegate["training_weight_mode"] == "source_family_balanced"
    assert delegate["training_weight_minimum"] < 1.0
    assert delegate["training_weight_maximum"] > 1.0


@pytest.mark.parametrize(
    ("sample_weight", "source_ids", "message"),
    [
        ([1.0] * 89, None, "match feature rows"),
        ([1.0] * 89 + [0.0], None, "strictly positive"),
        (None, ["family"] * 89, "match feature rows"),
        ([1.0] * 90, ["family"] * 90, "either sample_weight or source_ids"),
    ],
)
def test_pooled_interval_weibull_invalid_weights_fail_closed(
    sample_weight: list[float] | None,
    source_ids: list[str] | None,
    message: str,
) -> None:
    features, left, right, types = _interval_synthetic()
    with pytest.raises(ValueError, match=message):
        PooledIntervalWeibullBaseline().fit(
            features,
            left,
            right_bound_coordinate=right,
            censor_type=types,
            sample_weight=sample_weight,
            source_ids=source_ids,
        )


def test_interval_aft_source_balancing_changes_an_imbalanced_family_fit() -> None:
    features = np.zeros((90, 1), dtype=float)
    left = np.asarray([95.0] * 80 + [395.0] * 10)
    right: list[float | None] = [105.0] * 80 + [405.0] * 10
    types = np.asarray(["interval"] * 90)
    sources = np.asarray(["large-early"] * 80 + ["small-late"] * 10)

    for model_class in (IntervalWeibullAFTBaseline, IntervalLogNormalAFTBaseline):
        unweighted = model_class(l2_penalty=0.0).fit(
            features,
            left,
            right_bound_coordinate=right,
            censor_type=types,
        )
        balanced = model_class(l2_penalty=0.0).fit(
            features,
            left,
            right_bound_coordinate=right,
            censor_type=types,
            source_ids=sources,
        )

        unweighted_survival = float(unweighted.predict_survival([[0.0]], [180.0])[0, 0])
        balanced_survival = float(balanced.predict_survival([[0.0]], [180.0])[0, 0])
        assert balanced_survival > unweighted_survival
        assert balanced.fit_summary_.details["training_weight_mode"] == (
            "source_family_balanced"
        )
        assert balanced.fit_summary_.details["training_weight_sum"] == pytest.approx(
            90.0
        )
        assert balanced.fit_summary_.details["training_weight_minimum"] < 1.0
        assert balanced.fit_summary_.details["training_weight_maximum"] > 1.0


@pytest.mark.parametrize(
    ("sample_weight", "source_ids", "message"),
    [
        ([1.0] * 89, None, "match feature rows"),
        ([1.0] * 89 + [0.0], None, "strictly positive"),
        ([1.0] * 89 + [float("nan")], None, "strictly positive"),
        (None, ["family"] * 89, "match feature rows"),
        ([1.0] * 90, ["family"] * 90, "either sample_weight or source_ids"),
    ],
)
def test_interval_aft_training_weights_fail_closed(
    sample_weight: list[float] | None,
    source_ids: list[str] | None,
    message: str,
) -> None:
    features, left, right, types = _interval_synthetic()
    with pytest.raises(ValueError, match=message):
        IntervalLogNormalAFTBaseline().fit(
            features,
            left,
            right_bound_coordinate=right,
            censor_type=types,
            sample_weight=sample_weight,
            source_ids=source_ids,
        )


@pytest.mark.parametrize(
    "constructor",
    [IntervalWeibullAFTBaseline, IntervalLogNormalAFTBaseline],
)
@pytest.mark.parametrize("n_starts", [0, -1, True, 1.5])
def test_interval_aft_multistart_count_fails_closed(constructor, n_starts) -> None:
    with pytest.raises(ValueError, match="n_starts must be a positive integer"):
        constructor(n_starts=n_starts)


def test_interval_log_normal_multistart_is_row_order_invariant() -> None:
    features, left, right, types = _interval_synthetic()
    sources = np.where(np.arange(len(features)) < 45, "source-a", "source-b")
    order = np.random.default_rng(77).permutation(len(features))
    right_array = np.asarray(right, dtype=object)

    direct = IntervalLogNormalAFTBaseline(l2_penalty=1e-3, n_starts=3).fit(
        features,
        left,
        right_bound_coordinate=right,
        censor_type=types,
        source_ids=sources,
    )
    permuted = IntervalLogNormalAFTBaseline(l2_penalty=1e-3, n_starts=3).fit(
        features[order],
        left[order],
        right_bound_coordinate=right_array[order],
        censor_type=types[order],
        source_ids=sources[order],
    )

    grid = np.asarray([120.0, 180.0, 240.0, 300.0])
    assert np.allclose(
        direct.predict_survival(features[:10], grid),
        permuted.predict_survival(features[:10], grid),
        rtol=1e-5,
        atol=1e-7,
    )


def test_official_scikit_survival_adapters_smoke() -> None:
    pytest.importorskip("sksurv")
    features, duration, censored = _right_censored_synthetic()
    grid = np.array([120, 180, 240, 300], dtype=float)
    cox = ElasticNetCoxBaseline(alpha=0.01, l1_ratio=0.5).fit(
        features, duration, is_censored=censored
    )
    forest = RandomSurvivalForestBaseline(
        n_estimators=20,
        min_samples_split=6,
        min_samples_leaf=3,
        random_state=7,
    ).fit(features, duration, is_censored=censored)
    for model in (cox, forest):
        prediction = model.predict_survival(features[:6], grid)
        _assert_survival_matrix(prediction, 6, len(grid))
        assert model.fit_summary_.implementation == "scikit-survival"


def test_discrete_boosting_and_person_period_censoring_contract() -> None:
    features, duration, censored = _right_censored_synthetic()
    grid = np.array([120, 180, 240, 300], dtype=float)
    expansion = expand_person_period_rows(
        [[0.0], [1.0]],
        [180, 240],
        np.array([True, False]),
        grid,
    )
    first_cell = expansion.source_row_index == 0
    assert expansion.interval_index[first_cell].tolist() == [0, 1]
    assert expansion.target_event[first_cell].tolist() == [0, 0]
    model = GradientBoostedDiscreteSurvivalBaseline(
        grid,
        max_iter=30,
        max_leaf_nodes=7,
        min_samples_leaf=5,
        random_state=3,
    ).fit(
        features,
        duration,
        is_censored=censored,
        source_ids=np.where(np.arange(len(features)) < 50, "a", "b"),
    )
    prediction = model.predict_survival(features[:5], grid)
    _assert_survival_matrix(prediction, 5, len(grid))
    hazard = model.predict_hazard(features[:5])
    assert np.allclose(prediction, np.cumprod(1 - hazard, axis=1))


def test_person_period_expansion_repeats_cell_weight_for_likelihood_factors() -> None:
    expansion = expand_person_period_rows(
        [[0.0], [1.0]],
        [2.0, 3.0],
        np.asarray([True, False]),
        [1.0, 2.0, 3.0],
        cell_weights=[2.0, 3.0],
    )
    assert expansion.sample_weight[expansion.source_row_index == 0].tolist() == [
        2.0,
        2.0,
    ]
    assert expansion.sample_weight[expansion.source_row_index == 1].tolist() == [
        3.0,
        3.0,
        3.0,
    ]


def test_source_balancing_and_hazard_conversion() -> None:
    weights = source_balanced_cell_weights(["large", "large", "large", "small"])
    assert weights[:3].sum() == pytest.approx(weights[3])
    survival = np.array([[0.8, 0.6, 0.3]])
    hazard = survival_to_discrete_hazard(survival)
    assert hazard[0] == pytest.approx([0.2, 0.25, 0.5])


@pytest.mark.parametrize("source_ids", [["a", " a"], ["a", 1], ["a", ""]])
def test_source_family_weights_do_not_silently_normalize_or_collapse_ids(
    source_ids: list[object],
) -> None:
    with pytest.raises(ValueError, match="source_ids must be"):
        source_balanced_cell_weights(source_ids)
