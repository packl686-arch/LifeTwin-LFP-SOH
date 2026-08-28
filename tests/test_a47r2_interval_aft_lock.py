from __future__ import annotations

import json
import math
from pathlib import Path

import pytest

from lifetwin.experiments.a47r2_interval_aft_lock import (
    A47R2LockError,
    OOFLogProbability,
    choose_penalty_with_tolerance,
    pooled_oof_nll,
    verify_input_binding,
    validate_run_identity,
)


def test_tie_tolerance_breaks_only_true_ties() -> None:
    assert choose_penalty_with_tolerance({0.0: 1.0, 0.1: 1.0 + 1e-13}) == 0.0
    assert choose_penalty_with_tolerance({0.0: 1.0 + 1e-11, 0.1: 1.0}) == 0.1
    assert choose_penalty_with_tolerance({0.0: 1.0 + 1e-4, 0.1: 1.0}) == 0.1


def test_oof_nll_is_row_level_and_finite() -> None:
    rows = [
        OOFLogProbability("s", "a", 0, -1.0),
        OOFLogProbability("s", "b", 1, -3.0),
    ]
    assert pooled_oof_nll(rows) == 2.0
    with pytest.raises(A47R2LockError):
        pooled_oof_nll([])
    with pytest.raises(A47R2LockError):
        pooled_oof_nll([OOFLogProbability("s", "a", 0, math.nan)])


def test_run_identity_is_exact() -> None:
    validate_run_identity(run_id="r", output_dir="out", expected_run_id="r", expected_output_dir="out")
    with pytest.raises(A47R2LockError):
        validate_run_identity(run_id="r1", output_dir="out", expected_run_id="r", expected_output_dir="out")


def test_forward_protocol_binds_the_current_development_inputs() -> None:
    root = Path(__file__).resolve().parents[1]
    protocol_path = root / "research/early_cycle_shift/q1_protocol_v2/PROTOCOL_V2_1_AMENDMENT_A47R2_INTERVAL_AFT_BASELINE_COMPARISON_20260826.json"
    protocol = json.loads(protocol_path.read_text(encoding="utf-8"))
    verify_input_binding(protocol["exact_inputs"])
