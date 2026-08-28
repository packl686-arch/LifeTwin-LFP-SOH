from __future__ import annotations

from dataclasses import replace
import json
import math
from pathlib import Path
import random

import pytest

from lifetwin.evaluation.selective_identifiability_v2 import (
    FROZEN_PROTOCOL_ID,
    FORWARD_GATE_AMENDMENT_ID,
    MAXIMUM_LARGEST_TIE_FRACTION,
    MAXIMUM_MEDIAN_CELL_FLIP_RATE,
    MAXIMUM_REALIZED_COVERAGE,
    MAXIMUM_REJECTION_RATE,
    MINIMUM_EFFECTIVE_TIE_SUPPORT_FRACTION,
    MINIMUM_MEDIAN_ACCEPTED_JACCARD,
    MINIMUM_MEDIAN_DEFINED_RANK_CORRELATION,
    MINIMUM_REALIZED_COVERAGE,
    MINIMUM_REJECTION_RATE,
    PRIMARY_TARGET_COVERAGE,
    SelectiveIdentifiabilityError,
    SelectiveScoreAuditRow,
    audit_selective_score_identifiability,
)


_ROOT = Path(__file__).resolve().parents[1]
_PROTOCOL = (
    _ROOT
    / "research"
    / "early_cycle_shift"
    / "q1_protocol_v2"
    / "PROTOCOL_V2_0_20260823.json"
)


def _rows(
    *,
    n: int = 20,
    seeds: tuple[int, ...] = (0, 1, 2),
    accepted_count: int = 16,
    scorer_id: str = "uncertainty_only",
    family: str = "family-a",
    landmark: int = 100,
    batch: str = "synthetic-batch-1",
) -> list[SelectiveScoreAuditRow]:
    result: list[SelectiveScoreAuditRow] = []
    for seed in seeds:
        offset = seed / 1000
        threshold = accepted_count - 0.5 + offset
        for index in range(n):
            result.append(
                SelectiveScoreAuditRow(
                    analysis_batch_id=batch,
                    scorer_id=scorer_id,
                    source_family=family,
                    landmark=landmark,
                    seed=seed,
                    cell_id=f"cell-{index:03d}",
                    score=index + offset,
                    accepted=index < accepted_count,
                    transported_threshold=threshold,
                    target_coverage=PRIMARY_TARGET_COVERAGE,
                )
            )
    return result


def _replace_one(
    rows: list[SelectiveScoreAuditRow],
    predicate: object,
    **changes: object,
) -> list[SelectiveScoreAuditRow]:
    updated = list(rows)
    for index, row in enumerate(updated):
        if predicate(row):  # type: ignore[operator]
            updated[index] = replace(row, **changes)
            return updated
    raise AssertionError("fixture row was not found")


def test_frozen_constants_match_protocol_json_exactly() -> None:
    protocol = json.loads(_PROTOCOL.read_text(encoding="utf-8"))
    gates = protocol["outcome_free_identifiability_gates"]

    assert protocol["protocol_id"] == FROZEN_PROTOCOL_ID
    assert protocol["primary_outcome"]["coverage"] == PRIMARY_TARGET_COVERAGE
    assert gates["maximum_largest_tie_fraction"] == MAXIMUM_LARGEST_TIE_FRACTION
    assert (
        gates["minimum_effective_tie_support_fraction"]
        == MINIMUM_EFFECTIVE_TIE_SUPPORT_FRACTION
    )
    assert gates["primary_target_coverage_allowed"] == [
        MINIMUM_REALIZED_COVERAGE,
        MAXIMUM_REALIZED_COVERAGE,
    ]
    assert gates["rejection_rate_allowed"] == [
        MINIMUM_REJECTION_RATE,
        MAXIMUM_REJECTION_RATE,
    ]
    assert (
        gates["minimum_median_cross_seed_accepted_set_jaccard"]
        == MINIMUM_MEDIAN_ACCEPTED_JACCARD
    )
    assert gates["maximum_median_cell_flip_rate"] == MAXIMUM_MEDIAN_CELL_FLIP_RATE
    assert (
        gates["minimum_median_defined_rank_correlation"]
        == MINIMUM_MEDIAN_DEFINED_RANK_CORRELATION
    )
    assert gates["undefined_rank_is_failure"] is True


