from __future__ import annotations

from lifetwin.experiments.a47r7_source_within_censor_aware_runner import (
    _derive_partial_features,
    _fold_map,
    _select_penalty,
)


def _record(values: list[float | None]) -> dict[str, object]:
    return {
        "anonymous_cell_key": "cell-a",
        "source_family_id": "SOURCE",
        "reference_capacity_Ah": 1.0,
        "prefix_observations": [
            {"capacity_Ah": value, "coordinate": index + 1}
            for index, value in enumerate(values)
        ],
    }


def test_partial_feature_contract_retains_missing_position_branches() -> None:
    features = _derive_partial_features(_record([1.0, 0.99, None, 0.97, 0.96, 0.95, 0.94, 0.93, 0.92, None]))
    assert features["feature_0"] is None
    assert features["feature_1"] is None
    assert features["feature_2"] is not None
    assert features["feature_3"] is not None
    assert features["feature_4"] == 8.0


def test_low_valid_count_is_retained_until_fold_local_imputation() -> None:
    features = _derive_partial_features(_record([1.0, None, None, None, None, None, None, None, None, None]))
    assert features["feature_0"] is None
    assert features["feature_1"] is None
    assert features["feature_2"] is None
    assert features["feature_3"] == 1.0
    assert features["feature_4"] == 1.0


def test_fold_map_is_input_order_invariant() -> None:
    class Row:
        def __init__(self, source: str, cell: str) -> None:
            self.source = source
            self.cell = cell

    rows = [Row("S", str(index)) for index in range(20)]
    shuffled = list(reversed(rows))
    assert _fold_map(rows, purpose="outer", count=5) == _fold_map(shuffled, purpose="outer", count=5)


def test_penalty_selection_uses_nll_before_tie_break() -> None:
    assert _select_penalty({0.0: 1.2, 0.01: 1.0, 0.1: 1.0 + 5e-13, 1.0: 1.4}) == 0.01
    assert _select_penalty({0.0: 1.0, 0.01: 1.0, 0.1: 1.4, 1.0: 1.5}) == 0.0
