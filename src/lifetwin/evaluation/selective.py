from __future__ import annotations

import hashlib
import math
from typing import Mapping, Sequence

import numpy as np


class SelectiveEvaluationError(ValueError):
    """Raised when a selective-prediction metric cannot be identified."""


def _finite_vector(values: Sequence[float], *, name: str) -> np.ndarray:
    vector = np.asarray(values, dtype=float)
    if vector.ndim != 1 or len(vector) == 0:
        raise SelectiveEvaluationError(f"{name} must be a non-empty vector")
    if not np.isfinite(vector).all():
        raise SelectiveEvaluationError(f"{name} must be finite")
    return vector


def absolute_log_lifetime_error(
    y_true: Sequence[float], y_pred: Sequence[float]
) -> np.ndarray:
    truth = _finite_vector(y_true, name="y_true")
    prediction = _finite_vector(y_pred, name="y_pred")
    if truth.shape != prediction.shape:
        raise SelectiveEvaluationError("truth and prediction shapes differ")
    if (truth <= 0).any() or (prediction <= 0).any():
        raise SelectiveEvaluationError("lifetime values must be positive")
    return np.abs(np.log(prediction) - np.log(truth))


def hashed_tie_breakers(sample_ids: Sequence[object], *, seed: int) -> np.ndarray:
    if isinstance(seed, bool) or not isinstance(seed, int) or seed < 0:
        raise SelectiveEvaluationError("tie seed must be a non-negative integer")
    if not sample_ids:
        raise SelectiveEvaluationError("sample IDs cannot be empty")
    values: list[int] = []
    seen: set[str] = set()
    for value in sample_ids:
        identity = str(value)
        if not identity or identity in seen:
            raise SelectiveEvaluationError("sample IDs must be non-empty and unique")
        seen.add(identity)
        digest = hashlib.sha256(f"{seed}\0{identity}".encode()).digest()
        values.append(int.from_bytes(digest[:8], byteorder="big", signed=False))
    if len(set(values)) != len(values):
        raise SelectiveEvaluationError("hashed tie-break collision")
    return np.asarray(values, dtype=np.uint64)


def target_accept_count(sample_count: int, *, target_coverage: float) -> int:
    if isinstance(sample_count, bool) or not isinstance(sample_count, int):
        raise SelectiveEvaluationError("sample_count must be an integer")
    if sample_count <= 0:
        raise SelectiveEvaluationError("sample_count must be positive")
    if not math.isfinite(target_coverage) or not 0 < target_coverage <= 1:
        raise SelectiveEvaluationError("target coverage must lie in (0, 1]")
    return max(1, math.floor(target_coverage * sample_count))


def selective_risk_curve(
    errors: Sequence[float],
    risk_scores: Sequence[float],
    *,
    tie_breakers: Sequence[int],
    target_coverage: float = 0.8,
) -> dict[str, object]:
    error = _finite_vector(errors, name="errors")
    score = _finite_vector(risk_scores, name="risk_scores")
    tie = np.asarray(tie_breakers)
    if error.shape != score.shape or error.shape != tie.shape:
        raise SelectiveEvaluationError("selective metric inputs differ in shape")
    if (error < 0).any():
        raise SelectiveEvaluationError("errors cannot be negative")
    if tie.ndim != 1 or len(np.unique(tie)) != len(tie):
        raise SelectiveEvaluationError("tie breakers must be one-dimensional and unique")
    order = np.lexsort((tie, score))
    ordered_error = error[order]
    ordered_score = score[order]
    accepted = np.arange(1, len(error) + 1, dtype=int)
    coverage = accepted / len(error)
    risk = np.cumsum(ordered_error) / accepted
    target_count = target_accept_count(
        len(error), target_coverage=target_coverage
    )
    return {
        "sample_count": len(error),
        "accepted_count": accepted.tolist(),
        "selective_coverage": coverage.tolist(),
        "accepted_risk": risk.tolist(),
        "aurc": float(np.mean(risk)),
        "target_coverage_requested": target_coverage,
        "target_accepted_count": target_count,
        "target_coverage_realized": target_count / len(error),
        "target_accepted_risk": float(risk[target_count - 1]),
        "full_coverage_risk": float(risk[-1]),
        "risk_score_tie_count": int(
            len(ordered_score) - len(np.unique(ordered_score))
        ),
        "tie_break_rule": "sha256_seeded_unique_sample_identity",
    }


