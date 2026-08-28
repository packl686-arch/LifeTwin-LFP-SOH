from __future__ import annotations

import json
from pathlib import Path

import pytest

from lifetwin.experiments import a74_attribution_ablation as a74


def _row(label: int, primary: float, direct: float, forest: float, suffix: str) -> dict:
    return {
        "source_family_id": "SOURCE",
        "first_cell": f"first-{suffix}",
        "second_cell": f"second-{suffix}",
        "label_first_later": label,
        "primary_probability": primary,
        "pooled_logistic_probability": primary,
        "direct_pos5_probability": direct,
        "random_forest_probability": forest,
        "primary_margin": abs(primary - 0.5),
    }


def test_primary_and_pooled_use_identical_same_pairs_and_metrics() -> None:
    rows = [
        _row(1, 0.8, 0.7, 0.6, "a"),
        _row(0, 0.2, 0.9, 0.4, "b"),
        _row(1, 0.7, 0.1, 0.8, "c"),
        _row(0, 0.3, 0.2, 0.6, "d"),
    ]
    bundle = a74._metric_bundle(rows)
    assert bundle["same_pair_identity_count"] == 4
    assert bundle["models"]["primary"] == bundle["models"]["pooled_logistic"]
    comparison = bundle["primary_paired_comparisons"]["pooled_logistic"]
    assert comparison["primary_minus_comparator_accuracy"] == 0.0
    assert comparison["primary_minus_comparator_auc"] == 0.0


def test_margin_grid_never_changes_comparator_pair_count() -> None:
    rows = [
        _row(1, 0.51, 0.8, 0.2, "a"),
        _row(0, 0.44, 0.2, 0.7, "b"),
        _row(1, 0.72, 0.6, 0.8, "c"),
        _row(0, 0.09, 0.4, 0.1, "d"),
    ]
    records = a74._margin_rows(rows, [0.0, 0.05, 0.1, 0.4], dataset="x", source="SOURCE")
    assert [record["accepted_pair_count"] for record in records] == [4, 3, 2, 1]
    for record in records:
        counts = {item["pair_count"] for item in record["models"].values()}
        assert counts == {record["accepted_pair_count"]}
        assert all(
            item["same_pair_count"] == record["accepted_pair_count"]
            for item in record["primary_paired_comparisons"].values()
        )


@pytest.mark.parametrize(
    ("margin", "expected"),
    [
        (0.0, "[0.00,0.05)"),
        (0.049, "[0.00,0.05)"),
        (0.05, "[0.05,0.10)"),
        (0.1, "[0.10,0.20)"),
        (0.2, "[0.20,0.30)"),
        (0.3, "[0.30,0.50]"),
        (0.5, "[0.30,0.50]"),
    ],
)
def test_confidence_bins_are_frozen_at_boundaries(margin: float, expected: str) -> None:
    assert a74._confidence_bin(margin) == expected


def test_interval_pair_label_and_truth_gap() -> None:
    early = {"status": "interval_event", "L": 4, "R": 5}
    later = {"status": "interval_event", "L": 8, "R": 9}
    overlapping = {"status": "interval_event", "L": 4, "R": 8}
    assert a74._pair_label(early, later) == (0, 3)
    assert a74._pair_label(later, early) == (1, 3)
    assert a74._pair_label(early, overlapping) == (None, None)


def test_one_class_stratum_reports_null_auc_with_reason() -> None:
    rows = [_row(1, 0.8, 0.7, 0.6, "a"), _row(1, 0.9, 0.6, 0.8, "b")]
    metrics = a74._metrics(rows, "primary_probability")
    assert metrics["accuracy"] == 1.0
    assert metrics["auc"] is None
    assert metrics["auc_reason"] == "one_class_stratum"


def test_duplicate_pair_identity_fails_closed() -> None:
    row = _row(1, 0.8, 0.7, 0.6, "a")
    with pytest.raises(a74.A74ContractError, match="duplicate pair"):
        a74._metric_bundle([row, dict(row)])


def test_protocol_locks_all_margins_and_no_tongji_reopening() -> None:
    root = Path(__file__).resolve().parents[1]
    path = root / (
        "research/early_cycle_shift/q1_protocol_v2/"
        "PROTOCOL_V2_1_AMENDMENT_A74_ATTRIBUTION_ABLATION_20260828.json"
    )
    protocol = json.loads(path.read_text(encoding="utf-8"))
    assert protocol["margin_sensitivity"]["margins"] == [
        0.0,
        0.05,
        0.1,
        0.15,
        0.2,
        0.25,
        0.3,
        0.4,
    ]
    assert protocol["disclosure"]["A66_margin_0p10_was_post_result_development_selection"]
    assert not protocol["disclosure"]["tongji_reopening_authorized"]
    assert protocol["manuscript_sync"]["required"]


def test_non_numeric_or_nonfinite_probability_fails_closed() -> None:
    with pytest.raises(a74.A74ContractError):
        a74._probability("0.8", name="bad")
    with pytest.raises(a74.A74ContractError):
        a74._probability(float("inf"), name="bad")

