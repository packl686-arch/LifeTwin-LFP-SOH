"""A47R10 loader contract tests; no scientific execution is authorized here."""

from __future__ import annotations

import json

from lifetwin.experiments.a47r10_source_within_censor_aware_runner import _load_rows_reference_aware


def test_nonrisk_prefix_without_reference_is_not_a_loader_failure(tmp_path) -> None:
    prefix = tmp_path / "prefix.jsonl"
    endpoint = tmp_path / "endpoint.jsonl"
    prefix.write_text(
        json.dumps({"anonymous_cell_key": "risk", "prefix_observations": [{"capacity_Ah": 1.0}] * 10, "reference_capacity_Ah": 1.1})
        + "\n"
        + json.dumps({"anonymous_cell_key": "nonrisk", "prefix_observations": [{"capacity_Ah": 1.0}] * 10})
        + "\n",
        encoding="utf-8",
    )
    endpoint.write_text(
        json.dumps({"endpoint_variant_id": "primary_80", "anonymous_cell_key": "risk", "at_risk": True, "event_observed": True, "entry_remaining_coordinate": 1.0, "left_bound_coordinate": 101.0, "right_bound_coordinate": 102.0})
        + "\n"
        + json.dumps({"endpoint_variant_id": "primary_80", "anonymous_cell_key": "nonrisk", "at_risk": False})
        + "\n",
        encoding="utf-8",
    )
    rows, exclusions = _load_rows_reference_aware(prefix, endpoint, "SYNTHETIC")
    assert [row.cell for row in rows] == ["risk"]
    assert exclusions["prefix_reference_missing_nonrisk_candidate"] == 1


def test_at_risk_prefix_without_reference_fails_closed(tmp_path) -> None:
    prefix = tmp_path / "prefix.jsonl"
    endpoint = tmp_path / "endpoint.jsonl"
    prefix.write_text(json.dumps({"anonymous_cell_key": "risk", "prefix_observations": [{"capacity_Ah": 1.0}] * 10}) + "\n", encoding="utf-8")
    endpoint.write_text(json.dumps({"endpoint_variant_id": "primary_80", "anonymous_cell_key": "risk", "at_risk": True, "event_observed": True, "entry_remaining_coordinate": 1.0, "left_bound_coordinate": 101.0, "right_bound_coordinate": 102.0}) + "\n", encoding="utf-8")
    try:
        _load_rows_reference_aware(prefix, endpoint, "SYNTHETIC")
    except ValueError as exc:
        assert "feature contract" in str(exc)
    else:
        raise AssertionError("at-risk missing reference must fail closed")
