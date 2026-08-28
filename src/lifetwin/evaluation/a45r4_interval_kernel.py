"""Forward A45R4 interval-survival kernel.

This module is deliberately data-independent.  It fixes two boundaries that
must be settled before a future source-level run:

* a fixed grid has finite rates for ``[edge[i], edge[i+1])`` and one
  *separate* rate for ``[edges[-1], infinity)``;
* delayed-entry interval observations may have ``L < E < R``.  The event
  probability is then evaluated from ``max(L, E)`` after conditioning on
  survival to ``E``.  Rows with ``E >= R`` are not identifiable and fail
  closed.

No project data, labels, or model fitting are accessed here.  The module is a
future, non-current candidate implementation; A44R2 remains the current
scientific state until a separate protocol authorizes a real run.
"""

from __future__ import annotations

import hashlib
import json
import math
from collections.abc import Callable, Sequence


class A45R4IntervalKernelError(ValueError):
    """Raised when a grid or delayed-entry row is not identifiable."""


KERNEL_VERSION = "A45R4R1_EXPLICIT_OVERFLOW_DELAYED_ENTRY_V1"


def _finite(value: object, *, name: str) -> float:
    if isinstance(value, bool):
        raise A45R4IntervalKernelError(f"{name} must be numeric, not boolean")
    try:
        result = float(value)
    except (TypeError, ValueError) as exc:
        raise A45R4IntervalKernelError(f"{name} must be numeric") from exc
    if not math.isfinite(result):
        raise A45R4IntervalKernelError(f"{name} must be finite")
    return result


def _nonnegative(value: object, *, name: str) -> float:
    result = _finite(value, name=name)
    if result < 0.0:
        raise A45R4IntervalKernelError(f"{name} must be non-negative")
    return result


def _boolean(value: object, *, name: str) -> bool:
    if not isinstance(value, bool):
        raise A45R4IntervalKernelError(f"{name} must be a JSON boolean")
    return value


def _validate_grid(
    edges: Sequence[float], finite_rates: Sequence[float], overflow_rate: float
) -> tuple[tuple[float, ...], tuple[float, ...], float]:
    if len(edges) < 2:
        raise A45R4IntervalKernelError("at least two finite grid edges are required")
    if len(finite_rates) != len(edges) - 1:
        raise A45R4IntervalKernelError(
            "finite_rates must have exactly one value per finite interval"
        )
    edge_values = tuple(_nonnegative(edge, name="edge") for edge in edges)
    if any(right <= left for left, right in zip(edge_values, edge_values[1:])):
        raise A45R4IntervalKernelError("edges must be strictly increasing")
    rate_values = tuple(_nonnegative(rate, name="finite_rate") for rate in finite_rates)
    overflow = _nonnegative(overflow_rate, name="overflow_rate")
    return edge_values, rate_values, overflow


def cumulative_hazard_with_explicit_overflow(
    time: float,
    edges: Sequence[float],
    finite_rates: Sequence[float],
    overflow_rate: float,
) -> float:
    """Integrate a piecewise-constant hazard with an explicit last rate.

    ``finite_rates[i]`` applies only to ``[edges[i], edges[i+1])``.  The
    separate ``overflow_rate`` starts exactly at ``edges[-1]``.  In
    particular, evaluating at the final edge adds no overflow exposure.
    """

    edge_values, rate_values, overflow = _validate_grid(
        edges, finite_rates, overflow_rate
    )
    t = _finite(time, name="time")
    if t < edge_values[0]:
        raise A45R4IntervalKernelError("time is before the grid origin")

    total = 0.0
    for left, right, rate in zip(
        edge_values[:-1], edge_values[1:], rate_values, strict=True
    ):
        if t <= left:
            break
        total += (min(t, right) - left) * rate
        if t <= right:
            return total
    if t > edge_values[-1]:
        total += (t - edge_values[-1]) * overflow
    return total


