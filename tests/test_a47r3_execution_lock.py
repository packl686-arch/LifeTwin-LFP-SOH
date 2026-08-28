from __future__ import annotations

import math

import pytest

from lifetwin.experiments.a47r3_execution_lock import A47R3LockError, paired_oof_delta


def test_paired_oof_requires_finite_same_row_values() -> None:
    rows = [{"source_family_id": "s", "anonymous_cell_key": "a", "model_log_probability": -2.0, "intercept_log_probability": -3.0}]
    assert paired_oof_delta(rows) == -1.0
    with pytest.raises(A47R3LockError):
        paired_oof_delta([{**rows[0], "model_log_probability": math.nan}])


def test_paired_oof_does_not_silently_drop_one_side() -> None:
    with pytest.raises(A47R3LockError):
        paired_oof_delta([{"source_family_id": "s", "anonymous_cell_key": "a", "model_log_probability": -2.0}])
