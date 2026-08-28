"""Censoring-aware evaluation primitives for the LifeTwin Q1 V2 protocol.

The functions in this module evaluate already-frozen predictions.  They do not
fit a prognostic model and they never estimate a censoring distribution from a
test or holdout family.  The reverse Kaplan--Meier object must be fitted on
training/validation rows through :mod:`lifetwin.evaluation.ipcw`.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass
import math
from typing import Sequence

import numpy as np

from lifetwin.evaluation.ipcw import (
    IPCWUnavailableError,
    ReverseKaplanMeierCensoring,
)


def _time_vector(values: Sequence[float] | np.ndarray, *, name: str) -> np.ndarray:
    result = np.asarray(values, dtype=float)
    if result.ndim != 1 or len(result) == 0:
        raise ValueError(f"{name} must be a non-empty one-dimensional vector")
    if not np.isfinite(result).all() or (result <= 0).any():
        raise ValueError(f"{name} must contain finite positive values")
    return result


def _boolean_vector(
    values: Sequence[bool] | np.ndarray,
    *,
    row_count: int,
    name: str,
) -> np.ndarray:
    result = np.asarray(values)
    if result.ndim != 1 or len(result) != row_count:
        raise ValueError(f"{name} must be one-dimensional and match rows")
    if result.dtype != np.bool_:
        raise ValueError(f"{name} must contain boolean values")
    return result.astype(bool, copy=False)


def _probability_matrix(
    values: Sequence[Sequence[float]] | np.ndarray,
    *,
    expected_shape: tuple[int, int],
    name: str,
) -> np.ndarray:
    result = np.asarray(values, dtype=float)
    if result.shape != expected_shape:
        raise ValueError(f"{name} must have shape {expected_shape}, found {result.shape}")
    if not np.isfinite(result).all() or ((result < 0) | (result > 1)).any():
        raise ValueError(f"{name} must be finite and lie in [0, 1]")
    return result


@dataclass(frozen=True)
class DiscreteTimeLogLossEvaluation:
    status: str
    row_count: int
    event_count: int
    censored_count: int
    interval_count: int
    evaluation_horizon: float
    mean_negative_log_likelihood: float
    total_negative_log_likelihood: float
    mean_contributing_intervals: float
    clipped_probability_count: int
    probability_clip_epsilon: float

    def to_dict(self) -> dict[str, object]:
        return asdict(self)


def evaluate_discrete_time_log_loss(
    observed_time: Sequence[float] | np.ndarray,
    is_censored: Sequence[bool] | np.ndarray,
    hazard_probabilities: Sequence[Sequence[float]] | np.ndarray,
    interval_end_times: Sequence[float] | np.ndarray,
    *,
    probability_clip_epsilon: float = 1e-12,
) -> DiscreteTimeLogLossEvaluation:
    """Evaluate per-cell discrete-time event likelihood with right censoring.

    Event rows contribute survival through every interval ending strictly
    before their event and the event hazard in the first interval whose end is
    at or after the event.  Censored rows contribute survival through every
    fully observed interval ending at or before their censoring time.  Observed
    events beyond the declared grid fail closed rather than being silently
    converted to censoring.
    """

    time = _time_vector(observed_time, name="observed_time")
    censored = _boolean_vector(
        is_censored, row_count=len(time), name="is_censored"
    )
    grid = _time_vector(interval_end_times, name="interval_end_times")
    if not np.all(np.diff(grid) > 0):
        raise ValueError("interval_end_times must be strictly increasing")
    if not math.isfinite(probability_clip_epsilon) or not (
        0 < probability_clip_epsilon < 0.5
    ):
        raise ValueError("probability_clip_epsilon must lie in (0, 0.5)")
    hazards = _probability_matrix(
        hazard_probabilities,
        expected_shape=(len(time), len(grid)),
        name="hazard_probabilities",
    )
    event_observed = ~censored
    if np.any(event_observed & (time > grid[-1])):
        raise ValueError("an observed event lies beyond the discrete-time grid")

    clipped = np.clip(
        hazards,
        probability_clip_epsilon,
        1.0 - probability_clip_epsilon,
    )
    clipped_count = int(np.sum(clipped != hazards))
    losses = np.zeros(len(time), dtype=float)
    contributing = np.zeros(len(time), dtype=int)
    for row in range(len(time)):
        if event_observed[row]:
            event_bin = int(np.searchsorted(grid, time[row], side="left"))
            if event_bin:
                losses[row] -= float(np.log1p(-clipped[row, :event_bin]).sum())
            losses[row] -= math.log(float(clipped[row, event_bin]))
            contributing[row] = event_bin + 1
        else:
            observed_bins = int(np.searchsorted(grid, time[row], side="right"))
            if observed_bins:
                losses[row] -= float(
                    np.log1p(-clipped[row, :observed_bins]).sum()
                )
            contributing[row] = observed_bins

    return DiscreteTimeLogLossEvaluation(
        status="passed",
        row_count=len(time),
        event_count=int(event_observed.sum()),
        censored_count=int(censored.sum()),
        interval_count=len(grid),
        evaluation_horizon=float(grid[-1]),
        mean_negative_log_likelihood=float(losses.mean()),
        total_negative_log_likelihood=float(losses.sum()),
        mean_contributing_intervals=float(contributing.mean()),
        clipped_probability_count=clipped_count,
        probability_clip_epsilon=float(probability_clip_epsilon),
    )


@dataclass(frozen=True)
class UnoConcordanceEvaluation:
    status: str
    row_count: int
    horizon: float
    eligible_event_count: int
    comparable_pair_count: int
    concordant_pair_count: int
    tied_risk_pair_count: int
    weighted_comparable_pair_sum: float
    weighted_concordant_pair_sum: float
    uno_c: float
    max_event_weight: float
    censoring_reference_sha256: str

    def to_dict(self) -> dict[str, object]:
        return asdict(self)


def evaluate_uno_concordance(
    observed_time: Sequence[float] | np.ndarray,
    is_censored: Sequence[bool] | np.ndarray,
    risk_score: Sequence[float] | np.ndarray,
    censoring_model: ReverseKaplanMeierCensoring,
    *,
    horizon: float,
    minimum_comparable_pairs: int = 10,
) -> UnoConcordanceEvaluation:
    """Evaluate Uno's IPCW concordance; larger risk means earlier event."""

    time = _time_vector(observed_time, name="observed_time")
    censored = _boolean_vector(
        is_censored, row_count=len(time), name="is_censored"
    )
    risk = np.asarray(risk_score, dtype=float)
    if risk.ndim != 1 or len(risk) != len(time):
        raise ValueError("risk_score must be one-dimensional and match rows")
    if not np.isfinite(risk).all():
        raise ValueError("risk_score must be finite")
    if not math.isfinite(horizon) or horizon <= 0:
        raise ValueError("horizon must be finite and positive")
    if minimum_comparable_pairs < 1:
        raise ValueError("minimum_comparable_pairs must be positive")

    event_mask = (~censored) & (time <= horizon)
    event_indices = np.flatnonzero(event_mask)
    if len(event_indices) == 0:
        raise IPCWUnavailableError("Uno C has no observed event by the horizon")
    censor_survival = censoring_model.survival_at(
        time[event_indices], left_limit=True
    )
    if np.any(censor_survival <= 0):
        raise IPCWUnavailableError(
            "censoring survival is zero at an eligible event left limit"
        )
    event_weights = 1.0 / np.square(censor_survival)

    comparable_count = 0
    concordant_count = 0
    tied_count = 0
    weighted_comparable = 0.0
    weighted_concordant = 0.0
    for event_index, weight in zip(event_indices, event_weights, strict=True):
        later = np.flatnonzero(time > time[event_index])
        for later_index in later:
            comparable_count += 1
            weighted_comparable += float(weight)
            if risk[event_index] > risk[later_index]:
                concordant_count += 1
                weighted_concordant += float(weight)
            elif risk[event_index] == risk[later_index]:
                tied_count += 1
                weighted_concordant += 0.5 * float(weight)
    if comparable_count < minimum_comparable_pairs or weighted_comparable <= 0:
        raise IPCWUnavailableError(
            "Uno C has fewer than the required comparable pairs"
        )
    return UnoConcordanceEvaluation(
        status="passed",
        row_count=len(time),
        horizon=float(horizon),
        eligible_event_count=len(event_indices),
        comparable_pair_count=comparable_count,
        concordant_pair_count=concordant_count,
        tied_risk_pair_count=tied_count,
        weighted_comparable_pair_sum=weighted_comparable,
        weighted_concordant_pair_sum=weighted_concordant,
        uno_c=weighted_concordant / weighted_comparable,
        max_event_weight=float(event_weights.max()),
        censoring_reference_sha256=censoring_model.reference_sha256,
    )


