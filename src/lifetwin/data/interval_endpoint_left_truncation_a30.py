"""A30 interval endpoints with mutually exclusive landmark flows."""

from __future__ import annotations

from dataclasses import asdict, dataclass
from math import isfinite
from typing import Iterable, Sequence


TERMINAL_REASON_PRIORITY_A30 = (
    "semantic_QC_fail",
    "reference_incomplete",
    "missing_exact_p100",
    "crossing_before_p100",
    "crossing_at_p100",
    "p100_not_above_without_prior_variant_event",
    "no_post_p100_followup",
    "at_risk",
)
STAGE_DENOMINATORS_A30 = (
    "total_physical_cells",
    "after_semantic_QC",
    "after_reference_complete",
    "after_exact_p100",
    "after_crossing_before_p100_exclusion",
    "after_crossing_at_p100_exclusion",
    "after_p100_above_requirement",
    "after_post_p100_followup_requirement",
    "at_risk",
)
_REASON_RANK = {
    reason: index for index, reason in enumerate(TERMINAL_REASON_PRIORITY_A30)
}


@dataclass(frozen=True)
class CapacityObservationA30:
    """One observation-defined capacity on a frozen sequence position."""

    processed_sequence_position: int
    capacity_Ah: float


@dataclass(frozen=True)
class IntervalEndpointA30:
    """One A30 endpoint variant and its single terminal flow reason."""

    endpoint_id: str
    landmark_coordinate_name: str
    landmark_coordinate: int
    reference_capacity_Ah: float | None
    threshold_fraction: float
    threshold_capacity_Ah: float | None
    persistence_required: bool
    terminal_reason: str
    risk_set_status: str
    at_risk: bool
    event_observed: bool
    censor_type: str | None
    left_bound_coordinate: int | None
    right_bound_coordinate: int | None
    right_censor_bound: int | None
    event_interval_width: int | None
    exact_landmark_observed: bool
    landmark_capacity_Ah: float | None
    first_variant_event_coordinate: int | None
    first_crossing_recovery_observed: bool
    post_landmark_observation_count: int
    state: str

    def to_dict(self) -> dict[str, object]:
        return asdict(self)


class IntervalEndpointA30Error(ValueError):
    """Raised when an A30 endpoint cannot be derived deterministically."""


def _validate_observations(
    observations: Sequence[CapacityObservationA30],
) -> list[CapacityObservationA30]:
    ordered = list(observations)
    coordinates = [item.processed_sequence_position for item in ordered]
    if any(isinstance(value, bool) or not isinstance(value, int) for value in coordinates):
        raise IntervalEndpointA30Error("sequence positions must be exact integers")
    if any(value < 1 for value in coordinates):
        raise IntervalEndpointA30Error("sequence positions must be positive")
    if coordinates != sorted(coordinates) or len(coordinates) != len(set(coordinates)):
        raise IntervalEndpointA30Error(
            "sequence positions must be strictly increasing and unique"
        )
    if any(
        isinstance(item.capacity_Ah, bool)
        or not isinstance(item.capacity_Ah, (int, float))
        or not isfinite(float(item.capacity_Ah))
        or float(item.capacity_Ah) <= 0.0
        for item in ordered
    ):
        raise IntervalEndpointA30Error("capacities must be finite and positive")
    return ordered


def _event_indices(
    ordered: Sequence[CapacityObservationA30],
    *,
    threshold: float,
    persistence_required: bool,
) -> list[int]:
    if persistence_required:
        return [
            index
            for index in range(len(ordered) - 1)
            if float(ordered[index].capacity_Ah) <= threshold
            and float(ordered[index + 1].capacity_Ah) <= threshold
        ]
    return [
        index
        for index, item in enumerate(ordered)
        if float(item.capacity_Ah) <= threshold
    ]


