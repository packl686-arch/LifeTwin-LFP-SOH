from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pytest

from lifetwin.experiments import a61_interval_pairwise_lodo as a61
from lifetwin.experiments.a59_trajectory_source_within_efficacy import Row
from lifetwin.experiments.a65_four_source_pairwise_ood_lodo import (
    A65ContractError,
    COMMON_FEATURE_NAMES,
    _select_primary_candidate,
    common_first5_features,
    load_p100_common_rows,
    run_four_source_lodo,
)


def test_common_first5_features_are_unit_invariant_and_exact() -> None:
    first = common_first5_features([1.10, 1.08, 1.05, 1.03, 1.00])
    scaled = common_first5_features([1100.0, 1080.0, 1050.0, 1030.0, 1000.0])
    assert len(first) == len(COMMON_FEATURE_NAMES) == 9
    assert first == pytest.approx(scaled)
    assert first[-1] == 5.0


@pytest.mark.parametrize(
    "values",
    [[], [1.0] * 4, [1.0] * 6, [1.0, 1.0, 0.0, 1.0, 1.0], [1.0, np.nan, 1.0, 1.0, 1.0]],
)
def test_common_first5_features_fail_closed(values: list[float]) -> None:
    with pytest.raises(A65ContractError):
        common_first5_features(values)


def _prefix_record(source: str, cell: str, *, multiplier: float = 1.0) -> dict:
    observations = [
        {"coordinate": position, "capacity_Ah": multiplier * (1.2 - position * 0.001)}
        for position in range(1, 101)
    ]
    return {
        "source_family_id": source,
        "anonymous_cell_key": cell,
        "reference_capacity_Ah": 1.2 * multiplier,
        "prefix_observations": observations,
    }


def _endpoint_record(source: str, cell: str) -> dict:
    return {
        "source_family_id": source,
        "anonymous_cell_key": cell,
        "endpoint_variant_id": "primary_80",
        "at_risk": True,
        "event_observed": True,
        "entry_remaining_coordinate": 0,
        "left_bound_coordinate": 110,
        "right_bound_coordinate": 111,
    }


def _write_jsonl(path: Path, rows: list[dict]) -> None:
    path.write_text("".join(json.dumps(row) + "\n" for row in rows), encoding="utf-8")


def test_p100_loader_uses_only_first_five_and_is_scale_invariant(tmp_path: Path) -> None:
    source = "TEST_SOURCE"
    prefix_a = tmp_path / "prefix_a.jsonl"
    prefix_b = tmp_path / "prefix_b.jsonl"
    endpoint = tmp_path / "endpoint.jsonl"
    record_a = _prefix_record(source, "cell")
    record_b = _prefix_record(source, "cell", multiplier=1000.0)
    # A post-feature position may change without changing the first-five representation.
    record_b["prefix_observations"][99]["capacity_Ah"] = 10.0
    _write_jsonl(prefix_a, [record_a])
    _write_jsonl(prefix_b, [record_b])
    _write_jsonl(endpoint, [_endpoint_record(source, "cell")])
    rows_a, _ = load_p100_common_rows(prefix_a, endpoint, source)
    rows_b, _ = load_p100_common_rows(prefix_b, endpoint, source)
    assert rows_a[0].early_features == pytest.approx(rows_b[0].early_features)


def _synthetic_rows(source: str, *, reverse: bool = False) -> list[Row]:
    rows = []
    for index in range(12):
        signal = float(11 - index if reverse else index)
        normalized = np.asarray(
            [1.02, 1.01, 1.0, 0.99, 0.98], dtype=float
        ) + signal * 0.002
        vector = (
            *normalized.tolist(),
            float(normalized[4] - normalized[0]),
            float(np.polyfit(np.arange(1.0, 6.0), normalized, 1)[0]),
            float(np.percentile(normalized, 75) - np.percentile(normalized, 25)),
            5.0,
        )
        left = 2.0 * index + 1.0
        right = left + 1.0
        rows.append(Row(source, f"{source}-{index:02d}", vector, vector, 0.0, left, right, None, True))
    return rows


def test_candidate_selection_does_not_read_outer_family_outcomes() -> None:
    train_sources = ["A", "B", "C"]
    rows_by_source = {source: _synthetic_rows(source) for source in [*train_sources, "OUTER"]}
    pairs_by_source = {
        source: a61.comparable_pairs(rows) for source, rows in rows_by_source.items()
    }
    selected_a, audit_a = _select_primary_candidate(
        train_sources, rows_by_source, pairs_by_source
    )
    rows_by_source["OUTER"] = _synthetic_rows("OUTER", reverse=True)
    pairs_by_source["OUTER"] = a61.comparable_pairs(rows_by_source["OUTER"])
    selected_b, audit_b = _select_primary_candidate(
        train_sources, rows_by_source, pairs_by_source
    )
    assert selected_a == selected_b
    assert audit_a["selected_candidate_id"] == audit_b["selected_candidate_id"]


def test_four_source_lodo_runs_with_family_isolation_and_strong_baselines() -> None:
    rows = {source: _synthetic_rows(source) for source in ("A", "B", "C", "D")}
    result = run_four_source_lodo(rows, {source: {"synthetic": True} for source in rows})
    assert len(result["folds"]) == 4
    assert set(result["pair_count_by_source"]) == set(rows)
    assert all(count >= 25 for count in result["pair_count_by_source"].values())
    assert result["tongji"]["outcomes_used_in_A65"] is False
    for fold in result["folds"]:
        assert fold["held_out_source"] not in fold["training_sources"]
        assert len(fold["strong_baselines"]) == 3
        assert fold["inner_source_family_selection"]["candidate_count"] == 96
        assert fold["identifiable_pair_count"] == 66

