from pathlib import Path

from lifetwin.experiments.q1_isu_interval_a6_rule import (
    build_isu_interval_a6_rule,
    validate_isu_interval_a6_payload,
    validate_isu_interval_a6_rule,
)


ROOT = Path(__file__).resolve().parents[1]


def test_isu_a6_rule_is_sparse_rpt_and_post_result() -> None:
    payload = build_isu_interval_a6_rule(ROOT)
    validate_isu_interval_a6_payload(payload)
    measurement = payload["measurement_and_coordinate"]
    assert measurement["exact_RPT_at_landmark_required"] is False
    assert payload["timing"]["post_result_mechanical_recertification"] is True
    assert payload["training_authorized"] is False


def test_frozen_isu_a6_rule_validates() -> None:
    receipt = validate_isu_interval_a6_rule(ROOT)
    assert receipt["training_authorized"] is False