def derive_interval_endpoint_a30(
    observations: Sequence[CapacityObservationA30],
    *,
    endpoint_id: str,
    semantic_qc_pass: bool,
    reference_complete: bool,
    reference_capacity_Ah: float | None,
    landmark_coordinate: int = 100,
    threshold_fraction: float = 0.8,
    persistence_required: bool = False,
) -> IntervalEndpointA30:
    """Derive one endpoint with a single priority-ordered terminal reason."""

    if isinstance(landmark_coordinate, bool) or not isinstance(
        landmark_coordinate, int
    ):
        raise IntervalEndpointA30Error("landmark must be an exact integer")
    if landmark_coordinate < 1:
        raise IntervalEndpointA30Error("landmark must be positive")
    if not 0.0 < threshold_fraction < 1.0:
        raise IntervalEndpointA30Error("threshold fraction must lie in (0, 1)")
    ordered = _validate_observations(observations) if semantic_qc_pass else []
    reference_valid = (
        reference_capacity_Ah is not None
        and not isinstance(reference_capacity_Ah, bool)
        and isinstance(reference_capacity_Ah, (int, float))
        and isfinite(float(reference_capacity_Ah))
        and float(reference_capacity_Ah) > 0.0
    )
    if reference_complete and not reference_valid:
        raise IntervalEndpointA30Error(
            "a complete reference must be finite and positive"
        )
    threshold = (
        threshold_fraction * float(reference_capacity_Ah)
        if reference_valid
        else None
    )
    by_coordinate = {
        item.processed_sequence_position: item for item in ordered
    }
    landmark = by_coordinate.get(landmark_coordinate)
    post = [
        item
        for item in ordered
        if item.processed_sequence_position > landmark_coordinate
    ]

    def finish(
        reason: str,
        *,
        event_observed: bool = False,
        censor_type: str | None = None,
        left: int | None = None,
        right: int | None = None,
        censor: int | None = None,
        first_event: int | None = None,
        recovery: bool = False,
        state: str,
    ) -> IntervalEndpointA30:
        at_risk = reason == "at_risk"
        width = right - left if right is not None and left is not None else None
        if width is not None and width <= 0:
            raise IntervalEndpointA30Error("event interval width must be positive")
        return IntervalEndpointA30(
            endpoint_id=endpoint_id,
            landmark_coordinate_name="processed_sequence_position",
            landmark_coordinate=landmark_coordinate,
            reference_capacity_Ah=(
                float(reference_capacity_Ah) if reference_valid else None
            ),
            threshold_fraction=threshold_fraction,
            threshold_capacity_Ah=threshold,
            persistence_required=persistence_required,
            terminal_reason=reason,
            risk_set_status="at_risk" if at_risk else "excluded",
            at_risk=at_risk,
            event_observed=event_observed,
            censor_type=censor_type,
            left_bound_coordinate=left,
            right_bound_coordinate=right,
            right_censor_bound=censor,
            event_interval_width=width,
            exact_landmark_observed=landmark is not None,
            landmark_capacity_Ah=(
                float(landmark.capacity_Ah) if landmark is not None else None
            ),
            first_variant_event_coordinate=first_event,
            first_crossing_recovery_observed=recovery,
            post_landmark_observation_count=len(post),
            state=state,
        )

    if not semantic_qc_pass:
        return finish("semantic_QC_fail", state="semantic_QC_failed")
    if not reference_complete:
        return finish("reference_incomplete", state="reference_incomplete")
    if landmark is None:
        return finish("missing_exact_p100", state="exact_landmark_missing")
    assert threshold is not None
    event_indices = _event_indices(
        ordered,
        threshold=threshold,
        persistence_required=persistence_required,
    )
    first_event_index = event_indices[0] if event_indices else None
    first_event_coordinate = (
        ordered[first_event_index].processed_sequence_position
        if first_event_index is not None
        else None
    )
    first_raw_crossing_index = next(
        (
            index
            for index, item in enumerate(ordered)
            if float(item.capacity_Ah) <= threshold
        ),
        None,
    )
    recovery = bool(
        first_raw_crossing_index is not None
        and any(
            float(item.capacity_Ah) > threshold
            for item in ordered[first_raw_crossing_index + 1 :]
        )
    )
    if first_event_coordinate is not None and first_event_coordinate < landmark_coordinate:
        return finish(
            "crossing_before_p100",
            first_event=first_event_coordinate,
            recovery=recovery,
            state="variant_event_before_landmark",
        )
    if first_event_coordinate == landmark_coordinate:
        return finish(
            "crossing_at_p100",
            first_event=first_event_coordinate,
            recovery=recovery,
            state="variant_event_at_landmark",
        )
    if float(landmark.capacity_Ah) <= threshold:
        return finish(
            "p100_not_above_without_prior_variant_event",
            first_event=first_event_coordinate,
            recovery=recovery,
            state="landmark_not_above_without_confirmed_variant_event",
        )
    if not post:
        return finish(
            "no_post_p100_followup",
            first_event=first_event_coordinate,
            recovery=recovery,
            state="no_observation_after_landmark",
        )

    post_event_indices = [
        index
        for index in event_indices
        if ordered[index].processed_sequence_position > landmark_coordinate
    ]
    if post_event_indices:
        event_index = post_event_indices[0]
        right = ordered[event_index].processed_sequence_position
        above_before = [
            item.processed_sequence_position
            for item in ordered[:event_index]
            if float(item.capacity_Ah) > threshold
        ]
        if not above_before:
            raise IntervalEndpointA30Error("event has no valid left bound")
        return finish(
            "at_risk",
            event_observed=True,
            censor_type="interval",
            left=above_before[-1],
            right=right,
            first_event=first_event_coordinate,
            recovery=recovery,
            state=(
                "persistence_confirmed_interval_event"
                if persistence_required
                else "interval_event_observed"
            ),
        )

    post_above = [
        item.processed_sequence_position
        for item in post
        if float(item.capacity_Ah) > threshold
    ]
    if not post_above:
        return finish(
            "at_risk",
            event_observed=False,
            censor_type="right",
            left=landmark_coordinate,
            censor=landmark_coordinate,
            first_event=first_event_coordinate,
            recovery=recovery,
            state="right_censored_at_landmark_no_confirmed_persistence",
        )
    return finish(
        "at_risk",
        event_observed=False,
        censor_type="right",
        left=post_above[-1],
        censor=post_above[-1],
        first_event=first_event_coordinate,
        recovery=recovery,
        state=(
            "right_censored_no_persistent_event"
            if persistence_required
            else "right_censored"
        ),
    )


