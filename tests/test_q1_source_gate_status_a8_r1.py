from pathlib import Path

from lifetwin.experiments.q1_source_gate_status_a8 import (
    validate_a8_source_gate_files,
)
from lifetwin.experiments.q1_source_gate_status_a8_r1 import (
    build_a8_r1_source_gate_status,
    validate_a8_r1_source_gate_files,
)


ROOT = Path(__file__).resolve().parents[1]


def test_a8_r1_separates_support_and_comparability_counts() -> None:
    status = build_a8_r1_source_gate_status(ROOT)
    counts = status["counts"]
    assert counts["interval_support_qualified_development_families"] == 4
    assert counts["interval_analysis_eligible_comparable_development_families"] == 3
    assert counts["interval_recertified_development_families"] == 3
    assert status["SDU_A8_construct_interpretation"][
        "measurement_comparability_status"
    ] == "not_established"
    assert status["formal_training_authorized"] is False


def test_generated_a8_r1_current_files_validate() -> None:
    receipt = validate_a8_r1_source_gate_files(ROOT)
    assert receipt["counts"]["interval_support_qualified_development_families"] == 4
    assert receipt["training_authorized"] is False


def test_a8_support_snapshot_becomes_historical() -> None:
    receipt = validate_a8_source_gate_files(ROOT)
    assert receipt["evidence_role"] == "historical_superseded"
