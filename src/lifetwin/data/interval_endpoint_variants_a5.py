"""Source-agnostic A5 interval endpoint variants from observed capacity visits."""

from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Sequence


@dataclass(frozen=True)
class CapacityVisit:
    coordinate: int
    capacity_Ah: float


@dataclass(frozen=True)
class IntervalEndpointVariant:
    endpoint_id: str
    landmark_coordinate: int
    reference_capacity_Ah: float
    threshold_fraction: float
    threshold_capacity_Ah: float
    persistence_required: bool
    exact_landmark_observed: bool
    landmark_capacity_Ah: float | None
    post_landmark_observation_count: int
    at_risk: bool
    censor_type: str | None
    left_bound_coordinate: int | None
    right_bound_coordinate: int | None
    event_interval_width: int | None
    first_crossing_recovery_observed: bool
    state: str

    def to_dict(self) -> dict[str, object]:
        return asdict(self)


def derive_interval_endpoint_variant(
    visits: Sequence[CapacityVisit],
    *,
    reference_capacity_Ah: float,
    landmark_coordinate: int = 100,
    threshold_fraction: float = 0.8,
    persistence_required: bool = False,
    endpoint_id: str,
) -> IntervalEndpointVariant:
    if reference_capacity_Ah <= 0:
        raise ValueError("reference capacity must be positive")
    if landmark_coordinate < 1:
        raise ValueError("landmark coordinate must be positive")
    if not 0 < threshold_fraction < 1:
        raise ValueError("threshold fraction must lie in (0, 1)")
    ordered = sorted(visits, key=lambda item: item.coordinate)
    if not ordered:
        raise ValueError("capacity visits cannot be empty")
    coordinates = [item.coordinate for item in ordered]
    if len(set(coordinates)) != len(coordinates) or any(value < 1 for value in coordinates):
        raise ValueError("capacity visit coordinates must be unique positive integers")
    if any(item.capacity_Ah <= 0 for item in ordered):
        raise ValueError("capacity visits must be positive")
    by_coordinate = {item.coordinate: item for item in ordered}
    landmark = by_coordinate.get(landmark_coordinate)
    post = [item for item in ordered if item.coordinate > landmark_coordinate]
    threshold = threshold_fraction * reference_capacity_Ah
    common = {
        "endpoint_id": endpoint_id,
        "landmark_coordinate": landmark_coordinate,
        "reference_capacity_Ah": reference_capacity_Ah,
        "threshold_fraction": threshold_fraction,
        "threshold_capacity_Ah": threshold,
        "persistence_required": persistence_required,
        "exact_landmark_observed": landmark is not None,
        "landmark_capacity_Ah": (
            landmark.capacity_Ah if landmark is not None else None
        ),
        "post_landmark_observation_count": len(post),
    }
    if landmark is None or not post or landmark.capacity_Ah <= threshold:
        state = (
            "exact_landmark_missing"
            if landmark is None
            else "no_followup_after_landmark" if not post else "not_at_risk"
        )
        return IntervalEndpointVariant(
            **common,
            at_risk=False,
            censor_type=None,
            left_bound_coordinate=None,
            right_bound_coordinate=None,
            event_interval_width=None,
            first_crossing_recovery_observed=False,
            state=state,
        )
    sequence = [landmark, *post]
    first_crossing = next(
        (
            index
            for index, item in enumerate(sequence[1:], start=1)
            if item.capacity_Ah <= threshold
        ),
        None,
    )
    recovery = bool(
        first_crossing is not None
        and any(
            item.capacity_Ah > threshold for item in sequence[first_crossing + 1 :]
        )
    )
    if persistence_required:
        event_position = next(
            (
                index
                for index in range(1, len(sequence) - 1)
                if sequence[index].capacity_Ah <= threshold
                and sequence[index + 1].capacity_Ah <= threshold
            ),
            None,
        )
    else:
        event_position = first_crossing
    if event_position is None:
        above = [item for item in sequence if item.capacity_Ah > threshold]
        return IntervalEndpointVariant(
            **common,
            at_risk=True,
            censor_type="right",
            left_bound_coordinate=above[-1].coordinate,
            right_bound_coordinate=None,
            event_interval_width=None,
            first_crossing_recovery_observed=recovery,
            state=(
                "right_censored_no_persistent_event"
                if persistence_required
                else "right_censored"
            ),
        )
    above_before = [
        item for item in sequence[:event_position] if item.capacity_Ah > threshold
    ]
    left = above_before[-1]
    right = sequence[event_position]
    return IntervalEndpointVariant(
        **common,
        at_risk=True,
        censor_type="interval",
        left_bound_coordinate=left.coordinate,
        right_bound_coordinate=right.coordinate,
        event_interval_width=right.coordinate - left.coordinate,
        first_crossing_recovery_observed=recovery,
        state=(
            "persistence_confirmed_interval_event"
            if persistence_required
            else "interval_event_observed"
        ),
    )


def derive_four_a5_variants(
    visits: Sequence[CapacityVisit],
    *,
    reference_capacity_Ah: float,
    landmark_coordinate: int = 100,
) -> dict[str, IntervalEndpointVariant]:
    return {
        "primary_80": derive_interval_endpoint_variant(
            visits,
            reference_capacity_Ah=reference_capacity_Ah,
            landmark_coordinate=landmark_coordinate,
            threshold_fraction=0.80,
            persistence_required=False,
            endpoint_id="primary_first_crossing_80",
        ),
        "persistence_80": derive_interval_endpoint_variant(
            visits,
            reference_capacity_Ah=reference_capacity_Ah,
            landmark_coordinate=landmark_coordinate,
            threshold_fraction=0.80,
            persistence_required=True,
            endpoint_id="sensitivity_persistence_confirmed_80",
        ),
        "threshold_79": derive_interval_endpoint_variant(
            visits,
            reference_capacity_Ah=reference_capacity_Ah,
            landmark_coordinate=landmark_coordinate,
            threshold_fraction=0.79,
            persistence_required=False,
            endpoint_id="sensitivity_first_crossing_79",
        ),
        "threshold_81": derive_interval_endpoint_variant(
            visits,
            reference_capacity_Ah=reference_capacity_Ah,
            landmark_coordinate=landmark_coordinate,
            threshold_fraction=0.81,
            persistence_required=False,
            endpoint_id="sensitivity_first_crossing_81",
        ),
    }
