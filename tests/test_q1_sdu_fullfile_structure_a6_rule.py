from pathlib import Path

from lifetwin.experiments.q1_sdu_fullfile_structure_a6_rule import (
    build_sdu_fullfile_structure_rule,
    validate_sdu_fullfile_structure_payload,
    validate_sdu_fullfile_structure_rule,
)


ROOT = Path(__file__).resolve().parents[1]


def test_sdu_fullfile_structure_payload_is_nonendpoint() -> None:
    payload = build_sdu_fullfile_structure_rule(ROOT)
    validate_sdu_fullfile_structure_payload(payload)
    assert payload["effect"]["numeric_endpoint_qualification_authorized"] is False
    assert payload["effect"]["development_family_count_incremented"] is False


def test_frozen_sdu_fullfile_structure_rule_validates() -> None:
    receipt = validate_sdu_fullfile_structure_rule(ROOT)
    assert receipt["training_authorized"] is False