def test_well_identified_stable_scores_pass_without_outcomes() -> None:
    report = audit_selective_score_identifiability(_rows())

    assert report.gate_passed is True
    assert report.outcome_data_used is False
    assert report.protocol_id == FROZEN_PROTOCOL_ID
    assert report.forward_gate_amendment_id == FORWARD_GATE_AMENDMENT_ID
    assert report.seed_unit_count == 3
    assert report.cross_seed_group_count == 1
    assert "does not establish predictive validity" in report.interpretation
    unit = report.seed_units[0]
    assert unit.unique_score_count == 20
    assert unit.largest_tie_fraction == pytest.approx(1 / 20)
    assert unit.effective_tie_support_fraction == pytest.approx(1.0)
    assert unit.realized_coverage == pytest.approx(0.8)
    assert unit.rejection_rate == pytest.approx(0.2)
    group = report.cross_seed_groups[0]
    assert group.median_accepted_set_jaccard == 1.0
    assert group.median_cell_decision_flip_rate == 0.0
    assert group.median_defined_rank_correlation == pytest.approx(1.0)
    assert group.all_rank_correlations_defined is True


def test_constant_scores_fail_even_with_perfect_hash_like_pseudo_stability() -> None:
    rows = [
        replace(
            row,
            score=1.0,
            transported_threshold=1.0,
            accepted=int(row.cell_id.removeprefix("cell-")) < 16,
        )
        for row in _rows()
    ]

    report = audit_selective_score_identifiability(rows)

    assert report.gate_passed is False
    group = report.cross_seed_groups[0]
    assert group.median_accepted_set_jaccard == 1.0
    assert group.median_cell_decision_flip_rate == 0.0
    assert group.all_rank_correlations_defined is False
    assert group.median_defined_rank_correlation is None
    assert group.rank_correlation_gate_passed is False
    for unit in report.seed_units:
        assert unit.unique_score_count == 1
        assert unit.largest_tie_fraction == 1.0
        assert unit.effective_tie_support_fraction == pytest.approx(1 / 20)
        assert unit.unit_gate_passed is False


@pytest.mark.parametrize("accepted", [False, True])
def test_zero_or_full_coverage_fails_closed(accepted: bool) -> None:
    rows = [
        replace(
            row,
            accepted=accepted,
            transported_threshold=100.0 if accepted else -100.0,
        )
        for row in _rows()
    ]

    report = audit_selective_score_identifiability(rows)

    assert report.gate_passed is False
    for unit in report.seed_units:
        assert unit.realized_coverage in {0.0, 1.0}
        assert unit.realized_coverage_gate_passed is False
        assert unit.rejection_rate_gate_passed is False
    if accepted:
        assert report.cross_seed_groups[0].median_accepted_set_jaccard == 1.0
    else:
        assert report.cross_seed_groups[0].median_accepted_set_jaccard is None
        assert report.cross_seed_groups[0].accepted_set_jaccard_gate_passed is False


def test_seed_cell_set_mismatch_fails_before_stability_is_computed() -> None:
    rows = _replace_one(
        _rows(),
        lambda row: row.seed == 2 and row.cell_id == "cell-019",
        cell_id="different-cell",
    )

    with pytest.raises(SelectiveIdentifiabilityError, match="seed cell sets differ"):
        audit_selective_score_identifiability(rows)


def test_undefined_rank_is_failure_not_zero() -> None:
    rows = [
        replace(row, score=1.0, transported_threshold=1.0) if row.seed == 2 else row
        for row in _rows()
    ]

    report = audit_selective_score_identifiability(rows)

    group = report.cross_seed_groups[0]
    assert group.all_rank_correlations_defined is False
    assert group.median_defined_rank_correlation is None
    assert group.rank_correlation_gate_passed is False
    assert report.gate_passed is False


@pytest.mark.parametrize("accepted_count", [13, 19])
def test_realized_coverage_and_rejection_boundaries_are_inclusive(
    accepted_count: int,
) -> None:
    report = audit_selective_score_identifiability(_rows(accepted_count=accepted_count))

    assert report.gate_passed is True
    for unit in report.seed_units:
        assert unit.realized_coverage_gate_passed is True
        assert unit.rejection_rate_gate_passed is True
    expected_coverage = accepted_count / 20
    assert report.seed_units[0].realized_coverage == expected_coverage
    assert expected_coverage in {MINIMUM_REALIZED_COVERAGE, MAXIMUM_REALIZED_COVERAGE}


