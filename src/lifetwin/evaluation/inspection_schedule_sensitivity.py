"""Data-independent inspection-schedule sensitivity helpers.

The same latent event time produces different interval labels when inspected
on dense versus sparse schedules.  Raw interval NLL therefore mixes model fit
with the observation process.  This module makes that mechanism explicit and
provides a deterministic coarsening check: when a dense schedule refines a
predeclared sparse schedule, coarsening the dense interval must reproduce the
interval observed directly on the sparse schedule.

The helpers do not read project data or define a cross-source physical time
scale.  They support synthetic mechanism evidence only.
"""

from __future__ import annotations

from bisect import bisect_left, bisect_right
from dataclasses import asdict, dataclass
import hashlib
import json
import math
from collections.abc import Iterable, Sequence

from lifetwin.evaluation.a45r4_interval_kernel import (
    delayed_entry_interval_log_likelihood,
)


class InspectionScheduleError(ValueError):
    """Raised when an observation schedule or interval is invalid."""


SENSITIVITY_VERSION = "A54_SYNTHETIC_COMMON_SCHEDULE_V1"


def _finite_nonnegative(value: object, *, name: str) -> float:
    if isinstance(value, bool):
        raise InspectionScheduleError(f"{name} must be numeric, not boolean")
    try:
        result = float(value)
    except (TypeError, ValueError) as exc:
        raise InspectionScheduleError(f"{name} must be numeric") from exc
    if not math.isfinite(result) or result < 0.0:
        raise InspectionScheduleError(f"{name} must be finite and non-negative")
    return result


def _strict_bool(value: object, *, name: str) -> bool:
    if not isinstance(value, bool):
        raise InspectionScheduleError(f"{name} must be a JSON boolean")
    return value


@dataclass(frozen=True)
class InspectionSchedule:
    schedule_id: str
    visit_times: tuple[float, ...]

    def __post_init__(self) -> None:
        if not isinstance(self.schedule_id, str) or not self.schedule_id.strip():
            raise InspectionScheduleError("schedule_id must be a non-empty string")
        if self.schedule_id != self.schedule_id.strip():
            raise InspectionScheduleError("schedule_id must be trimmed")
        visits = tuple(
            _finite_nonnegative(value, name="visit_time") for value in self.visit_times
        )
        if len(visits) < 2 or visits[0] != 0.0:
            raise InspectionScheduleError(
                "schedule requires origin zero and at least one follow-up visit"
            )
        if any(right <= left for left, right in zip(visits, visits[1:])):
            raise InspectionScheduleError("visit times must be strictly increasing")
        object.__setattr__(self, "visit_times", visits)

    def digest(self) -> str:
        payload = {
            "version": SENSITIVITY_VERSION,
            "schedule_id": self.schedule_id,
            "visit_times": self.visit_times,
        }
        encoded = json.dumps(payload, sort_keys=True, separators=(",", ":")).encode(
            "utf-8"
        )
        return hashlib.sha256(encoded).hexdigest()


@dataclass(frozen=True)
class ObservedInterval:
    event: bool
    entry: float
    left: float
    right_or_censor: float

    def __post_init__(self) -> None:
        event = _strict_bool(self.event, name="event")
        entry = _finite_nonnegative(self.entry, name="entry")
        left = _finite_nonnegative(self.left, name="left")
        endpoint = _finite_nonnegative(
            self.right_or_censor, name="right_or_censor"
        )
        if event:
            if not left < endpoint:
                raise InspectionScheduleError("event interval requires L < R")
            if entry >= endpoint:
                raise InspectionScheduleError("event interval requires E < R")
        elif endpoint != left or endpoint < entry:
            raise InspectionScheduleError("right censor requires C == L and C >= E")
        object.__setattr__(self, "event", event)
        object.__setattr__(self, "entry", entry)
        object.__setattr__(self, "left", left)
        object.__setattr__(self, "right_or_censor", endpoint)

    def to_dict(self) -> dict[str, object]:
        return asdict(self)


