from pathlib import Path

from scripts.validate_a47r13_result import audit_aggregate


ROOT = Path(__file__).resolve().parents[1]
AGGREGATE = ROOT / "research/early_cycle_shift/q1_v2_outputs/a47r14_source_within_finite_metric_diagnostic_a1/aggregate_source_within_censor_aware.json"


def test_a47r14_aggregate_passes_finite_metric_validator() -> None:
    audit = audit_aggregate(AGGREGATE)
    assert audit["audit_status"] == "passed"
    assert audit["scientific_evidence_increment"] == 0
    assert audit["current_state_unchanged"] is True
