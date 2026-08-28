"""Censoring-aware common-feature baselines for the LifeTwin Q1 V2 study.

The classes expose one prediction contract: a survival matrix evaluated on a
caller-supplied grid. Hyperparameter selection and source-family splitting stay
outside this module so an outer family can never be consumed accidentally.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass
import math
from typing import Sequence

import numpy as np
from scipy.optimize import minimize
from scipy.special import log_ndtr, ndtr

from lifetwin.models.probabilistic import LogNormalAFT


def _feature_matrix(values: Sequence[Sequence[float]] | np.ndarray) -> np.ndarray:
    matrix = np.asarray(values, dtype=float)
    if matrix.ndim != 2 or matrix.shape[0] == 0 or matrix.shape[1] == 0:
        raise ValueError("features must be a non-empty two-dimensional matrix")
    if not np.isfinite(matrix).all():
        raise ValueError("features must contain finite values")
    return matrix


def _duration_vector(
    values: Sequence[float] | np.ndarray, row_count: int
) -> np.ndarray:
    duration = np.asarray(values, dtype=float)
    if duration.ndim != 1 or len(duration) != row_count:
        raise ValueError("durations must be one-dimensional and match rows")
    if not np.isfinite(duration).all() or (duration <= 0).any():
        raise ValueError("durations must contain finite positive values")
    return duration


def _censor_vector(values: Sequence[bool] | np.ndarray, row_count: int) -> np.ndarray:
    censored = np.asarray(values)
    if censored.ndim != 1 or len(censored) != row_count:
        raise ValueError("is_censored must be one-dimensional and match rows")
    if censored.dtype != np.bool_:
        raise ValueError("is_censored must contain boolean values")
    return censored.astype(bool, copy=False)


def _time_grid(values: Sequence[float] | np.ndarray) -> np.ndarray:
    grid = np.asarray(values, dtype=float)
    if grid.ndim != 1 or len(grid) == 0:
        raise ValueError("times must be a non-empty one-dimensional vector")
    if not np.isfinite(grid).all() or (grid <= 0).any():
        raise ValueError("times must contain finite positive values")
    if not np.all(np.diff(grid) > 0):
        raise ValueError("times must be strictly increasing")
    return grid


def _validate_survival_matrix(
    survival: np.ndarray, *, row_count: int, time_count: int
) -> np.ndarray:
    result = np.asarray(survival, dtype=float)
    if result.shape != (row_count, time_count):
        raise RuntimeError(
            "survival implementation returned an unexpected matrix shape"
        )
    if not np.isfinite(result).all() or ((result < 0) | (result > 1)).any():
        raise RuntimeError("survival implementation returned invalid probabilities")
    if (np.diff(result, axis=1) > 1e-10).any():
        raise RuntimeError("survival probabilities increased over time")
    return np.minimum.accumulate(np.clip(result, 0.0, 1.0), axis=1)


def survival_to_discrete_hazard(
    survival_probabilities: Sequence[Sequence[float]] | np.ndarray,
    *,
    probability_clip_epsilon: float = 1e-12,
) -> np.ndarray:
    """Convert marginal survival on a grid into conditional interval hazards."""

    survival = np.asarray(survival_probabilities, dtype=float)
    if survival.ndim != 2 or survival.shape[0] == 0 or survival.shape[1] == 0:
        raise ValueError("survival_probabilities must be a non-empty matrix")
    if not np.isfinite(survival).all() or ((survival < 0) | (survival > 1)).any():
        raise ValueError("survival probabilities must be finite and lie in [0, 1]")
    if (np.diff(survival, axis=1) > 1e-10).any():
        raise ValueError("survival probabilities cannot increase over time")
    if not 0 < probability_clip_epsilon < 0.5:
        raise ValueError("probability_clip_epsilon must lie in (0, 0.5)")
    previous = np.column_stack((np.ones(len(survival)), survival[:, :-1]))
    ratio = np.divide(
        survival,
        previous,
        out=np.ones_like(survival),
        where=previous > probability_clip_epsilon,
    )
    hazard = 1.0 - ratio
    return np.clip(hazard, probability_clip_epsilon, 1.0 - probability_clip_epsilon)


@dataclass(frozen=True)
class SurvivalBaselineFitSummary:
    method: str
    row_count: int
    feature_count: int
    event_count: int
    censored_count: int
    implementation: str
    implementation_version: str
    details: dict[str, object]

    def to_dict(self) -> dict[str, object]:
        return asdict(self)


class PooledKaplanMeierBaseline:
    """Feature-free Kaplan--Meier baseline fitted on development rows only."""

    def fit(
        self,
        features: Sequence[Sequence[float]] | np.ndarray,
        durations: Sequence[float] | np.ndarray,
        *,
        is_censored: Sequence[bool] | np.ndarray,
    ) -> PooledKaplanMeierBaseline:
        matrix = _feature_matrix(features)
        time = _duration_vector(durations, len(matrix))
        censored = _censor_vector(is_censored, len(matrix))
        event = ~censored
        if int(event.sum()) < 2:
            raise ValueError("pooled Kaplan-Meier requires at least two events")
        unique_time = np.unique(time)
        survival = 1.0
        values: list[float] = []
        for current in unique_time:
            risk = int(np.sum(time >= current))
            event_count = int(np.sum((time == current) & event))
            if event_count:
                survival *= 1.0 - event_count / risk
            values.append(float(survival))
        self.event_times_ = unique_time
        self.survival_after_time_ = np.asarray(values, dtype=float)
        self.n_features_in_ = matrix.shape[1]
        self.fit_summary_ = SurvivalBaselineFitSummary(
            method="pooled_kaplan_meier",
            row_count=len(matrix),
            feature_count=matrix.shape[1],
            event_count=int(event.sum()),
            censored_count=int(censored.sum()),
            implementation="lifetwin",
            implementation_version="v2.0",
            details={"feature_free": True},
        )
        return self

    def predict_survival(
        self,
        features: Sequence[Sequence[float]] | np.ndarray,
        times: Sequence[float] | np.ndarray,
    ) -> np.ndarray:
        if not hasattr(self, "fit_summary_"):
            raise RuntimeError("pooled Kaplan-Meier must be fitted before prediction")
        matrix = _feature_matrix(features)
        if matrix.shape[1] != self.n_features_in_:
            raise ValueError("feature count differs from fit")
        grid = _time_grid(times)
        indices = np.searchsorted(self.event_times_, grid, side="right") - 1
        curve = np.ones(len(grid), dtype=float)
        available = indices >= 0
        curve[available] = self.survival_after_time_[indices[available]]
        result = np.tile(curve, (len(matrix), 1))
        return _validate_survival_matrix(
            result, row_count=len(matrix), time_count=len(grid)
        )


class WeibullAFTBaseline:
    """Parametric Weibull AFT with right-censored likelihood and L2 shrinkage."""

    def __init__(
        self,
        *,
        l2_penalty: float = 1e-4,
        max_iterations: int = 5000,
        minimum_shape: float = 0.05,
        maximum_shape: float = 20.0,
    ) -> None:
        if not math.isfinite(l2_penalty) or l2_penalty < 0:
            raise ValueError("l2_penalty must be finite and non-negative")
        if max_iterations < 1:
            raise ValueError("max_iterations must be positive")
        if not 0 < minimum_shape < maximum_shape:
            raise ValueError("expected 0 < minimum_shape < maximum_shape")
        self.l2_penalty = float(l2_penalty)
        self.max_iterations = int(max_iterations)
        self.minimum_shape = float(minimum_shape)
        self.maximum_shape = float(maximum_shape)

    def fit(
        self,
        features: Sequence[Sequence[float]] | np.ndarray,
        durations: Sequence[float] | np.ndarray,
        *,
        is_censored: Sequence[bool] | np.ndarray,
    ) -> WeibullAFTBaseline:
        matrix = _feature_matrix(features)
        time = _duration_vector(durations, len(matrix))
        censored = _censor_vector(is_censored, len(matrix))
        observed = ~censored
        if int(observed.sum()) < 2:
            raise ValueError("Weibull AFT requires at least two observed events")
        mean = matrix.mean(axis=0)
        scale = matrix.std(axis=0, ddof=0)
        scale = np.where(scale > 1e-12, scale, 1.0)
        design = np.column_stack((np.ones(len(matrix)), (matrix - mean) / scale))
        log_time = np.log(time)
        initial_beta, *_ = np.linalg.lstsq(
            design[observed], log_time[observed], rcond=None
        )
        initial = np.concatenate((initial_beta, [np.array(0.0)]))

        def objective_gradient(parameters: np.ndarray) -> tuple[float, np.ndarray]:
            beta = parameters[:-1]
            log_shape = float(parameters[-1])
            shape = math.exp(log_shape)
            location = design @ beta
            log_ratio = log_time - location
            exponent = shape * log_ratio
            if np.any(exponent > 700):
                return 1e100, np.zeros_like(parameters)
            cumulative_hazard = np.exp(exponent)
            row_loss = cumulative_hazard.copy()
            row_loss[observed] += (
                -log_shape - shape * log_ratio[observed] + log_time[observed]
            )
            location_gradient = -shape * cumulative_hazard
            location_gradient[observed] += shape
            shape_gradient = shape * log_ratio * cumulative_hazard
            shape_gradient[observed] += -1.0 - shape * log_ratio[observed]
            penalty = 0.5 * self.l2_penalty * float(np.dot(beta[1:], beta[1:]))
            beta_gradient = design.T @ location_gradient
            beta_gradient[1:] += self.l2_penalty * beta[1:]
            objective = float(row_loss.sum() + penalty)
            gradient = np.concatenate((beta_gradient, [shape_gradient.sum()]))
            if not math.isfinite(objective) or not np.isfinite(gradient).all():
                return 1e100, np.zeros_like(parameters)
            return objective, gradient

        result = minimize(
            objective_gradient,
            initial,
            method="L-BFGS-B",
            jac=True,
            bounds=[(None, None)] * design.shape[1]
            + [(math.log(self.minimum_shape), math.log(self.maximum_shape))],
            options={
                "maxiter": self.max_iterations,
                "maxls": 100,
                "ftol": 1e-12,
                "gtol": 1e-8,
            },
        )
        if not result.success or not np.isfinite(result.x).all():
            raise RuntimeError(f"Weibull AFT optimization failed: {result.message}")
        scaled_beta = result.x[:-1]
        self.n_features_in_ = matrix.shape[1]
        self.coef_ = scaled_beta[1:] / scale
        self.intercept_ = float(scaled_beta[0] - np.dot(mean / scale, scaled_beta[1:]))
        self.shape_ = float(math.exp(result.x[-1]))
        self.fit_summary_ = SurvivalBaselineFitSummary(
            method="weibull_aft",
            row_count=len(matrix),
            feature_count=matrix.shape[1],
            event_count=int(observed.sum()),
            censored_count=int(censored.sum()),
            implementation="lifetwin_scipy_mle",
            implementation_version="v2.0",
            details={
                "l2_penalty": self.l2_penalty,
                "shape": self.shape_,
                "iterations": int(result.nit),
                "objective": float(result.fun),
            },
        )
        return self

    def predict_log_scale(
        self, features: Sequence[Sequence[float]] | np.ndarray
    ) -> np.ndarray:
        if not hasattr(self, "fit_summary_"):
            raise RuntimeError("Weibull AFT must be fitted before prediction")
        matrix = _feature_matrix(features)
        if matrix.shape[1] != self.n_features_in_:
            raise ValueError("feature count differs from fit")
        return self.intercept_ + matrix @ self.coef_

    def predict_survival(
        self,
        features: Sequence[Sequence[float]] | np.ndarray,
        times: Sequence[float] | np.ndarray,
    ) -> np.ndarray:
        location = self.predict_log_scale(features)
        grid = _time_grid(times)
        exponent = self.shape_ * (np.log(grid)[None, :] - location[:, None])
        cumulative_hazard = np.exp(np.clip(exponent, -745, 700))
        survival = np.exp(-cumulative_hazard)
        return _validate_survival_matrix(
            survival, row_count=len(location), time_count=len(grid)
        )


class LogNormalAFTBaseline:
    """Common survival-matrix adapter for the existing audited log-normal AFT."""

    def __init__(self, *, l2_penalty: float = 1e-4) -> None:
        self.l2_penalty = float(l2_penalty)

    def fit(
        self,
        features: Sequence[Sequence[float]] | np.ndarray,
        durations: Sequence[float] | np.ndarray,
        *,
        is_censored: Sequence[bool] | np.ndarray,
    ) -> LogNormalAFTBaseline:
        matrix = _feature_matrix(features)
        time = _duration_vector(durations, len(matrix))
        censored = _censor_vector(is_censored, len(matrix))
        self.model_ = LogNormalAFT(l2_penalty=self.l2_penalty).fit(
            matrix, time, is_censored=censored
        )
        self.n_features_in_ = matrix.shape[1]
        self.fit_summary_ = SurvivalBaselineFitSummary(
            method="log_normal_aft",
            row_count=len(matrix),
            feature_count=matrix.shape[1],
            event_count=int((~censored).sum()),
            censored_count=int(censored.sum()),
            implementation="lifetwin_scipy_mle",
            implementation_version="v1_existing_v2_adapter",
            details={
                "l2_penalty": self.l2_penalty,
                "sigma": self.model_.sigma_,
                "iterations": self.model_.fit_summary_.iterations,
            },
        )
        return self

    def predict_survival(
        self,
        features: Sequence[Sequence[float]] | np.ndarray,
        times: Sequence[float] | np.ndarray,
    ) -> np.ndarray:
        if not hasattr(self, "model_"):
            raise RuntimeError("log-normal AFT must be fitted before prediction")
        matrix = _feature_matrix(features)
        if matrix.shape[1] != self.n_features_in_:
            raise ValueError("feature count differs from fit")
        grid = _time_grid(times)
        survival = np.column_stack(
            [self.model_.survival_probability(matrix, float(time)) for time in grid]
        )
        return _validate_survival_matrix(
            survival, row_count=len(matrix), time_count=len(grid)
        )


def _interval_training_inputs(
    features: Sequence[Sequence[float]] | np.ndarray,
    left_bound_coordinate: Sequence[float] | np.ndarray,
    right_bound_coordinate: Sequence[float | None] | np.ndarray,
    censor_type: Sequence[str] | np.ndarray,
    entry_bound_coordinate: Sequence[float] | np.ndarray | None = None,
) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    matrix = _feature_matrix(features)
    left = np.asarray(left_bound_coordinate, dtype=float)
    if left.shape != (len(matrix),):
        raise ValueError("left_bound_coordinate must match rows")
    if not np.isfinite(left).all() or np.any(left < 0.0):
        raise ValueError(
            "left_bound_coordinate must contain finite non-negative values"
        )
    right = np.asarray(
        [np.nan if value is None else float(value) for value in right_bound_coordinate],
        dtype=float,
    )
    if right.shape != (len(matrix),):
        raise ValueError("right_bound_coordinate must match rows")
    types = np.asarray([str(value) for value in censor_type], dtype=object)
    if types.shape != (len(matrix),):
        raise ValueError("censor_type must match rows")
    unexpected = sorted(set(types) - {"interval", "right"})
    if unexpected:
        raise ValueError(f"unexpected censor_type values: {unexpected}")
    interval = types == "interval"
    if np.any(~np.isfinite(right[interval])) or np.any(
        right[interval] <= left[interval]
    ):
        raise ValueError(
            "interval events require finite right bounds above left bounds"
        )
    if np.any(np.isfinite(right[~interval])):
        raise ValueError("right-censored rows cannot have right bounds")
    if np.any(left[~interval] <= 0.0):
        raise ValueError(
            "right-censored rows require a positive observed follow-up bound"
        )
    if int(interval.sum()) < 2:
        raise ValueError("interval AFT requires at least two interval events")
    if entry_bound_coordinate is None:
        entry = np.zeros(len(matrix), dtype=float)
    else:
        entry = np.asarray(entry_bound_coordinate, dtype=float)
        if entry.shape != (len(matrix),):
            raise ValueError("entry_bound_coordinate must match rows")
        if not np.isfinite(entry).all() or np.any(entry < 0.0):
            raise ValueError(
                "entry_bound_coordinate must contain finite non-negative values"
            )
    if np.any(entry > left):
        raise ValueError("entry_bound_coordinate must satisfy 0 <= entry <= L/C")
    return matrix, left, right, interval, entry


def _interval_training_weights(
    row_count: int,
    *,
    sample_weight: Sequence[float] | np.ndarray | None,
    source_ids: Sequence[object] | np.ndarray | None,
) -> tuple[np.ndarray, str]:
    """Return strictly positive weights normalized to one mean per row.

    ``source_ids`` is the preferred public contract for the source-balanced
    primary sensitivity.  Explicit weights are supported for deterministic
    numerical fixtures, but callers cannot provide both mechanisms.
    """

    if sample_weight is not None and source_ids is not None:
        raise ValueError("provide either sample_weight or source_ids, not both")
    if source_ids is not None:
        weights = source_balanced_cell_weights(source_ids)
        mode = "source_family_balanced"
    elif sample_weight is not None:
        weights = np.asarray(sample_weight, dtype=float)
        mode = "caller_supplied"
    else:
        weights = np.ones(row_count, dtype=float)
        mode = "uniform_cells"
    if weights.shape != (row_count,):
        raise ValueError("interval training weights must match feature rows")
    if not np.isfinite(weights).all() or np.any(weights <= 0.0):
        raise ValueError(
            "interval training weights must be finite and strictly positive"
        )
    return weights * (row_count / float(weights.sum())), mode


def _weighted_location_scale(
    matrix: np.ndarray,
    weights: np.ndarray,
) -> tuple[np.ndarray, np.ndarray]:
    mean = np.average(matrix, axis=0, weights=weights)
    variance = np.average((matrix - mean) ** 2, axis=0, weights=weights)
    scale = np.sqrt(np.maximum(variance, 0.0))
    return mean, np.where(scale > 1e-12, scale, 1.0)


def _deterministic_scale_multistarts(
    initial: np.ndarray,
    *,
    count: int,
    lower_log_scale: float,
    upper_log_scale: float,
) -> tuple[np.ndarray, ...]:
    if isinstance(count, bool) or not isinstance(count, int) or count < 1:
        raise ValueError("n_starts must be a positive integer")
    if count == 1:
        return (initial.copy(),)
    offsets = np.linspace(-0.75, 0.75, count)
    starts: list[np.ndarray] = []
    for offset in offsets:
        candidate = initial.copy()
        candidate[-1] = float(
            np.clip(initial[-1] + offset, lower_log_scale, upper_log_scale)
        )
        starts.append(candidate)
    return tuple(starts)


def _log_nonnegative_time(values: np.ndarray) -> np.ndarray:
    """Return log(time), with an exact zero mapped to negative infinity.

    For a remaining-life interval whose left edge is the landmark, ``L=0`` is
    valid and every supported survival distribution has ``S(0)=1``.  Building
    the vector explicitly avoids a runtime warning from ``log(0)`` while
    retaining that exact likelihood limit.
    """

    result = np.full(len(values), -np.inf, dtype=float)
    positive = values > 0.0
    result[positive] = np.log(values[positive])
    return result


def _optimizer_gradient_infinity_norm(result: object) -> float | None:
    """Read SciPy's reported final gradient as a numerical diagnostic only."""

    gradient = np.asarray(getattr(result, "jac", np.asarray([])), dtype=float)
    if gradient.size == 0 or not np.isfinite(gradient).all():
        return None
    return float(np.max(np.abs(gradient)))


