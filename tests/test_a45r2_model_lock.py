from __future__ import annotations

import pytest

from lifetwin.experiments.a45r2_model_lock import (
    A45R2ModelLockError,
    PREFIX_FEATURE_COLUMNS,
    nested_grouped_folds,
    prefix_matrix_digest,
    validate_feature_columns,
    validate_prefix_row,
)


def _row() -> dict[str, object]:
    result: dict[str, object] = {}
    for index in range(1, 11):
        result[f"prefix_capacity_norm_pos_{index:02d}"] = 1.0 - 0.01 * index
        result[f"prefix_capacity_missing_pos_{index:02d}"] = 0
    result.update(
        {
            "prefix_capacity_delta_pos_01_to_10": -0.09,
            "prefix_capacity_slope_pos_01_to_10": -0.01,
            "prefix_capacity_mean_pos_01_to_10": 0.945,
            "prefix_capacity_iqr_pos_01_to_10": 0.045,
            "prefix_capacity_valid_count_pos_01_to_10": 10,
            "prefix_coordinate_span_pos_01_to_10": 9,
        }
    )
    return {column: result[column] for column in PREFIX_FEATURE_COLUMNS}


def test_prefix_schema_and_digest_are_deterministic() -> None:
    row = _row()
    assert validate_prefix_row(row)["prefix_capacity_valid_count_pos_01_to_10"] == 10
    assert prefix_matrix_digest([row]) == prefix_matrix_digest([row])


@pytest.mark.parametrize(
    "extra",
    ["suffix_capacity_101", "event_label", "right_censor_bound", "BatteryLife_train_split"],
)
def test_suffix_or_label_derived_feature_injection_fails_closed(extra: str) -> None:
    row = _row()
    row[extra] = 1.0
    with pytest.raises(A45R2ModelLockError, match="schema mismatch"):
        validate_prefix_row(row)


def test_missing_feature_fails_closed() -> None:
    row = _row()
    row.pop("prefix_capacity_slope_pos_01_to_10")
    with pytest.raises(A45R2ModelLockError, match="missing"):
        validate_prefix_row(row)


def test_nested_folds_are_grouped_and_outer_scoring_is_disjoint() -> None:
    cell_keys = [f"cell-{index}" for index in range(10) for _ in range(2)]
    folds = nested_grouped_folds(cell_keys)
    assert len(folds) == 5
    test_sets = [set(fold.outer_test_indices) for fold in folds]
    assert len(set().union(*test_sets)) == len(cell_keys)
    assert sum(len(values) for values in test_sets) == len(cell_keys)
    for fold in folds:
        train_cells = {cell_keys[index] for index in fold.outer_train_indices}
        test_cells = {cell_keys[index] for index in fold.outer_test_indices}
        assert train_cells.isdisjoint(test_cells)
        assert len(fold.inner_folds) == 5


def test_unknown_column_order_or_label_split_cannot_be_silently_dropped() -> None:
    with pytest.raises(A45R2ModelLockError):
        validate_feature_columns(tuple(reversed(PREFIX_FEATURE_COLUMNS)))
