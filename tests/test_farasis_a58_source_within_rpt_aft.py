from __future__ import annotations

import math

import pytest

from lifetwin.data.farasis_rpt_observation_a56 import RPTObservation
from lifetwin.data.farasis_rpt_prefix_a58 import (
    A58ContractError,
    FEATURE_NAMES,
    _feature_vector,
    _row_from_observations,
)
from lifetwin.experiments.a58_farasis_source_within_rpt_aft import (
    hash_sort_round_robin,
)


def test_first_five_features_are_finite_and_fixed() -> None:
    observations = [RPTObservation(index, value) for index, value in enumerate([1.0, 0.98, 0.96, 0.94, 0.92, 0.80], start=1)]
    values = _feature_vector(observations)
    assert len(values) == len(FEATURE_NAMES) == 9
    assert values[0] == pytest.approx(1.0 / 0.96)
    assert values[4] == pytest.approx(0.92 / 0.96)
    assert values[5] == pytest.approx(values[4] - values[0])
    assert values[-1] == 5.0
    assert all(math.isfinite(value) for value in values)


def test_landmark_relative_event_bounds_are_nonnegative() -> None:
    observations = [RPTObservation(index, value) for index, value in enumerate([1.0, 1.0, 1.0, 1.0, 1.0, 0.9, 0.7], start=10)]
    row = _row_from_observations(cell_id="001", cell_type="PA-b1", protocol_stratum="direct", observations=observations)
    assert row is not None
    assert row.left == 1.0
    assert row.right == 2.0
    assert row.censor is None


def test_hash_sorted_assignment_is_input_order_invariant() -> None:
    keys = [f"cell-{index}" for index in range(20)]
    first = hash_sort_round_robin(keys, purpose="outer", fold_count=5)
    second = hash_sort_round_robin(list(reversed(keys)), purpose="outer", fold_count=5)
    assert first == second
    assert set(first.values()) == set(range(5))


def test_invalid_first_five_capacity_fails_closed() -> None:
    observations = [RPTObservation(index, value) for index, value in enumerate([1.0, 1.0, float("nan"), 1.0, 1.0, 0.8], start=1)]
    with pytest.raises(A58ContractError, match="finite and positive"):
        _feature_vector(observations)


def test_pre_landmark_failure_is_not_silently_model_row() -> None:
    observations = [RPTObservation(index, value) for index, value in enumerate([1.0, 0.79, 1.0, 1.0, 1.0, 0.7], start=1)]
    assert _row_from_observations(cell_id="001", cell_type="PA-b1", protocol_stratum="direct", observations=observations) is None