def _latest_visit_at_or_before(schedule: InspectionSchedule, time: float) -> float:
    index = bisect_right(schedule.visit_times, time) - 1
    if index < 0:
        raise InspectionScheduleError("no visit exists at or before requested time")
    return schedule.visit_times[index]


def observe_latent_event(
    latent_event_time: float | None,
    schedule: InspectionSchedule,
    *,
    censor_time: float,
    entry: float = 0.0,
) -> ObservedInterval:
    """Observe one latent event on a fixed visit schedule.

    ``latent_event_time=None`` denotes no event before administrative censor.
    The returned event interval is the adjacent visit pair bracketing the
    event.  If no post-event visit occurs before censoring, the row is right
    censored at the latest scheduled visit not after ``censor_time``.
    """

    censor = _finite_nonnegative(censor_time, name="censor_time")
    entry_value = _finite_nonnegative(entry, name="entry")
    if entry_value > censor:
        raise InspectionScheduleError("entry cannot be after censor time")
    censor_visit = _latest_visit_at_or_before(schedule, censor)
    if censor_visit < entry_value:
        raise InspectionScheduleError("no scheduled follow-up exists after entry")

    if latent_event_time is None:
        return ObservedInterval(False, entry_value, censor_visit, censor_visit)
    event_time = _finite_nonnegative(latent_event_time, name="latent_event_time")
    if event_time <= entry_value:
        raise InspectionScheduleError("latent event must occur after delayed entry")
    if event_time > censor:
        return ObservedInterval(False, entry_value, censor_visit, censor_visit)

    right_index = bisect_left(schedule.visit_times, event_time)
    if right_index >= len(schedule.visit_times):
        return ObservedInterval(False, entry_value, censor_visit, censor_visit)
    right = schedule.visit_times[right_index]
    if right > censor:
        return ObservedInterval(False, entry_value, censor_visit, censor_visit)
    left_index = right_index - 1
    if left_index < 0:
        raise InspectionScheduleError("event has no preceding inspection")
    left = schedule.visit_times[left_index]
    return ObservedInterval(True, entry_value, left, right)


def coarsen_interval_to_schedule(
    row: ObservedInterval,
    target_schedule: InspectionSchedule,
) -> ObservedInterval:
    """Coarsen an interval using only a predeclared target schedule."""

    if not isinstance(row, ObservedInterval):
        raise TypeError("row must be an ObservedInterval")
    if row.event:
        left_index = bisect_right(target_schedule.visit_times, row.left) - 1
        right_index = bisect_left(target_schedule.visit_times, row.right_or_censor)
        if left_index < 0 or right_index >= len(target_schedule.visit_times):
            raise InspectionScheduleError("target schedule does not bracket event interval")
        left = target_schedule.visit_times[left_index]
        right = target_schedule.visit_times[right_index]
        if right <= left or row.entry >= right:
            raise InspectionScheduleError("coarsened event is not observable after entry")
        return ObservedInterval(True, row.entry, left, right)
    censor = _latest_visit_at_or_before(target_schedule, row.left)
    if censor < row.entry:
        raise InspectionScheduleError("coarsened censor is before entry")
    return ObservedInterval(False, row.entry, censor, censor)


def exponential_interval_nll(row: ObservedInterval, *, rate: float) -> float:
    """Score an observed interval under the true exponential survival model."""

    rate_value = _finite_nonnegative(rate, name="rate")
    if rate_value <= 0.0:
        raise InspectionScheduleError("rate must be positive")
    log_likelihood = delayed_entry_interval_log_likelihood(
        lambda time: rate_value * time,
        linear_predictor=0.0,
        entry=row.entry,
        left=row.left,
        right_or_censor=row.right_or_censor,
        event=row.event,
    )
    if not math.isfinite(log_likelihood):
        raise InspectionScheduleError("interval likelihood is not finite")
    return -log_likelihood