def _bounded_parameter_diagnostic(
    value: float,
    *,
    lower: float,
    upper: float,
) -> tuple[bool, str]:
    """Describe whether an optimized scalar finished at a frozen bound."""

    tolerance = 1e-7 * max(1.0, abs(lower), abs(upper))
    if abs(value - lower) <= tolerance:
        return True, "lower"
    if abs(value - upper) <= tolerance:
        return True, "upper"
    return False, "none"


def _log_probability_difference(
    log_larger_probability: np.ndarray,
    log_smaller_probability: np.ndarray,
) -> np.ndarray:
    difference = log_smaller_probability - log_larger_probability
    if np.any(difference > 1e-10):
        raise FloatingPointError("survival probability increased across interval")
    ratio = np.exp(np.minimum(difference, 0.0))
    ratio = np.minimum(ratio, 1.0 - 1e-15)
    return log_larger_probability + np.log1p(-ratio)


class IntervalWeibullAFTBaseline(WeibullAFTBaseline):
    """Weibull AFT fitted directly with interval/right-censored likelihood."""

    def __init__(
        self,
        *,
        l2_penalty: float = 1e-4,
        max_iterations: int = 5000,
        minimum_shape: float = 0.05,
        maximum_shape: float = 20.0,
        n_starts: int = 3,
    ) -> None:
        super().__init__(
            l2_penalty=l2_penalty,
            max_iterations=max_iterations,
            minimum_shape=minimum_shape,
            maximum_shape=maximum_shape,
        )
        if isinstance(n_starts, bool) or not isinstance(n_starts, int) or n_starts < 1:
            raise ValueError("n_starts must be a positive integer")
        self.n_starts = n_starts

    def fit(
        self,
        features: Sequence[Sequence[float]] | np.ndarray,
        left_bound_coordinate: Sequence[float] | np.ndarray,
        *,
        right_bound_coordinate: Sequence[float | None] | np.ndarray,
        censor_type: Sequence[str] | np.ndarray,
        entry_bound_coordinate: Sequence[float] | np.ndarray | None = None,
        sample_weight: Sequence[float] | np.ndarray | None = None,
        source_ids: Sequence[object] | np.ndarray | None = None,
    ) -> IntervalWeibullAFTBaseline:
        matrix, left, right, interval, entry = _interval_training_inputs(
            features,
            left_bound_coordinate,
            right_bound_coordinate,
            censor_type,
            entry_bound_coordinate,
        )
        weights, weight_mode = _interval_training_weights(
            len(matrix),
            sample_weight=sample_weight,
            source_ids=source_ids,
        )
        mean, scale = _weighted_location_scale(matrix, weights)
        design = np.column_stack((np.ones(len(matrix)), (matrix - mean) / scale))
        representative_time = np.where(interval, (left + right) / 2.0, left)
        event_sqrt_weight = np.sqrt(weights[interval])
        initial_beta, *_ = np.linalg.lstsq(
            design[interval] * event_sqrt_weight[:, None],
            np.log(representative_time[interval]) * event_sqrt_weight,
            rcond=None,
        )
        initial = np.concatenate((initial_beta, [0.0]))
        log_left = _log_nonnegative_time(left)
        log_entry = _log_nonnegative_time(entry)
        log_right = np.zeros(len(left), dtype=float)
        log_right[interval] = np.log(right[interval])

        def objective(parameters: np.ndarray) -> float:
            beta = parameters[:-1]
            shape = math.exp(float(parameters[-1]))
            location = design @ beta
            exponent_left = shape * (log_left - location)
            exponent_entry = shape * (log_entry - location)
            if np.any(exponent_left > 700) or np.any(exponent_entry > 700):
                return 1e100
            cumulative_left = np.exp(exponent_left)
            log_survival_entry = -np.exp(exponent_entry)
            log_likelihood = -cumulative_left - log_survival_entry
            if interval.any():
                exponent_right = shape * (log_right[interval] - location[interval])
                if np.any(exponent_right > 700):
                    return 1e100
                log_survival_right = -np.exp(exponent_right)
                try:
                    log_likelihood[interval] = (
                        _log_probability_difference(
                            -cumulative_left[interval], log_survival_right
                        )
                        - log_survival_entry[interval]
                    )
                except FloatingPointError:
                    return 1e100
            penalty = 0.5 * self.l2_penalty * float(np.dot(beta[1:], beta[1:]))
            value = float(-np.dot(weights, log_likelihood) + penalty)
            return value if math.isfinite(value) else 1e100

        lower_log_shape = math.log(self.minimum_shape)
        upper_log_shape = math.log(self.maximum_shape)
        attempts = [
            minimize(
                objective,
                start,
                method="L-BFGS-B",
                bounds=[(None, None)] * design.shape[1]
                + [(lower_log_shape, upper_log_shape)],
                options={
                    "maxiter": self.max_iterations,
                    "maxls": 100,
                    "ftol": 1e-12,
                },
            )
            for start in _deterministic_scale_multistarts(
                initial,
                count=self.n_starts,
                lower_log_scale=lower_log_shape,
                upper_log_scale=upper_log_shape,
            )
        ]
        successful = [
            (index, attempt)
            for index, attempt in enumerate(attempts)
            if attempt.success
            and np.isfinite(attempt.x).all()
            and math.isfinite(float(attempt.fun))
        ]
        if not successful:
            raise RuntimeError(
                "interval Weibull AFT optimization failed for every deterministic "
                f"start: {[str(attempt.message) for attempt in attempts]}"
            )
        selected_start_index, result = min(
            successful,
            key=lambda item: (float(item[1].fun), item[0]),
        )
        scaled_beta = result.x[:-1]
        self.n_features_in_ = matrix.shape[1]
        self.coef_ = scaled_beta[1:] / scale
        self.intercept_ = float(scaled_beta[0] - np.dot(mean / scale, scaled_beta[1:]))
        self.shape_ = float(math.exp(result.x[-1]))
        shape_at_boundary, shape_boundary = _bounded_parameter_diagnostic(
            float(result.x[-1]),
            lower=lower_log_shape,
            upper=upper_log_shape,
        )
        self.fit_summary_ = SurvivalBaselineFitSummary(
            method="interval_weibull_aft",
            row_count=len(matrix),
            feature_count=matrix.shape[1],
            event_count=int(interval.sum()),
            censored_count=int((~interval).sum()),
            implementation="lifetwin_scipy_interval_mle",
            implementation_version="v2.2_delayed_entry",
            details={
                "l2_penalty": self.l2_penalty,
                "shape": self.shape_,
                "iterations": int(result.nit),
                "objective": float(result.fun),
                "optimizer_gradient_infinity_norm": (
                    _optimizer_gradient_infinity_norm(result)
                ),
                "shape_at_optimizer_boundary": shape_at_boundary,
                "shape_optimizer_boundary": shape_boundary,
                "optimizer_diagnostics_are_not_identifiability_proof": True,
                "deterministic_start_count": self.n_starts,
                "successful_start_count": len(successful),
                "selected_start_index": selected_start_index,
                "start_objectives": [
                    float(attempt.fun) if math.isfinite(float(attempt.fun)) else None
                    for attempt in attempts
                ],
                "start_success": [bool(attempt.success) for attempt in attempts],
                "start_messages": [str(attempt.message) for attempt in attempts],
                "training_probability_floor": 1e-15,
                "training_weight_mode": weight_mode,
                "training_weight_sum": float(weights.sum()),
                "training_weight_minimum": float(weights.min()),
                "training_weight_maximum": float(weights.max()),
                "training_weight_effective_sample_size": float(
                    weights.sum() ** 2 / np.dot(weights, weights)
                ),
                "delayed_entry_count": int(np.sum(entry > 0.0)),
                "maximum_entry_coordinate": float(np.max(entry)),
                "entry_conditioning": "subtract_log_survival_at_entry",
            },
        )
        return self


