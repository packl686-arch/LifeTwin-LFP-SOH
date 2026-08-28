"""A47R11 strict endpoint and identity contract tests."""

from __future__ import annotations

import json

import pytest

from lifetwin.experiments.a47r11_source_within_censor_aware_runner import A47R11ContractError, _load_rows_strict


def _write_pair(tmp_path, *, at_risk=True, event=True, endpoint_source=None, include_extra_prefix=False):
    prefix = tmp_path / "prefix.jsonl"
    endpoint = tmp_path / "endpoint.jsonl"
    prefix_row = {"anonymous_cell_key": "cell", "source_family_id": "SYNTHETIC", "reference_capacity_Ah": 1.1, "prefix_observations": [{"capacity_Ah": 1.0}] * 10}
    prefix_rows = [prefix_row]
    if include_extra_prefix:
        prefix_rows.append({**prefix_row, "anonymous_cell_key": "orphan"})
    prefix.write_text("\n".join(json.dumps(row) for row in prefix_rows) + "\n", encoding="utf-8")
    endpoint.write_text(json.dumps({"endpoint_variant_id": "primary_80", "anonymous_cell_key": "cell", "source_family_id": endpoint_source or "SYNTHETIC", "at_risk": at_risk, "event_observed": event, "entry_remaining_coordinate": 1.0, "left_bound_coordinate": 101.0, "right_bound_coordinate": 102.0}) + "\n", encoding="utf-8")
    return prefix, endpoint


def test_strict_loader_rejects_non_boolean_endpoint_flags(tmp_path) -> None:
    prefix, endpoint = _write_pair(tmp_path)
    text = endpoint.read_text(encoding="utf-8").replace('"at_risk": true', '"at_risk": "true"')
    endpoint.write_text(text, encoding="utf-8")
    with pytest.raises(A47R11ContractError, match="JSON booleans"):
        _load_rows_strict(prefix, endpoint, "SYNTHETIC")


def test_strict_loader_rejects_orphan_prefix_and_source_mismatch(tmp_path) -> None:
    prefix, endpoint = _write_pair(tmp_path, endpoint_source="OTHER", include_extra_prefix=True)
    with pytest.raises(A47R11ContractError, match="source_family_id mismatch"):
        _load_rows_strict(prefix, endpoint, "SYNTHETIC")

