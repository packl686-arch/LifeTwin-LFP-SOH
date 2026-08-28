from __future__ import annotations

from lifetwin.experiments.a49_observation_process_audit import _quantiles


def test_quantiles_are_deterministic_and_empty_is_explicit() -> None:
    assert _quantiles([]) == {"median": None, "q90": None, "max": None}
    assert _quantiles([1.0, 2.0, 3.0]) == {"median": 2.0, "q90": 3.0, "max": 3.0}
