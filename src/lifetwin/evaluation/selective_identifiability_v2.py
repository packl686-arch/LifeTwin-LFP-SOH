"""Outcome-free identifiability audit for V2 selective-risk scores.

This module implements only the gates frozen in
``BASELINE_AND_SURVIVAL_METRIC_SPEC_V2_0_20260823.md`` and
``PROTOCOL_V2_0_20260823.json``, plus the forward result-independent
tie-atomicity correction identified before any V2 model result.  It consumes
scores, transported thresholds, and accept/reject decisions; it deliberately
has no outcome, lifetime, loss, or event input.

The *effective tie-support fraction* is made mechanically reproducible here as
the inverse-Simpson effective number of exact score groups divided by the cell
count::

    effective_fraction = n / sum_g(count_g ** 2)

It is one when every score is unique and ``1 / n`` when all scores are equal.
Exact floating-point equality defines a tie.  This audit does not round scores
or add a hash perturbation because either operation could manufacture apparent
rank support.

Acceptance must also be measurable with respect to the score: every exact-score
group is accepted or rejected as a whole.  A hash or row index may be retained
for deterministic display ordering, but it cannot split a threshold tie to
manufacture a requested coverage level.

Passing this software gate does not establish prediction accuracy, calibration,
transportability, or useful abstention.  Those require the separately frozen
outcome-aware evaluation.
"""

from __future__ import annotations

from dataclasses import dataclass
import math
import operator
from statistics import median
from typing import Iterable


FROZEN_PROTOCOL_ID = "LIFETWIN_Q1_V2_0_20260823"
FORWARD_GATE_AMENDMENT_ID = "LIFETWIN_V2_TIE_ATOMICITY_FORWARD_GUARD_20260825"
PRIMARY_TARGET_COVERAGE = 0.80
MINIMUM_UNIQUE_FRACTION = 0.10
MINIMUM_UNIQUE_COUNT_FLOOR = 10
MAXIMUM_LARGEST_TIE_FRACTION = 0.50
MINIMUM_EFFECTIVE_TIE_SUPPORT_FRACTION = 0.10
MINIMUM_REALIZED_COVERAGE = 0.65
MAXIMUM_REALIZED_COVERAGE = 0.95
MINIMUM_REJECTION_RATE = 0.05
MAXIMUM_REJECTION_RATE = 0.35
MINIMUM_MEDIAN_ACCEPTED_JACCARD = 0.70
MAXIMUM_MEDIAN_CELL_FLIP_RATE = 0.20
MINIMUM_MEDIAN_DEFINED_RANK_CORRELATION = 0.60
ALLOWED_LANDMARKS = frozenset({50, 100})


class SelectiveIdentifiabilityError(ValueError):
    """Raised when an outcome-free score audit input is not identifiable."""


@dataclass(frozen=True, slots=True)
class SelectiveScoreAuditRow:
    """One outcome-free decision row from one frozen analysis batch."""

    analysis_batch_id: str
    scorer_id: str
    source_family: str
    landmark: int
    seed: int
    cell_id: str
    score: float
    accepted: bool
    transported_threshold: float
    target_coverage: float


@dataclass(frozen=True, slots=True)
class SeedPairStabilityAudit:
    """Pairwise cross-seed stability on an identical, ordered cell set."""

    seed_left: int
    seed_right: int
    accepted_set_jaccard: float | None
    cell_decision_flip_rate: float
    flipped_cell_count: int
    spearman_rank_correlation: float | None
    rank_correlation_defined: bool


@dataclass(frozen=True, slots=True)
class SeedUnitIdentifiabilityAudit:
    """Frozen per-scorer/family/landmark/seed score diagnostics."""

    analysis_batch_id: str
    scorer_id: str
    source_family: str
    landmark: int
    seed: int
    cell_count: int
    target_coverage: float
    transported_threshold: float
    accepted_count: int
    rejected_count: int
    realized_coverage: float
    rejection_rate: float
    unique_score_count: int
    minimum_required_unique_score_count: int
    largest_tie_count: int
    largest_tie_fraction: float
    effective_tie_group_count: float
    effective_tie_support_fraction: float
    mixed_decision_tie_group_count: int
    mixed_decision_tied_cell_count: int
    acceptance_is_score_measurable: bool
    unique_score_gate_passed: bool
    largest_tie_gate_passed: bool
    effective_tie_support_gate_passed: bool
    score_measurable_acceptance_gate_passed: bool
    realized_coverage_gate_passed: bool
    rejection_rate_gate_passed: bool
    unit_gate_passed: bool
    failure_reasons: tuple[str, ...]


