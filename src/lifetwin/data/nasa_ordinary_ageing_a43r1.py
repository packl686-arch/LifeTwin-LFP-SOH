from __future__ import annotations

from dataclasses import dataclass
from math import isfinite
from statistics import median
from typing import Iterable, Mapping, Sequence


@dataclass(frozen=True)
class A43R1CellSummary:
    cell_id: str
    terminal_reason: str
    discharge_observation_count: int
    valid_capacity_count: int
    invalid_capacity_count: int
    reference_observation_count: int
    at_risk: bool
    interval_event: bool
    right_censored: bool
    no_post_landmark_followup: bool
    recovery_after_first_crossing: bool
    interval_width: int | None


def _finite_positive(value: object) -> float | None:
    if isinstance(value, bool):
        return None
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    return number if isfinite(number) and number > 0.0 else None


def derive_cell_summary(
    cell_id: str,
    discharge_cycles: Sequence[Mapping[str, object] | tuple[object, object]],
    *,
    landmark_position: int = 100,
) -> A43R1CellSummary:
    """Derive an aggregate-only endpoint flow from ordered discharge cycles.

    The sequence coordinate is the order of discharge observations, not a claim about
    physical cycle number. Invalid capacities retain their position but cannot serve as
    a reference, landmark, event, or censoring observation.
    """
    valid: list[tuple[int, float]] = []
    invalid = 0
    for position, cycle in enumerate(discharge_cycles, start=1):
        if isinstance(cycle, Mapping):
            raw = cycle.get("capacity")
        else:
            raw = cycle[1]
        capacity = _finite_positive(raw)
        if capacity is None:
            invalid += 1
            continue
        valid.append((position, capacity))

    reference_values = [value for position, value in valid if position <= 10]
    base = {
        "cell_id": cell_id,
        "discharge_observation_count": len(discharge_cycles),
        "valid_capacity_count": len(valid),
        "invalid_capacity_count": invalid,
        "reference_observation_count": len(reference_values),
    }
    if len(reference_values) < 10:
        return A43R1CellSummary(terminal_reason="reference_incomplete", at_risk=False, interval_event=False, right_censored=False, no_post_landmark_followup=False, recovery_after_first_crossing=False, interval_width=None, **base)
    threshold = 0.8 * median(reference_values)
    landmark = next((value for position, value in valid if position == landmark_position), None)
    if landmark is None:
        return A43R1CellSummary(terminal_reason="landmark_unavailable", at_risk=False, interval_event=False, right_censored=False, no_post_landmark_followup=False, recovery_after_first_crossing=False, interval_width=None, **base)
    if landmark <= threshold:
        return A43R1CellSummary(terminal_reason="already_failed_before_landmark", at_risk=False, interval_event=False, right_censored=False, no_post_landmark_followup=False, recovery_after_first_crossing=False, interval_width=None, **base)
    post = [(position, value) for position, value in valid if position > landmark_position]
    if not post:
        return A43R1CellSummary(terminal_reason="no_post_landmark_followup", at_risk=True, interval_event=False, right_censored=False, no_post_landmark_followup=True, recovery_after_first_crossing=False, interval_width=None, **base)
    crossing_index = next((index for index, (_, value) in enumerate(post) if value <= threshold), None)
    if crossing_index is None:
        return A43R1CellSummary(terminal_reason="right_censored", at_risk=True, interval_event=False, right_censored=True, no_post_landmark_followup=False, recovery_after_first_crossing=False, interval_width=None, **base)
    crossing_position = post[crossing_index][0]
    prior_above = [position for position, value in valid if landmark_position < position < crossing_position and value > threshold]
    left = prior_above[-1] if prior_above else landmark_position
    recovery = any(value > threshold for _, value in post[crossing_index + 1 :])
    return A43R1CellSummary(
        terminal_reason="interval_event",
        at_risk=True,
        interval_event=True,
        right_censored=False,
        no_post_landmark_followup=False,
        recovery_after_first_crossing=recovery,
        interval_width=crossing_position - left,
        **base,
    )


def summarize_flow(summaries: Iterable[A43R1CellSummary]) -> dict[str, object]:
    rows = list(summaries)
    terminal = {}
    for row in rows:
        terminal[row.terminal_reason] = terminal.get(row.terminal_reason, 0) + 1
    widths = [row.interval_width for row in rows if row.interval_width is not None]
    return {
        "unique_cell_count": len(rows),
        "terminal_reason_counts": terminal,
        "at_risk_count": sum(row.at_risk for row in rows),
        "interval_event_count": sum(row.interval_event for row in rows),
        "right_censored_count": sum(row.right_censored for row in rows),
        "no_post_landmark_followup_count": sum(row.no_post_landmark_followup for row in rows),
        "recovery_after_first_crossing_count": sum(row.recovery_after_first_crossing for row in rows),
        "interval_width_summary": {
            "count": len(widths),
            "median": median(widths) if widths else None,
            "max": max(widths) if widths else None,
        },
    }