def deterministic_exponential_quantiles(
    *, rate: float, count: int
) -> tuple[float, ...]:
    """Return midpoint quantiles without random-number or seed freedom."""

    rate_value = _finite_nonnegative(rate, name="rate")
    if rate_value <= 0.0:
        raise InspectionScheduleError("rate must be positive")
    if isinstance(count, bool) or not isinstance(count, int) or count < 2:
        raise InspectionScheduleError("count must be an integer >= 2")
    return tuple(
        -math.log1p(-((index + 0.5) / count)) / rate_value
        for index in range(count)
    )


def summarize_common_schedule_sensitivity(
    latent_event_times: Iterable[float],
    *,
    dense_schedule: InspectionSchedule,
    common_schedule: InspectionSchedule,
    rate: float,
    censor_time: float,
) -> dict[str, object]:
    """Compare raw dense, raw sparse, and coarsened-dense interval NLL."""

    latent = tuple(
        _finite_nonnegative(value, name="latent_event_time")
        for value in latent_event_times
    )
    if not latent:
        raise InspectionScheduleError("latent cohort must not be empty")
    if not set(common_schedule.visit_times).issubset(dense_schedule.visit_times):
        raise InspectionScheduleError(
            "common schedule must be an exact subset of the dense schedule"
        )

    dense_rows = tuple(
        observe_latent_event(value, dense_schedule, censor_time=censor_time)
        for value in latent
    )
    common_rows = tuple(
        observe_latent_event(value, common_schedule, censor_time=censor_time)
        for value in latent
    )
    coarsened_rows = tuple(
        coarsen_interval_to_schedule(row, common_schedule) for row in dense_rows
    )
    if coarsened_rows != common_rows:
        raise InspectionScheduleError(
            "coarsening a refined schedule did not reproduce common-schedule labels"
        )

    def mean_nll(rows: Sequence[ObservedInterval]) -> float:
        values = [exponential_interval_nll(row, rate=rate) for row in rows]
        return math.fsum(values) / len(values)

    dense_nll = mean_nll(dense_rows)
    common_nll = mean_nll(common_rows)
    coarsened_nll = mean_nll(coarsened_rows)
    return {
        "schema_version": "lifetwin.a54.synthetic_schedule_sensitivity.v0.1",
        "sensitivity_version": SENSITIVITY_VERSION,
        "latent_cohort_count": len(latent),
        "rate": float(rate),
        "censor_time": float(censor_time),
        "dense_schedule_id": dense_schedule.schedule_id,
        "dense_schedule_sha256": dense_schedule.digest(),
        "common_schedule_id": common_schedule.schedule_id,
        "common_schedule_sha256": common_schedule.digest(),
        "dense_event_count": sum(row.event for row in dense_rows),
        "dense_right_censor_count": sum(not row.event for row in dense_rows),
        "common_event_count": sum(row.event for row in common_rows),
        "common_right_censor_count": sum(not row.event for row in common_rows),
        "dense_mean_true_model_interval_nll": dense_nll,
        "common_mean_true_model_interval_nll": common_nll,
        "coarsened_dense_mean_true_model_interval_nll": coarsened_nll,
        "raw_common_minus_dense_nll": common_nll - dense_nll,
        "coarsened_dense_matches_direct_common": True,
        "coarsened_dense_nll_minus_direct_common_nll": coarsened_nll - common_nll,
        "interpretation": (
            "Raw interval NLL depends on inspection width even under the same true "
            "survival model; only labels evaluated on the same frozen schedule are "
            "directly comparable."
        ),
    }


__all__ = [
    "InspectionSchedule",
    "InspectionScheduleError",
    "ObservedInterval",
    "SENSITIVITY_VERSION",
    "coarsen_interval_to_schedule",
    "deterministic_exponential_quantiles",
    "exponential_interval_nll",
    "observe_latent_event",
    "summarize_common_schedule_sensitivity",
]
