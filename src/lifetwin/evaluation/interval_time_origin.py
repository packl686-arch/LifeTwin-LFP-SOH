"""Pure conversion from absolute endpoint coordinates to landmark residual time.

The constants in this module are intentionally local to this mechanical
transform.  A later integration change may unify them with a scoring contract;
this module does not import or modify any scorer.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass
import hashlib
import json
from math import isclose, isfinite
import re
from typing import Iterable, Mapping


COORDINATE_BASIS_REMAINING = "remaining_after_landmark"
TIME_ORIGIN_TRANSFORM_ID = "lifetwin.interval_time_origin.remaining.v2_delayed_entry"
_CENSOR_TYPES = frozenset({"interval", "right"})


class IntervalTimeOriginError(ValueError):
    """Raised when an endpoint or batch violates the time-origin contract."""


Coordinate = int | float


@dataclass(frozen=True)
class AbsoluteIntervalEndpoint:
    """One anonymous endpoint on its source's absolute coordinate."""

    task_id: str
    source_family_id: str
    anonymous_cell_key: str
    endpoint_variant_id: str
    landmark_coordinate: Coordinate
    censor_type: str
    absolute_left_bound: Coordinate
    absolute_right_bound: Coordinate | None
    time_scale: str
    # ``None`` is the backward-compatible exact-landmark entry contract.
    # Sparse inspection schedules must carry their first post-landmark
    # above-threshold confirmation coordinate explicitly.
    absolute_entry_bound: Coordinate | None = None


@dataclass(frozen=True)
class RemainingIntervalEndpoint:
    """Absolute endpoint plus its conditionally remaining coordinate."""

    task_id: str
    source_family_id: str
    anonymous_cell_key: str
    endpoint_variant_id: str
    landmark_coordinate: Coordinate
    censor_type: str
    absolute_left_bound: Coordinate
    absolute_right_bound: Coordinate | None
    time_scale: str
    remaining_left_bound: Coordinate
    remaining_right_bound: Coordinate | None
    coordinate_basis: str
    transform_id: str
    absolute_row_digest_sha256: str
    transformed_row_digest_sha256: str
    absolute_entry_bound: Coordinate | None = None
    remaining_entry_bound: Coordinate | None = None

    def to_dict(self) -> dict[str, object]:
        return asdict(self)


@dataclass(frozen=True)
class RemainingEndpointBatch:
    """One task/landmark/time-scale batch with preserved input order."""

    task_id: str
    landmark_coordinate: Coordinate
    time_scale: str
    row_count: int
    rows: tuple[RemainingIntervalEndpoint, ...]
    batch_digest_sha256: str


def _identifier(value: object, *, name: str) -> str:
    if not isinstance(value, str) or not value or value != value.strip():
        raise IntervalTimeOriginError(
            f"{name} must be a nonempty string without surrounding whitespace"
        )
    return value


def _coordinate(value: object, *, name: str) -> Coordinate:
    if (
        isinstance(value, bool)
        or not isinstance(value, (int, float))
        or not isfinite(float(value))
    ):
        raise IntervalTimeOriginError(f"{name} must be a finite numeric coordinate")
    return value


def _canonical_digest(value: Mapping[str, object]) -> str:
    encoded = json.dumps(
        value,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
        allow_nan=False,
    ).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


def _absolute_payload(row: AbsoluteIntervalEndpoint) -> dict[str, object]:
    return {
        "task_id": row.task_id,
        "source_family_id": row.source_family_id,
        "anonymous_cell_key": row.anonymous_cell_key,
        "endpoint_variant_id": row.endpoint_variant_id,
        "landmark_coordinate": row.landmark_coordinate,
        "censor_type": row.censor_type,
        "absolute_left_bound": row.absolute_left_bound,
        "absolute_right_bound": row.absolute_right_bound,
        "time_scale": row.time_scale,
        "absolute_entry_bound": row.absolute_entry_bound,
    }


def _remaining_payload(row: RemainingIntervalEndpoint) -> dict[str, object]:
    value = row.to_dict()
    value.pop("transformed_row_digest_sha256")
    return value


def absolute_row_digest(row: AbsoluteIntervalEndpoint) -> str:
    """Return a deterministic digest over already-anonymous input fields."""

    validate_absolute_endpoint(row)
    return _canonical_digest(_absolute_payload(row))


