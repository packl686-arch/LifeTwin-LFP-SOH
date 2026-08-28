from __future__ import annotations

import json
from pathlib import Path

import pytest

from lifetwin.experiments.a46_source_within_family_interval_diagnostic import (
    A46DiagnosticError,
    _folds,
    _load_rows,
    run,
)


ROOT = Path(__file__).resolve().parents[1]


def test_a46_development_sources_have_expected_flow() -> None:
    specs = {
        "MATR_A123_FASTCHARGE": ("matr35r1a2", 134, 83, 51),
        "UCONN_ISU_ILCC_AGING": ("isu35r1a2r1", 189, 174, 15),
        "MICHIGAN_BATTERY_LAB_NMC": ("m35r1a1", 40, 40, 0),
    }
    for source, (directory, at_risk, events, censored) in specs.items():
        rows, qc = _load_rows(
            ROOT / "research/early_cycle_shift/q1_v2_outputs" / directory / "prefix_inputs_development_only.jsonl",
            ROOT / "research/early_cycle_shift/q1_v2_outputs" / directory / "cell_interval_endpoints_development_only.jsonl",
            source,
        )
        assert len(rows) == at_risk
        assert sum(row.event for row in rows) == events
        assert len(rows) - sum(row.event for row in rows) == censored
        assert qc["endpoint_invalid"] == 0


def test_a46_folds_are_input_order_invariant() -> None:
    rows, _ = _load_rows(
        ROOT / "research/early_cycle_shift/q1_v2_outputs/matr35r1a2/prefix_inputs_development_only.jsonl",
        ROOT / "research/early_cycle_shift/q1_v2_outputs/matr35r1a2/cell_interval_endpoints_development_only.jsonl",
        "MATR_A123_FASTCHARGE",
    )
    original = _folds(rows)
    shuffled = list(reversed(rows))
    reversed_folds = _folds(shuffled)
    def assignment(folds, materialized):
        return {
            materialized[index].cell: fold
            for fold, (_, test, _) in enumerate(folds)
            for index in test
        }
    assert assignment(original, rows) == assignment(reversed_folds, shuffled)


def test_a46_never_overwrites_nonempty_output(tmp_path: Path) -> None:
    (tmp_path / "sentinel").write_text("keep", encoding="utf-8")
    with pytest.raises(A46DiagnosticError):
        run(tmp_path)


def test_a46_result_boundary_is_not_current_state() -> None:
    index = json.loads(
        (ROOT / "research/early_cycle_shift/reproducibility/A46_SOURCE_WITHIN_FAMILY_INTERVAL_DIAGNOSTIC_RESULT_INDEX_20260826.json").read_text(encoding="utf-8")
    )
    assert index["current_state_transition"] == "none; A44R2 remains current"
    assert index["source_gate_increment"] == 0
    assert index["model_ready_increment"] == 0
    assert index["holdout_accessed"] is False
