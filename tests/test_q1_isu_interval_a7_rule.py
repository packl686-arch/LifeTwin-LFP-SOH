from pathlib import Path

from lifetwin.experiments.q1_isu_interval_a7_rule import (
    build_isu_interval_a7_rule,
    validate_isu_interval_a7_payload,
    validate_isu_interval_a7_rule,
)


ROOT = Path(__file__).resolve().parents[1]


def test_isu_a7_rule_keeps_only_confirmed_risk_classes() -> None:
    payload = build_isu_interval_a7_rule(ROOT)
    validate_isu_interval_a7_payload(payload)
    assert payload["risk_classes_retained"] == [
        "exact_p100_above_confirmed",
        "post_p100_above_confirmed",
    ]
    assert payload["training_authorized"] is False


def test_frozen_isu_a7_rule_validates() -> None:
    receipt = validate_isu_interval_a7_rule(ROOT)
    assert receipt["training_authorized"] is False

