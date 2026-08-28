"""A55R1 forward correction for source-specific endpoint coarsening.

The original A55 failed when a delayed-entry right-censored row had no visit
on the step-100 grid at or after entry.  A55R1 keeps the frozen grid and the
raw ITT event/censor flow, but reports such rows as an explicit coarsening-
nonevaluable category.  It never silently removes them from the raw cohort.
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
    InspectionScheduleError,
    ObservedInterval,
    coarsen_interval_to_schedule,
)
from lifetwin.evaluation.source_specific_endpoint_coarsening import (
    SourceEndpointCoarseningError,
)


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


def coarsen_source_endpoints_r1(
    records: Iterable[dict[str, Any]],
    *,
    source_family_id: str,
    target_schedule: InspectionSchedule,
) -> dict[str, object]:
    """Return aggregate-only coarsening with explicit nonevaluable rows."""

    source = _identifier(source_family_id, name="source_family_id")
    rows = [row for row in records if row.get("endpoint_variant_id") == "primary_80"]
    if not rows:
        raise SourceEndpointCoarseningError("primary_80 endpoint release is empty")
    identities: set[str] = set()
    terminal_reasons: Counter[str] = Counter()
    raw_widths: list[float] = []
    coarse_widths: list[float] = []
    censor_shifts: list[float] = []
    raw_overlap_count = 0
    coarse_overlap_count = 0
    raw_events = 0
    raw_censors = 0
    nonrisk = 0
    coarsened_events = 0
    coarsened_censors = 0
    no_post_entry_visit = 0
    digest_rows: list[dict[str, object]] = []

    for row in rows:
        if row.get("source_family_id") != source:
            raise SourceEndpointCoarseningError("endpoint source_family_id mismatch")
        cell = _identifier(row.get("anonymous_cell_key"), name="anonymous_cell_key")
        if cell in identities:
            raise SourceEndpointCoarseningError("duplicate primary endpoint identity")
        identities.add(cell)
        at_risk = _strict_bool(row.get("at_risk"), name="at_risk")
        reason = _identifier(row.get("terminal_reason"), name="terminal_reason")
        terminal_reasons[reason] += 1
        if not at_risk:
            nonrisk += 1
            digest_rows.append(
                {"anonymous_cell_key": cell, "status": "raw_nonrisk", "reason": reason}
            )
            continue

        landmark = _finite(row.get("landmark_coordinate"), name="landmark_coordinate")
        entry_absolute = _finite(
            row.get("entry_absolute_coordinate"), name="entry_absolute_coordinate"
        )
        entry = _finite(row.get("entry_remaining_coordinate"), name="entry_remaining_coordinate")
        if entry < 0.0 or abs((entry_absolute - landmark) - entry) > 1e-9:
            raise SourceEndpointCoarseningError("entry absolute/remaining coordinates disagree")
        event = _strict_bool(row.get("event_observed"), name="event_observed")
        if event:
            if row.get("censor_type") != "interval":
                raise SourceEndpointCoarseningError("event row censor_type mismatch")
            left = _finite(row.get("left_bound_coordinate"), name="left_bound_coordinate") - landmark
            right = _finite(row.get("right_bound_coordinate"), name="right_bound_coordinate") - landmark
            raw = ObservedInterval(True, entry, left, right)
            raw_events += 1
            raw_widths.append(right - left)
        else:
            if row.get("censor_type") != "right":
                raise SourceEndpointCoarseningError("censor row censor_type mismatch")
            censor = _finite(row.get("right_censor_bound"), name="right_censor_bound") - landmark
            raw = ObservedInterval(False, entry, censor, censor)
            raw_censors += 1

        try:
            coarse = coarsen_interval_to_schedule(raw, target_schedule)
        except InspectionScheduleError as exc:
            if not raw.event and str(exc) == "coarsened censor is before entry":
                no_post_entry_visit += 1
                digest_rows.append(
                    {
                        "anonymous_cell_key": cell,
                        "status": "coarsening_nonevaluable_no_post_entry_visit",
                        "raw_event": False,
                        "entry": raw.entry,
                        "raw_censor": raw.left,
                    }
                )
                continue
            raise SourceEndpointCoarseningError(
                "unexpected target-schedule coarsening failure"
            ) from exc

        if raw.event:
            coarsened_events += 1
            coarse_widths.append(coarse.right_or_censor - coarse.left)
            raw_overlap_count += int(raw.left < raw.entry < raw.right_or_censor)
            coarse_overlap_count += int(
                coarse.left < coarse.entry < coarse.right_or_censor
            )
        else:
            coarsened_censors += 1
            censor_shifts.append(raw.left - coarse.left)
        digest_rows.append(
            {
                "anonymous_cell_key": cell,
                "status": "coarsened_evaluable",
                "raw_event": raw.event,
                "entry": coarse.entry,
                "left": coarse.left,
                "right_or_censor": coarse.right_or_censor,
            }
        )

    raw_at_risk = raw_events + raw_censors
    coarsened_evaluable = coarsened_events + coarsened_censors
    if len(rows) != nonrisk + raw_at_risk:
        raise SourceEndpointCoarseningError("raw ITT flow conservation failed")
    if raw_at_risk != coarsened_evaluable + no_post_entry_visit:
        raise SourceEndpointCoarseningError("coarsening evaluability flow failed")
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
        "raw_nonrisk_or_nonevaluable_rows": nonrisk,
        "raw_at_risk": raw_at_risk,
        "raw_interval_events": raw_events,
        "raw_right_censored": raw_censors,
        "coarsened_evaluable_rows": coarsened_evaluable,
        "coarsened_interval_events": coarsened_events,
        "coarsened_right_censored": coarsened_censors,
        "coarsening_nonevaluable_no_post_entry_visit": no_post_entry_visit,
        "terminal_reason_counts": dict(sorted(terminal_reasons.items())),
        "raw_event_interval_width": _quantiles(raw_widths),
        "coarsened_event_interval_width": _quantiles(coarse_widths),
        "evaluable_right_censor_backward_shift": _quantiles(censor_shifts),
        "raw_L_lt_E_lt_R_count": raw_overlap_count,
        "coarsened_L_lt_E_lt_R_count": coarse_overlap_count,
        "target_schedule_id": target_schedule.schedule_id,
        "target_schedule_sha256": target_schedule.digest(),
        "coarsened_row_digest_sha256": digest,
        "raw_ITT_flow_conserved": True,
        "coarsening_evaluability_flow_conserved": True,
        "individual_rows_exported": False,
        "interpretation": (
            "source-specific numeric-coordinate sensitivity only; rows without a "
            "post-entry target-grid visit remain in raw ITT flow and are explicitly "
            "reported as coarsening-nonevaluable"
        ),
    }


__all__ = ["coarsen_source_endpoints_r1"]
