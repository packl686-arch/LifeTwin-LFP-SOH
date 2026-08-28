from __future__ import annotations

import copy
import json
from pathlib import Path

import pytest

from lifetwin.experiments.q1_xjtu_a5_rule import (
    RULE_JSON,
    XJTUA5RuleValidationError,
    validate_xjtu_a5_payload,
    validate_xjtu_a5_rule,
)


ROOT = Path(__file__).resolve().parents[1]


def _payload() -> dict:
    return json.loads((ROOT / RULE_JSON).read_text(encoding="utf-8"))


def test_current_xjtu_a5_rule_is_pre_result_and_training_closed() -> None:
    receipt = validate_xjtu_a5_rule(ROOT)
    assert receipt["assertions"]["A4_A1_aggregate_unseen_at_rule_freeze"]
    assert receipt["assertions"]["primary_55_cell_ITT"]
    assert receipt["assertions"]["training_authorized"] is False


def test_xjtu_a5_rule_cannot_drop_proxy_exposed_cell() -> None:
    payload = copy.deepcopy(_payload())
    payload["primary_cohort"]["count"] = 54
    with pytest.raises(XJTUA5RuleValidationError, match="55-cell ITT"):
        validate_xjtu_a5_payload(payload)


def test_xjtu_a5_rule_cannot_make_persistence_primary() -> None:
    payload = copy.deepcopy(_payload())
    payload["endpoint_variants"][0]["role"] = "sensitivity"
    payload["endpoint_variants"][1]["role"] = "primary"
    with pytest.raises(XJTUA5RuleValidationError, match="variants"):
        validate_xjtu_a5_payload(payload)


def test_xjtu_a5_rule_cannot_open_model_truth() -> None:
    payload = copy.deepcopy(_payload())
    payload["output_contract"]["individual_truth_to_modeling_path"] = True
    with pytest.raises(XJTUA5RuleValidationError, match="modeling path"):
        validate_xjtu_a5_payload(payload)
