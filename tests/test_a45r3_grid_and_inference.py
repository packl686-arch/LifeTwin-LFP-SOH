from __future__ import annotations

import pytest

from lifetwin.experiments.a45r3_grid_and_inference import (
    A45R3InferenceError,
    FIXED_GRIDS,
    accepted_indices,
    cumulative_hazard_with_unbounded_overflow,
    ensemble_dispersion_score,
    fixed_grid_digest,
    ipcw_weight,
    model_dimension_gate,
    select_bootstrap_cluster,
)


def test_last_fixed_bin_is_unbounded_and_grid_digest_is_stable() -> None:
    grid = FIXED_GRIDS["MATR_A123_FASTCHARGE"]
    assert cumulative_hazard_with_unbounded_overflow([0.01] * (len(grid) - 1), grid, 2000) > 0
    assert fixed_grid_digest() == fixed_grid_digest()


def test_uncertainty_score_and_tie_rule_are_unique() -> None:
    score = ensemble_dispersion_score([[0.1, 0.2]] * 5)
    assert score == 0.0
    first = accepted_indices([0.0, 0.0, 0.2], 1 / 3, identity_keys=["b", "a", "c"])
    assert first == accepted_indices([0.0, 0.0, 0.2], 1 / 3, identity_keys=["b", "a", "c"])
    assert first in ((0,), (1,))


def test_ipcw_positivity_is_fail_closed() -> None:
    assert ipcw_weight(0.5) == pytest.approx(2.0)
    with pytest.raises(A45R3InferenceError, match="positivity"):
        ipcw_weight(0.09)


def test_bootstrap_cluster_precedence_and_dimension_gate() -> None:
    assert select_bootstrap_cluster({"campaign_id": [str(index) for index in range(5)]}) == "campaign_id"
    assert select_bootstrap_cluster({"campaign_id": ["a"] * 10, "anonymous_cell_key": [str(i) for i in range(10)]}) == "anonymous_cell_key"
    assert model_dimension_gate(event_count=40, design_rank=30) == "fixed_low_dimensional_fallback"
    assert model_dimension_gate(event_count=10, design_rank=30) == "not_estimable"