class PooledIntervalWeibullBaseline:
    """Feature-free pooled Weibull model fitted with interval likelihood.

    The public feature matrix is accepted only to preserve the shared baseline
    interface and to bind row count and prediction-time dimensionality.  Its
    values never enter fitting or prediction.  This is an intercept-only
    parametric Weibull baseline; it is deliberately not described as Turnbull
    or as a non-parametric interval-censoring estimator.
    """

    def __init__(
        self,
        *,
        max_iterations: int = 5000,
        minimum_shape: float = 0.05,
        maximum_shape: float = 20.0,
        n_starts: int = 3,
    ) -> None:
        self.max_iterations = max_iterations
        self.minimum_shape = minimum_shape
        self.maximum_shape = maximum_shape
        self.n_starts = n_starts

    def fit(
        self,
        features: Sequence[Sequence[float]] | np.ndarray,
        left_bound_coordinate: Sequence[float] | np.ndarray,
        *,
        right_bound_coordinate: Sequence[float | None] | np.ndarray,
        censor_type: Sequence[str] | np.ndarray,
        entry_bound_coordinate: Sequence[float] | np.ndarray | None = None,
        sample_weight: Sequence[float] | np.ndarray | None = None,
        source_ids: Sequence[object] | np.ndarray | None = None,
    ) -> PooledIntervalWeibullBaseline:
        matrix = _feature_matrix(features)
        constant_features = np.zeros((len(matrix), 1), dtype=float)
        delegate = IntervalWeibullAFTBaseline(
            l2_penalty=0.0,
            max_iterations=self.max_iterations,
            minimum_shape=self.minimum_shape,
            maximum_shape=self.maximum_shape,
            n_starts=self.n_starts,
        ).fit(
            constant_features,
            left_bound_coordinate,
            right_bound_coordinate=right_bound_coordinate,
            censor_type=censor_type,
            entry_bound_coordinate=entry_bound_coordinate,
            sample_weight=sample_weight,
            source_ids=source_ids,
        )
        delegate_summary = delegate.fit_summary_
        self.model_ = delegate
        self.n_input_features_ = matrix.shape[1]
        self.fit_summary_ = SurvivalBaselineFitSummary(
            method="pooled_interval_weibull",
            row_count=len(matrix),
            feature_count=0,
            event_count=delegate_summary.event_count,
            censored_count=delegate_summary.censored_count,
            implementation="lifetwin_scipy_interval_mle",
            implementation_version="v2.1_feature_free_pooled_adapter",
            details={
                "feature_free": True,
                "accepted_input_feature_count": self.n_input_features_,
                "interval_likelihood": {
                    "interval_event": "(S(left)-S(right))/S(entry)",
                    "right_censor": "S(censor)/S(entry)",
                },
                "parametric_family": "weibull",
                "nonparametric_turnbull": False,
                "delegate_method": delegate_summary.method,
                "delegate_diagnostics": dict(delegate_summary.details),
            },
        )
        return self

    def predict_survival(
        self,
        features: Sequence[Sequence[float]] | np.ndarray,
        times: Sequence[float] | np.ndarray,
    ) -> np.ndarray:
        if not hasattr(self, "model_"):
            raise RuntimeError(
                "pooled interval Weibull must be fitted before prediction"
            )
        matrix = _feature_matrix(features)
        if matrix.shape[1] != self.n_input_features_:
            raise ValueError("feature count differs from fit")
        constant_features = np.zeros((len(matrix), 1), dtype=float)
        return self.model_.predict_survival(constant_features, times)