@dataclass(frozen=True)
class SurvivalCalibrationBin:
    bin_index: int
    active_row_count: int
    weight_sum: float
    mean_predicted_event_probability: float
    ipcw_observed_event_probability: float
    absolute_calibration_gap: float

    def to_dict(self) -> dict[str, object]:
        return asdict(self)


@dataclass(frozen=True)
class SurvivalCalibrationEvaluation:
    status: str
    row_count: int
    horizon: float
    active_row_count: int
    observed_event_count: int
    alive_count: int
    censored_before_or_at_horizon_count: int
    weighted_mean_predicted_event_probability: float
    ipcw_observed_event_probability: float
    mean_prediction_minus_observed: float
    calibration_in_the_large: float
    calibration_intercept: float
    calibration_slope: float
    calibration_logit_clip_epsilon: float
    calibration_iterations: int
    expected_absolute_calibration_error: float
    requested_bin_count: int
    realized_bin_count: int
    censoring_reference_sha256: str
    bins: tuple[SurvivalCalibrationBin, ...]

    def to_dict(self) -> dict[str, object]:
        result = asdict(self)
        result["bins"] = [item.to_dict() for item in self.bins]
        return result


def _expit(values: np.ndarray) -> np.ndarray:
    """Numerically stable logistic inverse link."""

    result = np.empty_like(values, dtype=float)
    positive = values >= 0
    result[positive] = 1.0 / (1.0 + np.exp(-values[positive]))
    negative_exp = np.exp(values[~positive])
    result[~positive] = negative_exp / (1.0 + negative_exp)
    return result


