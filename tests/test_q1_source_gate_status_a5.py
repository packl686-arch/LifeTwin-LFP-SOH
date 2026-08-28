from pathlib import Path

from lifetwin.experiments.q1_source_gate_status_a5 import (
    build_a5_source_gate_status,
    validate_a5_source_gate_files,
)


ROOT = Path(__file__).resolve().parents[1]


def test_a5_status_has_one_development_and_no_holdout() -> None:
    status = build_a5_source_gate_status(ROOT)
    assert status["counts"] == {
        "interval_recertified_development_families": 1,
        "interval_recertified_process_sealed_internal_holdout_families": 0,
        "required_development_families": 4,
        "required_process_sealed_internal_holdout_families": 2,
    }
    assert status["source_gate_passed"] is False
    assert status["formal_training_authorized"] is False
    assert status["xjtu_A5_interpretation"]["pre_known_A5_at_risk_upper_bound"] == 1
    assert status["xjtu_A5_interpretation"]["holdout_family_count_increment"] == 0


def test_generated_current_a5_files_validate() -> None:
    receipt = validate_a5_source_gate_files(ROOT)
    assert receipt["scientific_gate_status"] == "closed"
    assert receipt["training_authorized"] is False