def grid_contract_digest(
    edges: Sequence[float], *, source_family: str, overflow_label: str = "[last_edge,infinity)"
) -> str:
    """Return a stable digest for the coordinate contract, not fitted rates."""

    if not isinstance(source_family, str) or not source_family.strip():
        raise A45R4IntervalKernelError("source_family must be a non-empty string")
    edge_values = tuple(_nonnegative(edge, name="edge") for edge in edges)
    if len(edge_values) < 2 or any(
        right <= left for left, right in zip(edge_values, edge_values[1:])
    ):
        raise A45R4IntervalKernelError("edges must be strictly increasing")
    payload = {
        "kernel_version": KERNEL_VERSION,
        "source_family": source_family,
        "edges": edge_values,
        "finite_interval_convention": "[edge_i, edge_i+1)",
        "overflow_interval": overflow_label,
    }
    encoded = json.dumps(payload, sort_keys=True, separators=(",", ":")).encode(
        "utf-8"
    )
    return hashlib.sha256(encoded).hexdigest()


def _log_survival(
    cumulative_hazard: Callable[[float], float], time: float, multiplier: float
) -> float:
    try:
        hazard = float(cumulative_hazard(time))
    except (TypeError, ValueError, OverflowError) as exc:
        raise A45R4IntervalKernelError("cumulative hazard is not numeric") from exc
    if not math.isfinite(hazard) or hazard < 0.0:
        raise A45R4IntervalKernelError(
            "cumulative hazard must be finite and non-negative"
        )
    log_survival = -hazard * multiplier
    if not math.isfinite(log_survival):
        raise A45R4IntervalKernelError("survival exponent is not finite")
    return log_survival


def _log_difference(log_a: float, log_b: float) -> float:
    """Stable ``log(exp(log_a)-exp(log_b))`` for ``log_a >= log_b``."""

    delta = log_b - log_a
    if delta > 1e-12:
        raise A45R4IntervalKernelError("survival probability increases over event interval")
    if delta >= 0.0:
        return float("-inf")
    return log_a + math.log(-math.expm1(delta))


def delayed_entry_interval_probability(
    cumulative_hazard: Callable[[float], float],
    *,
    linear_predictor: float,
    entry: float,
    left: float,
    right_or_censor: float,
    event: bool,
    origin: float = 0.0,
) -> float:
    """Return an interval/right-censor probability conditional on entry.

    For an event observed in ``(L, R]`` the admissible interval after delayed
    entry is ``(max(L, E), R]`` and the probability is
    ``[S(max(L,E)) - S(R)] / S(E)``.  Right censoring at ``C`` uses
    ``S(C) / S(E)`` and requires ``C >= E``.  The function intentionally
    rejects ``E >= R`` because no event probability is observable after entry.
    """

    o = _nonnegative(origin, name="origin")
    e = _nonnegative(entry, name="entry")
    left_value = _nonnegative(left, name="left")
    endpoint = _nonnegative(right_or_censor, name="right_or_censor")
    eta = _finite(linear_predictor, name="linear_predictor")
    event = _boolean(event, name="event")
    if e < o or left_value < o or endpoint < o:
        raise A45R4IntervalKernelError("times must be on or after origin")
    try:
        multiplier = math.exp(eta)
    except OverflowError as exc:
        raise A45R4IntervalKernelError("linear_predictor exponent is not finite") from exc
    if not math.isfinite(multiplier):
        raise A45R4IntervalKernelError("linear_predictor exponent is not finite")

    log_survival_entry = _log_survival(cumulative_hazard, e, multiplier)
    if not math.isfinite(log_survival_entry):
        raise A45R4IntervalKernelError("S(E) must be positive")

    if event:
        if not left_value < endpoint:
            raise A45R4IntervalKernelError("event requires L < R")
        if e >= endpoint:
            raise A45R4IntervalKernelError("event is not observable when E >= R")
        effective_left = max(left_value, e)
        log_survival_left = _log_survival(
            cumulative_hazard, effective_left, multiplier
        )
        log_survival_right = _log_survival(
            cumulative_hazard, endpoint, multiplier
        )
        log_numerator = _log_difference(log_survival_left, log_survival_right)
    else:
        if endpoint != left_value:
            raise A45R4IntervalKernelError("right censor requires C == L")
        if endpoint < e:
            raise A45R4IntervalKernelError("right censor requires C >= E")
        log_numerator = _log_survival(cumulative_hazard, endpoint, multiplier)

    log_probability = log_numerator - log_survival_entry
    if log_probability > 1e-12:
        raise A45R4IntervalKernelError(
            "entry-conditioned probability must lie in [0, 1]"
        )
    if log_probability == float("-inf"):
        return 0.0
    return min(1.0, max(0.0, math.exp(log_probability)))


