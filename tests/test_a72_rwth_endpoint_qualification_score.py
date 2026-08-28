from __future__ import annotations

from lifetwin.experiments.a72_rwth_endpoint_qualification_score import (
    _pair_label,
    score_committed_pairs,
)


def _event(key: str, left: int, right: int) -> dict:
    return {
        "anonymous_cell_key": key,
        "status": "interval_event",
        "L": left,
        "R": right,
    }


def test_interval_pair_is_identifiable_only_when_nonoverlapping() -> None:
    assert _pair_label(_event("a", 5, 6), _event("b", 8, 9)) == 0
    assert _pair_label(_event("a", 5, 8), _event("b", 7, 9)) is None


def test_score_uses_exact_same_accepted_pair_rows() -> None:
    endpoints = [
        _event("a", 5, 6),
        {"anonymous_cell_key": "b", "status": "right_censored", "C": 10},
        {"anonymous_cell_key": "c", "status": "right_censored", "C": 4},
    ]
    pairs = [
        {
            "accepted_primary_margin_0p10": True,
            "first_cell": "a",
            "second_cell": "b",
            "primary_logistic_probability_first_later": 0.1,
            "random_forest_probability_first_later": 0.2,
            "direct_pos5_probability_first_later": 0.3,
        },
        {
            "accepted_primary_margin_0p10": True,
            "first_cell": "b",
            "second_cell": "c",
            "primary_logistic_probability_first_later": 0.8,
            "random_forest_probability_first_later": 0.7,
            "direct_pos5_probability_first_later": 0.6,
        },
        {
            "accepted_primary_margin_0p10": False,
            "first_cell": "a",
            "second_cell": "c",
            "primary_logistic_probability_first_later": 0.9,
            "random_forest_probability_first_later": 0.9,
            "direct_pos5_probability_first_later": 0.9,
        },
    ]
    scored, summary = score_committed_pairs(pairs, endpoints)
    assert len(scored) == 2
    assert summary["accepted_pair_count"] == 2
    assert summary["identifiable_pair_count"] == 1
    assert summary["metrics"]["primary"]["n"] == 1
