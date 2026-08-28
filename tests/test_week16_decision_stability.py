from __future__ import annotations

import math

import pandas as pd

from scripts.generate_week16_decision_stability import compute_pair_metrics


def _frame(decisions: list[str], scores: list[float]) -> pd.DataFrame:
    return pd.DataFrame(
        {
            "physical_cell_id": ["a", "b", "c"],
            "decision": decisions,
            "joint_risk_score": scores,
        }
    )


def test_pair_metrics_detects_two_way_membership_change() -> None:
    baseline = _frame(["accept", "accept", "abstain"], [1.0, 2.0, 3.0])
    perturbed = _frame(["abstain", "accept", "accept"], [1.1, 2.1, 3.1])

    result = compute_pair_metrics(baseline, perturbed)

    assert result["accepted_set_jaccard"] == 1 / 3
    assert result["decision_flip_count"] == 2
    assert result["decision_flip_rate"] == 2 / 3
    assert result["accept_to_abstain_count"] == 1
    assert result["abstain_to_accept_count"] == 1
    assert result["risk_rank_spearman"] == 1.0
    assert result["risk_rank_status"] == "estimable"


def test_pair_metrics_does_not_impute_constant_risk_correlation() -> None:
    baseline = _frame(["accept", "accept", "abstain"], [1.0, 1.0, 1.0])
    perturbed = _frame(["accept", "abstain", "accept"], [1.0, 2.0, 3.0])

    result = compute_pair_metrics(baseline, perturbed)

    assert math.isnan(result["risk_rank_spearman"])
    assert result["risk_rank_status"] == "not_estimable_constant_score"
    assert result["baseline_unique_risk_count"] == 1
