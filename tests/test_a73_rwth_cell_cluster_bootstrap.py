from __future__ import annotations

from lifetwin.experiments.a73_rwth_cell_cluster_bootstrap import run_bootstrap


def test_cluster_bootstrap_is_deterministic_and_reports_paired_deltas() -> None:
    cells = ["a", "b", "c", "d"]
    pairs = [
        {"first_cell": "a", "second_cell": "b", "label": 1, "primary": 0.9, "random_forest": 0.8, "direct_pos5": 0.7},
        {"first_cell": "a", "second_cell": "c", "label": 0, "primary": 0.1, "random_forest": 0.2, "direct_pos5": 0.3},
        {"first_cell": "b", "second_cell": "d", "label": 1, "primary": 0.8, "random_forest": 0.7, "direct_pos5": 0.6},
        {"first_cell": "c", "second_cell": "d", "label": 0, "primary": 0.2, "random_forest": 0.3, "direct_pos5": 0.4},
    ]
    first = run_bootstrap(cells, pairs, replicates=200, seed=7)
    second = run_bootstrap(cells, pairs, replicates=200, seed=7)
    assert first == second
    assert first["summary"]["primary_auc"]["n"] > 0
    assert "primary_minus_direct_auc" in first["summary"]