def _validate_task_landmark(task_id: str, landmark: Coordinate) -> None:
    match = re.fullmatch(r"p([1-9][0-9]*)", task_id)
    if match is not None and float(landmark) != float(int(match.group(1))):
        raise IntervalTimeOriginError(
            "pNN task identifier and landmark coordinate disagree"
        )


def validate_absolute_endpoint(row: AbsoluteIntervalEndpoint) -> None:
    """Validate one absolute interval or right-censor row."""

    if not isinstance(row, AbsoluteIntervalEndpoint):
        raise IntervalTimeOriginError("row must be an AbsoluteIntervalEndpoint")
    task_id = _identifier(row.task_id, name="task_id")
    _identifier(row.source_family_id, name="source_family_id")
    _identifier(row.anonymous_cell_key, name="anonymous_cell_key")
    _identifier(row.endpoint_variant_id, name="endpoint_variant_id")
    _identifier(row.time_scale, name="time_scale")
    landmark = _coordinate(row.landmark_coordinate, name="landmark_coordinate")
    left = _coordinate(row.absolute_left_bound, name="absolute_left_bound")
    entry = (
        landmark
        if row.absolute_entry_bound is None
        else _coordinate(row.absolute_entry_bound, name="absolute_entry_bound")
    )
    if float(landmark) < 0.0:
        raise IntervalTimeOriginError("landmark coordinate cannot be negative")
    _validate_task_landmark(task_id, landmark)
    if row.censor_type not in _CENSOR_TYPES:
        raise IntervalTimeOriginError("censor_type must be interval or right")
    if row.censor_type == "interval":
        if row.absolute_right_bound is None:
            raise IntervalTimeOriginError("interval row requires an absolute R")
        right = _coordinate(row.absolute_right_bound, name="absolute_right_bound")
        if not float(landmark) <= float(entry) <= float(left) < float(right):
            raise IntervalTimeOriginError(
                "absolute interval must satisfy landmark <= entry <= L < R"
            )
    else:
        if row.absolute_right_bound is not None:
            raise IntervalTimeOriginError("right-censor row requires R=None")
        if not float(landmark) <= float(entry) <= float(left) or not float(
            left
        ) > float(landmark):
            raise IntervalTimeOriginError(
                "right censor must satisfy landmark <= entry <= C and C > landmark"
            )


def convert_absolute_endpoint(
    row: AbsoluteIntervalEndpoint,
) -> RemainingIntervalEndpoint:
    """Convert an absolute endpoint while preserving its complete lineage."""

    validate_absolute_endpoint(row)
    absolute_entry = (
        row.landmark_coordinate
        if row.absolute_entry_bound is None
        else row.absolute_entry_bound
    )
    remaining_left = row.absolute_left_bound - row.landmark_coordinate
    remaining_right = (
        row.absolute_right_bound - row.landmark_coordinate
        if row.absolute_right_bound is not None
        else None
    )
    absolute_digest = _canonical_digest(_absolute_payload(row))
    provisional = RemainingIntervalEndpoint(
        **_absolute_payload(row),
        remaining_left_bound=remaining_left,
        remaining_right_bound=remaining_right,
        coordinate_basis=COORDINATE_BASIS_REMAINING,
        transform_id=TIME_ORIGIN_TRANSFORM_ID,
        absolute_row_digest_sha256=absolute_digest,
        transformed_row_digest_sha256="pending",
        remaining_entry_bound=absolute_entry - row.landmark_coordinate,
    )
    transformed_digest = _canonical_digest(_remaining_payload(provisional))
    result = RemainingIntervalEndpoint(
        **{
            **provisional.to_dict(),
            "transformed_row_digest_sha256": transformed_digest,
        }
    )
    validate_remaining_endpoint(result)
    return result