@dataclass(frozen=True, slots=True)
class CrossSeedIdentifiabilityAudit:
    """Cross-seed stability gates for one scorer/family/landmark."""

    analysis_batch_id: str
    scorer_id: str
    source_family: str
    landmark: int
    seed_count: int
    seeds: tuple[int, ...]
    cell_count: int
    seed_pair_count: int
    pair_audits: tuple[SeedPairStabilityAudit, ...]
    median_accepted_set_jaccard: float | None
    median_cell_decision_flip_rate: float
    median_defined_rank_correlation: float | None
    all_rank_correlations_defined: bool
    accepted_set_jaccard_gate_passed: bool
    cell_decision_flip_gate_passed: bool
    rank_correlation_gate_passed: bool
    all_seed_units_passed: bool
    group_gate_passed: bool
    failure_reasons: tuple[str, ...]


@dataclass(frozen=True, slots=True)
class SelectiveIdentifiabilityAuditReport:
    """Complete deterministic audit result for one analysis batch."""

    protocol_id: str
    forward_gate_amendment_id: str
    analysis_batch_id: str
    outcome_data_used: bool
    target_coverage: float
    scorer_count: int
    family_count: int
    landmarks: tuple[int, ...]
    seed_unit_count: int
    cross_seed_group_count: int
    seed_units: tuple[SeedUnitIdentifiabilityAudit, ...]
    cross_seed_groups: tuple[CrossSeedIdentifiabilityAudit, ...]
    gate_passed: bool
    failure_reasons: tuple[str, ...]
    interpretation: str


@dataclass(frozen=True, slots=True)
class _NormalizedRow:
    analysis_batch_id: str
    scorer_id: str
    source_family: str
    landmark: int
    seed: int
    cell_id: str
    score: float
    accepted: bool
    transported_threshold: float
    target_coverage: float


def _label(value: object, *, name: str) -> str:
    if not isinstance(value, str) or not value:
        raise SelectiveIdentifiabilityError(f"{name} must be a non-empty string")
    if value != value.strip():
        raise SelectiveIdentifiabilityError(
            f"{name} cannot have leading or trailing whitespace"
        )
    if not value.isprintable():
        raise SelectiveIdentifiabilityError(
            f"{name} must contain only printable characters"
        )
    return value


def _integer(value: object, *, name: str) -> int:
    if isinstance(value, bool):
        raise SelectiveIdentifiabilityError(f"{name} must be an integer, not boolean")
    try:
        normalized = operator.index(value)
    except TypeError as exc:
        raise SelectiveIdentifiabilityError(f"{name} must be an integer") from exc
    return int(normalized)


def _finite_float(value: object, *, name: str) -> float:
    if isinstance(value, bool):
        raise SelectiveIdentifiabilityError(f"{name} must be numeric, not boolean")
    try:
        normalized = float(value)
    except (TypeError, ValueError) as exc:
        raise SelectiveIdentifiabilityError(f"{name} must be numeric") from exc
    if not math.isfinite(normalized):
        raise SelectiveIdentifiabilityError(f"{name} must be finite")
    return normalized


