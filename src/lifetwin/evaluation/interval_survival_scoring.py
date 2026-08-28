"""Data-independent interval-survival scoring and paired aggregation.

This module scores predictions that have already been produced.  It does not
read project data, fit a model, choose a configuration, or estimate a
censoring distribution.  Event intervals contribute ``S(L) - S(R)`` and
right-censored observations contribute ``S(L)``.

Every survival probability is conditional on being at risk at the landmark.
For remaining-time coordinates, ``S(u)`` means
``P(T - p > u | T > p)``.  For absolute coordinates, ``S(t)`` means
``P(T > t | T > p)`` rather than an unconditional survival curve.  Supporting
an unconditional absolute curve would require explicit division by ``S(p)``
under a separate contract and formula; this module deliberately does not do
that conversion.

The paired comparison deliberately gives every source family equal weight.
Cell-level losses are first averaged within each source-family/seed group,
then across seeds within a family, and only then across source families.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass
import math
import operator
from typing import Iterable


INTERVAL_EVENT = "interval"
RIGHT_CENSORED = "right"
_ALLOWED_CENSORING_STATUSES = frozenset({INTERVAL_EVENT, RIGHT_CENSORED})
REMAINING_AFTER_LANDMARK = "remaining_after_landmark"
ABSOLUTE_OBSERVATION_COORDINATE = "absolute_observation_coordinate"
_ALLOWED_COORDINATE_BASES = frozenset(
    {REMAINING_AFTER_LANDMARK, ABSOLUTE_OBSERVATION_COORDINATE}
)


def _validate_label(value: object, *, name: str) -> str:
    if not isinstance(value, str) or not value:
        raise ValueError(f"{name} must be a non-empty string")
    if value != value.strip():
        raise ValueError(f"{name} cannot have leading or trailing whitespace")
    if not value.isprintable():
        raise ValueError(f"{name} must contain only printable characters")
    return value


def _validate_seed(value: object) -> int:
    if isinstance(value, bool):
        raise ValueError("seed must be a non-negative integer, not boolean")
    try:
        normalized = operator.index(value)
    except TypeError as exc:
        raise ValueError("seed must be a non-negative integer") from exc
    if normalized < 0:
        raise ValueError("seed must be a non-negative integer")
    return int(normalized)


def _finite_float(value: object, *, name: str) -> float:
    if isinstance(value, bool):
        raise ValueError(f"{name} must be numeric, not boolean")
    try:
        normalized = float(value)
    except (TypeError, ValueError) as exc:
        raise ValueError(f"{name} must be numeric") from exc
    if not math.isfinite(normalized):
        raise ValueError(f"{name} must be finite")
    return normalized


def _positive_float(value: object, *, name: str) -> float:
    normalized = _finite_float(value, name=name)
    if normalized <= 0:
        raise ValueError(f"{name} must be positive")
    return normalized


def _nonnegative_float(value: object, *, name: str) -> float:
    normalized = _finite_float(value, name=name)
    if normalized < 0:
        raise ValueError(f"{name} must be non-negative")
    return normalized


def _probability(value: object, *, name: str) -> float:
    normalized = _finite_float(value, name=name)
    if not 0.0 <= normalized <= 1.0:
        raise ValueError(f"{name} must lie in [0, 1]")
    return normalized


def _clip_epsilon(value: object) -> float:
    normalized = _finite_float(value, name="probability_clip_epsilon")
    if not 0.0 < normalized < 0.5:
        raise ValueError("probability_clip_epsilon must lie in (0, 0.5)")
    return normalized


def _catastrophic_harm_threshold(value: object) -> float:
    normalized = _finite_float(value, name="catastrophic_harm_threshold_nats")
    if normalized <= 0.0:
        raise ValueError("catastrophic_harm_threshold_nats must be positive")
    return normalized


def _mean(values: Iterable[float]) -> float:
    materialized = tuple(values)
    if not materialized:
        raise ValueError("cannot average an empty collection")
    return math.fsum(materialized) / len(materialized)


def _quantile(values: Iterable[float], probability: float) -> float:
    ordered = sorted(values)
    if not ordered:
        raise ValueError("cannot calculate a quantile of an empty collection")
    position = (len(ordered) - 1) * probability
    lower = math.floor(position)
    upper = math.ceil(position)
    if lower == upper:
        return ordered[lower]
    weight = position - lower
    return ordered[lower] * (1.0 - weight) + ordered[upper] * weight


@dataclass(frozen=True)
class IntervalSurvivalPredictionRow:
    """One frozen survival prediction for one cell and one random seed."""

    analysis_task_id: str
    landmark_coordinate: float
    time_scale: str
    coordinate_basis: str
    cell_id: str
    source_family: str
    seed: int
    censoring_status: str
    left_bound: float
    right_bound: float | None
    survival_at_left_bound: float
    survival_at_right_bound: float | None
    # Both omitted means exact landmark entry with conditional survival one.
    # Sparse post-landmark risk confirmation must provide both fields.
    entry_bound: float | None = None
    survival_at_entry_bound: float | None = None


@dataclass(frozen=True)
class IntervalSurvivalScoreRow:
    """Auditable per-row likelihood and negative log likelihood."""

    analysis_task_id: str
    landmark_coordinate: float
    time_scale: str
    coordinate_basis: str
    cell_id: str
    source_family: str
    seed: int
    censoring_status: str
    left_bound: float
    right_bound: float | None
    survival_at_left_bound: float
    survival_at_right_bound: float | None
    entry_bound: float
    survival_at_entry_bound: float
    likelihood_numerator_before_entry_conditioning: float
    delayed_entry_conditioning_applied: bool
    unclipped_likelihood: float
    clipped_likelihood: float
    negative_log_likelihood: float
    likelihood_was_clipped: bool
    interval_width: float | None
    probability_clip_epsilon: float

    def to_dict(self) -> dict[str, object]:
        return asdict(self)


def score_interval_survival_row(
    row: IntervalSurvivalPredictionRow,
    *,
    probability_clip_epsilon: float = 1e-12,
) -> IntervalSurvivalScoreRow:
    """Score one interval event or right-censored survival prediction.

    With risk entry ``E``, an interval event uses
    ``[S(L) - S(R)] / S(E)`` and a right-censored row uses ``S(L) / S(E)``.
    Omitting both entry fields is the backward-compatible exact-landmark
    contract ``E=0`` (remaining time) or ``E=landmark`` (absolute time), with
    ``S(E)=1``.  The supplied curve is always conditional on being at risk at
    the landmark.  An unconditional absolute ``S(t)`` is not accepted.

    Under ``remaining_after_landmark``, ``L=0`` is mathematically valid for
    either status.  An endpoint-qualification layer will normally exclude a
    right-censored ``L=0`` row when it means there was no post-landmark
    follow-up; this scoring-only layer does not infer that eligibility fact.
    Zero likelihood is clipped only to keep the logarithm finite; the
    row-level clip flag preserves that fact.
    """

    if not isinstance(row, IntervalSurvivalPredictionRow):
        raise TypeError("row must be an IntervalSurvivalPredictionRow")
    analysis_task_id = _validate_label(
        row.analysis_task_id,
        name="analysis_task_id",
    )
    landmark_coordinate = _positive_float(
        row.landmark_coordinate,
        name="landmark_coordinate",
    )
    time_scale = _validate_label(row.time_scale, name="time_scale")
    coordinate_basis = row.coordinate_basis
    if coordinate_basis not in _ALLOWED_COORDINATE_BASES:
        raise ValueError(
            "coordinate_basis must be exactly 'remaining_after_landmark' or "
            "'absolute_observation_coordinate'"
        )
    cell_id = _validate_label(row.cell_id, name="cell_id")
    source_family = _validate_label(row.source_family, name="source_family")
    seed = _validate_seed(row.seed)
    status = row.censoring_status
    if status not in _ALLOWED_CENSORING_STATUSES:
        raise ValueError("censoring_status must be exactly 'interval' or 'right'")
    if coordinate_basis == REMAINING_AFTER_LANDMARK:
        left = _nonnegative_float(row.left_bound, name="left_bound")
    else:
        left = _positive_float(row.left_bound, name="left_bound")
    if (
        coordinate_basis == ABSOLUTE_OBSERVATION_COORDINATE
        and left < landmark_coordinate
    ):
        raise ValueError(
            "absolute_observation_coordinate requires left_bound >= landmark_coordinate"
        )
    survival_left = _probability(
        row.survival_at_left_bound,
        name="survival_at_left_bound",
    )
    coordinate_origin = (
        0.0 if coordinate_basis == REMAINING_AFTER_LANDMARK else landmark_coordinate
    )
    if (row.entry_bound is None) != (row.survival_at_entry_bound is None):
        raise ValueError(
            "entry_bound and survival_at_entry_bound must be supplied together"
        )
    if row.entry_bound is None:
        entry = coordinate_origin
        survival_entry = 1.0
    else:
        entry = (
            _nonnegative_float(row.entry_bound, name="entry_bound")
            if coordinate_basis == REMAINING_AFTER_LANDMARK
            else _positive_float(row.entry_bound, name="entry_bound")
        )
        survival_entry = _probability(
            row.survival_at_entry_bound,
            name="survival_at_entry_bound",
        )
    if not coordinate_origin <= entry <= left:
        raise ValueError("entry_bound must satisfy coordinate origin <= entry <= L/C")
    if survival_entry + 1e-12 < survival_left:
        raise ValueError("survival probability increases from entry to L/C")
    if entry == coordinate_origin and abs(survival_entry - 1.0) > 1e-12:
        raise ValueError(
            "landmark-conditional survival must equal 1 at the entry origin"
        )
    at_conditional_origin = (
        coordinate_basis == REMAINING_AFTER_LANDMARK and left == 0.0
    ) or (
        coordinate_basis == ABSOLUTE_OBSERVATION_COORDINATE
        and left == landmark_coordinate
    )
    if at_conditional_origin and abs(survival_left - 1.0) > 1e-12:
        raise ValueError(
            "landmark-conditional survival must equal 1 at the coordinate origin"
        )
    epsilon = _clip_epsilon(probability_clip_epsilon)

    if status == INTERVAL_EVENT:
        if row.right_bound is None:
            raise ValueError("interval events require a right_bound")
        if row.survival_at_right_bound is None:
            raise ValueError("interval events require survival_at_right_bound")
        right = _positive_float(row.right_bound, name="right_bound")
        if right <= left:
            raise ValueError("interval-event right_bound must exceed left_bound")
        if (
            coordinate_basis == ABSOLUTE_OBSERVATION_COORDINATE
            and right <= landmark_coordinate
        ):
            raise ValueError(
                "absolute_observation_coordinate requires right_bound > "
                "landmark_coordinate"
            )
        survival_right = _probability(
            row.survival_at_right_bound,
            name="survival_at_right_bound",
        )
        if survival_right > survival_left + 1e-12:
            raise ValueError("survival probability increases across the event interval")
        likelihood_numerator = max(survival_left - survival_right, 0.0)
        interval_width: float | None = right - left
    else:
        if row.right_bound is not None:
            raise ValueError("right-censored rows cannot carry a right_bound")
        if row.survival_at_right_bound is not None:
            raise ValueError("right-censored rows cannot carry survival_at_right_bound")
        right = None
        survival_right = None
        likelihood_numerator = survival_left
        interval_width = None

    if survival_entry <= 0.0:
        raise ValueError("survival_at_entry_bound must be positive")
    likelihood = likelihood_numerator / survival_entry
    if likelihood > 1.0 + 1e-12:
        raise ValueError("entry-conditioned likelihood cannot exceed one")
    likelihood = min(likelihood, 1.0)

    was_clipped = likelihood < epsilon
    clipped = max(likelihood, epsilon)
    return IntervalSurvivalScoreRow(
        analysis_task_id=analysis_task_id,
        landmark_coordinate=landmark_coordinate,
        time_scale=time_scale,
        coordinate_basis=coordinate_basis,
        cell_id=cell_id,
        source_family=source_family,
        seed=seed,
        censoring_status=status,
        left_bound=left,
        right_bound=right,
        survival_at_left_bound=survival_left,
        survival_at_right_bound=survival_right,
        entry_bound=entry,
        survival_at_entry_bound=survival_entry,
        likelihood_numerator_before_entry_conditioning=likelihood_numerator,
        delayed_entry_conditioning_applied=entry > coordinate_origin,
        unclipped_likelihood=likelihood,
        clipped_likelihood=clipped,
        negative_log_likelihood=-math.log(clipped),
        likelihood_was_clipped=was_clipped,
        interval_width=interval_width,
        probability_clip_epsilon=epsilon,
    )


def score_interval_survival_rows(
    rows: Iterable[IntervalSurvivalPredictionRow],
    *,
    probability_clip_epsilon: float = 1e-12,
) -> tuple[IntervalSurvivalScoreRow, ...]:
    """Score a non-empty collection while rejecting duplicate identities."""

    materialized = tuple(rows)
    if not materialized:
        raise ValueError("rows must not be empty")
    scored = tuple(
        score_interval_survival_row(
            row,
            probability_clip_epsilon=probability_clip_epsilon,
        )
        for row in materialized
    )
    contracts = {_analysis_contract(row) for row in scored}
    if len(contracts) != 1:
        raise ValueError(
            "rows must share one analysis_task_id, landmark_coordinate, "
            "time_scale, coordinate_basis, and probability_clip_epsilon"
        )
    identities = [_identity_key(row) for row in scored]
    if len(identities) != len(set(identities)):
        raise ValueError(
            "rows contain duplicate task/landmark/time_scale/coordinate_basis/"
            "source_family/cell_id/seed identities"
        )
    return scored


def _analysis_contract(
    row: IntervalSurvivalScoreRow,
) -> tuple[str, float, str, str, float]:
    return (
        row.analysis_task_id,
        row.landmark_coordinate,
        row.time_scale,
        row.coordinate_basis,
        row.probability_clip_epsilon,
    )


def _identity_key(
    row: IntervalSurvivalScoreRow,
) -> tuple[str, float, str, str, str, str, int]:
    return (
        row.analysis_task_id,
        row.landmark_coordinate,
        row.time_scale,
        row.coordinate_basis,
        row.source_family,
        row.cell_id,
        row.seed,
    )


@dataclass(frozen=True)
class PairedCellNLLContrast:
    source_family: str
    cell_id: str
    seed: int
    candidate_negative_log_likelihood: float
    comparator_negative_log_likelihood: float
    candidate_minus_comparator_nll: float


@dataclass(frozen=True)
class SeedFamilyNLLMean:
    source_family: str
    seed: int
    paired_cell_count: int
    candidate_mean_negative_log_likelihood: float
    comparator_mean_negative_log_likelihood: float
    candidate_minus_comparator_mean_nll: float


@dataclass(frozen=True)
class FamilyNLLContrast:
    source_family: str
    seed_count: int
    unique_cell_count: int
    paired_row_count: int
    paired_endpoint_count: int
    interval_event_count: int
    right_censored_count: int
    candidate_clipped_row_count: int
    comparator_clipped_row_count: int
    candidate_clipped_endpoint_count: int
    comparator_clipped_endpoint_count: int
    mean_interval_width: float | None
    median_interval_width: float | None
    q90_interval_width: float | None
    maximum_interval_width: float | None
    candidate_seed_mean_negative_log_likelihood: float
    comparator_seed_mean_negative_log_likelihood: float
    candidate_minus_comparator_mean_nll: float


@dataclass(frozen=True)
class LeaveOneFamilyOutNLLContrast:
    omitted_source_family: str
    included_family_count: int
    candidate_family_equal_mean_negative_log_likelihood: float
    comparator_family_equal_mean_negative_log_likelihood: float
    candidate_minus_comparator_family_equal_mean_nll: float


@dataclass(frozen=True)
class PairedFamilyEqualNLLAggregation:
    """All audit layers for a paired, family-equal NLL comparison."""

    computation_status: str
    analysis_task_id: str
    landmark_coordinate: float
    time_scale: str
    coordinate_basis: str
    probability_clip_epsilon: float
    metric: str
    contrast_definition: str
    aggregation_order: tuple[str, ...]
    paired_row_count: int
    unique_family_cell_count: int
    family_count: int
    seed_family_group_count: int
    candidate_cell_pooled_mean_negative_log_likelihood: float
    comparator_cell_pooled_mean_negative_log_likelihood: float
    candidate_minus_comparator_cell_pooled_mean_nll: float
    candidate_family_equal_mean_negative_log_likelihood: float
    comparator_family_equal_mean_negative_log_likelihood: float
    candidate_minus_comparator_family_equal_mean_nll: float
    worst_source_family: str
    worst_family_candidate_minus_comparator_mean_nll: float
    catastrophic_harm_threshold_nats: float
    harmful_family_count: int
    harmful_source_families: tuple[str, ...]
    cell_contrasts: tuple[PairedCellNLLContrast, ...]
    seed_family_means: tuple[SeedFamilyNLLMean, ...]
    family_contrasts: tuple[FamilyNLLContrast, ...]
    leave_one_family_out: tuple[LeaveOneFamilyOutNLLContrast, ...]

    def to_dict(self) -> dict[str, object]:
        return asdict(self)


def _validated_score_map(
    rows: Iterable[IntervalSurvivalScoreRow],
    *,
    role: str,
) -> dict[tuple[str, float, str, str, str, str, int], IntervalSurvivalScoreRow]:
    materialized = tuple(rows)
    if not materialized:
        raise ValueError(f"{role}_rows must not be empty")
    result: dict[
        tuple[str, float, str, str, str, str, int],
        IntervalSurvivalScoreRow,
    ] = {}
    for row in materialized:
        if not isinstance(row, IntervalSurvivalScoreRow):
            raise TypeError(f"{role}_rows must contain IntervalSurvivalScoreRow")
        expected = score_interval_survival_row(
            IntervalSurvivalPredictionRow(
                analysis_task_id=row.analysis_task_id,
                landmark_coordinate=row.landmark_coordinate,
                time_scale=row.time_scale,
                coordinate_basis=row.coordinate_basis,
                cell_id=row.cell_id,
                source_family=row.source_family,
                seed=row.seed,
                censoring_status=row.censoring_status,
                left_bound=row.left_bound,
                right_bound=row.right_bound,
                survival_at_left_bound=row.survival_at_left_bound,
                survival_at_right_bound=row.survival_at_right_bound,
                entry_bound=row.entry_bound,
                survival_at_entry_bound=row.survival_at_entry_bound,
            ),
            probability_clip_epsilon=row.probability_clip_epsilon,
        )
        if row != expected:
            raise ValueError(f"{role} score row is internally inconsistent")
        key = _identity_key(row)
        if key in result:
            raise ValueError(
                f"{role}_rows contain duplicate task/landmark/time_scale/"
                "coordinate_basis/source_family/cell_id/seed identities"
            )
        result[key] = row
    if len({_analysis_contract(row) for row in result.values()}) != 1:
        raise ValueError(
            f"{role}_rows must share one analysis task, landmark, time scale, "
            "coordinate basis, and probability_clip_epsilon"
        )
    return result


def _same_endpoint(
    candidate: IntervalSurvivalScoreRow,
    comparator: IntervalSurvivalScoreRow,
) -> bool:
    return (
        candidate.analysis_task_id == comparator.analysis_task_id
        and candidate.landmark_coordinate == comparator.landmark_coordinate
        and candidate.time_scale == comparator.time_scale
        and candidate.coordinate_basis == comparator.coordinate_basis
        and candidate.censoring_status == comparator.censoring_status
        and candidate.left_bound == comparator.left_bound
        and candidate.right_bound == comparator.right_bound
        and candidate.interval_width == comparator.interval_width
        and candidate.entry_bound == comparator.entry_bound
        and candidate.probability_clip_epsilon == comparator.probability_clip_epsilon
    )


def _validate_balanced_seed_cell_design(
    rows: Iterable[IntervalSurvivalScoreRow],
) -> None:
    family_seed_cells: dict[str, dict[int, set[str]]] = {}
    for row in rows:
        family_seed_cells.setdefault(row.source_family, {}).setdefault(
            row.seed, set()
        ).add(row.cell_id)

    family_seed_sets = {
        family: frozenset(seed_cells)
        for family, seed_cells in family_seed_cells.items()
    }
    distinct_seed_sets = set(family_seed_sets.values())
    if len(distinct_seed_sets) != 1:
        raise ValueError("all source families must use the same seed set")

    for family, seed_cells in sorted(family_seed_cells.items()):
        distinct_cell_sets = {frozenset(cells) for cells in seed_cells.values()}
        if len(distinct_cell_sets) != 1:
            raise ValueError(
                "every seed within a source family must contain the same cell set; "
                f"source_family={family!r}"
            )


def _validate_endpoint_constant_across_seeds(
    rows: Iterable[IntervalSurvivalScoreRow],
) -> None:
    endpoint_by_cell: dict[
        tuple[str, str],
        tuple[str, float, float | None, float | None],
    ] = {}
    for row in rows:
        key = (row.source_family, row.cell_id)
        endpoint = (
            row.censoring_status,
            row.left_bound,
            row.right_bound,
            row.interval_width,
        )
        if key in endpoint_by_cell and endpoint_by_cell[key] != endpoint:
            raise ValueError(
                "a cell endpoint differs across seeds; "
                f"source_family={row.source_family!r}, cell_id={row.cell_id!r}"
            )
        endpoint_by_cell[key] = endpoint


def aggregate_paired_interval_survival_scores(
    candidate_rows: Iterable[IntervalSurvivalScoreRow],
    comparator_rows: Iterable[IntervalSurvivalScoreRow],
    *,
    catastrophic_harm_threshold_nats: float = 0.05,
) -> PairedFamilyEqualNLLAggregation:
    """Compare paired scores without letting large families dominate.

    Pairing is exact on analysis task, landmark, time scale, coordinate basis,
    source family, cell, and seed; the observed endpoint must also match.
    Candidate-minus-comparator NLL below zero means the candidate is better.
    A family is harmful only when its contrast is strictly greater than the
    predeclared ``catastrophic_harm_threshold_nats``; equality is not
    classified as above-threshold harm.  At least two families are required
    because a leave-one-family-out sensitivity is returned.
    """

    harm_threshold = _catastrophic_harm_threshold(catastrophic_harm_threshold_nats)
    candidate = _validated_score_map(candidate_rows, role="candidate")
    comparator = _validated_score_map(comparator_rows, role="comparator")
    candidate_contract = _analysis_contract(next(iter(candidate.values())))
    comparator_contract = _analysis_contract(next(iter(comparator.values())))
    if candidate_contract != comparator_contract:
        raise ValueError(
            "candidate/comparator analysis task, landmark, time scale, or "
            "coordinate basis or probability_clip_epsilon mismatch"
        )
    if candidate.keys() != comparator.keys():
        candidate_only = len(candidate.keys() - comparator.keys())
        comparator_only = len(comparator.keys() - candidate.keys())
        raise ValueError(
            "candidate/comparator task/landmark/time_scale/coordinate_basis/"
            "source_family/cell_id/seed identities do not match "
            f"(candidate_only={candidate_only}, comparator_only={comparator_only})"
        )

    keys = sorted(candidate)
    families = sorted({key[4] for key in keys})
    if len(families) < 2:
        raise ValueError(
            "paired family-equal aggregation requires at least two source families"
        )
    _validate_balanced_seed_cell_design(candidate.values())
    _validate_endpoint_constant_across_seeds(candidate.values())
    for key in keys:
        if not _same_endpoint(candidate[key], comparator[key]):
            _, _, _, _, family, cell_id, seed = key
            raise ValueError(
                "candidate/comparator endpoint or clip epsilon mismatch for "
                f"source_family={family!r}, cell_id={cell_id!r}, seed={seed}"
            )

    cell_contrasts = tuple(
        PairedCellNLLContrast(
            source_family=family,
            cell_id=cell_id,
            seed=seed,
            candidate_negative_log_likelihood=(candidate[key].negative_log_likelihood),
            comparator_negative_log_likelihood=(
                comparator[key].negative_log_likelihood
            ),
            candidate_minus_comparator_nll=(
                candidate[key].negative_log_likelihood
                - comparator[key].negative_log_likelihood
            ),
        )
        for key in keys
        for _, _, _, _, family, cell_id, seed in (key,)
    )

    grouped: dict[tuple[str, int], list[PairedCellNLLContrast]] = {}
    for row in cell_contrasts:
        grouped.setdefault((row.source_family, row.seed), []).append(row)
    seed_family_means = tuple(
        SeedFamilyNLLMean(
            source_family=family,
            seed=seed,
            paired_cell_count=len(rows),
            candidate_mean_negative_log_likelihood=_mean(
                row.candidate_negative_log_likelihood for row in rows
            ),
            comparator_mean_negative_log_likelihood=_mean(
                row.comparator_negative_log_likelihood for row in rows
            ),
            candidate_minus_comparator_mean_nll=_mean(
                row.candidate_minus_comparator_nll for row in rows
            ),
        )
        for (family, seed), rows in sorted(grouped.items())
    )

    by_family: dict[str, list[SeedFamilyNLLMean]] = {}
    for row in seed_family_means:
        by_family.setdefault(row.source_family, []).append(row)
    family_contrast_rows: list[FamilyNLLContrast] = []
    for family, rows in sorted(by_family.items()):
        candidate_family_rows = [
            row for row in candidate.values() if row.source_family == family
        ]
        comparator_family_rows = [
            row for row in comparator.values() if row.source_family == family
        ]
        endpoint_by_cell: dict[str, IntervalSurvivalScoreRow] = {}
        for row in candidate_family_rows:
            endpoint_by_cell.setdefault(row.cell_id, row)
        interval_widths = [
            row.interval_width
            for row in endpoint_by_cell.values()
            if row.censoring_status == INTERVAL_EVENT and row.interval_width is not None
        ]
        family_contrast_rows.append(
            FamilyNLLContrast(
                source_family=family,
                seed_count=len(rows),
                unique_cell_count=len(endpoint_by_cell),
                paired_row_count=sum(row.paired_cell_count for row in rows),
                paired_endpoint_count=len(endpoint_by_cell),
                interval_event_count=sum(
                    row.censoring_status == INTERVAL_EVENT
                    for row in endpoint_by_cell.values()
                ),
                right_censored_count=sum(
                    row.censoring_status == RIGHT_CENSORED
                    for row in endpoint_by_cell.values()
                ),
                candidate_clipped_row_count=sum(
                    row.likelihood_was_clipped for row in candidate_family_rows
                ),
                comparator_clipped_row_count=sum(
                    row.likelihood_was_clipped for row in comparator_family_rows
                ),
                candidate_clipped_endpoint_count=len(
                    {
                        row.cell_id
                        for row in candidate_family_rows
                        if row.likelihood_was_clipped
                    }
                ),
                comparator_clipped_endpoint_count=len(
                    {
                        row.cell_id
                        for row in comparator_family_rows
                        if row.likelihood_was_clipped
                    }
                ),
                mean_interval_width=(
                    _mean(interval_widths) if interval_widths else None
                ),
                median_interval_width=(
                    _quantile(interval_widths, 0.5) if interval_widths else None
                ),
                q90_interval_width=(
                    _quantile(interval_widths, 0.9) if interval_widths else None
                ),
                maximum_interval_width=(
                    max(interval_widths) if interval_widths else None
                ),
                candidate_seed_mean_negative_log_likelihood=_mean(
                    row.candidate_mean_negative_log_likelihood for row in rows
                ),
                comparator_seed_mean_negative_log_likelihood=_mean(
                    row.comparator_mean_negative_log_likelihood for row in rows
                ),
                candidate_minus_comparator_mean_nll=_mean(
                    row.candidate_minus_comparator_mean_nll for row in rows
                ),
            )
        )
    family_contrasts = tuple(family_contrast_rows)

    family_by_name = {row.source_family: row for row in family_contrasts}
    family_candidate = _mean(
        row.candidate_seed_mean_negative_log_likelihood for row in family_contrasts
    )
    family_comparator = _mean(
        row.comparator_seed_mean_negative_log_likelihood for row in family_contrasts
    )
    family_delta = _mean(
        row.candidate_minus_comparator_mean_nll for row in family_contrasts
    )
    maximum_family_delta = max(
        row.candidate_minus_comparator_mean_nll for row in family_contrasts
    )
    worst_family = min(
        row.source_family
        for row in family_contrasts
        if row.candidate_minus_comparator_mean_nll == maximum_family_delta
    )
    harmful_families = tuple(
        sorted(
            row.source_family
            for row in family_contrasts
            if row.candidate_minus_comparator_mean_nll > harm_threshold
        )
    )

    leave_one_out: list[LeaveOneFamilyOutNLLContrast] = []
    for omitted in families:
        included = [family_by_name[family] for family in families if family != omitted]
        leave_one_out.append(
            LeaveOneFamilyOutNLLContrast(
                omitted_source_family=omitted,
                included_family_count=len(included),
                candidate_family_equal_mean_negative_log_likelihood=_mean(
                    row.candidate_seed_mean_negative_log_likelihood for row in included
                ),
                comparator_family_equal_mean_negative_log_likelihood=_mean(
                    row.comparator_seed_mean_negative_log_likelihood for row in included
                ),
                candidate_minus_comparator_family_equal_mean_nll=_mean(
                    row.candidate_minus_comparator_mean_nll for row in included
                ),
            )
        )

    candidate_cell_pooled = _mean(
        row.candidate_negative_log_likelihood for row in cell_contrasts
    )
    comparator_cell_pooled = _mean(
        row.comparator_negative_log_likelihood for row in cell_contrasts
    )
    return PairedFamilyEqualNLLAggregation(
        computation_status="completed",
        analysis_task_id=candidate_contract[0],
        landmark_coordinate=candidate_contract[1],
        time_scale=candidate_contract[2],
        coordinate_basis=candidate_contract[3],
        probability_clip_epsilon=candidate_contract[4],
        metric="interval_survival_negative_log_likelihood",
        contrast_definition=(
            "candidate_minus_comparator; lower_negative_log_likelihood_is_better"
        ),
        aggregation_order=(
            "paired_cell_scores",
            "cell_mean_within_source_family_and_seed",
            "seed_mean_within_source_family",
            "candidate_minus_comparator_family_contrast",
            "equal_mean_across_source_families",
        ),
        paired_row_count=len(cell_contrasts),
        unique_family_cell_count=len(
            {(row.source_family, row.cell_id) for row in cell_contrasts}
        ),
        family_count=len(family_contrasts),
        seed_family_group_count=len(seed_family_means),
        candidate_cell_pooled_mean_negative_log_likelihood=(candidate_cell_pooled),
        comparator_cell_pooled_mean_negative_log_likelihood=(comparator_cell_pooled),
        candidate_minus_comparator_cell_pooled_mean_nll=(
            candidate_cell_pooled - comparator_cell_pooled
        ),
        candidate_family_equal_mean_negative_log_likelihood=family_candidate,
        comparator_family_equal_mean_negative_log_likelihood=family_comparator,
        candidate_minus_comparator_family_equal_mean_nll=family_delta,
        worst_source_family=worst_family,
        worst_family_candidate_minus_comparator_mean_nll=maximum_family_delta,
        catastrophic_harm_threshold_nats=harm_threshold,
        harmful_family_count=len(harmful_families),
        harmful_source_families=harmful_families,
        cell_contrasts=cell_contrasts,
        seed_family_means=seed_family_means,
        family_contrasts=family_contrasts,
        leave_one_family_out=tuple(leave_one_out),
    )


def score_and_aggregate_paired_interval_survival_predictions(
    candidate_rows: Iterable[IntervalSurvivalPredictionRow],
    comparator_rows: Iterable[IntervalSurvivalPredictionRow],
    *,
    probability_clip_epsilon: float = 1e-12,
    catastrophic_harm_threshold_nats: float = 0.05,
) -> PairedFamilyEqualNLLAggregation:
    """Convenience wrapper that scores two frozen, paired prediction sets."""

    return aggregate_paired_interval_survival_scores(
        score_interval_survival_rows(
            candidate_rows,
            probability_clip_epsilon=probability_clip_epsilon,
        ),
        score_interval_survival_rows(
            comparator_rows,
            probability_clip_epsilon=probability_clip_epsilon,
        ),
        catastrophic_harm_threshold_nats=catastrophic_harm_threshold_nats,
    )


__all__ = [
    "ABSOLUTE_OBSERVATION_COORDINATE",
    "FamilyNLLContrast",
    "INTERVAL_EVENT",
    "IntervalSurvivalPredictionRow",
    "IntervalSurvivalScoreRow",
    "LeaveOneFamilyOutNLLContrast",
    "PairedCellNLLContrast",
    "PairedFamilyEqualNLLAggregation",
    "REMAINING_AFTER_LANDMARK",
    "RIGHT_CENSORED",
    "SeedFamilyNLLMean",
    "aggregate_paired_interval_survival_scores",
    "score_and_aggregate_paired_interval_survival_predictions",
    "score_interval_survival_row",
    "score_interval_survival_rows",
]
