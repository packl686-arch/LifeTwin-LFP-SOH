"""Interval-censored L80 evaluation for the LifeTwin V2.1 A4 estimand."""

from __future__ import annotations

from dataclasses import asdict, dataclass
import math
from typing import Sequence

import numpy as np


def _positive_vector(
    values: Sequence[float] | np.ndarray, *, name: str
) -> np.ndarray:
    result = np.asarray(values, dtype=float)
    if result.ndim != 1 or len(result) == 0:
        raise ValueError(f"{name} must be a non-empty one-dimensional vector")
    if not np.isfinite(result).all() or (result <= 0).any():
        raise ValueError(f"{name} must contain finite positive values")
    return result


def _censor_types(values: Sequence[str] | np.ndarray, row_count: int) -> np.ndarray:
    result = np.asarray(values, dtype=object)
    if result.ndim != 1 or len(result) != row_count:
        raise ValueError("censor_type must be one-dimensional and match rows")
    normalized = np.asarray([str(value) for value in result], dtype=object)
    unexpected = sorted(set(normalized) - {"interval", "right"})
    if unexpected:
        raise ValueError(f"unexpected censor_type values: {unexpected}")
    return normalized


def _optional_probability_vector(
    values: Sequence[float | None] | np.ndarray,
    *,
    row_count: int,
    name: str,
) -> np.ndarray:
    result = np.asarray(
        [np.nan if value is None else float(value) for value in values], dtype=float
    )
    if result.ndim != 1 or len(result) != row_count:
        raise ValueError(f"{name} must be one-dimensional and match rows")
    finite = np.isfinite(result)
    if ((result[finite] < 0) | (result[finite] > 1)).any():
        raise ValueError(f"{name} finite values must lie in [0, 1]")
    return result


@dataclass(frozen=True)
class IntervalCensoredLogLossEvaluation:
    status: str
    row_count: int
    interval_event_count: int
    right_censored_count: int
    mean_negative_log_likelihood: float
    total_negative_log_likelihood: float
    mean_interval_event_negative_log_likelihood: float | None
    mean_right_censor_negative_log_likelihood: float | None
    minimum_unclipped_likelihood: float
    clipped_likelihood_count: int
    probability_clip_epsilon: float
    mean_event_interval_width: float | None
    median_event_interval_width: float | None
    q90_event_interval_width: float | None
    maximum_event_interval_width: float | None

    def to_dict(self) -> dict[str, object]:
        return asdict(self)


def evaluate_interval_censored_log_loss(
    left_bound_coordinate: Sequence[float] | np.ndarray,
    right_bound_coordinate: Sequence[float | None] | np.ndarray,
    censor_type: Sequence[str] | np.ndarray,
    survival_at_left_bound: Sequence[float] | np.ndarray,
    survival_at_right_bound: Sequence[float | None] | np.ndarray,
    *,
    probability_clip_epsilon: float = 1e-12,
) -> IntervalCensoredLogLossEvaluation:
    """Score interval events with ``S(L)-S(R)`` and right censoring with ``S(L)``.

    ``survival_at_right_bound`` must be missing for right-censored rows.  A
    survival curve that increases across an event interval is a hard failure;
    zero probability mass is clipped only for finite numerical scoring and is
    counted explicitly.
    """

    left = _positive_vector(left_bound_coordinate, name="left_bound_coordinate")
    types = _censor_types(censor_type, len(left))
    right = np.asarray(
        [np.nan if value is None else float(value) for value in right_bound_coordinate],
        dtype=float,
    )
    if right.ndim != 1 or len(right) != len(left):
        raise ValueError("right_bound_coordinate must match rows")
    left_survival = np.asarray(survival_at_left_bound, dtype=float)
    if left_survival.shape != (len(left),):
        raise ValueError("survival_at_left_bound must match rows")
    if not np.isfinite(left_survival).all() or (
        (left_survival < 0) | (left_survival > 1)
    ).any():
        raise ValueError("survival_at_left_bound must be finite and lie in [0, 1]")
    right_survival = _optional_probability_vector(
        survival_at_right_bound,
        row_count=len(left),
        name="survival_at_right_bound",
    )
    if not math.isfinite(probability_clip_epsilon) or not (
        0 < probability_clip_epsilon < 0.5
    ):
        raise ValueError("probability_clip_epsilon must lie in (0, 0.5)")

    interval = types == "interval"
    right_censored = types == "right"
    if np.any(~np.isfinite(right[interval])):
        raise ValueError("interval events require a finite right bound")
    if np.any(right[interval] <= left[interval]):
        raise ValueError("interval-event right bound must exceed left bound")
    if np.any(np.isfinite(right[right_censored])):
        raise ValueError("right-censored rows cannot carry a right bound")
    if np.any(~np.isfinite(right_survival[interval])):
        raise ValueError("interval events require survival at the right bound")
    if np.any(np.isfinite(right_survival[right_censored])):
        raise ValueError("right-censored rows cannot carry right-bound survival")
    if np.any(right_survival[interval] > left_survival[interval] + 1e-12):
        raise ValueError("survival probability increases across an event interval")

    likelihood = np.empty(len(left), dtype=float)
    likelihood[interval] = (
        left_survival[interval] - right_survival[interval]
    )
    likelihood[right_censored] = left_survival[right_censored]
    if (likelihood < -1e-12).any():
        raise ValueError("interval likelihood is negative")
    likelihood = np.maximum(likelihood, 0.0)
    clipped = np.clip(likelihood, probability_clip_epsilon, 1.0)
    losses = -np.log(clipped)
    widths = right[interval] - left[interval]

    def optional_mean(mask: np.ndarray) -> float | None:
        return float(losses[mask].mean()) if mask.any() else None

    return IntervalCensoredLogLossEvaluation(
        status="passed",
        row_count=len(left),
        interval_event_count=int(interval.sum()),
        right_censored_count=int(right_censored.sum()),
        mean_negative_log_likelihood=float(losses.mean()),
        total_negative_log_likelihood=float(losses.sum()),
        mean_interval_event_negative_log_likelihood=optional_mean(interval),
        mean_right_censor_negative_log_likelihood=optional_mean(right_censored),
        minimum_unclipped_likelihood=float(likelihood.min()),
        clipped_likelihood_count=int(np.sum(likelihood < probability_clip_epsilon)),
        probability_clip_epsilon=float(probability_clip_epsilon),
        mean_event_interval_width=(float(widths.mean()) if len(widths) else None),
        median_event_interval_width=(float(np.median(widths)) if len(widths) else None),
        q90_event_interval_width=(float(np.quantile(widths, 0.9)) if len(widths) else None),
        maximum_event_interval_width=(float(widths.max()) if len(widths) else None),
    )


def survival_at_individual_times(
    model: object,
    features: Sequence[Sequence[float]] | np.ndarray,
    times: Sequence[float] | np.ndarray,
) -> np.ndarray:
    """Evaluate a common-grid baseline at one requested time per row."""

    matrix = np.asarray(features, dtype=float)
    requested = _positive_vector(times, name="times")
    if matrix.ndim != 2 or len(matrix) != len(requested):
        raise ValueError("features must be a matrix matching times")
    unique_times, inverse = np.unique(requested, return_inverse=True)
    predict = getattr(model, "predict_survival", None)
    if predict is None:
        raise TypeError("model must provide predict_survival(features, times)")
    survival = np.asarray(predict(matrix, unique_times), dtype=float)
    if survival.shape != (len(matrix), len(unique_times)):
        raise RuntimeError("model returned an unexpected survival matrix")
    return survival[np.arange(len(matrix)), inverse]
