from __future__ import annotations

import pytest

from lifetwin.experiments.a45r3_model_lock import (
    A45R3ModelLockError,
    BoundPrefixRecord,
    FALLBACK_FEATURE_COLUMNS,
    PREFIX_FEATURE_COLUMNS,
    bound_matrix_digest,
    nested_grouped_folds,
    select_penalty,
    validate_bound_record,
)


def _features() -> dict[str, object]:
    result: dict[str, object] = {}
    for index in range(1, 11):
        result[f"prefix_capacity_norm_pos_{index:02d}"] = None if index == 1 else 1.0 - 0.01 * index
        result[f"prefix_capacity_missing_pos_{index:02d}"] = int(index == 1)
    result.update(
        {
            "prefix_capacity_delta_pos_01_to_10": 0.0,
            "prefix_capacity_slope_pos_01_to_10": 0.0,
            "prefix_capacity_mean_pos_01_to_10": 0.94,
            "prefix_capacity_iqr_pos_01_to_10": 0.04,
            "prefix_capacity_valid_count_pos_01_to_10": 9,
            "prefix_coordinate_span_pos_01_to_10": 8,
            "prefix_delta_missing": 1,
            "prefix_slope_missing": 0,
            "prefix_distribution_missing": 0,
            "prefix_coordinate_span_missing": 0,
        }
    )
    return {column: result[column] for column in PREFIX_FEATURE_COLUMNS}


def _record(cell: str, source: str = "MATR_A123_FASTCHARGE") -> BoundPrefixRecord:
    return BoundPrefixRecord(source, cell, _features())


def test_missing_branches_are_explicit_and_fallback_is_fixed() -> None:
    validated = validate_bound_record(_record("cell-1"))
    assert validated.features["prefix_capacity_norm_pos_01"] is None
    assert validated.features["prefix_capacity_missing_pos_01"] == 1
    assert tuple(FALLBACK_FEATURE_COLUMNS) == (
        "prefix_capacity_norm_pos_10",
        "prefix_capacity_delta_pos_01_to_10",
        "prefix_capacity_slope_pos_01_to_10",
        "prefix_capacity_mean_pos_01_to_10",
        "prefix_capacity_valid_count_pos_01_to_10",
    )


def test_pos10_and_low_valid_count_have_fixed_zero_plus_indicator_branches() -> None:
    row = _features()
    for index in range(1, 11):
        row[f"prefix_capacity_norm_pos_{index:02d}"] = None
        row[f"prefix_capacity_missing_pos_{index:02d}"] = 1
    row.update(
        {
            "prefix_capacity_delta_pos_01_to_10": 0.0,
            "prefix_capacity_slope_pos_01_to_10": 0.0,
            "prefix_capacity_mean_pos_01_to_10": 0.0,
            "prefix_capacity_iqr_pos_01_to_10": 0.0,
            "prefix_capacity_valid_count_pos_01_to_10": 0,
            "prefix_coordinate_span_pos_01_to_10": 0.0,
            "prefix_delta_missing": 1,
            "prefix_slope_missing": 1,
            "prefix_distribution_missing": 1,
            "prefix_coordinate_span_missing": 1,
        }
    )
    validated = validate_bound_record(BoundPrefixRecord("MATR_A123_FASTCHARGE", "cell-low", row))
    assert validated.features["prefix_capacity_missing_pos_10"] == 1
    assert validated.features["prefix_slope_missing"] == 1


def test_identity_is_bound_into_digest_and_swapping_identity_changes_it() -> None:
    first = _record("cell-1")
    second = _record("cell-2")
    assert bound_matrix_digest([first, second]) != bound_matrix_digest([_record("cell-9"), second])
    with pytest.raises(A45R3ModelLockError, match="duplicate"):
        bound_matrix_digest([first, first])


def test_protocol_fold_algorithm_is_balanced_hash_sort_round_robin_and_order_invariant() -> None:
    records = [_record(f"cell-{index}") for index in range(20)]
    shuffled = list(reversed(records))
    first = nested_grouped_folds(records)
    second = nested_grouped_folds(shuffled)
    first_assignment = {records[index].anonymous_cell_key: fold.outer_fold for fold in first for index in fold.outer_test_indices}
    second_assignment = {shuffled[index].anonymous_cell_key: fold.outer_fold for fold in second for index in fold.outer_test_indices}
    assert first_assignment == second_assignment
    assert len(first_assignment) == 20
    for fold in first:
        train = {records[index].anonymous_cell_key for index in fold.outer_train_indices}
        test = {records[index].anonymous_cell_key for index in fold.outer_test_indices}
        assert train.isdisjoint(test)
    assert first_assignment == {
        "cell-12": 0, "cell-15": 1, "cell-8": 2, "cell-13": 3, "cell-17": 4,
        "cell-11": 0, "cell-3": 1, "cell-1": 2, "cell-4": 3, "cell-6": 4,
        "cell-19": 0, "cell-2": 1, "cell-9": 2, "cell-18": 3, "cell-7": 4,
        "cell-10": 0, "cell-5": 1, "cell-16": 2, "cell-14": 3, "cell-0": 4,
    }


def test_suffix_or_label_columns_fail_closed() -> None:
    row = _features()
    row["suffix_capacity_101"] = 1.0
    with pytest.raises(A45R3ModelLockError, match="schema mismatch"):
        validate_bound_record(BoundPrefixRecord("MATR_A123_FASTCHARGE", "cell", row))


def test_penalty_selection_uses_nll_before_penalty_tie_break() -> None:
    assert select_penalty({0.0: 2.0, 0.01: 1.0}, {0.0: "a", 0.01: "z"}) == 0.01
    assert select_penalty({0.0: 1.0, 0.01: 1.0 + 1e-13}, {0.0: "a", 0.01: "z"}) == 0.0
