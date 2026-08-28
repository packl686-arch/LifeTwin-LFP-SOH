from __future__ import annotations

import json
from pathlib import Path

import pytest

from lifetwin.experiments import a59r2_trajectory_source_within_efficacy as a59r2


def _prefix(cell: str, source: str = "SRC", length: int = 100) -> dict:
    return {
        "anonymous_cell_key": cell,
        "source_family_id": source,
        "reference_capacity_Ah": 1.0,
        "prefix_observations": [
            {"coordinate": position, "capacity_Ah": 1.0 - 0.001 * position}
            for position in range(1, length + 1)
        ],
    }


def _endpoint(cell: str, source: str = "SRC", at_risk: bool = True) -> dict:
    return {
        "anonymous_cell_key": cell,
        "source_family_id": source,
        "endpoint_variant_id": "primary_80",
        "at_risk": at_risk,
        "event_observed": at_risk,
        "entry_remaining_coordinate": 0.0,
        "left_bound_coordinate": 120.0 if at_risk else None,
        "right_bound_coordinate": 121.0 if at_risk else None,
        "right_censor_bound": None if at_risk else 120.0,
    }


def _write(path: Path, records: list[dict]) -> None:
    path.write_text("\n".join(json.dumps(record) for record in records), encoding="utf-8")


def test_incomplete_prefix_is_explicit_outcome_free_exclusion(tmp_path: Path) -> None:
    prefix_path = tmp_path / "prefix.jsonl"
    endpoint_path = tmp_path / "endpoint.jsonl"
    _write(prefix_path, [_prefix("complete"), _prefix("short", length=4)])
    _write(endpoint_path, [_endpoint("complete"), _endpoint("short", at_risk=False)])
    rows, qc = a59r2.load_rows(prefix_path, endpoint_path, "SRC")
    assert [row.cell for row in rows] == ["complete"]
    assert qc["prefix_count_total"] == 2
    assert qc["prefix_count_complete"] == 1
    assert qc["prefix_incomplete_exclusion_count"] == 1
    assert qc["prefix_incomplete_exclusions"][0]["observed_prefix_length"] == 4


def test_incomplete_prefix_does_not_mask_identity_mismatch(tmp_path: Path) -> None:
    prefix_path = tmp_path / "prefix.jsonl"
    endpoint_path = tmp_path / "endpoint.jsonl"
    _write(prefix_path, [_prefix("complete"), _prefix("short", length=4)])
    _write(endpoint_path, [_endpoint("complete"), _endpoint("other", at_risk=False)])
    with pytest.raises(a59r2.A59ContractError):
        a59r2.load_rows(prefix_path, endpoint_path, "SRC")