def validate_remaining_endpoint(row: RemainingIntervalEndpoint) -> None:
    """Validate formulae, basis, and both deterministic row digests."""

    if not isinstance(row, RemainingIntervalEndpoint):
        raise IntervalTimeOriginError("row must be a RemainingIntervalEndpoint")
    absolute = AbsoluteIntervalEndpoint(
        task_id=row.task_id,
        source_family_id=row.source_family_id,
        anonymous_cell_key=row.anonymous_cell_key,
        endpoint_variant_id=row.endpoint_variant_id,
        landmark_coordinate=row.landmark_coordinate,
        censor_type=row.censor_type,
        absolute_left_bound=row.absolute_left_bound,
        absolute_right_bound=row.absolute_right_bound,
        time_scale=row.time_scale,
        absolute_entry_bound=row.absolute_entry_bound,
    )
    validate_absolute_endpoint(absolute)
    if row.coordinate_basis != COORDINATE_BASIS_REMAINING:
        raise IntervalTimeOriginError(
            "coordinate basis is not remaining-after-landmark"
        )
    if row.transform_id != TIME_ORIGIN_TRANSFORM_ID:
        raise IntervalTimeOriginError("time-origin transform identifier drifted")
    remaining_left = _coordinate(row.remaining_left_bound, name="remaining_left_bound")
    if row.remaining_entry_bound is None:
        raise IntervalTimeOriginError("remaining endpoint requires an entry bound")
    remaining_entry = _coordinate(
        row.remaining_entry_bound, name="remaining_entry_bound"
    )
    absolute_entry = (
        row.landmark_coordinate
        if row.absolute_entry_bound is None
        else row.absolute_entry_bound
    )
    expected_entry = absolute_entry - row.landmark_coordinate
    expected_left = row.absolute_left_bound - row.landmark_coordinate
    if float(remaining_left) < 0.0 or not isclose(
        float(remaining_left), float(expected_left), rel_tol=1e-12, abs_tol=1e-12
    ):
        raise IntervalTimeOriginError("remaining L does not equal absolute L - p")
    if float(remaining_entry) < 0.0 or not isclose(
        float(remaining_entry), float(expected_entry), rel_tol=1e-12, abs_tol=1e-12
    ):
        raise IntervalTimeOriginError(
            "remaining entry does not equal absolute entry - p"
        )
    if float(remaining_entry) > float(remaining_left):
        raise IntervalTimeOriginError("remaining entry cannot exceed remaining L")
    if row.censor_type == "interval":
        if row.remaining_right_bound is None or row.absolute_right_bound is None:
            raise IntervalTimeOriginError("interval transform requires remaining R")
        remaining_right = _coordinate(
            row.remaining_right_bound, name="remaining_right_bound"
        )
        expected_right = row.absolute_right_bound - row.landmark_coordinate
        if not (
            float(remaining_left) < float(remaining_right)
            and isclose(
                float(remaining_right),
                float(expected_right),
                rel_tol=1e-12,
                abs_tol=1e-12,
            )
        ):
            raise IntervalTimeOriginError("remaining interval must satisfy 0 <= L < R")
    elif row.remaining_right_bound is not None:
        raise IntervalTimeOriginError(
            "right-censor transform requires remaining R=None"
        )
    if row.censor_type == "right" and not float(remaining_left) > 0.0:
        raise IntervalTimeOriginError("right-censor remaining L must be positive")

    expected_absolute_digest = _canonical_digest(_absolute_payload(absolute))
    if row.absolute_row_digest_sha256 != expected_absolute_digest:
        raise IntervalTimeOriginError("absolute-row lineage digest mismatch")
    expected_transformed_digest = _canonical_digest(_remaining_payload(row))
    if row.transformed_row_digest_sha256 != expected_transformed_digest:
        raise IntervalTimeOriginError("transformed-row digest mismatch")


def restore_absolute_endpoint(
    row: RemainingIntervalEndpoint,
) -> AbsoluteIntervalEndpoint:
    """Strictly verify lineage and return the exact preserved absolute row."""

    validate_remaining_endpoint(row)
    result = AbsoluteIntervalEndpoint(
        task_id=row.task_id,
        source_family_id=row.source_family_id,
        anonymous_cell_key=row.anonymous_cell_key,
        endpoint_variant_id=row.endpoint_variant_id,
        landmark_coordinate=row.landmark_coordinate,
        censor_type=row.censor_type,
        absolute_left_bound=row.absolute_left_bound,
        absolute_right_bound=row.absolute_right_bound,
        time_scale=row.time_scale,
        absolute_entry_bound=row.absolute_entry_bound,
    )
    if absolute_row_digest(result) != row.absolute_row_digest_sha256:
        raise IntervalTimeOriginError("round-trip absolute digest mismatch")
    return result


def _batch_digest(
    *,
    task_id: str,
    landmark_coordinate: Coordinate,
    time_scale: str,
    rows: tuple[RemainingIntervalEndpoint, ...],
) -> str:
    return _canonical_digest(
        {
            "task_id": task_id,
            "landmark_coordinate": landmark_coordinate,
            "time_scale": time_scale,
            "row_count": len(rows),
            "ordered_transformed_row_digests": [
                row.transformed_row_digest_sha256 for row in rows
            ],
        }
    )


