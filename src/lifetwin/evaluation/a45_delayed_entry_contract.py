"""Data-independent delayed-entry interval likelihood contract.

This module is deliberately small and does not read battery data or fit a
model.  It makes the A45R1 boundary cases executable: an event interval is
only scoreable when ``O <= E <= L < R``; an entry point inside the interval is
not silently replaced by ``max(E, L)``.  That distinction is important for a
sparse inspection process because the first post-landmark confirmation can
otherwise create a delayed-entry/interval overlap that is not identified by
the ordinary ``S(L)-S(R)`` term.
"""

from __future__ import annotations

from dataclasses import dataclass
import math
from typing import Callable


SurvivalFunction = Callable[[float], float]


class DelayedEntryContractError(ValueError):
    """Raised when a delayed-entry row is not identified by A45R1."""


@dataclass(frozen=True)
class DelayedEntryScore:
    status: str
    entry: float
    left: float
    right_or_censor: float
    survival_at_entry: float
    numerator: float
    likelihood: float


def _finite_nonnegative(value: object, *, name: str) -> float:
    if isinstance(value, bool):
        raise DelayedEntryContractError(f"{name} must be numeric, not boolean")
    try:
        normalized = float(value)
    except (TypeError, ValueError) as exc:
        raise DelayedEntryContractError(f"{name} must be numeric") from exc
    if not math.isfinite(normalized) or normalized < 0.0:
        raise DelayedEntryContractError(f"{name} must be finite and non-negative")
    return normalized


def _survival(value: object, *, name: str) -> float:
    try:
        normalized = float(value)
    except (TypeError, ValueError) as exc:
        raise DelayedEntryContractError(f"{name} must be numeric") from exc
    if not math.isfinite(normalized) or not 0.0 <= normalized <= 1.0:
        raise DelayedEntryContractError(f"{name} must lie in [0, 1]")
    return normalized


def _evaluate_survival(fn: SurvivalFunction, time: float) -> float:
    try:
        value = fn(time)
    except Exception as exc:  # pragma: no cover - defensive boundary
        raise DelayedEntryContractError("survival function evaluation failed") from exc
    return _survival(value, name=f"S({time:g})")


def classify_interval_entry(entry: float, left: float, right: float) -> str:
    """Return the frozen A45R1 relation between E and (L, R]."""

    e = _finite_nonnegative(entry, name="entry")
    left_value = _finite_nonnegative(left, name="left")
    right_value = _finite_nonnegative(right, name="right")
    if not left_value < right_value:
        raise DelayedEntryContractError("interval requires left < right")
    if e <= left_value:
        return "entry_at_or_before_left"
    if e < right_value:
        return "entry_inside_interval"
    return "entry_at_or_after_right"


def score_interval_event(
    entry: float,
    left: float,
    right: float,
    survival: SurvivalFunction,
    *,
    origin: float = 0.0,
) -> DelayedEntryScore:
    """Score ``(L, R]`` conditional on survival through ``E``.

    ``L < E < R`` and ``E >= R`` are rejected instead of being repaired.  The
    latter is a qualification problem, not a numerical corner case.
    """

    o = _finite_nonnegative(origin, name="origin")
    e = _finite_nonnegative(entry, name="entry")
    left_value = _finite_nonnegative(left, name="left")
    right_value = _finite_nonnegative(right, name="right")
    if e < o:
        raise DelayedEntryContractError("entry is before coordinate origin")
    relation = classify_interval_entry(e, left_value, right_value)
    if relation == "entry_inside_interval":
        raise DelayedEntryContractError("entry_inside_interval: do not replace L by max(E,L)")
    if relation == "entry_at_or_after_right":
        raise DelayedEntryContractError("entry_at_or_after_right")
    s_e = _evaluate_survival(survival, e)
    s_l = _evaluate_survival(survival, left_value)
    s_r = _evaluate_survival(survival, right_value)
    if s_e <= 0.0:
        raise DelayedEntryContractError("S(E) must be positive")
    numerator = s_l - s_r
    if numerator < -1e-12:
        raise DelayedEntryContractError("survival must be non-increasing")
    numerator = max(numerator, 0.0)
    if numerator > s_e + 1e-12:
        raise DelayedEntryContractError("interval mass exceeds S(E)")
    likelihood = numerator / s_e
    if not 0.0 <= likelihood <= 1.0 + 1e-12:
        raise DelayedEntryContractError("interval likelihood is outside [0, 1]")
    return DelayedEntryScore(
        status="interval_scored",
        entry=e,
        left=left_value,
        right_or_censor=right_value,
        survival_at_entry=s_e,
        numerator=numerator,
        likelihood=min(likelihood, 1.0),
    )


def score_right_censor(
    entry: float,
    censor: float,
    survival: SurvivalFunction,
    *,
    origin: float = 0.0,
) -> DelayedEntryScore:
    """Score ``T > C`` conditional on ``T > E``."""

    o = _finite_nonnegative(origin, name="origin")
    e = _finite_nonnegative(entry, name="entry")
    c = _finite_nonnegative(censor, name="censor")
    if e < o:
        raise DelayedEntryContractError("entry is before coordinate origin")
    if c < e:
        raise DelayedEntryContractError("censor_before_entry")
    s_e = _evaluate_survival(survival, e)
    s_c = _evaluate_survival(survival, c)
    if s_e <= 0.0:
        raise DelayedEntryContractError("S(E) must be positive")
    likelihood = s_c / s_e
    if not 0.0 <= likelihood <= 1.0 + 1e-12:
        raise DelayedEntryContractError("right-censor likelihood is outside [0, 1]")
    return DelayedEntryScore(
        status="right_censor_scored",
        entry=e,
        left=c,
        right_or_censor=c,
        survival_at_entry=s_e,
        numerator=s_c,
        likelihood=min(likelihood, 1.0),
    )