def _normalize_row(row: SelectiveScoreAuditRow) -> _NormalizedRow:
    if not isinstance(row, SelectiveScoreAuditRow):
        raise SelectiveIdentifiabilityError(
            "rows must be SelectiveScoreAuditRow instances"
        )
    landmark = _integer(row.landmark, name="landmark")
    if landmark not in ALLOWED_LANDMARKS:
        raise SelectiveIdentifiabilityError(
            "landmark must be one of the frozen values 50 or 100"
        )
    seed = _integer(row.seed, name="seed")
    if seed < 0:
        raise SelectiveIdentifiabilityError("seed must be non-negative")
    if not isinstance(row.accepted, bool):
        raise SelectiveIdentifiabilityError("accepted must be boolean")
    target_coverage = _finite_float(row.target_coverage, name="target_coverage")
    if target_coverage != PRIMARY_TARGET_COVERAGE:
        raise SelectiveIdentifiabilityError(
            "target_coverage must equal the frozen primary value 0.80"
        )
    return _NormalizedRow(
        analysis_batch_id=_label(row.analysis_batch_id, name="analysis_batch_id"),
        scorer_id=_label(row.scorer_id, name="scorer_id"),
        source_family=_label(row.source_family, name="source_family"),
        landmark=landmark,
        seed=seed,
        cell_id=_label(row.cell_id, name="cell_id"),
        score=_finite_float(row.score, name="score"),
        accepted=row.accepted,
        transported_threshold=_finite_float(
            row.transported_threshold, name="transported_threshold"
        ),
        target_coverage=target_coverage,
    )


def _average_ranks(values: tuple[float, ...]) -> tuple[float, ...]:
    order = sorted(range(len(values)), key=lambda index: (values[index], index))
    ranks = [0.0] * len(values)
    start = 0
    while start < len(order):
        stop = start + 1
        value = values[order[start]]
        while stop < len(order) and values[order[stop]] == value:
            stop += 1
        average_rank = ((start + 1) + stop) / 2.0
        for position in range(start, stop):
            ranks[order[position]] = average_rank
        start = stop
    return tuple(ranks)


def _spearman(left: tuple[float, ...], right: tuple[float, ...]) -> float | None:
    if len(left) != len(right) or not left:
        raise SelectiveIdentifiabilityError(
            "rank-correlation inputs must have the same non-zero length"
        )
    left_rank = _average_ranks(left)
    right_rank = _average_ranks(right)
    left_mean = sum(left_rank) / len(left_rank)
    right_mean = sum(right_rank) / len(right_rank)
    left_centered = tuple(value - left_mean for value in left_rank)
    right_centered = tuple(value - right_mean for value in right_rank)
    left_ss = sum(value * value for value in left_centered)
    right_ss = sum(value * value for value in right_centered)
    if left_ss == 0.0 or right_ss == 0.0:
        return None
    numerator = sum(
        left_value * right_value
        for left_value, right_value in zip(left_centered, right_centered, strict=True)
    )
    result = numerator / math.sqrt(left_ss * right_ss)
    return max(-1.0, min(1.0, float(result)))