def delayed_entry_interval_log_likelihood(
    cumulative_hazard: Callable[[float], float],
    *,
    linear_predictor: float,
    entry: float,
    left: float,
    right_or_censor: float,
    event: bool,
    origin: float = 0.0,
) -> float:
    """Return ``log(delayed_entry_interval_probability(...))``."""

    o = _nonnegative(origin, name="origin")
    e = _nonnegative(entry, name="entry")
    left_value = _nonnegative(left, name="left")
    endpoint = _nonnegative(right_or_censor, name="right_or_censor")
    eta = _finite(linear_predictor, name="linear_predictor")
    event = _boolean(event, name="event")
    if e < o or left_value < o or endpoint < o:
        raise A45R4IntervalKernelError("times must be on or after origin")
    try:
        multiplier = math.exp(eta)
    except OverflowError as exc:
        raise A45R4IntervalKernelError("linear_predictor exponent is not finite") from exc
    if not math.isfinite(multiplier):
        raise A45R4IntervalKernelError("linear_predictor exponent is not finite")
    log_entry = _log_survival(cumulative_hazard, e, multiplier)
    if not math.isfinite(log_entry):
        raise A45R4IntervalKernelError("S(E) must be positive")
    if event:
        if not left_value < endpoint:
            raise A45R4IntervalKernelError("event requires L < R")
        if e >= endpoint:
            raise A45R4IntervalKernelError("event is not observable when E >= R")
        log_left = _log_survival(cumulative_hazard, max(left_value, e), multiplier)
        log_right = _log_survival(cumulative_hazard, endpoint, multiplier)
        log_numerator = _log_difference(log_left, log_right)
    else:
        if endpoint != left_value:
            raise A45R4IntervalKernelError("right censor requires C == L")
        if endpoint < e:
            raise A45R4IntervalKernelError("right censor requires C >= E")
        log_numerator = _log_survival(cumulative_hazard, endpoint, multiplier)
    log_probability = log_numerator - log_entry
    if log_probability > 1e-12:
        raise A45R4IntervalKernelError(
            "entry-conditioned probability must lie in [0, 1]"
        )
    return log_probability


def piecewise_exponential_delayed_entry_log_likelihood(
    finite_rates: Sequence[float],
    edges: Sequence[float],
    overflow_rate: float,
    *,
    linear_predictor: float,
    entry: float,
    left: float,
    right_or_censor: float,
    event: bool,
) -> float:
    """Evaluate delayed-entry likelihood on the explicit-overflow grid."""

    # Validate once before the callable is used so malformed grids fail before
    # any endpoint branch is evaluated.
    _validate_grid(edges, finite_rates, overflow_rate)
    return delayed_entry_interval_log_likelihood(
        lambda time: cumulative_hazard_with_explicit_overflow(
            time, edges, finite_rates, overflow_rate
        ),
        linear_predictor=linear_predictor,
        entry=entry,
        left=left,
        right_or_censor=right_or_censor,
        event=event,
    )


__all__ = [
    "A45R4IntervalKernelError",
    "KERNEL_VERSION",
    "cumulative_hazard_with_explicit_overflow",
    "delayed_entry_interval_log_likelihood",
    "delayed_entry_interval_probability",
    "grid_contract_digest",
    "piecewise_exponential_delayed_entry_log_likelihood",
]
