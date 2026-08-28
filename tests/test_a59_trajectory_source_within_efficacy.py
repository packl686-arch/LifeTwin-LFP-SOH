from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pytest

from lifetwin.experiments import a59_trajectory_source_within_efficacy as a59


def _prefix(cell: str = "cell-1", source: str = "SRC") -> dict:
    return {
        "anonymous_cell_key": cell,
        "source_family_id": source,
        "reference_capacity_Ah": 1.0,
        "prefix_observations": [
            {"coordinate": position, "capacity_Ah": 1.0 - 0.001 * position}
            for position in range(1, 101)
        ],
    }


def _endpoint(cell: str = "cell-1", source: str = "SRC") -> dict:
    return {
        "anonymous_cell_key": cell,
        "source_family_id": source,
        "endpoint_variant_id": "primary_80",
        "at_risk": True,
        "event_observed": True,
        "entry_remaining_coordinate": 5.0,
        "left_bound_coordinate": 103.0,
        "right_bound_coordinate": 106.0,
    }


def _write_pair(tmp_path: Path, prefix: dict | list[dict], endpoint: dict | list[dict]) -> tuple[Path, Path]:
    prefix_path = tmp_path / "prefix.jsonl"
    endpoint_path = tmp_path / "endpoint.jsonl"
    prefix_path.write_text("\n".join(json.dumps(item) for item in (prefix if isinstance(prefix, list) else [prefix])), encoding="utf-8")
    endpoint_path.write_text("\n".join(json.dumps(item) for item in (endpoint if isinstance(endpoint, list) else [endpoint])), encoding="utf-8")
    return prefix_path, endpoint_path


def test_load_rows_and_delayed_entry_uses_max_entry_left(tmp_path: Path) -> None:
    prefix_path, endpoint_path = _write_pair(tmp_path, _prefix(), _endpoint())
    rows, qc = a59.load_rows(prefix_path, endpoint_path, "SRC")
    assert len(rows) == 1
    assert rows[0].entry == 5.0
    assert rows[0].left == 5.0
    assert rows[0].right == 6.0
    assert qc["prefix_count"] == 1


def test_load_rows_rejects_non_boolean_endpoint_and_identity(tmp_path: Path) -> None:
    bad = _endpoint()
    bad["event_observed"] = "false"
    prefix_path, endpoint_path = _write_pair(tmp_path, _prefix(), bad)
    with pytest.raises(a59.A59ContractError):
        a59.load_rows(prefix_path, endpoint_path, "SRC")

    bad_prefix = _prefix()
    bad_prefix["source_family_id"] = "OTHER"
    prefix_path, endpoint_path = _write_pair(tmp_path, bad_prefix, _endpoint())
    with pytest.raises(a59.A59ContractError):
        a59.load_rows(prefix_path, endpoint_path, "SRC")


def test_fold_assignment_is_order_invariant() -> None:
    rows = []
    for index in range(10):
        rows.append(
            a59.Row(
                "SRC",
                f"cell-{index}",
                (0.9, 0.0, -0.001, 0.95, 10.0),
                (0.9, 0.8, 0.7, -0.002, 0.0),
                0.0,
                10.0,
                11.0,
                None,
                True,
            )
        )
    first = a59.nested_folds(rows)
    second = a59.nested_folds(list(reversed(rows)))
    def signature(folds: list[dict], ordered_rows: list[a59.Row]) -> list[tuple[int, tuple[str, ...], tuple[str, ...]]]:
        return [
            (
                fold["outer"],
                tuple(sorted(ordered_rows[index].cell for index in fold["train"])),
                tuple(sorted(ordered_rows[index].cell for index in fold["test"])),
            )
            for fold in folds
        ]
    assert signature(first, rows) == signature(second, list(reversed(rows)))


def test_prefix_suffix_values_are_not_exported_or_used(tmp_path: Path) -> None:
    record = _prefix()
    early, trajectory = a59._prefix_features(record, source="SRC")
    assert len(early) == len(a59.EARLY_FEATURE_NAMES) == 5
    assert len(trajectory) == len(a59.TRAJECTORY_FEATURE_NAMES) == 5
    record["future_suffix"] = [{"capacity_Ah": 999.0}]
    assert a59._prefix_features(record, source="SRC") == (early, trajectory)


def test_run_source_fixture_is_finite() -> None:
    rows = []
    for index in range(25):
        start = 0.97 - index * 0.002
        values = tuple(start - 0.001 * position for position in (10, 50, 100))
        rows.append(
            a59.Row(
                "SRC",
                f"cell-{index}",
                (values[0], values[0] - 1.0, -0.001, 0.95, 10.0),
                (values[0], values[1], values[2], -0.001, 0.0),
                0.0,
                20.0 + index,
                21.0 + index,
                None,
                True,
            )
        )
    result = a59.run_source(rows, {"prefix_count": len(rows), "primary_endpoint_count": len(rows)})
    assert result["n_interval_events"] == 25
    assert np.isfinite(result["trajectory"]["oof_nll"])
    assert len(result["oof_rows"]) == 75
    assert len(result["paired_oof"]) == 25