def _seed_unit(
    rows: tuple[_NormalizedRow, ...],
) -> SeedUnitIdentifiabilityAudit:
    first = rows[0]
    n = len(rows)
    threshold_values = {row.transported_threshold for row in rows}
    if len(threshold_values) != 1:
        raise SelectiveIdentifiabilityError(
            "transported_threshold must be constant within each seed unit"
        )
    coverage_values = {row.target_coverage for row in rows}
    if coverage_values != {PRIMARY_TARGET_COVERAGE}:
        raise SelectiveIdentifiabilityError(
            "target_coverage must be constant within each seed unit"
        )
    threshold = first.transported_threshold
    for row in rows:
        if row.accepted and row.score > threshold:
            raise SelectiveIdentifiabilityError(
                "accepted decision contradicts the transported threshold"
            )
        if not row.accepted and row.score < threshold:
            raise SelectiveIdentifiabilityError(
                "rejected decision contradicts the transported threshold"
            )

    score_counts: dict[float, int] = {}
    score_decisions: dict[float, set[bool]] = {}
    for row in rows:
        score_counts[row.score] = score_counts.get(row.score, 0) + 1
        score_decisions.setdefault(row.score, set()).add(row.accepted)
    counts = tuple(score_counts.values())
    unique_count = len(counts)
    largest_tie_count = max(counts)
    sum_squared_counts = sum(count * count for count in counts)
    effective_group_count = (n * n) / sum_squared_counts
    effective_fraction = effective_group_count / n
    accepted_count = sum(row.accepted for row in rows)
    rejected_count = n - accepted_count
    realized_coverage = accepted_count / n
    rejection_rate = rejected_count / n
    minimum_unique = max(
        MINIMUM_UNIQUE_COUNT_FLOOR,
        math.ceil(MINIMUM_UNIQUE_FRACTION * n),
    )
    unique_passed = unique_count >= minimum_unique
    largest_tie_fraction = largest_tie_count / n
    largest_tie_passed = largest_tie_fraction <= MAXIMUM_LARGEST_TIE_FRACTION
    effective_passed = effective_fraction >= MINIMUM_EFFECTIVE_TIE_SUPPORT_FRACTION
    mixed_groups = tuple(
        score for score, decisions in score_decisions.items() if len(decisions) > 1
    )
    mixed_group_count = len(mixed_groups)
    mixed_cell_count = sum(score_counts[score] for score in mixed_groups)
    score_measurable = mixed_group_count == 0
    coverage_passed = (
        MINIMUM_REALIZED_COVERAGE <= realized_coverage <= MAXIMUM_REALIZED_COVERAGE
    )
    rejection_passed = (
        MINIMUM_REJECTION_RATE <= rejection_rate <= MAXIMUM_REJECTION_RATE
    )
    failures: list[str] = []
    if not unique_passed:
        failures.append("minimum_unique_score_count_failed")
    if not largest_tie_passed:
        failures.append("maximum_largest_tie_fraction_failed")
    if not effective_passed:
        failures.append("minimum_effective_tie_support_fraction_failed")
    if not score_measurable:
        failures.append("threshold_tie_partial_acceptance_failed")
    if not coverage_passed:
        failures.append("transported_threshold_realized_coverage_failed")
    if not rejection_passed:
        failures.append("rejection_rate_failed")
    return SeedUnitIdentifiabilityAudit(
        analysis_batch_id=first.analysis_batch_id,
        scorer_id=first.scorer_id,
        source_family=first.source_family,
        landmark=first.landmark,
        seed=first.seed,
        cell_count=n,
        target_coverage=first.target_coverage,
        transported_threshold=threshold,
        accepted_count=accepted_count,
        rejected_count=rejected_count,
        realized_coverage=realized_coverage,
        rejection_rate=rejection_rate,
        unique_score_count=unique_count,
        minimum_required_unique_score_count=minimum_unique,
        largest_tie_count=largest_tie_count,
        largest_tie_fraction=largest_tie_fraction,
        effective_tie_group_count=effective_group_count,
        effective_tie_support_fraction=effective_fraction,
        mixed_decision_tie_group_count=mixed_group_count,
        mixed_decision_tied_cell_count=mixed_cell_count,
        acceptance_is_score_measurable=score_measurable,
        unique_score_gate_passed=unique_passed,
        largest_tie_gate_passed=largest_tie_passed,
        effective_tie_support_gate_passed=effective_passed,
        score_measurable_acceptance_gate_passed=score_measurable,
        realized_coverage_gate_passed=coverage_passed,
        rejection_rate_gate_passed=rejection_passed,
        unit_gate_passed=not failures,
        failure_reasons=tuple(failures),
    )


