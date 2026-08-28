"""A28 interval endpoints with explicit landmark left truncation."""

from __future__ import annotations

from dataclasses import asdict, dataclass
from math import isfinite
from typing import Sequence


@dataclass(frozen=True)
class CapacityObservationA28:
    """One observation-defined capacity visit on a frozen integer coordinate."""

    coordinate: int
    capacity_Ah: float


@dataclass(frozen=True)
class IntervalEndpointA28:
    """One left-truncated interval/right-censored endpoint variant."""

    endpoint_id: str
    landmark_coordinate: int
    reference_capacity_Ah: float
    threshold_fraction: float
    threshold_capacity_Ah: float
    persistence_required: bool
    exact_landmark_observed: bool
    landmark_capacity_Ah: float | None
    pre_landmark_event_coordinate: int | None
    post_landmark_observation_count: int
    risk_set_status: str
    at_risk: bool
    event_observed: bool
    censor_type: str | None
    left_bound_coordinate: int | None
    right_bound_coordinate: int | None
    right_censor_bound: int | None
    event_interval_width: int | None
    first_crossing_recovery_observed: bool
    exclusion_reason: str | None
    state: str

    def to_dict(self) -> dict[str, object]:
        return asdict(self)


def _validated_observations(
    observations: Sequence[CapacityObservationA28],
) -> list[CapacityObservationA28]:
    ordered = sorted(observations, key=lambda item: item.coordinate)
    if not ordered:
        raise ValueError("capacity observations cannot be empty")
    coordinates = [item.coordinate for item in ordered]
    if len(coordinates) != len(set(coordinates)):
        raise ValueError("capacity observation coordinates must be unique")
    if any(value < 1 for value in coordinates):
        raise ValueError("capacity observation coordinates must be positive")
    if any(
        not isfinite(item.capacity_Ah) or item.capacity_Ah <= 0.0
        for item in ordered
    ):
        raise ValueError("capacity observations must be finite and positive")
    return ordered


def _event_positions(
    ordered: Sequence[CapacityObservationA28],
    *,
    threshold: float,
    persistence_required: bool,
) -> list[int]:
    if persistence_required:
        return [
            index
            for index in range(len(ordered) - 1)
            if ordered[index].capacity_Ah <= threshold
            and ordered[index + 1].capacity_Ah <= threshold
        ]
    return [
        index
        for index, item in enumerate(ordered)
        if item.capacity_Ah <= threshold
    ]


