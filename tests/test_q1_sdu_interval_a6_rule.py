import copy
import json
from pathlib import Path

import pytest

from lifetwin.experiments.q1_sdu_interval_a6_rule import (
    RULE_JSON,
    SDUA6RuleValidationError,
    validate_sdu_a6_rule_payload,
    validate_sdu_interval_a6_rule,
)


ROOT = Path(__file__).resolve().parents[1]


def _payload() -> dict:
    return json.loads((ROOT / RULE_JSON).read_text(encoding="utf-8"))


def test_sdu_a6_rule_is_identity_corrected_and_training_closed() -> None:
    result = validate_sdu_interval_a6_rule(ROOT)
    assert result["assertions"]["Battery_ID_physical_key"]
    assert result["assertions"]["sixteen_protocols_one_source_family"]
    assert result["assertions"]["training_authorized"] is False


def test_sdu_a6_rule_cannot_split_protocols_into_sources() -> None:
    payload = copy.deepcopy(_payload())
    payload["within_source_heterogeneity"]["source_family_count"] = 16
    with pytest.raises(SDUA6RuleValidationError, match="split"):
        validate_sdu_a6_rule_payload(payload)


def test_sdu_a6_rule_requires_full_file_identity_constancy() -> None:
    payload = copy.deepcopy(_payload())
    payload["identity"]["Battery_ID_required_constant_across_entire_member"] = False
    with pytest.raises(SDUA6RuleValidationError, match="identity guard"):
        validate_sdu_a6_rule_payload(payload)