class IntervalLogNormalAFTBaseline:
    """Log-normal AFT fitted directly with interval/right-censored likelihood."""

    def __init__(
        self,
        *,
        l2_penalty: float = 1e-4,
        max_iterations: int = 5000,
        minimum_sigma: float = 1e-3,
        maximum_sigma: float = 10.0,
        n_starts: int = 3,
    ) -> None:
        if not math.isfinite(l2_penalty) or l2_penalty < 0:
            raise ValueError("l2_penalty must be finite and non-negative")
        if isinstance(max_iterations, bool) or not isinstance(max_iterations, int):
            raise ValueError("max_iterations must be a positive integer")
        if max_iterations < 1:
            raise ValueError("max_iterations must be a positive integer")
        if not 0 < minimum_sigma < maximum_sigma:
            raise ValueError("expected 0 < minimum_sigma < maximum_sigma")
        self.l2_penalty = float(l2_penalty)
        self.max_iterations = max_iterations
        self.minimum_sigma = float(minimum_sigma)
        self.maximum_sigma = float(maximum_sigma)
        if isinstance(n_starts, bool) or not isinstance(n_starts, int) or n_starts < 1:
            raise ValueError("n_starts must be a positive integer")
        self.n_starts = n_starts

    def fit(
        self,
        features: Sequence[Sequence[float]] | np.ndarray,
        left_bound_coordinate: Sequence[float] | np.ndarray,
        *,
        right_bound_coordinate: Sequence[float | None] | np.ndarray,
        censor_type: Sequence[str] | np.ndarray,
        entry_bound_coordinate: Sequence[float] | np.ndarray | None = None,
        sample_weight: Sequence[float] | np.ndarray | None = None,
        source_ids: Sequence[object] | np.ndarray | None = None,
    ) -> IntervalLogNormalAFTBaseline:
        matrix, left, right, interval, entry = _interval_training_inputs(
            features,
            left_bound_coordinate,
            right_bound_coordinate,
            censor_type,
            entry_bound_coordinate,
        )
        weights, weight_mode = _interval_training_weights(
            len(matrix),
            sample_weight=sample_weight,
            source_ids=source_ids,
        )
        mean, scale = _weighted_location_scale(matrix, weights)
        design = np.column_stack((np.ones(len(matrix)), (matrix - mean) / scale))
        representative_time = np.where(interval, (left + right) / 2.0, left)
        log_representative = np.log(representative_time)
        event_sqrt_weight = np.sqrt(weights[interval])
        initial_beta, *_ = np.linalg.lstsq(
            design[interval] * event_sqrt_weight[:, None],
            log_representative[interval] * event_sqrt_weight,
            rcond=None,
        )
        residual = log_representative[interval] - design[interval] @ initial_beta
        initial_sigma = float(
            np.sqrt(
                np.average(
                    residual**2,
                    weights=weights[interval],
                )
            )
        )
        if not math.isfinite(initial_sigma) or initial_sigma < 0.05:
            initial_sigma = 0.25
        initial_sigma = float(
            np.clip(initial_sigma, self.minimum_sigma, self.maximum_sigma)
        )
        initial = np.concatenate((initial_beta, [math.log(initial_sigma)]))
        log_left = _log_nonnegative_time(left)
        log_entry = _log_nonnegative_time(entry)
        log_right = np.zeros(len(left), dtype=float)
        log_right[interval] = np.log(right[interval])

        def objective(parameters: np.ndarray) -> float:
            beta = parameters[:-1]
            sigma = math.exp(float(parameters[-1]))
            location = design @ beta
            z_left = (log_left - location) / sigma
            z_entry = (log_entry - location) / sigma
            log_survival_left = log_ndtr(-z_left)
            log_survival_entry = log_ndtr(-z_entry)
            log_likelihood = log_survival_left - log_survival_entry
            if interval.any():
                z_right = (log_right[interval] - location[interval]) / sigma
                log_survival_right = log_ndtr(-z_right)
                try:
                    log_likelihood[interval] = (
                        _log_probability_difference(
                            log_survival_left[interval], log_survival_right
                        )
                        - log_survival_entry[interval]
                    )
                except FloatingPointError:
                    return 1e100
            penalty = 0.5 * self.l2_penalty * float(np.dot(beta[1:], beta[1:]))
            value = float(-np.dot(weights, log_likelihood) + penalty)
            return value if math.isfinite(value) else 1e100

        lower_log_sigma = math.log(self.minimum_sigma)
        upper_log_sigma = math.log(self.maximum_sigma)
        attempts = [
            minimize(
                objective,
                start,
                method="L-BFGS-B",
                bounds=[(None, None)] * design.shape[1]
                + [(lower_log_sigma, upper_log_sigma)],
                options={
                    "maxiter": self.max_iterations,
                    "maxls": 100,
                    "ftol": 1e-12,
                },
            )
            for start in _deterministic_scale_multistarts(
                initial,
                count=self.n_starts,
                lower_log_scale=lower_log_sigma,
                upper_log_scale=upper_log_sigma,
            )
        ]
        successful = [
            (index, attempt)
            for index, attempt in enumerate(attempts)
            if attempt.success
            and np.isfinite(attempt.x).all()
            and math.isfinite(float(attempt.fun))
        ]
        if not successful:
            raise RuntimeError(
                "interval log-normal AFT optimization failed for every deterministic "
                f"start: {[str(attempt.message) for attempt in attempts]}"
            )
        selected_start_index, result = min(
            successful,
            key=lambda item: (float(item[1].fun), item[0]),
        )
        scaled_beta = result.x[:-1]
        self.n_features_in_ = matrix.shape[1]
        self.coef_ = scaled_beta[1:] / scale
        self.intercept_ = float(scaled_beta[0] - np.dot(mean / scale, scaled_beta[1:]))
        self.sigma_ = float(math.exp(result.x[-1]))
        sigma_at_boundary, sigma_boundary = _bounded_parameter_diagnostic(
            float(result.x[-1]),
            lower=lower_log_sigma,
            upper=upper_log_sigma,
        )
        self.fit_summary_ = SurvivalBaselineFitSummary(
            method="interval_log_normal_aft",
            row_count=len(matrix),
            feature_count=matrix.shape[1],
            event_count=int(interval.sum()),
            censored_count=int((~interval).sum()),
            implementation="lifetwin_scipy_interval_mle",
            implementation_version="v2.2_delayed_entry",
            details={
                "l2_penalty": self.l2_penalty,
                "sigma": self.sigma_,
                "iterations": int(result.nit),
                "objective": float(result.fun),
                "optimizer_gradient_infinity_norm": (
                    _optimizer_gradient_infinity_norm(result)
                ),
                "sigma_at_optimizer_boundary": sigma_at_boundary,
                "sigma_optimizer_boundary": sigma_boundary,
                "optimizer_diagnostics_are_not_identifiability_proof": True,
                "deterministic_start_count": self.n_starts,
                "successful_start_count": len(successful),
                "selected_start_index": selected_start_index,
                "start_objectives": [
                    float(attempt.fun) if math.isfinite(float(attempt.fun)) else None
                    for attempt in attempts
                ],
                "start_success": [bool(attempt.success) for attempt in attempts],
                "start_messages": [str(attempt.message) for attempt in attempts],
                "training_probability_floor": 1e-15,
                "training_weight_mode": weight_mode,
                "training_weight_sum": float(weights.sum()),
                "training_weight_minimum": float(weights.min()),
                "training_weight_maximum": float(weights.max()),
                "training_weight_effective_sample_size": float(
                    weights.sum() ** 2 / np.dot(weights, weights)
                ),
                "delayed_entry_count": int(np.sum(entry > 0.0)),
                "maximum_entry_coordinate": float(np.max(entry)),
                "entry_conditioning": "subtract_log_survival_at_entry",
            },
        )
        return self

    def predict_survival(
        self,
        features: Sequence[Sequence[float]] | np.ndarray,
        times: Sequence[float] | np.ndarray,
    ) -> np.ndarray:
        if not hasattr(self, "fit_summary_"):
            raise RuntimeError(
                "interval log-normal AFT must be fitted before prediction"
            )
        matrix = _feature_matrix(features)
        if matrix.shape[1] != self.n_features_in_:
            raise ValueError("feature count differs from fit")
        grid = _time_grid(times)
        location = self.intercept_ + matrix @ self.coef_
        z_score = (np.log(grid)[None, :] - location[:, None]) / self.sigma_
        survival = ndtr(-z_score)
        return _validate_survival_matrix(
            survival, row_count=len(matrix), time_count=len(grid)
        )


