"""Source-specific coarsening of already released development endpoints.

This audit operates only on observation-defined endpoint coordinates.  It
does not claim that a numeric step of 100 has the same physical meaning across
MATR, ISU, and Michigan.  Its purpose is to quantify, within each source, how
an externally fixed inspection grid changes interval widths while preserving
the event/censor flow.
"""

from __future__ import annotations

from collections import Counter
from collections.abc import Iterable
import hashlib
import json
import math
import statistics
from typing import Any

from lifetwin.evaluation.inspection_schedule_sensitivity import (
    InspectionSchedule,
    ObservedInterval,
    coarsen_interval_to_schedule,
)


class SourceEndpointCoarseningError(ValueError):
    pass


def iter_json_objects(text: str) -> Iterable[dict[str, Any]]:
    decoder = json.JSONDecoder()
    index = 0
    while index < len(text):
        while index < len(text) and text[index].isspace():
            index += 1
        if index >= len(text):
            break
        try:
            value, index = decoder.raw_decode(text, index)
        except json.JSONDecodeError as exc:
            raise SourceEndpointCoarseningError("endpoint release is not valid JSON objects") from exc
        if not isinstance(value, dict):
            raise SourceEndpointCoarseningError("endpoint release contains a non-object")
        yield value


def _identifier(value: object, *, name: str) -> str:
    if not isinstance(value, str) or not value.strip() or value != value.strip():
        raise SourceEndpointCoarseningError(f"{name} must be a non-empty trimmed string")
    return value


def _strict_bool(value: object, *, name: str) -> bool:
    if not isinstance(value, bool):
        raise SourceEndpointCoarseningError(f"{name} must be a JSON boolean")
    return value


def _finite(value: object, *, name: str) -> float:
    if isinstance(value, bool):
        raise SourceEndpointCoarseningError(f"{name} must be numeric, not boolean")
    try:
        result = float(value)
    except (TypeError, ValueError) as exc:
        raise SourceEndpointCoarseningError(f"{name} must be numeric") from exc
    if not math.isfinite(result):
        raise SourceEndpointCoarseningError(f"{name} must be finite")
    return result


def _quantiles(values: list[float]) -> dict[str, float | None]:
    if not values:
        return {"mean": None, "median": None, "q90": None, "max": None}
    ordered = sorted(values)
    q90_index = min(len(ordered) - 1, math.ceil(0.9 * len(ordered)) - 1)
    return {
        "mean": math.fsum(ordered) / len(ordered),
        "median": float(statistics.median(ordered)),
        "q90": float(ordered[q90_index]),
        "max": float(ordered[-1]),
    }


def _primary_rows(records: Iterable[dict[str, Any]]) -> list[dict[str, Any]]:
    rows = [row for row in records if row.get("endpoint_variant_id") == "primary_80"]
    if not rows:
        raise SourceEndpointCoarseningError("primary_80 endpoint release is empty")
    return rows


