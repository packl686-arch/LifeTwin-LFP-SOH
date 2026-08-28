from __future__ import annotations

from pathlib import Path

import pytest

from lifetwin.experiments.a47r4_source_within_aft_runner import (
    A47R4ContractError,
    _paired_oof_nll,
    _select_penalty,
    run,
)


def test_penalty_tie_tolerance_only_breaks_near_ties() -> None:
    assert _select_penalty({0.0: 1.0, 0.1: 1.0 + 1e-13, 1.0: 0.9}) == 1.0
    assert _select_penalty({0.0: 1.0, 0.1: 1.0 + 1e-13}) == 0.0
    assert _select_penalty({0.0: 1.0, 0.1: 1.0 + 1e-11}) == 0.0


def test_paired_oof_requires_one_finite_row_per_cell() -> None:
    rows = [
        {"source_family_id": "s", "anonymous_cell_key": "a", "model_log_probability": -1.0, "intercept_log_probability": -2.0},
        {"source_family_id": "s", "anonymous_cell_key": "b", "model_log_probability": -2.0, "intercept_log_probability": -2.5},
    ]
    assert _paired_oof_nll(rows) == (1.5, 2.25, -0.75)
    with pytest.raises(A47R4ContractError):
        _paired_oof_nll(rows + [dict(rows[0])])
    bad = dict(rows[0], model_log_probability=float("nan"))
    with pytest.raises(A47R4ContractError):
        _paired_oof_nll([bad, rows[1]])


def test_candidate_run_fails_closed_before_opening_inputs(tmp_path: Path) -> None:
    with pytest.raises(A47R4ContractError, match="cannot be executed"):
        run(tmp_path / "candidate-output")
    assert not (tmp_path / "candidate-output").exists()