def _structured_survival_target(time: np.ndarray, censored: np.ndarray) -> np.ndarray:
    try:
        from sksurv.util import Surv
    except ImportError as exc:  # pragma: no cover - environment-specific path
        raise RuntimeError(
            "scikit-survival 0.28.x is required for this baseline"
        ) from exc
    return Surv.from_arrays(event=~censored, time=time)


def _step_survival_on_grid(
    survival_at_training_times: np.ndarray,
    training_times: np.ndarray,
    requested_times: np.ndarray,
) -> np.ndarray:
    """Evaluate right-continuous survival steps, extending the last value."""

    indices = np.searchsorted(training_times, requested_times, side="right") - 1
    result = np.ones((len(survival_at_training_times), len(requested_times)))
    available = indices >= 0
    result[:, available] = survival_at_training_times[:, indices[available]]
    return result


class ElasticNetCoxBaseline:
    """Official scikit-survival Coxnet adapter with a fixed alpha."""

    def __init__(
        self,
        *,
        alpha: float,
        l1_ratio: float = 0.5,
        max_iterations: int = 100000,
    ) -> None:
        if not math.isfinite(alpha) or alpha <= 0:
            raise ValueError("alpha must be finite and positive")
        if not 0 < l1_ratio <= 1:
            raise ValueError("l1_ratio must lie in (0, 1]")
        if max_iterations < 1:
            raise ValueError("max_iterations must be positive")
        self.alpha = float(alpha)
        self.l1_ratio = float(l1_ratio)
        self.max_iterations = int(max_iterations)

    def fit(
        self,
        features: Sequence[Sequence[float]] | np.ndarray,
        durations: Sequence[float] | np.ndarray,
        *,
        is_censored: Sequence[bool] | np.ndarray,
    ) -> ElasticNetCoxBaseline:
        try:
            import sksurv
            from sksurv.linear_model import CoxnetSurvivalAnalysis
        except ImportError as exc:  # pragma: no cover - environment-specific path
            raise RuntimeError(
                "scikit-survival 0.28.x is required for elastic-net Cox"
            ) from exc
        matrix = _feature_matrix(features)
        time = _duration_vector(durations, len(matrix))
        censored = _censor_vector(is_censored, len(matrix))
        if int((~censored).sum()) < 2:
            raise ValueError("elastic-net Cox requires at least two events")
        self.feature_mean_ = matrix.mean(axis=0)
        self.feature_scale_ = matrix.std(axis=0, ddof=0)
        self.feature_scale_ = np.where(
            self.feature_scale_ > 1e-12, self.feature_scale_, 1.0
        )
        standardized = (matrix - self.feature_mean_) / self.feature_scale_
        self.model_ = CoxnetSurvivalAnalysis(
            alphas=[self.alpha],
            l1_ratio=self.l1_ratio,
            normalize=False,
            max_iter=self.max_iterations,
            fit_baseline_model=True,
        ).fit(standardized, _structured_survival_target(time, censored))
        self.n_features_in_ = matrix.shape[1]
        self.fit_summary_ = SurvivalBaselineFitSummary(
            method="elastic_net_cox",
            row_count=len(matrix),
            feature_count=matrix.shape[1],
            event_count=int((~censored).sum()),
            censored_count=int(censored.sum()),
            implementation="scikit-survival",
            implementation_version=str(sksurv.__version__),
            details={
                "alpha": self.alpha,
                "l1_ratio": self.l1_ratio,
                "fit_baseline_model": True,
            },
        )
        return self

    def predict_survival(
        self,
        features: Sequence[Sequence[float]] | np.ndarray,
        times: Sequence[float] | np.ndarray,
    ) -> np.ndarray:
        if not hasattr(self, "model_"):
            raise RuntimeError("elastic-net Cox must be fitted before prediction")
        matrix = _feature_matrix(features)
        if matrix.shape[1] != self.n_features_in_:
            raise ValueError("feature count differs from fit")
        grid = _time_grid(times)
        standardized = (matrix - self.feature_mean_) / self.feature_scale_
        at_training_times = self.model_.predict_survival_function(
            standardized, alpha=self.alpha, return_array=True
        )
        survival = _step_survival_on_grid(
            at_training_times, np.asarray(self.model_.unique_times_), grid
        )
        return _validate_survival_matrix(
            survival, row_count=len(matrix), time_count=len(grid)
        )


