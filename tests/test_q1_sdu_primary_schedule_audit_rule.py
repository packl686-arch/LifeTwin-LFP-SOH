import copy
import json
from pathlib import Path

import pytest

from lifetwin.experiments.q1_sdu_primary_schedule_audit_rule import (
    RULE_JSON,
    SDUPrimaryScheduleAuditRuleError,
    validate_sdu_primary_schedule_audit_payload,
    validate_sdu_primary_schedule_audit_rule,
)


ROOT = Path(__file__).resolve().parents[1]


def _payload() -> dict:
    return json.loads((ROOT / RULE_JSON).read_text(encoding="utf-8"))


def test_schedule_rule_is_post_result_aggregate_only() -> None:
    result = validate_sdu_primary_schedule_audit_rule(ROOT)
    assert result["assertions"]["post_result_timing_disclosed"]
    assert result["assertions"]["official_scope_guarded"]
    assert result["assertions"]["aggregate_only"]
    assert result["assertions"]["A9_not_created"]
    assert result["assertions"]["training_authorized"] is False


def test_schedule_rule_cannot_assume_second_life_mapping_for_primary() -> None:
    payload = copy.deepcopy(_payload())
    payload["official_evidence"]["second_life_mapping_assumed_for_primary"] = True
    with pytest.raises(SDUPrimaryScheduleAuditRuleError, match="overextended"):
        validate_sdu_primary_schedule_audit_payload(payload)


def test_schedule_rule_cannot_create_A9_in_same_run() -> None:
    payload = copy.deepcopy(_payload())
    payload["output_contract"]["A9_endpoint_creation_allowed_in_this_run"] = True
    with pytest.raises(SDUPrimaryScheduleAuditRuleError, match="A9_endpoint"):
        validate_sdu_primary_schedule_audit_payload(payload)
