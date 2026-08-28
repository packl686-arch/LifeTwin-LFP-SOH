"""Pure p100 left-truncation algorithms for dense and sparse observations.

This module contains no source I/O, protocol state, or execution logic.  It
supports an exact-landmark rule for dense capacity series and an explicit
two-sided-above rule for sparse RPT series.  The sparse rule never manufactures
an observation at the landmark.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass
from math import isclose, isfinite
from typing import Iterable, Mapping, Sequence


DENSE_EXACT_P100 = "dense_exact_p100"
SPARSE_RPT_EXACT_OR_BRACKET = "sparse_rpt_exact_or_two_sided_above"
LANDMARK_MODES = frozenset({DENSE_EXACT_P100, SPARSE_RPT_EXACT_OR_BRACKET})

TERMINAL_REASONS = (
    "semantic_QC_fail",
    "prefix_incomplete",
    "reference_incomplete",
    "landmark_unavailable_or_ambiguous",
    "crossing_before_p100",
    "crossing_at_p100",
    "p100_not_above_without_confirmed_event",
    "no_post_p100_followup",
    "at_risk",
)

STAGE_DENOMINATORS = (
    "total_physical_cells",
    "after_semantic_QC",
    "after_prefix_complete",
    "after_reference_complete",
    "after_landmark_available",
    "after_crossing_before_p100_exclusion",
    "after_crossing_at_p100_exclusion",
    "after_p100_above_requirement",
    "after_post_p100_followup_requirement",
    "at_risk",
)

_TERMINAL_RANK = {reason: rank for rank, reason in enumerate(TERMINAL_REASONS)}

STANDARD_VARIANTS = (
    ("primary_80", 0.80, False),
    ("persistence_80", 0.80, True),
    ("threshold_79", 0.79, False),
    ("threshold_81", 0.81, False),
)


class LeftTruncationError(ValueError):
    """Raised when a pure endpoint input or output violates its contract."""


@dataclass(frozen=True)
class CapacityObservation:
    """One source-native capacity observation on a strict integer coordinate."""

    coordinate: int
    capacity_Ah: float


@dataclass(frozen=True)
class _EventEvidence:
    event_index: int
    confirmation_index: int


@dataclass(frozen=True)
class LeftTruncatedEndpoint:
    """One mutually exclusive p100 endpoint result."""

    source_family_id: str
    anonymous_cell_key: str
    endpoint_variant_id: str
    landmark_mode: str
    landmark_coordinate: int
    event_search_start_coordinate: int
    reference_capacity_Ah: float | None
    threshold_fraction: float
    threshold_capacity_Ah: float | None
    persistence_required: bool
    terminal_reason: str
    terminal_detail: str
    landmark_confirmation_class: str | None
    entry_mode: str | None
    entry_absolute_coordinate: int | None
    entry_remaining_coordinate: int | None
    left_risk_confirmation_anchor_coordinate: int | None
    right_risk_confirmation_anchor_coordinate: int | None
    exact_landmark_observed: bool
    landmark_capacity_Ah: float | None
    first_variant_event_coordinate: int | None
    first_variant_event_confirmation_coordinate: int | None
    first_raw_crossing_recovery_observed: bool
    post_landmark_observation_count: int
    at_risk: bool
    event_observed: bool
    censor_type: str | None
    left_bound_coordinate: int | None
    right_bound_coordinate: int | None
    right_censor_bound: int | None
    event_interval_width: int | None

    def to_dict(self) -> dict[str, object]:
        return asdict(self)


def _exact_bool(value: object, *, name: str) -> bool:
    if not isinstance(value, bool):
        raise LeftTruncationError(f"{name} must be an exact boolean")
    return value


def _validate_identifier(value: object, *, name: str) -> str:
    if not isinstance(value, str) or not value or value != value.strip():
        raise LeftTruncationError(
            f"{name} must be a nonempty string without surrounding whitespace"
        )
    return value


def _validate_observations(
    observations: Sequence[CapacityObservation],
) -> list[CapacityObservation]:
    ordered = list(observations)
    coordinates: list[int] = []
    for observation in ordered:
        if not isinstance(observation, CapacityObservation):
            raise LeftTruncationError("every observation must be a CapacityObservation")
        coordinate = observation.coordinate
        capacity = observation.capacity_Ah
        if isinstance(coordinate, bool) or not isinstance(coordinate, int):
            raise LeftTruncationError("observation coordinates must be exact integers")
        if coordinate < 1:
            raise LeftTruncationError("observation coordinates must be positive")
        if (
            isinstance(capacity, bool)
            or not isinstance(capacity, (int, float))
            or not isfinite(float(capacity))
            or float(capacity) <= 0.0
        ):
            raise LeftTruncationError(
                "observation capacities must be finite positive numbers"
            )
        coordinates.append(coordinate)
    if coordinates != sorted(coordinates):
        raise LeftTruncationError(
            "observations must be supplied in strictly increasing coordinate order"
        )
    if len(coordinates) != len(set(coordinates)):
        raise LeftTruncationError("observation coordinates must be unique")
    return ordered


def _event_evidence(
    ordered: Sequence[CapacityObservation],
    *,
    threshold: float,
    persistence_required: bool,
    event_search_start_coordinate: int,
) -> list[_EventEvidence]:
    if persistence_required:
        return [
            _EventEvidence(index, index + 1)
            for index in range(len(ordered) - 1)
            if ordered[index].coordinate >= event_search_start_coordinate
            and float(ordered[index].capacity_Ah) <= threshold
            and float(ordered[index + 1].capacity_Ah) <= threshold
        ]
    return [
        _EventEvidence(index, index)
        for index, observation in enumerate(ordered)
        if observation.coordinate >= event_search_start_coordinate
        and float(observation.capacity_Ah) <= threshold
    ]


def validate_left_truncated_endpoint(endpoint: LeftTruncatedEndpoint) -> None:
    """Fail closed if an endpoint row is internally inconsistent."""

    _validate_identifier(endpoint.source_family_id, name="source_family_id")
    _validate_identifier(endpoint.anonymous_cell_key, name="anonymous_cell_key")
    _validate_identifier(endpoint.endpoint_variant_id, name="endpoint_variant_id")
    if endpoint.landmark_mode not in LANDMARK_MODES:
        raise LeftTruncationError("endpoint has an unknown landmark mode")
    for name, value in (
        ("landmark_coordinate", endpoint.landmark_coordinate),
        ("event_search_start_coordinate", endpoint.event_search_start_coordinate),
    ):
        if isinstance(value, bool) or not isinstance(value, int) or value < 1:
            raise LeftTruncationError(f"{name} must be a positive integer")
    if endpoint.event_search_start_coordinate > endpoint.landmark_coordinate:
        raise LeftTruncationError("event-search start cannot exceed the landmark")
    if not isinstance(endpoint.persistence_required, bool):
        raise LeftTruncationError("persistence flag must be an exact boolean")
    if not isinstance(endpoint.first_raw_crossing_recovery_observed, bool):
        raise LeftTruncationError("recovery flag must be an exact boolean")
    if not isinstance(endpoint.exact_landmark_observed, bool):
        raise LeftTruncationError("exact-landmark flag must be an exact boolean")
    if not isinstance(endpoint.at_risk, bool) or not isinstance(
        endpoint.event_observed, bool
    ):
        raise LeftTruncationError("risk and event flags must be exact booleans")
    if (
        isinstance(endpoint.threshold_fraction, bool)
        or not isinstance(endpoint.threshold_fraction, (int, float))
        or not isfinite(float(endpoint.threshold_fraction))
        or not 0.0 < float(endpoint.threshold_fraction) < 1.0
    ):
        raise LeftTruncationError("endpoint threshold fraction is invalid")
    if endpoint.reference_capacity_Ah is None:
        if endpoint.threshold_capacity_Ah is not None:
            raise LeftTruncationError("threshold cannot exist without a reference")
    else:
        if (
            isinstance(endpoint.reference_capacity_Ah, bool)
            or not isinstance(endpoint.reference_capacity_Ah, (int, float))
            or not isfinite(float(endpoint.reference_capacity_Ah))
            or float(endpoint.reference_capacity_Ah) <= 0.0
            or endpoint.threshold_capacity_Ah is None
            or isinstance(endpoint.threshold_capacity_Ah, bool)
            or not isinstance(endpoint.threshold_capacity_Ah, (int, float))
            or not isfinite(float(endpoint.threshold_capacity_Ah))
            or not isclose(
                float(endpoint.threshold_capacity_Ah),
                float(endpoint.reference_capacity_Ah)
                * float(endpoint.threshold_fraction),
                rel_tol=1e-12,
                abs_tol=1e-12,
            )
        ):
            raise LeftTruncationError("reference and threshold fields are inconsistent")
    if endpoint.terminal_reason not in TERMINAL_REASONS:
        raise LeftTruncationError("endpoint has an unknown terminal reason")
    if not isinstance(endpoint.terminal_detail, str) or not endpoint.terminal_detail:
        raise LeftTruncationError("terminal detail must be a nonempty string")
    if endpoint.at_risk != (endpoint.terminal_reason == "at_risk"):
        raise LeftTruncationError("at-risk flag conflicts with terminal reason")
    if (
        isinstance(endpoint.post_landmark_observation_count, bool)
        or not isinstance(endpoint.post_landmark_observation_count, int)
        or endpoint.post_landmark_observation_count < 0
    ):
        raise LeftTruncationError("post-landmark count cannot be negative")

    coordinate_fields = (
        endpoint.entry_absolute_coordinate,
        endpoint.left_risk_confirmation_anchor_coordinate,
        endpoint.right_risk_confirmation_anchor_coordinate,
        endpoint.first_variant_event_coordinate,
        endpoint.first_variant_event_confirmation_coordinate,
        endpoint.left_bound_coordinate,
        endpoint.right_bound_coordinate,
        endpoint.right_censor_bound,
        endpoint.event_interval_width,
    )
    if any(
        value is not None
        and (isinstance(value, bool) or not isinstance(value, int) or value < 1)
        for value in coordinate_fields
    ):
        raise LeftTruncationError("all exported coordinates must be positive integers")
    if endpoint.entry_remaining_coordinate is not None and (
        isinstance(endpoint.entry_remaining_coordinate, bool)
        or not isinstance(endpoint.entry_remaining_coordinate, int)
        or endpoint.entry_remaining_coordinate < 0
    ):
        raise LeftTruncationError(
            "remaining entry must be a non-negative integer coordinate"
        )
    first_event = endpoint.first_variant_event_coordinate
    first_confirmation = endpoint.first_variant_event_confirmation_coordinate
    if (first_event is None) != (first_confirmation is None):
        raise LeftTruncationError("event and confirmation coordinates must co-occur")
    if (
        first_event is not None
        and first_confirmation is not None
        and first_confirmation < first_event
    ):
        raise LeftTruncationError("event confirmation cannot precede the event")
    if endpoint.exact_landmark_observed:
        if (
            endpoint.landmark_capacity_Ah is None
            or isinstance(endpoint.landmark_capacity_Ah, bool)
            or not isinstance(endpoint.landmark_capacity_Ah, (int, float))
            or not isfinite(float(endpoint.landmark_capacity_Ah))
            or float(endpoint.landmark_capacity_Ah) <= 0.0
        ):
            raise LeftTruncationError("exact landmark requires a valid capacity")
    elif endpoint.landmark_capacity_Ah is not None:
        raise LeftTruncationError("missing exact landmark cannot carry its capacity")

    if endpoint.landmark_confirmation_class == "exact_landmark_above_threshold":
        if (
            not endpoint.exact_landmark_observed
            or endpoint.left_risk_confirmation_anchor_coordinate
            != endpoint.landmark_coordinate
            or endpoint.right_risk_confirmation_anchor_coordinate
            != endpoint.landmark_coordinate
            or endpoint.landmark_capacity_Ah is None
            or endpoint.threshold_capacity_Ah is None
            or float(endpoint.landmark_capacity_Ah)
            <= float(endpoint.threshold_capacity_Ah)
        ):
            raise LeftTruncationError("exact landmark confirmation is inconsistent")
    elif endpoint.landmark_confirmation_class == ("sparse_two_sided_above_threshold"):
        left_anchor = endpoint.left_risk_confirmation_anchor_coordinate
        right_anchor = endpoint.right_risk_confirmation_anchor_coordinate
        if (
            endpoint.exact_landmark_observed
            or left_anchor is None
            or right_anchor is None
            or not left_anchor < endpoint.landmark_coordinate < right_anchor
        ):
            raise LeftTruncationError("sparse landmark confirmation is inconsistent")
    elif endpoint.landmark_confirmation_class is not None:
        raise LeftTruncationError("unknown landmark confirmation class")

    if endpoint.terminal_reason not in {"no_post_p100_followup", "at_risk"}:
        if endpoint.landmark_confirmation_class is not None:
            raise LeftTruncationError(
                "excluded pre-confirmation endpoint cannot claim landmark confirmation"
            )
    if endpoint.terminal_reason == "crossing_before_p100":
        if (
            first_event is None
            or first_confirmation is None
            or first_event >= endpoint.landmark_coordinate
            or first_confirmation > endpoint.landmark_coordinate
        ):
            raise LeftTruncationError("pre-p100 crossing fields are inconsistent")
    elif endpoint.terminal_reason == "crossing_at_p100":
        if first_event != endpoint.landmark_coordinate:
            raise LeftTruncationError("p100 crossing does not occur at the landmark")
    elif endpoint.terminal_reason == ("p100_not_above_without_confirmed_event"):
        if (
            not endpoint.exact_landmark_observed
            or endpoint.landmark_capacity_Ah is None
            or endpoint.threshold_capacity_Ah is None
            or float(endpoint.landmark_capacity_Ah)
            > float(endpoint.threshold_capacity_Ah)
        ):
            raise LeftTruncationError("low-p100 exclusion fields are inconsistent")
    elif endpoint.terminal_reason == "no_post_p100_followup":
        if (
            endpoint.post_landmark_observation_count != 0
            or endpoint.landmark_confirmation_class != "exact_landmark_above_threshold"
        ):
            raise LeftTruncationError("no-follow-up endpoint fields are inconsistent")

    if not endpoint.at_risk:
        if endpoint.event_observed or endpoint.censor_type is not None:
            raise LeftTruncationError("excluded endpoint cannot carry an event")
        if any(
            value is not None
            for value in (
                endpoint.entry_absolute_coordinate,
                endpoint.entry_remaining_coordinate,
                endpoint.left_bound_coordinate,
                endpoint.right_bound_coordinate,
                endpoint.right_censor_bound,
                endpoint.event_interval_width,
            )
        ):
            raise LeftTruncationError("excluded endpoint cannot carry score bounds")
        if endpoint.entry_mode is not None:
            raise LeftTruncationError("excluded endpoint cannot carry an entry mode")
        return

    if endpoint.landmark_confirmation_class not in {
        "exact_landmark_above_threshold",
        "sparse_two_sided_above_threshold",
    }:
        raise LeftTruncationError("at-risk endpoint lacks landmark-risk confirmation")
    left = endpoint.left_bound_coordinate
    right = endpoint.right_bound_coordinate
    censor = endpoint.right_censor_bound
    entry = endpoint.entry_absolute_coordinate
    if entry is None:
        raise LeftTruncationError("at-risk endpoint lacks a risk-entry coordinate")
    if endpoint.entry_remaining_coordinate != entry - endpoint.landmark_coordinate:
        raise LeftTruncationError(
            "remaining entry must equal absolute entry minus the landmark"
        )
    if endpoint.landmark_confirmation_class == "exact_landmark_above_threshold":
        if entry != endpoint.landmark_coordinate or endpoint.entry_mode != (
            "exact_p100_entry"
        ):
            raise LeftTruncationError(
                "exact-landmark endpoint must enter at the landmark"
            )
    elif entry != endpoint.right_risk_confirmation_anchor_coordinate or (
        endpoint.entry_mode != "sparse_two_sided_delayed_entry"
    ):
        raise LeftTruncationError(
            "sparse endpoint must enter at its post-landmark risk anchor"
        )
    if endpoint.event_observed:
        if endpoint.censor_type != "interval":
            raise LeftTruncationError("event endpoint must be interval censored")
        if left is None or right is None:
            raise LeftTruncationError("interval endpoint requires both bounds")
        if not (
            endpoint.landmark_coordinate <= entry <= left < right
            and endpoint.event_interval_width == right - left
            and censor is None
        ):
            raise LeftTruncationError("interval endpoint violates L < R")
        if first_event != right or first_confirmation is None:
            raise LeftTruncationError("event interval does not match event evidence")
    else:
        if endpoint.censor_type != "right":
            raise LeftTruncationError("non-event endpoint must be right censored")
        if (
            left is None
            or censor is None
            or left != censor
            or not endpoint.landmark_coordinate <= entry <= left
            or right is not None
            or endpoint.event_interval_width is not None
        ):
            raise LeftTruncationError("right-censored endpoint has invalid bounds")
        if first_event is not None or first_confirmation is not None:
            raise LeftTruncationError(
                "right-censored endpoint carries a confirmed event"
            )


def derive_left_truncated_endpoint(
    observations: Sequence[CapacityObservation],
    *,
    source_family_id: str,
    anonymous_cell_key: str,
    endpoint_variant_id: str,
    landmark_mode: str,
    semantic_qc_pass: bool,
    prefix_complete: bool,
    reference_complete: bool,
    reference_capacity_Ah: float | None,
    landmark_coordinate: int = 100,
    event_search_start_coordinate: int = 1,
    threshold_fraction: float = 0.80,
    persistence_required: bool = False,
) -> LeftTruncatedEndpoint:
    """Derive one dense or sparse endpoint without synthesizing p100.

    For sparse RPT observations, risk at p100 is confirmed either by an exact
    above-threshold observation or by the nearest observations strictly before
    and after p100 both being above threshold.  The latter observation becomes
    the post-landmark risk anchor; it is not rewritten as coordinate 100.
    """

    semantic_qc_pass = _exact_bool(semantic_qc_pass, name="semantic_qc_pass")
    prefix_complete = _exact_bool(prefix_complete, name="prefix_complete")
    reference_complete = _exact_bool(reference_complete, name="reference_complete")
    persistence_required = _exact_bool(
        persistence_required, name="persistence_required"
    )
    source_family_id = _validate_identifier(source_family_id, name="source_family_id")
    anonymous_cell_key = _validate_identifier(
        anonymous_cell_key, name="anonymous_cell_key"
    )
    endpoint_variant_id = _validate_identifier(
        endpoint_variant_id, name="endpoint_variant_id"
    )
    if landmark_mode not in LANDMARK_MODES:
        raise LeftTruncationError("unknown landmark mode")
    if (
        isinstance(landmark_coordinate, bool)
        or not isinstance(landmark_coordinate, int)
        or landmark_coordinate < 1
    ):
        raise LeftTruncationError("landmark coordinate must be a positive integer")
    if (
        isinstance(event_search_start_coordinate, bool)
        or not isinstance(event_search_start_coordinate, int)
        or not 1 <= event_search_start_coordinate <= landmark_coordinate
    ):
        raise LeftTruncationError(
            "event-search start must be an integer in [1, landmark]"
        )
    if (
        isinstance(threshold_fraction, bool)
        or not isinstance(threshold_fraction, (int, float))
        or not isfinite(float(threshold_fraction))
        or not 0.0 < float(threshold_fraction) < 1.0
    ):
        raise LeftTruncationError("threshold fraction must lie in (0, 1)")

    reference_valid = (
        reference_capacity_Ah is not None
        and not isinstance(reference_capacity_Ah, bool)
        and isinstance(reference_capacity_Ah, (int, float))
        and isfinite(float(reference_capacity_Ah))
        and float(reference_capacity_Ah) > 0.0
    )
    if reference_complete and not reference_valid:
        raise LeftTruncationError(
            "a complete reference must be a finite positive number"
        )
    threshold = (
        float(reference_capacity_Ah) * float(threshold_fraction)
        if reference_valid
        else None
    )
    ordered = _validate_observations(observations) if semantic_qc_pass else []
    by_coordinate = {item.coordinate: item for item in ordered}
    landmark = by_coordinate.get(landmark_coordinate)
    post_landmark_count = sum(item.coordinate > landmark_coordinate for item in ordered)

    events: list[_EventEvidence] = []
    first_event: _EventEvidence | None = None
    recovery = False
    if threshold is not None and semantic_qc_pass:
        events = _event_evidence(
            ordered,
            threshold=threshold,
            persistence_required=persistence_required,
            event_search_start_coordinate=event_search_start_coordinate,
        )
        first_event = events[0] if events else None
        raw_crossing_index = next(
            (
                index
                for index, item in enumerate(ordered)
                if item.coordinate >= event_search_start_coordinate
                and float(item.capacity_Ah) <= threshold
            ),
            None,
        )
        recovery = bool(
            raw_crossing_index is not None
            and any(
                float(item.capacity_Ah) > threshold
                for item in ordered[raw_crossing_index + 1 :]
            )
        )

    confirmation_class: str | None = None
    confirmation_left: int | None = None
    confirmation_right: int | None = None
    risk_anchor_index: int | None = None

    def finish(
        reason: str,
        detail: str,
        *,
        event_observed: bool = False,
        censor_type: str | None = None,
        left: int | None = None,
        right: int | None = None,
        censor: int | None = None,
    ) -> LeftTruncatedEndpoint:
        first_coordinate = (
            ordered[first_event.event_index].coordinate
            if first_event is not None
            else None
        )
        confirmation_coordinate = (
            ordered[first_event.confirmation_index].coordinate
            if first_event is not None
            else None
        )
        result = LeftTruncatedEndpoint(
            source_family_id=source_family_id,
            anonymous_cell_key=anonymous_cell_key,
            endpoint_variant_id=endpoint_variant_id,
            landmark_mode=landmark_mode,
            landmark_coordinate=landmark_coordinate,
            event_search_start_coordinate=event_search_start_coordinate,
            reference_capacity_Ah=(
                float(reference_capacity_Ah) if reference_valid else None
            ),
            threshold_fraction=float(threshold_fraction),
            threshold_capacity_Ah=threshold,
            persistence_required=persistence_required,
            terminal_reason=reason,
            terminal_detail=detail,
            landmark_confirmation_class=confirmation_class,
            entry_mode=(
                (
                    "sparse_two_sided_delayed_entry"
                    if confirmation_class == "sparse_two_sided_above_threshold"
                    else "exact_p100_entry"
                )
                if reason == "at_risk"
                else None
            ),
            entry_absolute_coordinate=(
                confirmation_right if reason == "at_risk" else None
            ),
            entry_remaining_coordinate=(
                confirmation_right - landmark_coordinate
                if reason == "at_risk" and confirmation_right is not None
                else None
            ),
            left_risk_confirmation_anchor_coordinate=confirmation_left,
            right_risk_confirmation_anchor_coordinate=confirmation_right,
            exact_landmark_observed=landmark is not None,
            landmark_capacity_Ah=(
                float(landmark.capacity_Ah) if landmark is not None else None
            ),
            first_variant_event_coordinate=first_coordinate,
            first_variant_event_confirmation_coordinate=confirmation_coordinate,
            first_raw_crossing_recovery_observed=recovery,
            post_landmark_observation_count=post_landmark_count,
            at_risk=reason == "at_risk",
            event_observed=event_observed,
            censor_type=censor_type,
            left_bound_coordinate=left,
            right_bound_coordinate=right,
            right_censor_bound=censor,
            event_interval_width=(
                right - left if right is not None and left is not None else None
            ),
        )
        validate_left_truncated_endpoint(result)
        return result

    if not semantic_qc_pass:
        return finish("semantic_QC_fail", "semantic_QC_failed")
    if not prefix_complete:
        return finish("prefix_incomplete", "analysis_prefix_incomplete")
    if not reference_complete:
        return finish("reference_incomplete", "reference_window_incomplete")
    assert threshold is not None

    if landmark_mode == DENSE_EXACT_P100:
        if landmark is None:
            return finish("landmark_unavailable_or_ambiguous", "exact_landmark_missing")
        risk_anchor_index = ordered.index(landmark)
    else:
        if landmark is not None:
            risk_anchor_index = ordered.index(landmark)
        else:
            if first_event is not None:
                event_coordinate = ordered[first_event.event_index].coordinate
                confirm_coordinate = ordered[first_event.confirmation_index].coordinate
                if event_coordinate < landmark_coordinate < confirm_coordinate:
                    return finish(
                        "landmark_unavailable_or_ambiguous",
                        "variant_event_confirmation_straddles_landmark",
                    )
                if event_coordinate < landmark_coordinate and (
                    confirm_coordinate <= landmark_coordinate
                ):
                    return finish(
                        "crossing_before_p100",
                        "variant_event_confirmed_before_landmark",
                    )
            before = [
                (index, item)
                for index, item in enumerate(ordered)
                if item.coordinate < landmark_coordinate
            ]
            after = [
                (index, item)
                for index, item in enumerate(ordered)
                if item.coordinate > landmark_coordinate
            ]
            if not before or not after:
                return finish(
                    "landmark_unavailable_or_ambiguous",
                    "sparse_two_sided_landmark_anchor_missing",
                )
            before_index, before_item = before[-1]
            after_index, after_item = after[0]
            if (
                float(before_item.capacity_Ah) <= threshold
                or float(after_item.capacity_Ah) <= threshold
            ):
                return finish(
                    "landmark_unavailable_or_ambiguous",
                    "sparse_landmark_bracket_not_above_on_both_sides",
                )
            risk_anchor_index = after_index
            confirmation_class = "sparse_two_sided_above_threshold"
            confirmation_left = before_item.coordinate
            confirmation_right = after_item.coordinate

    assert risk_anchor_index is not None
    if first_event is not None:
        event_coordinate = ordered[first_event.event_index].coordinate
        confirm_coordinate = ordered[first_event.confirmation_index].coordinate
        if event_coordinate < landmark_coordinate:
            if confirm_coordinate > landmark_coordinate:
                return finish(
                    "landmark_unavailable_or_ambiguous",
                    "variant_event_confirmation_straddles_landmark",
                )
            return finish(
                "crossing_before_p100",
                "variant_event_confirmed_before_landmark",
            )
        if event_coordinate == landmark_coordinate:
            return finish("crossing_at_p100", "variant_event_at_landmark")

    assert landmark is not None or landmark_mode == SPARSE_RPT_EXACT_OR_BRACKET
    if landmark is not None and float(landmark.capacity_Ah) <= threshold:
        return finish(
            "p100_not_above_without_confirmed_event",
            "landmark_low_without_confirmed_persistence_event",
        )
    if landmark is not None:
        confirmation_class = "exact_landmark_above_threshold"
        confirmation_left = landmark_coordinate
        confirmation_right = landmark_coordinate

    if landmark is not None and post_landmark_count == 0:
        return finish("no_post_p100_followup", "no_observation_after_exact_landmark")

    post_risk_events = [
        event for event in events if event.event_index > risk_anchor_index
    ]
    if post_risk_events:
        event = post_risk_events[0]
        right = ordered[event.event_index].coordinate
        above_before = [
            item.coordinate
            for item in ordered[risk_anchor_index : event.event_index]
            if float(item.capacity_Ah) > threshold
        ]
        if not above_before:
            raise LeftTruncationError("post-landmark event has no above-threshold L")
        return finish(
            "at_risk",
            (
                "persistence_confirmed_interval_event"
                if persistence_required
                else "interval_event_observed"
            ),
            event_observed=True,
            censor_type="interval",
            left=above_before[-1],
            right=right,
        )

    above_at_or_after_anchor = [
        item.coordinate
        for item in ordered[risk_anchor_index:]
        if float(item.capacity_Ah) > threshold
    ]
    if not above_at_or_after_anchor:
        raise LeftTruncationError("confirmed risk anchor is not above threshold")
    censor = above_at_or_after_anchor[-1]
    return finish(
        "at_risk",
        (
            "right_censored_no_persistent_event"
            if persistence_required
            else "right_censored"
        ),
        censor_type="right",
        left=censor,
        censor=censor,
    )


def derive_standard_variants(
    observations: Sequence[CapacityObservation],
    *,
    source_family_id: str,
    anonymous_cell_key: str,
    landmark_mode: str,
    semantic_qc_pass: bool,
    prefix_complete: bool,
    reference_complete: bool,
    reference_capacity_Ah: float | None,
    landmark_coordinate: int = 100,
    event_search_start_coordinate: int = 1,
) -> dict[str, LeftTruncatedEndpoint]:
    """Derive primary, persistence, 79%, and 81% risk sets independently."""

    return {
        name: derive_left_truncated_endpoint(
            observations,
            source_family_id=source_family_id,
            anonymous_cell_key=anonymous_cell_key,
            endpoint_variant_id=name,
            landmark_mode=landmark_mode,
            semantic_qc_pass=semantic_qc_pass,
            prefix_complete=prefix_complete,
            reference_complete=reference_complete,
            reference_capacity_Ah=reference_capacity_Ah,
            landmark_coordinate=landmark_coordinate,
            event_search_start_coordinate=event_search_start_coordinate,
            threshold_fraction=threshold,
            persistence_required=persistence,
        )
        for name, threshold, persistence in STANDARD_VARIANTS
    }


def validate_stage_denominators(
    stages: Mapping[str, int], *, expected_total: int
) -> None:
    """Validate the exact stage set, total, and monotonic attrition."""

    if (
        isinstance(expected_total, bool)
        or not isinstance(expected_total, int)
        or expected_total < 0
    ):
        raise LeftTruncationError("expected total must be a nonnegative integer")
    if set(stages) != set(STAGE_DENOMINATORS):
        raise LeftTruncationError("stage denominator field set is incomplete")
    values: list[int] = []
    for name in STAGE_DENOMINATORS:
        value = stages[name]
        if isinstance(value, bool) or not isinstance(value, int) or value < 0:
            raise LeftTruncationError("stage denominators must be nonnegative integers")
        values.append(value)
    if values[0] != expected_total:
        raise LeftTruncationError("stage total does not equal the expected population")
    if any(left < right for left, right in zip(values, values[1:])):
        raise LeftTruncationError("stage denominators must be nonincreasing")


def aggregate_endpoint_flow(
    endpoints: Iterable[LeftTruncatedEndpoint],
    *,
    expected_source_family_id: str | None = None,
    expected_endpoint_variant_id: str | None = None,
) -> dict[str, object]:
    """Validate identity, stage monotonicity, and flow for exactly one variant."""

    if expected_source_family_id is not None:
        expected_source_family_id = _validate_identifier(
            expected_source_family_id, name="expected_source_family_id"
        )
    if expected_endpoint_variant_id is not None:
        expected_endpoint_variant_id = _validate_identifier(
            expected_endpoint_variant_id, name="expected_endpoint_variant_id"
        )

    rows = list(endpoints)
    if not rows:
        raise LeftTruncationError("endpoint flow cannot be empty")
    terminal_counts = {reason: 0 for reason in TERMINAL_REASONS}
    stages = {stage: 0 for stage in STAGE_DENOMINATORS}
    interval_event = 0
    right_censored = 0
    identities: set[tuple[str, str, str]] = set()
    variants: set[str] = set()
    families: set[str] = set()
    for row in rows:
        validate_left_truncated_endpoint(row)
        identity = (
            row.source_family_id,
            row.anonymous_cell_key,
            row.endpoint_variant_id,
        )
        if identity in identities:
            raise LeftTruncationError("duplicate family/cell/variant identity")
        identities.add(identity)
        variants.add(row.endpoint_variant_id)
        families.add(row.source_family_id)
        if (
            expected_source_family_id is not None
            and row.source_family_id != expected_source_family_id
        ):
            raise LeftTruncationError("endpoint belongs to an unexpected family")
        if (
            expected_endpoint_variant_id is not None
            and row.endpoint_variant_id != expected_endpoint_variant_id
        ):
            raise LeftTruncationError("endpoint belongs to an unexpected variant")
        terminal_counts[row.terminal_reason] += 1
        rank = _TERMINAL_RANK[row.terminal_reason]
        stages["total_physical_cells"] += 1
        for index, stage in enumerate(STAGE_DENOMINATORS[1:-1], start=1):
            if rank >= index:
                stages[stage] += 1
        if row.at_risk:
            stages["at_risk"] += 1
        if row.event_observed:
            interval_event += 1
        elif row.at_risk:
            right_censored += 1
    if len(variants) != 1:
        raise LeftTruncationError("one aggregate must contain exactly one variant")
    total = len(rows)
    total_passed = sum(terminal_counts.values()) == total
    risk_passed = terminal_counts["at_risk"] == interval_event + right_censored
    stage_values = [stages[name] for name in STAGE_DENOMINATORS]
    stages_monotonic = all(
        left >= right for left, right in zip(stage_values, stage_values[1:])
    )
    validate_stage_denominators(stages, expected_total=total)
    if stages["at_risk"] != terminal_counts["at_risk"]:
        raise LeftTruncationError("final stage does not equal the at-risk terminal")
    if not total_passed or not risk_passed or not stages_monotonic:
        raise LeftTruncationError("endpoint-flow conservation failed")
    return {
        "total": total,
        "source_family_ids": sorted(families),
        "endpoint_variant_id": next(iter(variants)),
        "terminal_reason_priority": list(TERMINAL_REASONS),
        "terminal_reason_counts": terminal_counts,
        "stage_denominators": stages,
        "interval_event": interval_event,
        "right_censored": right_censored,
        "total_terminal_reason_equation_passed": total_passed,
        "at_risk_event_censor_equation_passed": risk_passed,
        "stage_denominators_nonincreasing": stages_monotonic,
    }


def aggregate_standard_variant_flows(
    records: Iterable[Mapping[str, LeftTruncatedEndpoint]],
    *,
    expected_source_family_id: str | None = None,
) -> dict[str, dict[str, object]]:
    """Aggregate four separately derived variant flows across physical cells."""

    rows = list(records)
    expected = {name for name, _threshold, _persistence in STANDARD_VARIANTS}
    for row in rows:
        if set(row) != expected:
            raise LeftTruncationError("record variant set does not match the lock")
        identities = {
            (endpoint.source_family_id, endpoint.anonymous_cell_key)
            for endpoint in row.values()
        }
        if len(identities) != 1:
            raise LeftTruncationError(
                "one physical-cell record has inconsistent family/cell identity"
            )
        if any(endpoint.endpoint_variant_id != name for name, endpoint in row.items()):
            raise LeftTruncationError("variant key and endpoint identity disagree")
    return {
        name: aggregate_endpoint_flow(
            (row[name] for row in rows),
            expected_source_family_id=expected_source_family_id,
            expected_endpoint_variant_id=name,
        )
        for name in sorted(expected)
    }