class RandomSurvivalForestBaseline:
    """Official scikit-survival random survival forest adapter."""

    def __init__(
        self,
        *,
        n_estimators: int = 500,
        min_samples_split: int = 10,
        min_samples_leaf: int = 5,
        max_features: str | int | float | None = "sqrt",
        random_state: int = 42,
        n_jobs: int = 1,
    ) -> None:
        if n_estimators < 1:
            raise ValueError("n_estimators must be positive")
        self.n_estimators = int(n_estimators)
        self.min_samples_split = int(min_samples_split)
        self.min_samples_leaf = int(min_samples_leaf)
        self.max_features = max_features
        self.random_state = int(random_state)
        self.n_jobs = int(n_jobs)

    def fit(
        self,
        features: Sequence[Sequence[float]] | np.ndarray,
        durations: Sequence[float] | np.ndarray,
        *,
        is_censored: Sequence[bool] | np.ndarray,
        sample_weight: Sequence[float] | np.ndarray | None = None,
    ) -> RandomSurvivalForestBaseline:
        try:
            import sksurv
            from sksurv.ensemble import RandomSurvivalForest
        except ImportError as exc:  # pragma: no cover - environment-specific path
            raise RuntimeError(
                "scikit-survival 0.28.x is required for random survival forest"
            ) from exc
        matrix = _feature_matrix(features)
        time = _duration_vector(durations, len(matrix))
        censored = _censor_vector(is_censored, len(matrix))
        if int((~censored).sum()) < 2:
            raise ValueError("random survival forest requires at least two events")
        weights = None
        if sample_weight is not None:
            weights = np.asarray(sample_weight, dtype=float)
            if weights.shape != (len(matrix),) or not np.isfinite(weights).all():
                raise ValueError("sample_weight must be finite and match rows")
            if (weights < 0).any() or float(weights.sum()) <= 0:
                raise ValueError("sample_weight must be non-negative with positive sum")
        self.model_ = RandomSurvivalForest(
            n_estimators=self.n_estimators,
            min_samples_split=self.min_samples_split,
            min_samples_leaf=self.min_samples_leaf,
            max_features=self.max_features,
            random_state=self.random_state,
            n_jobs=self.n_jobs,
        ).fit(
            matrix,
            _structured_survival_target(time, censored),
            sample_weight=weights,
        )
        self.n_features_in_ = matrix.shape[1]
        self.fit_summary_ = SurvivalBaselineFitSummary(
            method="random_survival_forest",
            row_count=len(matrix),
            feature_count=matrix.shape[1],
            event_count=int((~censored).sum()),
            censored_count=int(censored.sum()),
            implementation="scikit-survival",
            implementation_version=str(sksurv.__version__),
            details={
                "n_estimators": self.n_estimators,
                "min_samples_split": self.min_samples_split,
                "min_samples_leaf": self.min_samples_leaf,
                "max_features": self.max_features,
                "random_state": self.random_state,
                "weighted": weights is not None,
            },
        )
        return self

    def predict_survival(
        self,
        features: Sequence[Sequence[float]] | np.ndarray,
        times: Sequence[float] | np.ndarray,
    ) -> np.ndarray:
        if not hasattr(self, "model_"):
            raise RuntimeError(
                "random survival forest must be fitted before prediction"
            )
        matrix = _feature_matrix(features)
        if matrix.shape[1] != self.n_features_in_:
            raise ValueError("feature count differs from fit")
        grid = _time_grid(times)
        at_training_times = self.model_.predict_survival_function(
            matrix, return_array=True
        )
        survival = _step_survival_on_grid(
            at_training_times, np.asarray(self.model_.unique_times_), grid
        )
        return _validate_survival_matrix(
            survival, row_count=len(matrix), time_count=len(grid)
        )


