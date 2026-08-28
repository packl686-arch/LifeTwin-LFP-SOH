"""Exact interval-censoring likelihood contracts for A45R2 baselines.

The helpers are data-independent.  They are intentionally not a Cox partial
likelihood: interval endpoints do not identify an exact event time, so the
contract uses a full likelihood based on a baseline cumulative hazard.  The
piecewise-exponential helper also handles endpoints that fall inside a fixed
bin instead of pretending that a product of bin survivals is an interval
event probability.
"""

from __future__ import annotations

import math
from collections.abc import Callable, Sequence


class IntervalBaselineContractError(ValueError):
    """Raised when a baseline likelihood row is not identifiable."""


def _finite_nonnegative(value: object, *, name: str) -> float:
    if isinstance(value, bool):
        raise IntervalBaselineContractError(f"{name} must be numeric, not boolean")
    try:
        result = float(value)
    except (TypeError, ValueError) as exc:
        raise IntervalBaselineContractError(f"{name} must be numeric") from exc
    if not math.isfinite(result) or result < 0.0:
        raise IntervalBaselineContractError(f"{name} must be finite and non-negative")
    return result


def _positive(value: object, *, name: str) -> float:
    result = _finite_nonnegative(value, name=name)
    if result <= 0.0:
        raise IntervalBaselineContractError(f"{name} must be positive")
    return result


def _log_survival_from_cumulative_hazard(cumulative_hazard: float) -> float:
    if not math.isfinite(cumulative_hazard) or cumulative_hazard < 0.0:
        raise IntervalBaselineContractError("cumulative hazard must be finite and non-negative")
    return -cumulative_hazard


def _log_difference(log_a: float, log_b: float) -> float:
    if log_b > log_a + 1e-12:
        raise IntervalBaselineContractError("survival must be non-increasing")
    if log_b == log_a:
        return float("-inf")
    return log_a + math.log1p(-math.exp(min(log_b - log_a, 0.0)))


def interval_ph_log_likelihood(
    cumulative_hazard: Callable[[float], float],
    *,
    linear_predictor: float,
    entry: float,
    left: float,
    right_or_censor: float,
    event: bool,
    origin: float = 0.0,
) -> float:
    """Return an interval-censored PH full log likelihood.

    The survival curve is ``S_i(t)=exp(-H_0(t) exp(eta_i))``.  Events use
    ``log(S(L)-S(R))-log(S(E))`` and right censoring uses
    ``log(S(C))-log(S(E))``.  ``E<=L<R`` is required for events and ``E<=C``
    for right censoring.
    """

    o = _finite_nonnegative(origin, name="origin")
    e = _finite_nonnegative(entry, name="entry")
    left_value = _finite_nonnegative(left, name="left")
    endpoint = _finite_nonnegative(right_or_censor, name="right_or_censor")
    if e < o:
        raise IntervalBaselineContractError("entry is before origin")
    if not math.isfinite(linear_predictor):
        raise IntervalBaselineContractError("linear_predictor must be finite")
    if event:
        if not e <= left_value < endpoint:
            raise IntervalBaselineContractError("event requires E <= L < R")
    elif endpoint != left_value or endpoint < e:
        raise IntervalBaselineContractError("right censor requires C == L and E <= C")

    multiplier = math.exp(linear_predictor)

    def log_survival(time: float) -> float:
        return _log_survival_from_cumulative_hazard(
            float(cumulative_hazard(time)) * multiplier
        )

    log_entry = log_survival(e)
    if not math.isfinite(log_entry):
        raise IntervalBaselineContractError("S(E) must be positive")
    log_left = log_survival(left_value)
    if event:
        log_right = log_survival(endpoint)
        return _log_difference(log_left, log_right) - log_entry
    return log_left - log_entry


def piecewise_exponential_interval_log_likelihood(
    rates: Sequence[float],
    edges: Sequence[float],
    *,
    linear_predictor: float,
    entry: float,
    left: float,
    right_or_censor: float,
    event: bool,
) -> float:
    """Evaluate a fixed-grid piecewise-exponential interval likelihood.

    The cumulative hazard integrates a constant rate through partial bins, so
    ``L`` and ``R`` need not lie exactly on an edge.  This is the A45R2
    discrete-time baseline contract; it is not a Cox/Breslow point-event
    approximation.
    """

    if len(edges) != len(rates) + 1 or len(rates) == 0:
        raise IntervalBaselineContractError("edges must have exactly one more item than rates")
    edge_values = tuple(_finite_nonnegative(value, name="edge") for value in edges)
    rate_values = tuple(_positive(value, name="rate") for value in rates)
    if any(right <= left for left, right in zip(edge_values, edge_values[1:])):
        raise IntervalBaselineContractError("edges must be strictly increasing")

    def cumulative_hazard(time: float) -> float:
        t = _finite_nonnegative(time, name="time")
        if t < edge_values[0] or t > edge_values[-1]:
            raise IntervalBaselineContractError("time is outside the fixed grid")
        total = 0.0
        for rate, lower, upper in zip(rate_values, edge_values, edge_values[1:], strict=True):
            total += rate * max(0.0, min(t, upper) - lower)
            if t <= upper:
                break
        return total

    endpoint = left if not event else right_or_censor
    return interval_ph_log_likelihood(
        cumulative_hazard,
        linear_predictor=linear_predictor,
        entry=entry,
        left=left,
        right_or_censor=endpoint,
        event=event,
    )
