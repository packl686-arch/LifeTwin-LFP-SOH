from __future__ import annotations

import numpy as np
import pytest

from lifetwin.experiments.a59_trajectory_source_within_efficacy import Row
from lifetwin.experiments.a67_final_four_source_model import (
    A67ContractError,
    FINAL_C,
    FINAL_MARGIN,
    predict_logistic_pair,
    train_final_models,
)


def _rows(source: str) -> list[Row]:
    result = []
    for index in range(12):
        vector = (
            1.02 + 0.002 * index,
            1.01 + 0.002 * index,
            1.00 + 0.002 * index,
            0.99 + 0.002 * index,
            0.98 + 0.002 * index,
            -0.04,
            -0.01,
            0.02,
            5.0,
        )
        left = 2.0 * index + 1.0
        result.append(
            Row(source, f"{source}-{index}", vector, vector, 0.0, left, left + 1.0, None, True)
        )
    return result


def test_final_model_is_deterministic_family_equal_and_antisymmetric() -> None:
    rows = {source: _rows(source) for source in ("A", "B", "C", "D")}
    first, forest_a, _ = train_final_models(rows)
    second, forest_b, _ = train_final_models(rows)
    model = first["logistic_model"]
    assert model["C"] == FINAL_C
    assert model["acceptance_margin"] == FINAL_MARGIN
    assert model["model_digest"] == second["logistic_model"]["model_digest"]
    assert len(forest_a.estimators_) == len(forest_b.estimators_) == 500
    a = np.asarray(rows["A"][2].early_features)
    b = np.asarray(rows["A"][9].early_features)
    forward = predict_logistic_pair(model, a, b)
    reverse = predict_logistic_pair(model, b, a)
    assert forward + reverse == pytest.approx(1.0)
    assert model["training_pair_count_by_source"] == {source: 66 for source in rows}
    assert model["tongji_used"] is False
    assert model["rwth_used"] is False


def test_final_model_requires_four_bound_families() -> None:
    with pytest.raises(A67ContractError, match="exactly four"):
        train_final_models({source: _rows(source) for source in ("A", "B", "C")})