def source_balanced_cell_weights(
    source_ids: Sequence[object] | np.ndarray,
) -> np.ndarray:
    """Give every source family equal total training weight."""

    sources = np.asarray(source_ids, dtype=object)
    if sources.ndim != 1 or len(sources) == 0:
        raise ValueError("source_ids must be a non-empty one-dimensional vector")
    normalized_values: list[str] = []
    for value in sources:
        if (
            not isinstance(value, str)
            or not value
            or value != value.strip()
            or not value.isprintable()
        ):
            raise ValueError(
                "source_ids must be non-empty printable strings without surrounding "
                "whitespace"
            )
        normalized_values.append(value)
    normalized = np.asarray(normalized_values, dtype=object)
    unique, inverse, counts = np.unique(
        normalized, return_inverse=True, return_counts=True
    )
    weights = 1.0 / (len(unique) * counts[inverse])
    return weights * len(weights)


@dataclass(frozen=True)
class PersonPeriodExpansion:
    features: np.ndarray
    target_event: np.ndarray
    sample_weight: np.ndarray
    source_row_index: np.ndarray
    interval_index: np.ndarray


def expand_person_period_rows(
    features: Sequence[Sequence[float]] | np.ndarray,
    durations: Sequence[float] | np.ndarray,
    is_censored: Sequence[bool] | np.ndarray,
    interval_end_times: Sequence[float] | np.ndarray,
    *,
    cell_weights: Sequence[float] | np.ndarray | None = None,
) -> PersonPeriodExpansion:
    """Expand cells into observed discrete-time rows without future bins."""

    matrix = _feature_matrix(features)
    time = _duration_vector(durations, len(matrix))
    censored = _censor_vector(is_censored, len(matrix))
    grid = _time_grid(interval_end_times)
    if np.any((~censored) & (time > grid[-1])):
        raise ValueError("an observed event lies beyond the interval grid")
    if cell_weights is None:
        weights = np.ones(len(matrix), dtype=float)
    else:
        weights = np.asarray(cell_weights, dtype=float)
        if weights.shape != (len(matrix),) or not np.isfinite(weights).all():
            raise ValueError("cell_weights must be finite and match cells")
        if (weights < 0).any() or float(weights.sum()) <= 0:
            raise ValueError("cell_weights must be non-negative with positive sum")
    rows: list[np.ndarray] = []
    targets: list[int] = []
    row_weights: list[float] = []
    source_rows: list[int] = []
    intervals: list[int] = []
    for row_index in range(len(matrix)):
        if censored[row_index]:
            contributing = int(np.searchsorted(grid, time[row_index], side="right"))
            event_interval = None
        else:
            event_interval = int(np.searchsorted(grid, time[row_index], side="left"))
            contributing = event_interval + 1
        if contributing == 0:
            continue
        # A cell's discrete survival log likelihood is the *sum* of its
        # observed period contributions.  Repeating its cell/family weight on
        # every period preserves that likelihood.  Dividing by the number of
        # periods would instead optimize mean loss per observed period and
        # would systematically downweight longer-followed cells.
        per_row_weight = float(weights[row_index])
        for interval in range(contributing):
            time_features = np.array(
                [interval + 1.0, grid[interval] / grid[-1], math.log1p(grid[interval])],
                dtype=float,
            )
            rows.append(np.concatenate((matrix[row_index], time_features)))
            targets.append(
                int(event_interval is not None and interval == event_interval)
            )
            row_weights.append(per_row_weight)
            source_rows.append(row_index)
            intervals.append(interval)
    if not rows:
        raise ValueError("no person-period rows are observable on the grid")
    return PersonPeriodExpansion(
        features=np.vstack(rows),
        target_event=np.asarray(targets, dtype=int),
        sample_weight=np.asarray(row_weights, dtype=float),
        source_row_index=np.asarray(source_rows, dtype=int),
        interval_index=np.asarray(intervals, dtype=int),
    )


