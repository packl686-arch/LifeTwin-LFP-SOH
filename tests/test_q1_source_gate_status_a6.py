from pathlib import Path

from lifetwin.experiments.q1_source_gate_status_a6 import (
    build_a6_source_gate_status,
    validate_a6_source_gate_files,
)


ROOT = Path(__file__).resolve().parents[1]


def test_a6_gate_preserves_one_zero_and_sdu_failure() -> None:
    status = build_a6_source_gate_status(ROOT)
    assert status["counts"]["interval_recertified_development_families"] == 1
    assert status["counts"][
        "interval_recertified_process_sealed_internal_holdout_families"
    ] == 0
    assert status["SDU_A6_interpretation"]["support_counts_available"] is False
    assert status["SDU_A6_interpretation"]["development_family_count_increment"] == 0
    assert status["formal_training_authorized"] is False


def test_generated_a6_current_files_validate() -> None:
    receipt = validate_a6_source_gate_files(ROOT)
    assert receipt["scientific_gate_status"] == "closed"
    assert receipt["training_authorized"] is False