def _cross_seed_group(
    key: tuple[str, str, int],
    rows_by_seed: dict[int, tuple[_NormalizedRow, ...]],
    unit_by_seed: dict[int, SeedUnitIdentifiabilityAudit],
) -> CrossSeedIdentifiabilityAudit:
    scorer_id, source_family, landmark = key
    seeds = tuple(sorted(rows_by_seed))
    if len(seeds) < 2:
        raise SelectiveIdentifiabilityError(
            "each scorer/family/landmark group requires at least two seeds"
        )
    normalized_by_seed: dict[int, dict[str, _NormalizedRow]] = {
        seed: {row.cell_id: row for row in rows_by_seed[seed]} for seed in seeds
    }
    reference_cells = frozenset(normalized_by_seed[seeds[0]])
    for seed in seeds[1:]:
        if frozenset(normalized_by_seed[seed]) != reference_cells:
            raise SelectiveIdentifiabilityError(
                "seed cell sets differ within a scorer/family/landmark group"
            )
    ordered_cells = tuple(sorted(reference_cells))
    pairs: list[SeedPairStabilityAudit] = []
    for left_index, left_seed in enumerate(seeds[:-1]):
        for right_seed in seeds[left_index + 1 :]:
            left_rows = normalized_by_seed[left_seed]
            right_rows = normalized_by_seed[right_seed]
            left_accepted = {
                cell_id for cell_id in ordered_cells if left_rows[cell_id].accepted
            }
            right_accepted = {
                cell_id for cell_id in ordered_cells if right_rows[cell_id].accepted
            }
            union = left_accepted | right_accepted
            jaccard = (
                len(left_accepted & right_accepted) / len(union) if union else None
            )
            flipped = sum(
                left_rows[cell_id].accepted != right_rows[cell_id].accepted
                for cell_id in ordered_cells
            )
            flip_rate = flipped / len(ordered_cells)
            rank_correlation = _spearman(
                tuple(left_rows[cell_id].score for cell_id in ordered_cells),
                tuple(right_rows[cell_id].score for cell_id in ordered_cells),
            )
            pairs.append(
                SeedPairStabilityAudit(
                    seed_left=left_seed,
                    seed_right=right_seed,
                    accepted_set_jaccard=jaccard,
                    cell_decision_flip_rate=flip_rate,
                    flipped_cell_count=flipped,
                    spearman_rank_correlation=rank_correlation,
                    rank_correlation_defined=rank_correlation is not None,
                )
            )
    defined_jaccards = tuple(
        pair.accepted_set_jaccard
        for pair in pairs
        if pair.accepted_set_jaccard is not None
    )
    defined_correlations = tuple(
        pair.spearman_rank_correlation
        for pair in pairs
        if pair.spearman_rank_correlation is not None
    )
    median_jaccard = (
        float(median(defined_jaccards)) if len(defined_jaccards) == len(pairs) else None
    )
    median_flip = float(median(pair.cell_decision_flip_rate for pair in pairs))
    all_correlations_defined = len(defined_correlations) == len(pairs)
    median_correlation = (
        float(median(defined_correlations)) if all_correlations_defined else None
    )
    jaccard_passed = (
        median_jaccard is not None and median_jaccard >= MINIMUM_MEDIAN_ACCEPTED_JACCARD
    )
    flip_passed = median_flip <= MAXIMUM_MEDIAN_CELL_FLIP_RATE
    rank_passed = (
        all_correlations_defined
        and median_correlation is not None
        and median_correlation >= MINIMUM_MEDIAN_DEFINED_RANK_CORRELATION
    )
    all_units_passed = all(unit_by_seed[seed].unit_gate_passed for seed in seeds)
    failures: list[str] = []
    if not all_units_passed:
        failures.append("one_or_more_seed_unit_gates_failed")
    if not jaccard_passed:
        failures.append("minimum_median_cross_seed_accepted_set_jaccard_failed")
    if not flip_passed:
        failures.append("maximum_median_cell_decision_flip_rate_failed")
    if not rank_passed:
        failures.append("minimum_median_defined_rank_correlation_failed")
    return CrossSeedIdentifiabilityAudit(
        analysis_batch_id=rows_by_seed[seeds[0]][0].analysis_batch_id,
        scorer_id=scorer_id,
        source_family=source_family,
        landmark=landmark,
        seed_count=len(seeds),
        seeds=seeds,
        cell_count=len(ordered_cells),
        seed_pair_count=len(pairs),
        pair_audits=tuple(pairs),
        median_accepted_set_jaccard=median_jaccard,
        median_cell_decision_flip_rate=median_flip,
        median_defined_rank_correlation=median_correlation,
        all_rank_correlations_defined=all_correlations_defined,
        accepted_set_jaccard_gate_passed=jaccard_passed,
        cell_decision_flip_gate_passed=flip_passed,
        rank_correlation_gate_passed=rank_passed,
        all_seed_units_passed=all_units_passed,
        group_gate_passed=not failures,
        failure_reasons=tuple(failures),
    )


