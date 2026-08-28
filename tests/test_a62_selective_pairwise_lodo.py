from __future__ import annotations

from dataclasses import replace

import numpy as np

from lifetwin.experiments import a62_selective_pairwise_lodo as a62
from lifetwin.experiments.a59_trajectory_source_within_efficacy import Row


def _event(source: str, index: int, shift: float) -> Row:
    signal = shift + index / 10.0
    early = (signal, signal - 0.01, signal / 100.0, signal - 0.005, 10.0)
    trajectory = (
        signal,
        signal + 0.01,
        signal + 0.02,
        signal / 100.0,
        signal / 200.0,
    )
    return Row(
        source,
        f"{source}-cell-{index:02d}",
        early,
        trajectory,
        0.0,
        float(index * 2),
        float(index * 2) + 0.25,
        None,
        True,
    )


def _rows(source: str, shift: float) -> list[Row]:
    return [_event(source, index, shift) for index in range(1, 10)]


def test_mask_metrics_reports_no_predictions_without_fabricating_score() -> None:
    result = a62._mask_metrics(
        np.asarray([0, 1]), np.asarray([0.25, 0.75]), np.asarray([False, False])
    )

    assert result == {
        "status": "no_predictions",
        "accepted_pair_count": 0,
        "coverage": 0.0,
        "pair_accuracy": None,
        "pair_auc": None,
        "pair_log_loss": None,
        "selective_risk": None,
    }


def test_lodo_experts_never_include_the_held_out_source() -> None:
    rows = {"A": _rows("A", 0.0), "B": _rows("B", 0.2), "C": _rows("C", 0.4)}
    result = a62.run_selective_lodo(rows, {source: {} for source in rows})

    for fold in result["folds"]:
        assert fold["held_out_source"] not in fold["training_sources"]
        assert {expert["source_family_id"] for expert in fold["experts"]} == set(
            fold["training_sources"]
        )
        assert fold["primary_margin"] == 0.10
        assert set(fold["risk_coverage_by_minimum_margin"]) == {
            "0.00",
            "0.05",
            "0.10",
            "0.20",
            "0.30",
            "0.40",
        }


def test_target_feature_change_does_not_change_expert_parameters() -> None:
    rows = {"A": _rows("A", 0.0), "B": _rows("B", 0.2), "C": _rows("C", 0.4)}
    first = a62.run_selective_lodo(rows, {source: {} for source in rows})
    c_rows = [
        replace(
            row,
            early_features=tuple(value * 100.0 for value in row.early_features),
        )
        for row in rows["C"]
    ]
    second_rows = {**rows, "C": c_rows}
    second = a62.run_selective_lodo(
        second_rows, {source: {} for source in second_rows}
    )

    first_c = next(fold for fold in first["folds"] if fold["held_out_source"] == "C")
    second_c = next(
        fold for fold in second["folds"] if fold["held_out_source"] == "C"
    )
    def training_parameters(experts: list[dict[str, object]]) -> list[dict[str, object]]:
        return [
            {key: value for key, value in expert.items() if key != "target_probability_clipped_count"}
            for expert in experts
        ]

    assert training_parameters(first_c["experts"]) == training_parameters(
        second_c["experts"]
    )
