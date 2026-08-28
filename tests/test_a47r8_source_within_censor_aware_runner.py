from __future__ import annotations

import json

import pytest

from lifetwin.experiments.a47r8_source_within_censor_aware_runner import (
    A47R8ContractError,
    _load_rows_short_prefix_exclusion,
)


def _prefix(cell: str, count: int) -> dict[str, object]:
    return {
        "anonymous_cell_key": cell,
        "source_family_id": "S",
        "reference_capacity_Ah": 1.0,
        "prefix_observations": [{"capacity_Ah": 1.0, "coordinate": i + 1} for i in range(count)],
    }


def _endpoint(cell: str, at_risk: bool = True) -> dict[str, object]:
    return {
        "anonymous_cell_key": cell,
        "endpoint_variant_id": "primary_80",
        "at_risk": at_risk,
        "event_observed": True,
        "entry_remaining_coordinate": 0,
        "left_bound_coordinate": 150,
        "right_bound_coordinate": 151,
    }


def test_short_nonrisk_prefix_is_counted_and_skipped(tmp_path) -> None:
    prefix = tmp_path / "prefix.jsonl"
    endpoint = tmp_path / "endpoint.jsonl"
    prefix.write_text("\n".join(json.dumps(_prefix(cell, count)) for cell, count in [("short", 1), ("full", 10)]), encoding="utf-8")
    endpoint.write_text(json.dumps(_endpoint("full")), encoding="utf-8")
    rows, exclusions = _load_rows_short_prefix_exclusion(prefix, endpoint, "S")
    assert len(rows) == 1
    assert exclusions["prefix_short_nonrisk_candidate"] == 1


def test_at_risk_endpoint_cannot_use_short_prefix(tmp_path) -> None:
    prefix = tmp_path / "prefix.jsonl"
    endpoint = tmp_path / "endpoint.jsonl"
    prefix.write_text(json.dumps(_prefix("short", 1)), encoding="utf-8")
    endpoint.write_text(json.dumps(_endpoint("short")), encoding="utf-8")
    with pytest.raises(A47R8ContractError, match="complete ten-position"):
        _load_rows_short_prefix_exclusion(prefix, endpoint, "S")
