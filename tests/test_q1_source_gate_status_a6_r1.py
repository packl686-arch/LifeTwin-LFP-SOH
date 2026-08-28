from pathlib import Path

from lifetwin.experiments.q1_source_gate_status_a6_r1 import (
    build_a6_r1_source_gate_status,
    validate_a6_r1_source_gate_files,
)


ROOT = Path(__file__).resolve().parents[1]


def test_a6_r1_counts_matr_but_withholds_isu() -> None:
    status = build_a6_r1_source_gate_status(ROOT)
    assert status["counts"]["interval_recertified_development_families"] == 2
    assert status["counts"][
        "interval_recertified_process_sealed_internal_holdout_families"
    ] == 0
    assert status["MATR_A6_interpretation"]["countability"] == (
        "counted_one_development_family"
    )
    assert status["ISU_A6_interpretation"]["development_family_count_increment"] == 0
    assert status["formal_training_authorized"] is False


def test_generated_a6_r1_files_validate() -> None:
    receipt = validate_a6_r1_source_gate_files(ROOT)
    assert receipt["counts"]["interval_recertified_development_families"] == 2
    assert receipt["training_authorized"] is False

