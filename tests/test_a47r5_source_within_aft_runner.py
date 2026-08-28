from __future__ import annotations

import json
from pathlib import Path

import pytest

from lifetwin.experiments.a47r5_source_within_aft_runner import (
    A47R5ContractError,
    _derive_partial_features,
    _load_partial_rows,
    _row_pooled_nll,
    run,
)


def _record(values: list[object]) -> dict[str, object]:
    return {"anonymous_cell_key": "cell", "reference_capacity_Ah": 1.0, "prefix_observations": [{"capacity_Ah": value, "coordinate": index} for index, value in enumerate(values, start=1)]}


def test_partial_features_are_retained_before_imputation() -> None:
    third_missing = _derive_partial_features(_record([1.0, 1.0, None, 1.0, 1.0, 1.0, 1.0, 1.0, 1.0, 1.0]))
    assert third_missing[0] == 1.0 and third_missing[1] == 0.0 and third_missing[4] == 9.0
    tenth_missing = _derive_partial_features(_record([1.0, 1.0, 1.0, 1.0, 1.0, 1.0, 1.0, 1.0, 1.0, None]))
    assert tenth_missing[0] is None and tenth_missing[1] is None and tenth_missing[4] == 9.0
    one_valid = _derive_partial_features(_record([1.0, None, None, None, None, None, None, None, None, None]))
    assert one_valid[:4] == (None, None, None, 1.0) and one_valid[4] == 1.0


def test_loader_keeps_partial_cell_and_reports_qc(tmp_path: Path) -> None:
    prefix = tmp_path / "prefix.jsonl"
    endpoint = tmp_path / "endpoint.jsonl"
    prefix.write_text(json.dumps(_record([1.0, 1.0, None, 1.0, 1.0, 1.0, 1.0, 1.0, 1.0, None]) | {"anonymous_cell_key": "cell-a"}) + "\n", encoding="utf-8")
    endpoint.write_text(json.dumps({"anonymous_cell_key": "cell-a", "endpoint_variant_id": "primary_80", "at_risk": True, "entry_remaining_coordinate": 0, "event_observed": False, "right_censor_bound": 110}) + "\n", encoding="utf-8")
    rows, qc = _load_partial_rows(prefix, endpoint, "source")
    assert len(rows) == 1
    assert any(value is None for value in rows[0].x)
    assert qc["retained_partial_feature_rows"] == 1


def test_inner_score_is_row_pooled_not_fold_macro() -> None:
    assert _row_pooled_nll(-2.0, 2) == 1.0
    assert _row_pooled_nll(-14.0, 10) == 1.4
    assert _row_pooled_nll(-16.0, 12) == 16.0 / 12.0


def test_candidate_run_fails_closed_before_receipt_or_input_access(tmp_path: Path) -> None:
    with pytest.raises(A47R5ContractError, match="cannot be executed"):
        run(tmp_path / "candidate-output")
    assert not (tmp_path / "candidate-output").exists()
