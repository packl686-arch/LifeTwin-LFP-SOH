from __future__ import annotations

import json
from pathlib import Path

import pytest

from lifetwin.experiments.a66_pooled_confidence_selector import (
    A66ContractError,
    EXPECTED_SOURCES,
    evaluate_fixed_selector,
    load_pair_rows,
)


def _row(source: str, index: int, *, target_rejected: bool = False) -> dict:
    label = index % 2
    pooled = (
        0.51
        if target_rejected or index >= 30
        else (0.85 if label else 0.15)
    )
    return {
        "held_out_source": source,
        "first_cell": f"{source}-a-{index}",
        "second_cell": f"{source}-b-{index}",
        "label_first_later": label,
        "relation": "synthetic_nonoverlap",
        "pooled_logistic_probability": pooled,
        "random_forest_probability": 0.60,
        "direct_pos5_probability": 0.55,
    }


def test_fixed_selector_issues_three_and_rejects_low_confidence_family() -> None:
    sources = sorted(EXPECTED_SOURCES)
    rows = [
        _row(source, index, target_rejected=(source == sources[-1]))
        for source in sources
        for index in range(40)
    ]
    result = evaluate_fixed_selector(rows)
    assert result["advance_gate"]["passed"] is True
    assert len(result["issued_source_families"]) == 3
    assert result["rejected_source_families"] == [sources[-1]]
    assert all(
        fold["coverage"] == 0.75
        for fold in result["folds"]
        if fold["family_decision"] == "issue_selected_pairs"
    )


def test_strict_loader_rejects_nan_and_duplicate_pairs(tmp_path: Path) -> None:
    malformed = tmp_path / "nan.jsonl"
    malformed.write_text('{"held_out_source":"FARASIS_COMMERCIAL_NMC","x":NaN}\n')
    with pytest.raises(A66ContractError, match="non-standard/non-finite"):
        load_pair_rows(malformed)

    source = sorted(EXPECTED_SOURCES)[0]
    record = {
        "held_out_source": source,
        "first_cell": "a",
        "second_cell": "b",
        "label_first_later": 1,
        "relation": "test",
        "pooled_logistic_probability_first_later": 0.8,
        "random_forest_probability_first_later": 0.7,
        "direct_pos5_probability_first_later": 0.6,
    }
    duplicate = tmp_path / "duplicate.jsonl"
    duplicate.write_text(json.dumps(record) + "\n" + json.dumps(record) + "\n")
    with pytest.raises(A66ContractError, match="duplicate pair"):
        load_pair_rows(duplicate)


@pytest.mark.parametrize("value", [None, True, "false", -1, 2])
def test_invalid_labels_fail_closed(value: object, tmp_path: Path) -> None:
    rows = []
    for source in EXPECTED_SOURCES:
        record = {
            "held_out_source": source,
            "first_cell": f"{source}-a",
            "second_cell": f"{source}-b",
            "label_first_later": value,
            "relation": "test",
            "pooled_logistic_probability_first_later": 0.8,
            "random_forest_probability_first_later": 0.7,
            "direct_pos5_probability_first_later": 0.6,
        }
        rows.append(record)
    path = tmp_path / "labels.jsonl"
    path.write_text("".join(json.dumps(row) + "\n" for row in rows))
    with pytest.raises(A66ContractError, match="integer 0 or 1"):
        load_pair_rows(path)


def test_real_a65_pair_payload_is_strict_finite_and_matches_frozen_direction() -> None:
    path = Path(
        "research/early_cycle_shift/q1_v2_outputs/"
        "a65_four_source_pairwise_ood_lodo_a1/pair_predictions.jsonl"
    )
    if not path.is_file():
        pytest.skip("A65 immutable payload is not present")
    rows = load_pair_rows(path)
    result = evaluate_fixed_selector(rows)
    assert result["advance_gate"]["passed"] is True
    assert result["issued_source_families"] == [
        "FARASIS_COMMERCIAL_NMC",
        "MATR_A123_FASTCHARGE",
        "UCONN_ISU_ILCC_AGING",
    ]
    assert result["rejected_source_families"] == ["MICHIGAN_BATTERY_LAB_NMC"]
