from pathlib import Path

from lifetwin.experiments.q1_interval_status_a5_lock import (
    validate_interval_status_a5_lock,
)


ROOT = Path(__file__).resolve().parents[1]


def test_active_a5_interval_output_has_separate_computation_status() -> None:
    result = validate_interval_status_a5_lock(ROOT)
    assert result["assertions"]["numerical_likelihood_unchanged"]
    assert result["assertions"]["active_ambiguous_status_absent"]
    assert result["assertions"]["metric_does_not_assign_scientific_gate"]
    assert result["assertions"]["training_authorized"] is False
