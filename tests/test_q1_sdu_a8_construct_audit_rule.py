import copy
import json
from pathlib import Path

import pytest

from lifetwin.experiments.q1_sdu_a8_construct_audit_rule import (
    RULE_JSON,
    SDUA8ConstructAuditRuleError,
    validate_sdu_a8_construct_audit_payload,
    validate_sdu_a8_construct_audit_rule,
)


ROOT = Path(__file__).resolve().parents[1]


def _payload() -> dict:
    return json.loads((ROOT / RULE_JSON).read_text(encoding="utf-8"))


def test_construct_audit_is_post_result_aggregate_only() -> None:
    result = validate_sdu_a8_construct_audit_rule(ROOT)
    assert result["assertions"]["post_result_timing_disclosed"]
    assert result["assertions"]["A8_preserved"]
    assert result["assertions"]["protocol_aggregate_only"]
    assert result["assertions"]["training_authorized"] is False


def test_construct_audit_cannot_recalculate_a8_endpoint() -> None:
    payload = copy.deepcopy(_payload())
    payload["output_contract"]["A8_endpoint_recalculation_allowed"] = True
    with pytest.raises(SDUA8ConstructAuditRuleError, match="endpoint_recalculation"):
        validate_sdu_a8_construct_audit_payload(payload)


def test_construct_audit_cannot_export_individual_cycles() -> None:
    payload = copy.deepcopy(_payload())
    payload["output_contract"]["individual_cycle_rows_allowed"] = True
    with pytest.raises(SDUA8ConstructAuditRuleError, match="individual_cycle"):
        validate_sdu_a8_construct_audit_payload(payload)
