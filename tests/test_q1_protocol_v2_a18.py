import copy
import json
from pathlib import Path

import pytest

from lifetwin.experiments.q1_protocol_v2_a18 import (
    A18_JSON,
    ProtocolA18ValidationError,
    validate_a18_payload,
    validate_protocol_a18,
)
from lifetwin.validation.stanford_split_firewall_a18 import (
    StanfordSplitFirewallA18Error,
    validate_stanford_split_firewall_a18,
)


ROOT = Path(__file__).resolve().parents[1]


def _payload() -> dict:
    return json.loads((ROOT / A18_JSON).read_text(encoding="utf-8"))


def _plan() -> dict:
    return {
        "feature_inputs": ["early_capacity_feature"],
        "outer_fold_inputs": ["source_family_id"],
        "inner_fold_inputs": ["physical_cell_id"],
        "selector_inputs": ["development_metric"],
        "threshold_inputs": ["development_risk_score"],
        "calibration_inputs": ["source_family_id"],
        "evaluation_inputs": ["source_family_id", "physical_cell_id"],
        "standardized_release_columns": ["source_family_id", "physical_cell_id"],
        "outer_evaluation_unit": "source_family_id",
        "stanford_source_family_count": 1,
        "third_party_split_metadata_role": "wrapper_provenance_only",
        "unknown_alias_policy": "fail_closed",
    }


def test_a18_protocol_validates() -> None:
    result = validate_protocol_a18(ROOT)
    assert result["assertions"]["third_party_split_provenance_only"]
    assert result["assertions"]["link_follow_authorized"] is False


@pytest.mark.parametrize(
    "role",
    [
        "feature_inputs",
        "outer_fold_inputs",
        "inner_fold_inputs",
        "selector_inputs",
        "threshold_inputs",
        "calibration_inputs",
        "evaluation_inputs",
        "standardized_release_columns",
    ],
)
def test_a18_split_marker_fails_closed_in_every_model_role(role: str) -> None:
    plan = _plan()
    plan[role] = [*plan[role], "BatteryLife_split"]
    with pytest.raises(StanfordSplitFirewallA18Error, match="third-party split"):
        validate_stanford_split_firewall_a18(plan)


def test_a18_valid_firewall_plan_passes() -> None:
    validate_stanford_split_firewall_a18(_plan())


def test_a18_rejects_multiple_stanford_families() -> None:
    plan = _plan()
    plan["stanford_source_family_count"] = 3
    with pytest.raises(StanfordSplitFirewallA18Error, match="multiple"):
        validate_stanford_split_firewall_a18(plan)


def test_a18_rejects_extra_landing_read() -> None:
    payload = copy.deepcopy(_payload())
    payload["first_party_discovery_contract"]["allowed_reads"].append("follow paper")
    with pytest.raises(ProtocolA18ValidationError, match="allowed reads"):
        validate_a18_payload(payload)


def test_a18_rejects_missing_forbidden_operation() -> None:
    payload = copy.deepcopy(_payload())
    payload["first_party_discovery_contract"]["forbidden_reads_or_outputs"].pop()
    with pytest.raises(ProtocolA18ValidationError, match="forbidden"):
        validate_a18_payload(payload)


def test_a18_rejects_split_reuse() -> None:
    payload = copy.deepcopy(_payload())
    payload["third_party_split_firewall"]["inner_CV_may_reuse_BatteryLife_split"] = True
    with pytest.raises(ProtocolA18ValidationError, match="firewall scalar"):
        validate_a18_payload(payload)
