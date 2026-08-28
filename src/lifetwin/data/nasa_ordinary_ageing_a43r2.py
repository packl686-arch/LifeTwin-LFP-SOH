from __future__ import annotations

from dataclasses import dataclass
from math import isfinite
from statistics import median
from typing import Iterable, Mapping, Sequence


@dataclass(frozen=True)
class A43R2CellSummary:
    cell_id: str
    terminal_reason: str
    raw_operation_count: int
    discharge_observation_count: int
    valid_capacity_count: int
    invalid_capacity_count: int
    official_cycle_number_count: int
    reference_observation_count: int
    single_crossing: bool
    persistence_confirmed: bool
    recovery_after_single_crossing: bool
    interval_width: int | None


def _finite_positive(value: object) -> float | None:
    if isinstance(value, bool):
        return None
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    return number if isfinite(number) and number > 0.0 else None


def derive_observation_summary(cell_id: str, operations: Sequence[Mapping[str, object]]) -> A43R2CellSummary:
    discharge: list[tuple[int, float, int | None]] = []
    raw_operation_count = len(operations)
    official_count = 0
    for raw_index, operation in enumerate(operations, start=1):
        if str(operation.get("type", "")).strip().lower() != "discharge":
            continue
        official = operation.get("official_cycle_number")
        official_index: int | None = None
        if isinstance(official, int) and not isinstance(official, bool) and official >= 0:
            official_index = official
            official_count += 1
        discharge.append((raw_index, float("nan"), official_index))
        capacity = _finite_positive(operation.get("capacity"))
        if capacity is not None:
            discharge[-1] = (raw_index, capacity, official_index)

    valid = [(index + 1, value, official) for index, (_, value, official) in enumerate(discharge) if isfinite(value) and value > 0.0]
    invalid = len(discharge) - len(valid)
    reference = [value for position, value, _ in valid if position <= 10]
    base = {
        "cell_id": cell_id,
        "raw_operation_count": raw_operation_count,
        "discharge_observation_count": len(discharge),
        "valid_capacity_count": len(valid),
        "invalid_capacity_count": invalid,
        "official_cycle_number_count": official_count,
        "reference_observation_count": len(reference),
        "single_crossing": False,
        "persistence_confirmed": False,
        "recovery_after_single_crossing": False,
        "interval_width": None,
    }
    if len(reference) < 10:
        return A43R2CellSummary(terminal_reason="reference_incomplete", **base)
    threshold = 0.8 * median(reference)
    landmark = next((value for position, value, _ in valid if position == 100), None)
    if landmark is None:
        return A43R2CellSummary(terminal_reason="landmark_unavailable", **base)
    if landmark <= threshold:
        return A43R2CellSummary(terminal_reason="already_failed_before_diagnostic_index", **base)
    post = [(position, value) for position, value, _ in valid if position > 100]
    if not post:
        return A43R2CellSummary(terminal_reason="no_post_diagnostic_followup", **base)
    crossing = next((index for index, (_, value) in enumerate(post) if value <= threshold), None)
    if crossing is None:
        return A43R2CellSummary(terminal_reason="right_censored", **base)
    crossing_position = post[crossing][0]
    consecutive = crossing + 1 < len(post) and post[crossing + 1][1] <= threshold
    recovered = any(value > threshold for _, value in post[crossing + 1 :])
    previous_above = [position for position, value, _ in valid if 100 < position < crossing_position and value > threshold]
    left = previous_above[-1] if previous_above else 100
    return A43R2CellSummary(
        terminal_reason="persistence_confirmed_event" if consecutive else "single_crossing_event",
        single_crossing=True,
        persistence_confirmed=consecutive,
        recovery_after_single_crossing=recovered,
        interval_width=crossing_position - left,
        **{key: value for key, value in base.items() if key not in {"single_crossing", "persistence_confirmed", "recovery_after_single_crossing", "interval_width"}},
    )


def summarize_observation_flow(rows: Iterable[A43R2CellSummary]) -> dict[str, object]:
    values = list(rows)
    widths = [row.interval_width for row in values if row.interval_width is not None]
    terminal: dict[str, int] = {}
    for row in values:
        terminal[row.terminal_reason] = terminal.get(row.terminal_reason, 0) + 1
    return {
        "unique_cell_count": len(values),
        "terminal_reason_counts": terminal,
        "single_crossing_count": sum(row.single_crossing for row in values),
        "persistence_confirmed_event_count": sum(row.persistence_confirmed for row in values),
        "recovery_after_single_crossing_count": sum(row.recovery_after_single_crossing for row in values),
        "coordinate_mapping": {
            "raw_operation_count": sum(row.raw_operation_count for row in values),
            "discharge_observation_count": sum(row.discharge_observation_count for row in values),
            "official_cycle_number_available_cell_count": sum(row.official_cycle_number_count > 0 for row in values),
            "official_cycle_number_scalar_count": sum(row.official_cycle_number_count for row in values),
        },
        "interval_width_summary": {
            "count": len(widths),
            "median": median(widths) if widths else None,
            "max": max(widths) if widths else None,
        },
    }