def audit_selective_score_identifiability(
    rows: Iterable[SelectiveScoreAuditRow],
) -> SelectiveIdentifiabilityAuditReport:
    """Audit the frozen V2 primary outcome-free score gates.

    The function fails closed on malformed identities, duplicates, non-finite
    values, mixed batches, incomplete scorer grids, inconsistent seed cell sets,
    or decisions that contradict the transported threshold.  Rows are sorted by
    their full identity, making the report invariant to input row order.
    """

    normalized = tuple(_normalize_row(row) for row in rows)
    if not normalized:
        raise SelectiveIdentifiabilityError("rows cannot be empty")
    batch_ids = {row.analysis_batch_id for row in normalized}
    if len(batch_ids) != 1:
        raise SelectiveIdentifiabilityError("mixed analysis batches are forbidden")
    batch_id = next(iter(batch_ids))

    identities: set[tuple[str, str, int, int, str]] = set()
    for row in normalized:
        identity = (
            row.scorer_id,
            row.source_family,
            row.landmark,
            row.seed,
            row.cell_id,
        )
        if identity in identities:
            raise SelectiveIdentifiabilityError(
                "duplicate selective-score row identity"
            )
        identities.add(identity)

    ordered = tuple(
        sorted(
            normalized,
            key=lambda row: (
                row.scorer_id,
                row.source_family,
                row.landmark,
                row.seed,
                row.cell_id,
            ),
        )
    )
    grouped: dict[tuple[str, str, int, int], list[_NormalizedRow]] = {}
    for row in ordered:
        grouped.setdefault(
            (row.scorer_id, row.source_family, row.landmark, row.seed), []
        ).append(row)

    scorer_grid: dict[str, set[tuple[str, int, int]]] = {}
    for scorer_id, family, landmark, seed in grouped:
        scorer_grid.setdefault(scorer_id, set()).add((family, landmark, seed))
    reference_grid = next(iter(scorer_grid.values()))
    if any(grid != reference_grid for grid in scorer_grid.values()):
        raise SelectiveIdentifiabilityError(
            "scorers must share the same family/landmark/seed analysis grid"
        )

    cross_scorer_cells: dict[tuple[str, int, int], frozenset[str]] = {}
    for (scorer_id, family, landmark, seed), group_rows in grouped.items():
        context = (family, landmark, seed)
        cells = frozenset(row.cell_id for row in group_rows)
        prior = cross_scorer_cells.setdefault(context, cells)
        if cells != prior:
            raise SelectiveIdentifiabilityError(
                "scorers must share the same cell set within each family/landmark/seed"
            )

    units = tuple(
        _seed_unit(tuple(grouped[key]))
        for key in sorted(
            grouped, key=lambda item: (item[0], item[1], item[2], item[3])
        )
    )
    unit_lookup = {
        (unit.scorer_id, unit.source_family, unit.landmark, unit.seed): unit
        for unit in units
    }
    cross_groups_raw: dict[
        tuple[str, str, int], dict[int, tuple[_NormalizedRow, ...]]
    ] = {}
    for (scorer_id, family, landmark, seed), group_rows in grouped.items():
        cross_groups_raw.setdefault((scorer_id, family, landmark), {})[seed] = tuple(
            group_rows
        )
    cross_groups = tuple(
        _cross_seed_group(
            key,
            rows_by_seed,
            {
                seed: unit_lookup[(key[0], key[1], key[2], seed)]
                for seed in rows_by_seed
            },
        )
        for key, rows_by_seed in sorted(cross_groups_raw.items())
    )
    failures = tuple(
        f"{group.scorer_id}/{group.source_family}/p{group.landmark}:{reason}"
        for group in cross_groups
        for reason in group.failure_reasons
    )
    return SelectiveIdentifiabilityAuditReport(
        protocol_id=FROZEN_PROTOCOL_ID,
        forward_gate_amendment_id=FORWARD_GATE_AMENDMENT_ID,
        analysis_batch_id=batch_id,
        outcome_data_used=False,
        target_coverage=PRIMARY_TARGET_COVERAGE,
        scorer_count=len(scorer_grid),
        family_count=len({row.source_family for row in ordered}),
        landmarks=tuple(sorted({row.landmark for row in ordered})),
        seed_unit_count=len(units),
        cross_seed_group_count=len(cross_groups),
        seed_units=units,
        cross_seed_groups=cross_groups,
        gate_passed=not failures,
        failure_reasons=failures,
        interpretation=(
            "Passing confirms only outcome-free score identifiability and decision "
            "stability under the frozen V2 gates; it does not establish predictive "
            "validity, calibration, transportability, or outcome-aware utility."
        ),
    )