def campaign_macro_selective_summary(
    campaign_inputs: Mapping[str, Mapping[str, Sequence[float] | Sequence[int]]],
    *,
    target_coverage: float = 0.8,
) -> dict[str, object]:
    if not campaign_inputs:
        raise SelectiveEvaluationError("campaign inputs cannot be empty")
    reports: dict[str, dict[str, object]] = {}
    for campaign_id, values in sorted(campaign_inputs.items()):
        if not campaign_id:
            raise SelectiveEvaluationError("campaign ID cannot be empty")
        try:
            reports[campaign_id] = selective_risk_curve(
                values["errors"],  # type: ignore[arg-type]
                values["risk_scores"],  # type: ignore[arg-type]
                tie_breakers=values["tie_breakers"],  # type: ignore[arg-type]
                target_coverage=target_coverage,
            )
        except KeyError as exc:
            raise SelectiveEvaluationError(
                f"campaign {campaign_id} is missing a selective input"
            ) from exc
    aurc = np.asarray([report["aurc"] for report in reports.values()], dtype=float)
    target_risk = np.asarray(
        [report["target_accepted_risk"] for report in reports.values()],
        dtype=float,
    )
    return {
        "campaign_count": len(reports),
        "campaign_reports": reports,
        "campaign_macro_aurc": float(np.mean(aurc)),
        "campaign_macro_target_risk": float(np.mean(target_risk)),
        "worst_campaign_aurc": float(np.max(aurc)),
        "worst_campaign_target_risk": float(np.max(target_risk)),
        "target_coverage_requested": target_coverage,
    }


def random_rejection_reference(
    errors: Sequence[float],
    *,
    n_permutations: int = 1000,
    random_seed: int,
    target_coverage: float = 0.8,
    confidence_level: float = 0.95,
) -> dict[str, object]:
    error = _finite_vector(errors, name="errors")
    if (error < 0).any():
        raise SelectiveEvaluationError("errors cannot be negative")
    if isinstance(n_permutations, bool) or n_permutations < 1:
        raise SelectiveEvaluationError("n_permutations must be positive")
    if not 0 < confidence_level < 1:
        raise SelectiveEvaluationError("confidence level must lie in (0, 1)")
    rng = np.random.default_rng(random_seed)
    target_count = target_accept_count(
        len(error), target_coverage=target_coverage
    )
    aurc = np.empty(n_permutations, dtype=float)
    target_risk = np.empty(n_permutations, dtype=float)
    accepted = np.arange(1, len(error) + 1, dtype=int)
    for index in range(n_permutations):
        ordered_error = error[rng.permutation(len(error))]
        curve = np.cumsum(ordered_error) / accepted
        aurc[index] = float(np.mean(curve))
        target_risk[index] = float(curve[target_count - 1])
    tail = (1 - confidence_level) / 2

    def summarize(values: np.ndarray) -> dict[str, float]:
        return {
            "mean": float(np.mean(values)),
            "lower": float(np.quantile(values, tail)),
            "upper": float(np.quantile(values, 1 - tail)),
        }

    return {
        "n_permutations": n_permutations,
        "random_seed": random_seed,
        "confidence_level": confidence_level,
        "target_coverage_requested": target_coverage,
        "target_accepted_count": target_count,
        "aurc": summarize(aurc),
        "target_accepted_risk": summarize(target_risk),
    }


def prediction_interval_metrics(
    y_true: Sequence[float],
    lower: Sequence[float],
    upper: Sequence[float],
    *,
    nominal_coverage: float = 0.9,
) -> dict[str, float | int]:
    truth = _finite_vector(y_true, name="y_true")
    lower_bound = _finite_vector(lower, name="lower")
    upper_bound = _finite_vector(upper, name="upper")
    if truth.shape != lower_bound.shape or truth.shape != upper_bound.shape:
        raise SelectiveEvaluationError("interval metric shapes differ")
    if (
        (truth <= 0).any()
        or (lower_bound <= 0).any()
        or (upper_bound < lower_bound).any()
    ):
        raise SelectiveEvaluationError("interval bounds and truth are invalid")
    if not math.isfinite(nominal_coverage) or not 0 < nominal_coverage < 1:
        raise SelectiveEvaluationError("nominal coverage must lie in (0, 1)")
    covered = (truth >= lower_bound) & (truth <= upper_bound)
    empirical = float(np.mean(covered))
    log_width = np.log(upper_bound / lower_bound)
    return {
        "sample_count": len(truth),
        "nominal_interval_coverage": nominal_coverage,
        "empirical_interval_coverage": empirical,
        "absolute_interval_coverage_error": abs(empirical - nominal_coverage),
        "mean_log_interval_width": float(np.mean(log_width)),
        "median_log_interval_width": float(np.median(log_width)),
    }
