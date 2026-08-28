from __future__ import annotations

from lifetwin.experiments.a47r2_interval_aft_baseline_runner import _digest_feature_rows
from lifetwin.experiments.a46_source_within_family_interval_diagnostic import Row


def test_feature_digest_binds_source_and_cell_identity() -> None:
    first = [Row("s", "a", (1.0, 2.0), 0.0, 1.0, 2.0, None, True)]
    second = [Row("s", "b", (1.0, 2.0), 0.0, 1.0, 2.0, None, True)]
    assert _digest_feature_rows(first) != _digest_feature_rows(second)
