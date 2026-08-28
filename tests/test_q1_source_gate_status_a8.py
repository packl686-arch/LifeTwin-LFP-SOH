from pathlib import Path

from lifetwin.experiments.q1_source_gate_status_a7 import (
    validate_a7_source_gate_files,
)
from lifetwin.experiments.q1_source_gate_status_a8 import (
    build_a8_source_gate_status,
    validate_a8_source_gate_files,
)


ROOT = Path(__file__).resolve().parents[1]


def test_a8_counts_four_development_and_no_holdout() -> None:
    status = build_a8_source_gate_status(ROOT)
    assert status["counts"]["interval_recertified_development_families"] == 4
    assert status["counts"][
        "interval_recertified_process_sealed_internal_holdout_families"
    ] == 0
    assert status["SDU_A8_interpretation"]["primary_at_risk"] == 66
    assert status["SDU_A8_interpretation"]["primary_first_crossing_recovery"] == 43
    assert status["formal_training_authorized"] is False


def test_generated_a8_current_files_validate() -> None:
    receipt = validate_a8_source_gate_files(ROOT)
    assert receipt["counts"]["interval_recertified_development_families"] == 4
    assert receipt["training_authorized"] is False


def test_a7_becomes_explicitly_historical() -> None:
    receipt = validate_a7_source_gate_files(ROOT)
    assert receipt["evidence_role"] == "historical_superseded"