def convert_absolute_endpoint_batch(
    rows: Iterable[AbsoluteIntervalEndpoint],
    *,
    expected_task_id: str | None = None,
    expected_landmark_coordinate: Coordinate | None = None,
    expected_time_scale: str | None = None,
) -> RemainingEndpointBatch:
    """Convert one homogeneous task/landmark/time-scale batch in input order."""

    values = list(rows)
    if not values:
        raise IntervalTimeOriginError("endpoint batch cannot be empty")
    if expected_task_id is not None:
        expected_task_id = _identifier(expected_task_id, name="expected_task_id")
    if expected_landmark_coordinate is not None:
        expected_landmark_coordinate = _coordinate(
            expected_landmark_coordinate, name="expected_landmark_coordinate"
        )
    if expected_time_scale is not None:
        expected_time_scale = _identifier(
            expected_time_scale, name="expected_time_scale"
        )

    identities: set[tuple[str, str, str, str]] = set()
    task_ids: set[str] = set()
    landmarks: set[Coordinate] = set()
    time_scales: set[str] = set()
    converted: list[RemainingIntervalEndpoint] = []
    for row in values:
        validate_absolute_endpoint(row)
        identity = (
            row.task_id,
            row.source_family_id,
            row.anonymous_cell_key,
            row.endpoint_variant_id,
        )
        if identity in identities:
            raise IntervalTimeOriginError("duplicate task/family/cell/variant identity")
        identities.add(identity)
        task_ids.add(row.task_id)
        landmarks.add(row.landmark_coordinate)
        time_scales.add(row.time_scale)
        converted.append(convert_absolute_endpoint(row))
    if len(task_ids) != 1:
        raise IntervalTimeOriginError("one batch cannot mix endpoint tasks")
    if len(landmarks) != 1:
        raise IntervalTimeOriginError("one batch cannot mix landmarks")
    if len(time_scales) != 1:
        raise IntervalTimeOriginError("one batch cannot mix time scales")
    task_id = next(iter(task_ids))
    landmark = next(iter(landmarks))
    time_scale = next(iter(time_scales))
    if expected_task_id is not None and task_id != expected_task_id:
        raise IntervalTimeOriginError("batch task differs from its expected task")
    if expected_landmark_coordinate is not None and float(landmark) != float(
        expected_landmark_coordinate
    ):
        raise IntervalTimeOriginError(
            "batch landmark differs from its expected landmark"
        )
    if expected_time_scale is not None and time_scale != expected_time_scale:
        raise IntervalTimeOriginError(
            "batch time scale differs from its expected scale"
        )
    converted_rows = tuple(converted)
    result = RemainingEndpointBatch(
        task_id=task_id,
        landmark_coordinate=landmark,
        time_scale=time_scale,
        row_count=len(converted_rows),
        rows=converted_rows,
        batch_digest_sha256=_batch_digest(
            task_id=task_id,
            landmark_coordinate=landmark,
            time_scale=time_scale,
            rows=converted_rows,
        ),
    )
    validate_remaining_endpoint_batch(result)
    return result


def validate_remaining_endpoint_batch(batch: RemainingEndpointBatch) -> None:
    """Validate batch identity preservation, homogeneity, and ordered digest."""

    if not isinstance(batch, RemainingEndpointBatch):
        raise IntervalTimeOriginError("batch must be a RemainingEndpointBatch")
    if batch.row_count != len(batch.rows) or batch.row_count < 1:
        raise IntervalTimeOriginError("batch row count is inconsistent")
    identities: set[tuple[str, str, str, str]] = set()
    for row in batch.rows:
        validate_remaining_endpoint(row)
        if (
            row.task_id != batch.task_id
            or float(row.landmark_coordinate) != float(batch.landmark_coordinate)
            or row.time_scale != batch.time_scale
        ):
            raise IntervalTimeOriginError(
                "batch contains a mixed task, landmark, or scale"
            )
        identity = (
            row.task_id,
            row.source_family_id,
            row.anonymous_cell_key,
            row.endpoint_variant_id,
        )
        if identity in identities:
            raise IntervalTimeOriginError("batch contains a duplicate identity")
        identities.add(identity)
    expected = _batch_digest(
        task_id=batch.task_id,
        landmark_coordinate=batch.landmark_coordinate,
        time_scale=batch.time_scale,
        rows=batch.rows,
    )
    if batch.batch_digest_sha256 != expected:
        raise IntervalTimeOriginError("batch lineage digest mismatch")
