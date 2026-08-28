from __future__ import annotations

from lifetwin.experiments.a45r4_grid_imputation import (
    A45R4ContractError,
    cumulative_hazard_with_explicit_overflow,
    fit_outer_train_median_imputer,
    transform_with_outer_train_imputer,
)


def test_overflow_starts_at_final_edge_and_has_explicit_rate() -> None:
    edges = [0.0, 10.0, 20.0]
    rates = [1.0, 2.0]
    assert cumulative_hazard_with_explicit_overflow(19.999999, edges, rates, 3.0) < 30.0
    assert cumulative_hazard_with_explicit_overflow(20.0, edges, rates, 3.0) == 30.0
    assert cumulative_hazard_with_explicit_overflow(21.0, edges, rates, 3.0) == 33.0


def test_outer_test_missing_values_cannot_change_training_imputer() -> None:
    train = [{"x": 1.0}, {"x": 3.0}, {"x": None}]
    imputer = fit_outer_train_median_imputer(train, ["x"])
    assert imputer["medians"] == {"x": 2.0}
    assert transform_with_outer_train_imputer([{"cell": "test", "x": None}], imputer) == [{"cell": "test", "x": 2.0, "x__missing": 1.0}]
    assert transform_with_outer_train_imputer([{"cell": "test", "x": 9999.0}], imputer) == [{"cell": "test", "x": 9999.0, "x__missing": 0.0}]


def test_generator_and_multicolumn_missing_contract_is_stable() -> None:
    columns = [f"x{i}" for i in range(10)]
    rows = ({column: (None if index == 0 and row_index == 0 else float(index + row_index)) for index, column in enumerate(columns)} for row_index in range(3))
    imputer_from_generator = fit_outer_train_median_imputer(rows, columns)
    imputer_from_list = fit_outer_train_median_imputer([{column: (None if index == 0 and row_index == 0 else float(index + row_index)) for index, column in enumerate(columns)} for row_index in range(3)], columns)
    assert imputer_from_generator == imputer_from_list
    transformed = transform_with_outer_train_imputer([{column: None for column in columns}], imputer_from_generator)[0]
    assert all(f"{column}__missing" in transformed for column in columns)


def test_grid_dimension_mismatch_fails_closed() -> None:
    try:
        cumulative_hazard_with_explicit_overflow(1.0, [0.0, 1.0], [1.0, 2.0], 3.0)
    except A45R4ContractError:
        pass
    else:
        raise AssertionError("invalid grid was accepted")