def test_maximum_tie_fraction_and_minimum_unique_count_boundary_pass() -> None:
    # Counts are [10, 2, 1, ..., 1]: exactly 10 unique groups and a 50% max tie.
    base_scores = [0.0] * 10 + [1.0] * 2 + [float(i) for i in range(2, 10)]
    rows = []
    for row in _rows():
        index = int(row.cell_id.removeprefix("cell-"))
        score = base_scores[index] + row.seed * 100.0
        threshold = base_scores[15] + row.seed * 100.0
        rows.append(replace(row, score=score, transported_threshold=threshold))

    report = audit_selective_score_identifiability(rows)

    for unit in report.seed_units:
        assert unit.unique_score_count == unit.minimum_required_unique_score_count == 10
        assert unit.largest_tie_fraction == MAXIMUM_LARGEST_TIE_FRACTION
        assert unit.unique_score_gate_passed is True
        assert unit.largest_tie_gate_passed is True
        assert unit.effective_tie_support_gate_passed is True
    assert report.gate_passed is True


def test_input_row_order_does_not_change_report() -> None:
    ordered = _rows()
    shuffled = list(ordered)
    random.Random(20260824).shuffle(shuffled)

    assert audit_selective_score_identifiability(shuffled) == (
        audit_selective_score_identifiability(ordered)
    )


@pytest.mark.parametrize(
    ("change", "message"),
    [
        ({"score": math.nan}, "score must be finite"),
        ({"score": math.inf}, "score must be finite"),
        ({"transported_threshold": math.nan}, "transported_threshold must be finite"),
        ({"target_coverage": 0.9}, "frozen primary value 0.80"),
        ({"landmark": 75}, "frozen values 50 or 100"),
        ({"seed": True}, "seed must be an integer, not boolean"),
        ({"accepted": 1}, "accepted must be boolean"),
        ({"cell_id": " cell-000"}, "leading or trailing whitespace"),
        ({"source_family": ""}, "source_family must be a non-empty string"),
    ],
)
def test_malformed_rows_fail_closed(change: dict[str, object], message: str) -> None:
    rows = [replace(_rows()[0], **change)] + _rows()[1:]

    with pytest.raises(SelectiveIdentifiabilityError, match=message):
        audit_selective_score_identifiability(rows)


def test_mixed_batches_fail_closed() -> None:
    rows = _replace_one(
        _rows(),
        lambda row: row.seed == 0 and row.cell_id == "cell-000",
        analysis_batch_id="other-batch",
    )

    with pytest.raises(SelectiveIdentifiabilityError, match="mixed analysis batches"):
        audit_selective_score_identifiability(rows)


def test_duplicate_identity_fails_closed() -> None:
    rows = _rows()
    rows.append(rows[0])

    with pytest.raises(SelectiveIdentifiabilityError, match="duplicate"):
        audit_selective_score_identifiability(rows)


@pytest.mark.parametrize(
    ("accepted", "score", "threshold"),
    [(True, 16.0, 15.5), (False, 15.0, 15.5)],
)
def test_decision_that_contradicts_transported_threshold_fails_closed(
    accepted: bool,
    score: float,
    threshold: float,
) -> None:
    rows = _replace_one(
        _rows(),
        lambda row: row.seed == 0 and row.cell_id == "cell-000",
        accepted=accepted,
        score=score,
        transported_threshold=threshold,
    )

    with pytest.raises(SelectiveIdentifiabilityError, match="contradicts"):
        audit_selective_score_identifiability(rows)


def test_partial_acceptance_inside_large_exact_threshold_tie_fails_atomicity() -> None:
    rows = []
    for row in _rows():
        index = int(row.cell_id.removeprefix("cell-"))
        score = float(index - 8) if index < 8 else 1.0
        rows.append(
            replace(
                row,
                score=score,
                accepted=index < 16,
                transported_threshold=1.0,
            )
        )

    report = audit_selective_score_identifiability(rows)

    assert report.seed_units[0].largest_tie_count == 12
    assert report.seed_units[0].largest_tie_gate_passed is False
    assert report.seed_units[0].mixed_decision_tie_group_count == 1
    assert report.seed_units[0].mixed_decision_tied_cell_count == 12
    assert report.seed_units[0].acceptance_is_score_measurable is False
    assert report.seed_units[0].score_measurable_acceptance_gate_passed is False
    assert report.gate_passed is False


