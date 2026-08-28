from pathlib import Path

from lifetwin.experiments.q1_source_gate_status_a7 import (
    build_a7_source_gate_status,
    validate_a7_source_gate_files,
)


ROOT = Path(__file__).resolve().parents[1]


def test_a7_counts_three_development_and_no_holdout() -> None:
    status = build_a7_source_gate_status(ROOT)
    assert status["counts"]["interval_recertified_development_families"] == 3
    assert status["counts"][
        "interval_recertified_process_sealed_internal_holdout_families"
    ] == 0
    assert status["ISU_A7_interpretation"]["retained_crossing_landmark_intervals"] == 0
    assert status["formal_training_authorized"] is False


def test_generated_a7_current_files_validate() -> None:
    receipt = validate_a7_source_gate_files(ROOT)
    assert receipt["counts"]["interval_recertified_development_families"] == 3
    assert receipt["training_authorized"] is False

