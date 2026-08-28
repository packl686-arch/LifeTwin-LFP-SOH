from __future__ import annotations

import json

import pytest

from lifetwin.experiments.a47r6_source_within_aft_runner import (
    A47R6ContractError,
    _load_partial_rows_strict,
)


def _prefix(cell: str = "c1") -> dict[str, object]:
    return {
        "anonymous_cell_key": cell,
        "reference_capacity_Ah": 1.0,
        "prefix_observations": [
            {"position": index, "capacity_Ah": 1.0 - index * 0.001}
            for index in range(1, 11)
        ],
    }


def _endpoint(cell: str = "c1") -> dict[str, object]:
    return {
        "anonymous_cell_key": cell,
        "endpoint_variant_id": "primary_80",
        "at_risk": True,
        "entry_remaining_coordinate": 1.0,
        "event_observed": True,
        "left_bound_coordinate": 101.0,
        "right_bound_coordinate": 102.0,
    }


def _write(path, rows):
    path.write_text("\n".join(json.dumps(row) for row in rows) + "\n", encoding="utf-8")


def test_strict_loader_retains_partial_features_and_counts_exclusions(tmp_path):
    prefix, endpoint = tmp_path / "prefix.jsonl", tmp_path / "endpoint.jsonl"
    row = _prefix()
    row["prefix_observations"][9]["capacity_Ah"] = None
    _write(prefix, [row])
    _write(
        endpoint, [_endpoint(), {**_endpoint(), "endpoint_variant_id": "persistence"}]
    )
    rows, excluded = _load_partial_rows_strict(prefix, endpoint, "MATR")
    assert len(rows) == 1
    assert excluded["retained_partial_feature_rows"] == 1
    assert excluded["non_primary_variant"] == 1


def test_duplicate_prefix_key_fails_closed(tmp_path):
    prefix, endpoint = tmp_path / "prefix.jsonl", tmp_path / "endpoint.jsonl"
    _write(prefix, [_prefix(), _prefix()])
    _write(endpoint, [_endpoint()])
    with pytest.raises(A47R6ContractError, match="duplicate prefix"):
        _load_partial_rows_strict(prefix, endpoint, "MATR")


def test_bad_endpoint_bounds_fail_closed(tmp_path):
    prefix, endpoint = tmp_path / "prefix.jsonl", tmp_path / "endpoint.jsonl"
    _write(prefix, [_prefix()])
    bad = _endpoint()
    bad["right_bound_coordinate"] = 99.0
    _write(endpoint, [bad])
    with pytest.raises(A47R6ContractError, match="ordering"):
        _load_partial_rows_strict(prefix, endpoint, "MATR")