class GradientBoostedDiscreteSurvivalBaseline:
    """Histogram gradient boosting on an auditable person-period expansion."""

    def __init__(
        self,
        interval_end_times: Sequence[float] | np.ndarray,
        *,
        learning_rate: float = 0.05,
        max_iter: int = 300,
        max_leaf_nodes: int = 15,
        min_samples_leaf: int = 20,
        l2_regularization: float = 1.0,
        random_state: int = 42,
    ) -> None:
        self.interval_end_times = tuple(
            float(value) for value in _time_grid(interval_end_times)
        )
        self.learning_rate = float(learning_rate)
        self.max_iter = int(max_iter)
        self.max_leaf_nodes = int(max_leaf_nodes)
        self.min_samples_leaf = int(min_samples_leaf)
        self.l2_regularization = float(l2_regularization)
        self.random_state = int(random_state)

    def fit(
        self,
        features: Sequence[Sequence[float]] | np.ndarray,
        durations: Sequence[float] | np.ndarray,
        *,
        is_censored: Sequence[bool] | np.ndarray,
        source_ids: Sequence[object] | np.ndarray | None = None,
    ) -> GradientBoostedDiscreteSurvivalBaseline:
        try:
            import sklearn
            from sklearn.ensemble import HistGradientBoostingClassifier
        except ImportError as exc:  # pragma: no cover
            raise RuntimeError(
                "scikit-learn is required for discrete survival"
            ) from exc
        matrix = _feature_matrix(features)
        time = _duration_vector(durations, len(matrix))
        censored = _censor_vector(is_censored, len(matrix))
        weights = (
            source_balanced_cell_weights(source_ids)
            if source_ids is not None
            else np.ones(len(matrix), dtype=float)
        )
        expansion = expand_person_period_rows(
            matrix,
            time,
            censored,
            self.interval_end_times,
            cell_weights=weights,
        )
        if len(np.unique(expansion.target_event)) < 2:
            raise ValueError(
                "discrete survival expansion must contain event and survival rows"
            )
        self.model_ = HistGradientBoostingClassifier(
            loss="log_loss",
            learning_rate=self.learning_rate,
            max_iter=self.max_iter,
            max_leaf_nodes=self.max_leaf_nodes,
            min_samples_leaf=self.min_samples_leaf,
            l2_regularization=self.l2_regularization,
            random_state=self.random_state,
        ).fit(
            expansion.features,
            expansion.target_event,
            sample_weight=expansion.sample_weight,
        )
        self.n_features_in_ = matrix.shape[1]
        self.fit_summary_ = SurvivalBaselineFitSummary(
            method="gradient_boosted_discrete_survival",
            row_count=len(matrix),
            feature_count=matrix.shape[1],
            event_count=int((~censored).sum()),
            censored_count=int(censored.sum()),
            implementation="scikit-learn_hist_gradient_boosting",
            implementation_version=str(sklearn.__version__),
            details={
                "interval_count": len(self.interval_end_times),
                "person_period_row_count": len(expansion.target_event),
                "learning_rate": self.learning_rate,
                "max_iter": self.max_iter,
                "max_leaf_nodes": self.max_leaf_nodes,
                "min_samples_leaf": self.min_samples_leaf,
                "l2_regularization": self.l2_regularization,
                "random_state": self.random_state,
                "source_balanced": source_ids is not None,
            },
        )
        return self

    def predict_hazard(
        self,
        features: Sequence[Sequence[float]] | np.ndarray,
    ) -> np.ndarray:
        if not hasattr(self, "model_"):
            raise RuntimeError(
                "discrete survival baseline must be fitted before prediction"
            )
        matrix = _feature_matrix(features)
        if matrix.shape[1] != self.n_features_in_:
            raise ValueError("feature count differs from fit")
        grid = np.asarray(self.interval_end_times, dtype=float)
        prediction_rows = []
        for interval, current_time in enumerate(grid):
            time_features = np.tile(
                [interval + 1.0, current_time / grid[-1], math.log1p(current_time)],
                (len(matrix), 1),
            )
            prediction_rows.append(np.column_stack((matrix, time_features)))
        stacked = np.vstack(prediction_rows)
        event_class = int(np.flatnonzero(self.model_.classes_ == 1)[0])
        probability = self.model_.predict_proba(stacked)[:, event_class]
        hazard = probability.reshape(len(grid), len(matrix)).T
        return np.clip(hazard, 1e-12, 1.0 - 1e-12)

    def predict_survival(
        self,
        features: Sequence[Sequence[float]] | np.ndarray,
        times: Sequence[float] | np.ndarray,
    ) -> np.ndarray:
        requested = _time_grid(times)
        frozen_grid = np.asarray(self.interval_end_times, dtype=float)
        if len(requested) != len(frozen_grid) or not np.array_equal(
            requested, frozen_grid
        ):
            raise ValueError(
                "discrete survival must be evaluated on its frozen interval grid"
            )
        hazard = self.predict_hazard(features)
        survival = np.cumprod(1.0 - hazard, axis=1)
        return _validate_survival_matrix(
            survival, row_count=len(hazard), time_count=len(requested)
        )
