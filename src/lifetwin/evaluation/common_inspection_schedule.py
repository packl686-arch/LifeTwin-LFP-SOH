"""Outcome-free row selection for a common inspection-schedule sensitivity."""

from __future__ import annotations

import hashlib
import json
import math
from dataclasses import dataclass
from typing import Sequence


SUPPORT_MINIMUM = 1
SUPPORT_MAXIMUM = 10_000
WINDOW_WIDTH = 50
FROZEN_OFFSETS = (0, 25)


class CommonInspectionScheduleError(ValueError):
    """Raised when a coordinate sequence cannot enter the frozen sensitivity."""


@dataclass(frozen=True)
class CommonScheduleSelection:
    """Outcome-free indexes and diagnostics for one frozen offset."""

    offset: int
    selected_indexes: tuple[int, ...]
    selected_coordinates: tuple[int, ...]
    window_end_coordinates: tuple[int, ...]
    missing_window_count: int
    selection_sha256: str


def schedule_boundaries(offset: int) -> tuple[int, ...]:
    """Return fixed window ends without reading observations or outcomes."""

    if isinstance(offset, bool) or offset not in FROZEN_OFFSETS:
        raise CommonInspectionScheduleError("offset is not one of the frozen values")
    if offset == 0:
        return tuple(range(WINDOW_WIDTH, SUPPORT_MAXIMUM + 1, WINDOW_WIDTH))
    boundaries = [offset]
    boundaries.extend(range(offset + WINDOW_WIDTH, SUPPORT_MAXIMUM, WINDOW_WIDTH))
    if boundaries[-1] != SUPPORT_MAXIMUM:
        boundaries.append(SUPPORT_MAXIMUM)
    return tuple(boundaries)


def _exact_coordinate(value: object) -> int:
    if isinstance(value, bool):
        raise CommonInspectionScheduleError("Boolean coordinates are forbidden")
    try:
        numeric = float(value)
    except (TypeError, ValueError) as error:
        raise CommonInspectionScheduleError("coordinates must be numeric") from error
    if not math.isfinite(numeric) or numeric != math.floor(numeric):
        raise CommonInspectionScheduleError("coordinates must be finite integers")
    coordinate = int(numeric)
    if coordinate < SUPPORT_MINIMUM or coordinate > SUPPORT_MAXIMUM:
        raise CommonInspectionScheduleError("coordinate is outside frozen support")
    return coordinate


def select_common_schedule(
    coordinates: Sequence[object],
    *,
    offset: int,
) -> CommonScheduleSelection:
    """Select the last recorded coordinate in each fixed window.

    No capacity, threshold, event, censor or follow-up value is accepted by the
    interface, so those values cannot influence the selected row indexes.
    """

    parsed = tuple(_exact_coordinate(value) for value in coordinates)
    if not parsed:
        raise CommonInspectionScheduleError("at least one inspection is required")
    if any(right <= left for left, right in zip(parsed, parsed[1:])):
        raise CommonInspectionScheduleError("coordinates must be strictly increasing")
    boundaries = schedule_boundaries(offset)
    selected_indexes: list[int] = []
    selected_coordinates: list[int] = []
    selected_windows: list[int] = []
    cursor = 0
    previous_boundary = 0
    missing = 0
    for boundary in boundaries:
        candidates: list[int] = []
        while cursor < len(parsed) and parsed[cursor] <= boundary:
            if parsed[cursor] > previous_boundary:
                candidates.append(cursor)
            cursor += 1
        if candidates:
            chosen = candidates[-1]
            selected_indexes.append(chosen)
            selected_coordinates.append(parsed[chosen])
            selected_windows.append(boundary)
        else:
            missing += 1
        previous_boundary = boundary
        if cursor >= len(parsed) and previous_boundary >= parsed[-1]:
            break

    canonical = json.dumps(
        {
            "offset": offset,
            "selected_indexes": selected_indexes,
            "selected_coordinates": selected_coordinates,
            "window_end_coordinates": selected_windows,
        },
        sort_keys=True,
        separators=(",", ":"),
    ).encode("utf-8")
    return CommonScheduleSelection(
        offset=offset,
        selected_indexes=tuple(selected_indexes),
        selected_coordinates=tuple(selected_coordinates),
        window_end_coordinates=tuple(selected_windows),
        missing_window_count=missing,
        selection_sha256=hashlib.sha256(canonical).hexdigest(),
    )