def derive_interval_endpoint_a28(
    observations: Sequence[CapacityObservationA28],
    *,
    reference_capacity_Ah: float,
    endpoint_id: str,
    landmark_coordinate: int = 100,
    threshold_fraction: float = 0.8,
    persistence_required: bool = False,
    require_exact_landmark: bool = True,
) -> IntervalEndpointA28:
    """Derive one endpoint without reintroducing a pre-landmark event.

    Persistence means that the first below-threshold observation is followed by
    another below-threshold observation. Its event coordinate remains the first
    observation of that confirming pair.
    """

    if not isfinite(reference_capacity_Ah) or reference_capacity_Ah <= 0.0:
        raise ValueError("reference capacity must be finite and positive")
    if landmark_coordinate < 1:
        raise ValueError("landmark coordinate must be positive")
    if not 0.0 < threshold_fraction < 1.0:
        raise ValueError("threshold fraction must lie in (0, 1)")
    ordered = _validated_observations(observations)
    threshold = threshold_fraction * reference_capacity_Ah
    by_coordinate = {item.coordinate: item for item in ordered}
    landmark = by_coordinate.get(landmark_coordinate)
    post = [item for item in ordered if item.coordinate > landmark_coordinate]
    event_positions = _event_positions(
        ordered,
        threshold=threshold,
        persistence_required=persistence_required,
    )
    pre_event_positions = [
        index
        for index in event_positions
        if ordered[index].coordinate <= landmark_coordinate
    ]
    pre_event_coordinate = (
        ordered[pre_event_positions[0]].coordinate if pre_event_positions else None
    )
    first_crossing_index = next(
        (
            index
            for index, item in enumerate(ordered)
            if item.capacity_Ah <= threshold
        ),
        None,
    )
    recovery = bool(
        first_crossing_index is not None
        and any(
            item.capacity_Ah > threshold
            for item in ordered[first_crossing_index + 1 :]
        )
    )
    common = {
        "endpoint_id": endpoint_id,
        "landmark_coordinate": landmark_coordinate,
        "reference_capacity_Ah": reference_capacity_Ah,
        "threshold_fraction": threshold_fraction,
        "threshold_capacity_Ah": threshold,
        "persistence_required": persistence_required,
        "exact_landmark_observed": landmark is not None,
        "landmark_capacity_Ah": landmark.capacity_Ah if landmark else None,
        "pre_landmark_event_coordinate": pre_event_coordinate,
        "post_landmark_observation_count": len(post),
        "first_crossing_recovery_observed": recovery,
    }

    def excluded(reason: str, state: str) -> IntervalEndpointA28:
        return IntervalEndpointA28(
            **common,
            risk_set_status="excluded",
            at_risk=False,
            event_observed=False,
            censor_type=None,
            left_bound_coordinate=None,
            right_bound_coordinate=None,
            right_censor_bound=None,
            event_interval_width=None,
            exclusion_reason=reason,
            state=state,
        )

    if require_exact_landmark and landmark is None:
        return excluded("exact_landmark_missing", "exact_landmark_missing")
    if pre_event_coordinate is not None:
        return excluded(
            "pre_p100_variant_event_excluded",
            "observed_variant_event_at_or_before_landmark",
        )
    if landmark is None:
        return excluded(
            "landmark_risk_not_exactly_observed",
            "landmark_risk_not_exactly_observed",
        )
    if landmark.capacity_Ah <= threshold:
        return excluded("p100_not_above_variant_threshold", "not_at_risk")
    if not post:
        return excluded(
            "no_post_p100_followup",
            "no_observation_after_landmark",
        )

    post_event_positions = [
        index
        for index in event_positions
        if ordered[index].coordinate > landmark_coordinate
    ]
    if post_event_positions:
        event_index = post_event_positions[0]
        right = ordered[event_index]
        above_before = [
            item
            for item in ordered[:event_index]
            if item.capacity_Ah > threshold
        ]
        if not above_before:
            raise ValueError("left bound is absent after landmark-risk confirmation")
        left = above_before[-1]
        width = right.coordinate - left.coordinate
        if width <= 0:
            raise ValueError("event interval width must be positive")
        return IntervalEndpointA28(
            **common,
            risk_set_status="at_risk",
            at_risk=True,
            event_observed=True,
            censor_type="interval",
            left_bound_coordinate=left.coordinate,
            right_bound_coordinate=right.coordinate,
            right_censor_bound=None,
            event_interval_width=width,
            exclusion_reason=None,
            state=(
                "persistence_confirmed_interval_event"
                if persistence_required
                else "interval_event_observed"
            ),
        )

    post_above = [item for item in post if item.capacity_Ah > threshold]
    if not post_above:
        return excluded(
            "no_post_p100_evaluable_above_threshold_followup",
            "terminal_unconfirmed_below_threshold_observation",
        )
    censor = post_above[-1]
    return IntervalEndpointA28(
        **common,
        risk_set_status="at_risk",
        at_risk=True,
        event_observed=False,
        censor_type="right",
        left_bound_coordinate=censor.coordinate,
        right_bound_coordinate=None,
        right_censor_bound=censor.coordinate,
        event_interval_width=None,
        exclusion_reason=None,
        state=(
            "right_censored_no_persistent_event"
            if persistence_required
            else "right_censored"
        ),
    )