def coarsen_source_endpoints(
    records: Iterable[dict[str, Any]],
    *,
    source_family_id: str,
    target_schedule: InspectionSchedule,
) -> dict[str, object]:
    """Return aggregate-only source-specific coarsening diagnostics."""

    source = _identifier(source_family_id, name="source_family_id")
    rows = _primary_rows(records)
    identities: set[str] = set()
    terminal_reasons: Counter[str] = Counter()
    raw_widths: list[float] = []
    coarse_widths: list[float] = []
    censor_shifts: list[float] = []
    raw_overlap_count = 0
    coarse_overlap_count = 0
    events = 0
    censors = 0
    nonrisk = 0
    digest_rows: list[dict[str, object]] = []

    for row in rows:
        if row.get("source_family_id") != source:
            raise SourceEndpointCoarseningError("endpoint source_family_id mismatch")
        cell = _identifier(row.get("anonymous_cell_key"), name="anonymous_cell_key")
        if cell in identities:
            raise SourceEndpointCoarseningError("duplicate primary endpoint identity")
        identities.add(cell)
        at_risk = _strict_bool(row.get("at_risk"), name="at_risk")
        terminal_reason = _identifier(row.get("terminal_reason"), name="terminal_reason")
        terminal_reasons[terminal_reason] += 1
        if not at_risk:
            nonrisk += 1
            digest_rows.append(
                {"anonymous_cell_key": cell, "at_risk": False, "terminal_reason": terminal_reason}
            )
            continue

        landmark = _finite(row.get("landmark_coordinate"), name="landmark_coordinate")
        entry_absolute = _finite(
            row.get("entry_absolute_coordinate"), name="entry_absolute_coordinate"
        )
        entry_remaining = _finite(
            row.get("entry_remaining_coordinate"), name="entry_remaining_coordinate"
        )
        if entry_remaining < 0.0 or abs((entry_absolute - landmark) - entry_remaining) > 1e-9:
            raise SourceEndpointCoarseningError("entry absolute/remaining coordinates disagree")
        event = _strict_bool(row.get("event_observed"), name="event_observed")
        if event:
            if row.get("censor_type") != "interval":
                raise SourceEndpointCoarseningError("event row censor_type mismatch")
            left = _finite(row.get("left_bound_coordinate"), name="left_bound_coordinate") - landmark
            right = _finite(row.get("right_bound_coordinate"), name="right_bound_coordinate") - landmark
            raw = ObservedInterval(True, entry_remaining, left, right)
            events += 1
            raw_widths.append(right - left)
        else:
            if row.get("censor_type") != "right":
                raise SourceEndpointCoarseningError("censor row censor_type mismatch")
            censor = _finite(row.get("right_censor_bound"), name="right_censor_bound") - landmark
            raw = ObservedInterval(False, entry_remaining, censor, censor)
            censors += 1

        coarse = coarsen_interval_to_schedule(raw, target_schedule)
        if raw.event:
            coarse_widths.append(coarse.right_or_censor - coarse.left)
            raw_overlap_count += int(raw.left < raw.entry < raw.right_or_censor)
            coarse_overlap_count += int(
                coarse.left < coarse.entry < coarse.right_or_censor
            )
        else:
            censor_shifts.append(raw.left - coarse.left)
        digest_rows.append(
            {
                "anonymous_cell_key": cell,
                "at_risk": True,
                "event": coarse.event,
                "entry": coarse.entry,
                "left": coarse.left,
                "right_or_censor": coarse.right_or_censor,
            }
        )

    if len(rows) != nonrisk + events + censors:
        raise SourceEndpointCoarseningError("ITT flow conservation failed")
    digest_payload = {
        "source_family_id": source,
        "schedule_sha256": target_schedule.digest(),
        "rows": sorted(digest_rows, key=lambda item: str(item["anonymous_cell_key"])),
    }
    digest = hashlib.sha256(
        json.dumps(
            digest_payload,
            sort_keys=True,
            separators=(",", ":"),
            allow_nan=False,
        ).encode("utf-8")
    ).hexdigest()
    return {
        "source_family_id": source,
        "primary_endpoint_rows": len(rows),
        "unique_anonymous_cells": len(identities),
        "nonrisk_or_nonevaluable_rows": nonrisk,
        "at_risk": events + censors,
        "interval_events": events,
        "right_censored": censors,
        "terminal_reason_counts": dict(sorted(terminal_reasons.items())),
        "raw_event_interval_width": _quantiles(raw_widths),
        "coarsened_event_interval_width": _quantiles(coarse_widths),
        "right_censor_backward_shift": _quantiles(censor_shifts),
        "raw_L_lt_E_lt_R_count": raw_overlap_count,
        "coarsened_L_lt_E_lt_R_count": coarse_overlap_count,
        "target_schedule_id": target_schedule.schedule_id,
        "target_schedule_sha256": target_schedule.digest(),
        "coarsened_row_digest_sha256": digest,
        "event_censor_flow_preserved": True,
        "individual_rows_exported": False,
        "interpretation": (
            "source-specific numeric-coordinate coarsening only; numeric step size is "
            "not assumed physically exchangeable across sources"
        ),
    }


__all__ = [
    "SourceEndpointCoarseningError",
    "coarsen_source_endpoints",
    "iter_json_objects",
]
