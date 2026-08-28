from __future__ import annotations

from dataclasses import replace

import numpy as np
import pytest

from lifetwin.experiments import a61_interval_pairwise_lodo as a61
from lifetwin.experiments.a59_trajectory_source_within_efficacy import Row


def _event(source: str, cell: str, time: float, signal: float) -> Row:
    early = (signal, signal - 0.01, signal / 100.0, signal - 0.005, 10.0)
    trajectory = (
        signal,
        signal + 0.01,
        signal + 0.02,
        signal / 100.0,
        signal / 200.0,
    )
    return Row(source, cell, early, trajectory, 0.0, time, time + 0.25, None, True)


def _censor(source: str, cell: str, time: float, signal: float) -> Row:
    row = _event(source, cell, time, signal)
    return replace(row, left=None, right=None, censor=time, event=False)


def _source_rows(source: str, *, shift: float = 0.0) -> list[Row]:
    return [
        _event(source, f"{source}-cell-{index:02d}", float(index * 2), shift + index / 10.0)
        for index in range(1, 10)
    ]


def test_interval_and_censor_pair_identification_is_strict() -> None:
    early = _event("S", "early", 1.0, 0.1)
    late = _event("S", "late", 3.0, 0.9)
    overlapping = replace(late, left=1.1, right=2.0)
    censored = _censor("S", "censored", 5.0, 1.1)

    assert a61._earlier_relation(early, late) == "nonoverlapping_event_intervals"
    assert a61._earlier_relation(early, overlapping) is None
    assert a61._earlier_relation(early, censored) == "event_before_other_censor_bound"
    assert a61._earlier_relation(censored, early) is None
    assert a61._earlier_relation(censored, _censor("S", "c2", 7.0, 1.2)) is None


def test_pair_orientation_is_deterministic_and_contains_both_labels() -> None:
    rows = _source_rows("S")
    pairs = a61.comparable_pairs(rows)

    assert len(pairs) == 36
    assert {pair.label_first_later for pair in pairs} == {0, 1}
    assert pairs == a61.comparable_pairs(rows)


def test_direct_position100_scaler_never_uses_held_out_prefix_distribution() -> None:
    rows_by_source = {
        "A": _source_rows("A", shift=0.0),
        "B": _source_rows("B", shift=1.0),
        "C": _source_rows("C", shift=10.0),
    }
    pairs_by_source = {
        source: a61.comparable_pairs(sorted(rows, key=lambda row: row.cell))
        for source, rows in rows_by_source.items()
    }
    first, _ = a61._evaluate_pos100(
        ["A", "B"], "C", rows_by_source, pairs_by_source
    )
    rows_by_source["C"] = [
        replace(
            row,
            trajectory_features=tuple(value * 1000.0 for value in row.trajectory_features),
        )
        for row in rows_by_source["C"]
    ]
    second, _ = a61._evaluate_pos100(
        ["A", "B"], "C", rows_by_source, pairs_by_source
    )

    assert first["training_family_scaler"] == second["training_family_scaler"]


def test_run_lodo_is_source_family_held_out_and_finite() -> None:
    rows = {
        "A": _source_rows("A", shift=0.0),
        "B": _source_rows("B", shift=0.3),
        "C": _source_rows("C", shift=0.6),
    }
    result = a61.run_lodo(rows, {source: {"fixture": True} for source in rows})

    assert {fold["held_out_source"] for fold in result["folds"]} == set(rows)
    assert all(
        fold["held_out_source"] not in fold["training_sources"] for fold in result["folds"]
    )
    assert all(count >= 25 for count in result["pair_count_by_source"].values())
    for metrics in result["family_macro_metrics"].values():
        assert all(np.isfinite(value) for value in metrics.values())
    assert result["scientific_evidence_increment"] == 0


def test_contract_rejects_source_mismatch_and_too_few_pairs() -> None:
    rows = {
        "A": _source_rows("A"),
        "B": _source_rows("B"),
        "C": _source_rows("C"),
    }
    rows["C"][0] = replace(rows["C"][0], source="WRONG")
    with pytest.raises(a61.A61ContractError, match="source identity"):
        a61.run_lodo(rows, {source: {} for source in rows})

    too_small = {source: _source_rows(source)[:5] for source in ("A", "B", "C")}
    with pytest.raises(a61.A61ContractError, match="fewer than 25"):
        a61.run_lodo(too_small, {source: {} for source in too_small})
