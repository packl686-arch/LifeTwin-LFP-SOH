from pathlib import Path

from lifetwin.experiments.q1_matr_interval_a6_rule import (
    build_matr_interval_a6_rule,
    validate_matr_interval_a6_payload,
    validate_matr_interval_a6_rule,
)


ROOT = Path(__file__).resolve().parents[1]


def test_matr_a6_rule_discloses_post_result_timing() -> None:
    payload = build_matr_interval_a6_rule(ROOT)
    validate_matr_interval_a6_payload(payload)
    assert payload["timing"]["post_result_mechanical_recertification"] is True
    assert payload["training_authorized"] is False


def test_frozen_matr_a6_rule_validates() -> None:
    receipt = validate_matr_interval_a6_rule(ROOT)
    assert receipt["training_authorized"] is False