def aggregate_endpoint_flow_a30(
    outcomes: Iterable[IntervalEndpointA30],
) -> dict[str, object]:
    """Aggregate and validate A29/A30 terminal-flow conservation."""

    rows = list(outcomes)
    reason_counts = {reason: 0 for reason in TERMINAL_REASON_PRIORITY_A30}
    interval_event = 0
    right_censored = 0
    stages = {stage: 0 for stage in STAGE_DENOMINATORS_A30}
    for row in rows:
        if row.terminal_reason not in _REASON_RANK:
            raise IntervalEndpointA30Error("unknown terminal reason")
        reason_counts[row.terminal_reason] += 1
        rank = _REASON_RANK[row.terminal_reason]
        stages["total_physical_cells"] += 1
        for index, stage in enumerate(STAGE_DENOMINATORS_A30[1:-1], start=1):
            if rank >= index:
                stages[stage] += 1
        if row.at_risk:
            stages["at_risk"] += 1
        if row.at_risk != (row.terminal_reason == "at_risk"):
            raise IntervalEndpointA30Error("risk status conflicts with terminal reason")
        if row.event_observed:
            if not row.at_risk or row.censor_type != "interval":
                raise IntervalEndpointA30Error("event row is not a valid at-risk interval")
            interval_event += 1
        elif row.at_risk:
            if row.censor_type != "right":
                raise IntervalEndpointA30Error("non-event at-risk row is not right censored")
            right_censored += 1
    total = len(rows)
    total_equation_passed = sum(reason_counts.values()) == total
    risk_equation_passed = (
        reason_counts["at_risk"] == interval_event + right_censored
    )
    stage_values = [stages[name] for name in STAGE_DENOMINATORS_A30]
    monotonic_passed = all(
        left >= right for left, right in zip(stage_values, stage_values[1:])
    )
    if not (total_equation_passed and risk_equation_passed and monotonic_passed):
        raise IntervalEndpointA30Error("endpoint flow conservation failed")
    return {
        "terminal_reason_priority": list(TERMINAL_REASON_PRIORITY_A30),
        "terminal_reason_counts": reason_counts,
        "stage_denominators": stages,
        "interval_event": interval_event,
        "right_censored": right_censored,
        "total_terminal_reason_equation_passed": total_equation_passed,
        "at_risk_event_censor_equation_passed": risk_equation_passed,
        "stage_denominators_nonincreasing": monotonic_passed,
    }
