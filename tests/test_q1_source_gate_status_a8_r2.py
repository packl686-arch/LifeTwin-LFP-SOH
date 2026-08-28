from pathlib import Path

from lifetwin.experiments.q1_source_gate_status_a8_r1 import (
    validate_a8_r1_source_gate_files,
)
from lifetwin.experiments.q1_source_gate_status_a8_r2 import (
    build_a8_r2_source_gate_status,
    validate_a8_r2_source_gate_files,
)


ROOT = Path(__file__).resolve().parents[1]


def test_a8_r2_preserves_support_but_rejects_sdu_analysis_count() -> None:
    status = build_a8_r2_source_gate_status(ROOT)
    counts = status["counts"]
    assert counts["interval_support_qualified_development_families"] == 4
    assert counts["interval_analysis_eligible_comparable_development_families"] == 3
    assert status["SDU_primary_schedule_interpretation"][
        "frozen_structure_gate_passed"
    ] is False
    assert status["SDU_primary_schedule_interpretation"]["A9_endpoint_created"] is False
    assert status["formal_training_authorized"] is False


def test_generated_a8_r2_current_files_validate() -> None:
    receipt = validate_a8_r2_source_gate_files(ROOT)
    assert receipt["counts"]["interval_support_qualified_development_families"] == 4
    assert receipt["evidence_role"] == "historical_superseded"
    assert receipt["training_authorized"] is False


def test_a8_r1_becomes_historical() -> None:
    receipt = validate_a8_r1_source_gate_files(ROOT)
    assert receipt["evidence_role"] == "historical_superseded"