def _weighted_logistic_nll(
    design: np.ndarray,
    truth: np.ndarray,
    weights: np.ndarray,
    coefficients: np.ndarray,
) -> float:
    linear = design @ coefficients
    return float(np.sum(weights * (np.logaddexp(0.0, linear) - truth * linear)))


def _fit_weighted_logistic_calibration(
    logit_prediction: np.ndarray,
    truth: np.ndarray,
    weights: np.ndarray,
    *,
    maximum_iterations: int = 100,
    convergence_tolerance: float = 1e-10,
) -> tuple[float, float, int]:
    """Fit unpenalized IPCW logistic recalibration by damped Newton steps.

    A singular Hessian, complete separation, or failure to converge is an
    identifiability failure.  It is never repaired with an undisclosed ridge
    penalty because doing so would change the reported calibration estimand.
    """

    design = np.column_stack((np.ones(len(logit_prediction)), logit_prediction))
    coefficients = np.array([0.0, 1.0], dtype=float)
    previous_nll = _weighted_logistic_nll(design, truth, weights, coefficients)
    for iteration in range(1, maximum_iterations + 1):
        probability = _expit(design @ coefficients)
        working_weight = weights * probability * (1.0 - probability)
        hessian = design.T @ (working_weight[:, None] * design)
        if np.linalg.matrix_rank(hessian) < 2:
            raise IPCWUnavailableError(
                "IPCW calibration intercept/slope are not identifiable"
            )
        condition = float(np.linalg.cond(hessian))
        if not math.isfinite(condition) or condition > 1e12:
            raise IPCWUnavailableError(
                "IPCW calibration Hessian is numerically singular"
            )
        score = design.T @ (weights * (truth - probability))
        step = np.linalg.solve(hessian, score)
        step_scale = 1.0
        accepted = False
        while step_scale >= 2.0**-20:
            candidate = coefficients + step_scale * step
            candidate_nll = _weighted_logistic_nll(
                design, truth, weights, candidate
            )
            if candidate_nll <= previous_nll + 1e-12:
                coefficients = candidate
                previous_nll = candidate_nll
                accepted = True
                break
            step_scale *= 0.5
        if not accepted:
            raise IPCWUnavailableError(
                "IPCW calibration Newton step could not reduce log loss"
            )
        if np.max(np.abs(coefficients)) > 30:
            raise IPCWUnavailableError(
                "IPCW calibration shows complete or quasi-complete separation"
            )
        if np.max(np.abs(step_scale * step)) <= convergence_tolerance:
            return float(coefficients[0]), float(coefficients[1]), iteration
    raise IPCWUnavailableError(
        "IPCW calibration intercept/slope did not converge"
    )


