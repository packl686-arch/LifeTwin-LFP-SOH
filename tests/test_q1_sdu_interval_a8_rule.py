import copy
import json
from pathlib import Path

import pytest

from lifetwin.experiments.q1_sdu_interval_a8_rule import (
    RULE_JSON,
    SDUA8RuleValidationError,
    validate_sdu_a8_rule_payload,
    validate_sdu_interval_a8_rule,
)


ROOT = Path(__file__).resolve().parents[1]


def _payload() -> dict:
    return json.loads((ROOT / RULE_JSON).read_text(encoding="utf-8"))


def test_sdu_a8_rule_is_frozen_and_training_closed() -> None:
    result = validate_sdu_interval_a8_rule(ROOT)
    assert result["assertions"]["A1_and_A6_failures_preserved"]
    assert result["assertions"]["raw_order_Cycle_Index_contract"]
    assert result["assertions"]["Test_Time_stage_reset_only"]
    assert result["assertions"]["training_authorized"] is False


def test_sdu_a8_rule_cannot_sort_records() -> None:
    payload = copy.deepcopy(_payload())
    payload["coordinate"]["sorting_allowed"] = True
    with pytest.raises(SDUA8RuleValidationError, match="sorting_allowed"):
        validate_sdu_a8_rule_payload(payload)


def test_sdu_a8_rule_cannot_lower_support_gate() -> None:
    payload = copy.deepcopy(_payload())
    payload["scientific_gate"]["minimum_p100_interval_events"] = 24
    with pytest.raises(SDUA8RuleValidationError, match="event gate"):
        validate_sdu_a8_rule_payload(payload)
