from pathlib import Path

from lifetwin.experiments.q1_sdu_identity_a5_rule import (
    validate_sdu_identity_a5_rule,
)


ROOT = Path(__file__).resolve().parents[1]


def test_sdu_identity_rule_is_outcome_free_and_nonqualifying() -> None:
    result = validate_sdu_identity_a5_rule(ROOT)
    assert result["assertions"]["one_record_per_86_members"]
    assert result["assertions"]["identity_fields_only"]
    assert result["assertions"]["SDU_A1_not_retried"]
    assert result["assertions"]["scientific_gate_not_evaluated"]
    assert result["assertions"]["training_authorized"] is False