def _fit_weighted_calibration_in_the_large(
    logit_prediction: np.ndarray,
    truth: np.ndarray,
    weights: np.ndarray,
) -> float:
    """Fit the calibration intercept with the prediction logit as an offset."""

    lower = -50.0
    upper = 50.0
    for _ in range(200):
        midpoint = (lower + upper) / 2.0
        score = float(np.sum(weights * (truth - _expit(logit_prediction + midpoint))))
        if score > 0:
            lower = midpoint
        else:
            upper = midpoint
    estimate = (lower + upper) / 2.0
    if abs(estimate) >= 49.0:
        raise IPCWUnavailableError(
            "IPCW calibration-in-the-large is not identifiable"
        )
    return estimate


def evaluate_ipcw_survival_calibration(
    observed_time: Sequence[float] | np.ndarray,
    is_censored: Sequence[bool] | np.ndarray,
    survival_probability: Sequence[float] | np.ndarray,
    censoring_model: ReverseKaplanMeierCensoring,
    *,
    horizon: float,
    bin_count: int = 5,
    minimum_active_rows: int = 20,
    minimum_events: int = 5,
    minimum_alive: int = 5,
    calibration_logit_clip_epsilon: float = 1e-6,
) -> SurvivalCalibrationEvaluation:
    """Evaluate fixed-horizon calibration using IPCW and quantile bins."""

    time = _time_vector(observed_time, name="observed_time")
    censored = _boolean_vector(
        is_censored, row_count=len(time), name="is_censored"
    )
    survival = np.asarray(survival_probability, dtype=float)
    if survival.ndim != 1 or len(survival) != len(time):
        raise ValueError("survival_probability must be one-dimensional and match rows")
    if not np.isfinite(survival).all() or ((survival < 0) | (survival > 1)).any():
        raise ValueError("survival_probability must be finite and lie in [0, 1]")
    if not math.isfinite(horizon) or horizon <= 0:
        raise ValueError("horizon must be finite and positive")
    if bin_count < 2:
        raise ValueError("bin_count must be at least two")
    if not math.isfinite(calibration_logit_clip_epsilon) or not (
        0 < calibration_logit_clip_epsilon < 0.5
    ):
        raise ValueError("calibration_logit_clip_epsilon must lie in (0, 0.5)")

    event_mask = (~censored) & (time <= horizon)
    alive_mask = time > horizon
    uninformative = censored & (time <= horizon)
    weights = np.zeros(len(time), dtype=float)
    if event_mask.any():
        event_g = censoring_model.survival_at(time[event_mask], left_limit=True)
        if np.any(event_g <= 0):
            raise IPCWUnavailableError(
                "censoring survival is zero at an event left limit"
            )
        weights[event_mask] = 1.0 / event_g
    horizon_g = float(censoring_model.survival_at(horizon)[0])
    if alive_mask.any():
        if horizon_g <= 0:
            raise IPCWUnavailableError("censoring survival is zero at the horizon")
        weights[alive_mask] = 1.0 / horizon_g
    active = weights > 0
    active_count = int(active.sum())
    if active_count < minimum_active_rows:
        raise IPCWUnavailableError("calibration active rows below minimum")
    event_count = int(event_mask.sum())
    alive_count = int(alive_mask.sum())
    if event_count < minimum_events or alive_count < minimum_alive:
        raise IPCWUnavailableError("calibration event/alive support below minimum")

    event_probability = 1.0 - survival
    truth = event_mask.astype(float)
    total_weight = float(weights.sum())
    observed_risk = float(np.sum(weights * truth) / total_weight)
    predicted_risk = float(np.sum(weights * event_probability) / total_weight)
    clipped_event_probability = np.clip(
        event_probability,
        calibration_logit_clip_epsilon,
        1.0 - calibration_logit_clip_epsilon,
    )
    logit_prediction = np.log(
        clipped_event_probability / (1.0 - clipped_event_probability)
    )
    calibration_in_the_large = _fit_weighted_calibration_in_the_large(
        logit_prediction[active], truth[active], weights[active]
    )
    calibration_intercept, calibration_slope, calibration_iterations = (
        _fit_weighted_logistic_calibration(
            logit_prediction[active], truth[active], weights[active]
        )
    )

    active_indices = np.flatnonzero(active)
    order = active_indices[
        np.argsort(event_probability[active_indices], kind="mergesort")
    ]
    groups = [group for group in np.array_split(order, bin_count) if len(group)]
    bins: list[SurvivalCalibrationBin] = []
    weighted_gap_sum = 0.0
    for index, group in enumerate(groups, start=1):
        group_weights = weights[group]
        group_weight_sum = float(group_weights.sum())
        group_predicted = float(
            np.sum(group_weights * event_probability[group]) / group_weight_sum
        )
        group_observed = float(
            np.sum(group_weights * truth[group]) / group_weight_sum
        )
        gap = abs(group_observed - group_predicted)
        weighted_gap_sum += group_weight_sum * gap
        bins.append(
            SurvivalCalibrationBin(
                bin_index=index,
                active_row_count=len(group),
                weight_sum=group_weight_sum,
                mean_predicted_event_probability=group_predicted,
                ipcw_observed_event_probability=group_observed,
                absolute_calibration_gap=gap,
            )
        )
    return SurvivalCalibrationEvaluation(
        status="passed",
        row_count=len(time),
        horizon=float(horizon),
        active_row_count=active_count,
        observed_event_count=event_count,
        alive_count=alive_count,
        censored_before_or_at_horizon_count=int(uninformative.sum()),
        weighted_mean_predicted_event_probability=predicted_risk,
        ipcw_observed_event_probability=observed_risk,
        mean_prediction_minus_observed=predicted_risk - observed_risk,
        calibration_in_the_large=calibration_in_the_large,
        calibration_intercept=calibration_intercept,
        calibration_slope=calibration_slope,
        calibration_logit_clip_epsilon=float(calibration_logit_clip_epsilon),
        calibration_iterations=calibration_iterations,
        expected_absolute_calibration_error=weighted_gap_sum / total_weight,
        requested_bin_count=bin_count,
        realized_bin_count=len(bins),
        censoring_reference_sha256=censoring_model.reference_sha256,
        bins=tuple(bins),
    )