def test_small_threshold_tie_cannot_be_hash_split_to_reach_target_coverage() -> None:
    rows: list[SelectiveScoreAuditRow] = []
    for row in _rows(n=40, accepted_count=32):
        index = int(row.cell_id.removeprefix("cell-"))
        offset = row.seed / 1000
        score = float(index) + offset
        if index in {31, 32, 33}:
            score = 31.0 + offset
        rows.append(
            replace(
                row,
                score=score,
                accepted=index < 32,
                transported_threshold=31.0 + offset,
            )
        )

    report = audit_selective_score_identifiability(rows)

    for unit in report.seed_units:
        assert unit.largest_tie_fraction == pytest.approx(3 / 40)
        assert unit.largest_tie_gate_passed is True
        assert unit.unique_score_gate_passed is True
        assert unit.effective_tie_support_gate_passed is True
        assert unit.realized_coverage == pytest.approx(0.8)
        assert unit.mixed_decision_tie_group_count == 1
        assert unit.mixed_decision_tied_cell_count == 3
        assert unit.acceptance_is_score_measurable is False
        assert "threshold_tie_partial_acceptance_failed" in unit.failure_reasons
    assert report.gate_passed is False


def test_exact_score_groups_accepted_atomically_remain_eligible() -> None:
    rows: list[SelectiveScoreAuditRow] = []
    for row in _rows(n=40, accepted_count=32):
        index = int(row.cell_id.removeprefix("cell-"))
        offset = row.seed / 1000
        score = float(index) + offset
        if index in {29, 30, 31}:
            score = 29.0 + offset
        rows.append(
            replace(
                row,
                score=score,
                accepted=index < 32,
                transported_threshold=31.5 + offset,
            )
        )

    report = audit_selective_score_identifiability(rows)

    assert report.gate_passed is True
    assert all(unit.acceptance_is_score_measurable for unit in report.seed_units)
    assert all(unit.mixed_decision_tie_group_count == 0 for unit in report.seed_units)


def test_transported_threshold_must_be_constant_within_seed_unit() -> None:
    rows = _replace_one(
        _rows(),
        lambda row: row.seed == 0 and row.cell_id == "cell-000",
        transported_threshold=16.0,
    )

    with pytest.raises(SelectiveIdentifiabilityError, match="must be constant"):
        audit_selective_score_identifiability(rows)


def test_scorers_must_share_complete_grid_and_cell_sets() -> None:
    first = _rows(scorer_id="score-a")
    second = _rows(scorer_id="score-b")
    missing_group = [row for row in second if row.seed != 2]
    with pytest.raises(SelectiveIdentifiabilityError, match="analysis grid"):
        audit_selective_score_identifiability(first + missing_group)

    changed_cell = _replace_one(
        second,
        lambda row: row.seed == 1 and row.cell_id == "cell-019",
        cell_id="different-cell",
    )
    with pytest.raises(SelectiveIdentifiabilityError, match="same cell set"):
        audit_selective_score_identifiability(first + changed_cell)


def test_at_least_two_seeds_are_required_for_cross_seed_gate() -> None:
    with pytest.raises(SelectiveIdentifiabilityError, match="at least two seeds"):
        audit_selective_score_identifiability(_rows(seeds=(0,)))


def test_flip_rate_boundary_is_inclusive() -> None:
    rows = _rows(seeds=(0, 1))
    # Swap two accepted cells with two rejected cells in seed 1: 4/20 = 0.20.
    changed: list[SelectiveScoreAuditRow] = []
    for row in rows:
        if row.seed == 1 and row.cell_id in {"cell-014", "cell-015"}:
            changed.append(
                replace(row, accepted=False, score=18.0, transported_threshold=15.5)
            )
        elif row.seed == 1 and row.cell_id in {"cell-016", "cell-017"}:
            changed.append(
                replace(row, accepted=True, score=14.0, transported_threshold=15.5)
            )
        elif row.seed == 1:
            changed.append(replace(row, transported_threshold=15.5))
        else:
            changed.append(row)

    report = audit_selective_score_identifiability(changed)

    group = report.cross_seed_groups[0]
    assert group.median_cell_decision_flip_rate == MAXIMUM_MEDIAN_CELL_FLIP_RATE
    assert group.cell_decision_flip_gate_passed is True
    assert group.median_accepted_set_jaccard == pytest.approx(14 / 18)
    assert group.accepted_set_jaccard_gate_passed is True
