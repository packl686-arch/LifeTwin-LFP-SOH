from __future__ import annotations

import copy
import json
from pathlib import Path

import pytest

from lifetwin.experiments.q1_xjtu_interval_rule import (
    RULE_JSON,
    STRUCTURE_JSON,
    XJTURuleValidationError,
    validate_xjtu_interval_rule,
    validate_xjtu_rule_payload,
)


ROOT = Path(__file__).resolve().parents[1]


def _payloads() -> tuple[dict, dict]:
    rule = json.loads((ROOT / RULE_JSON).read_text(encoding="utf-8"))
    structure = json.loads((ROOT / STRUCTURE_JSON).read_text(encoding="utf-8"))
    return rule, structure


def test_current_xjtu_rule_preserves_holdout_and_incident_boundaries() -> None:
    receipt = validate_xjtu_interval_rule(ROOT)
    assert receipt["assertions"]["capacity_and_L80_unseen_at_rule_freeze"]
    assert receipt["assertions"]["followup_length_incident_disclosed"]
    assert receipt["assertions"]["one_exposed_cell_excluded"]
    assert receipt["assertions"]["training_authorized"] is False
    assert receipt["assertions"]["holdout_scoring_authorized"] is False


def test_xjtu_rule_cannot_hide_exposed_member() -> None:
    rule, structure = _payloads()
    modified = copy.deepcopy(rule)
    modified["timing"]["custody_incident_member_length_seen"] = False
    with pytest.raises(XJTURuleValidationError, match="hidden"):
        validate_xjtu_rule_payload(modified, structure)


def test_xjtu_rule_cannot_enable_interpolation() -> None:
    rule, structure = _payloads()
    modified = copy.deepcopy(rule)
    modified["capacity_observation"]["interpolation"] = True
    with pytest.raises(XJTURuleValidationError, match="forbidden"):
        validate_xjtu_rule_payload(modified, structure)


def test_xjtu_rule_cannot_lower_event_gate() -> None:
    rule, structure = _payloads()
    modified = copy.deepcopy(rule)
    modified["scientific_gate"]["minimum_p100_interval_events"] = 20
    with pytest.raises(XJTURuleValidationError, match="event gate"):
        validate_xjtu_rule_payload(modified, structure)


def test_xjtu_rule_cannot_open_scoring_stage() -> None:
    rule, structure = _payloads()
    modified = copy.deepcopy(rule)
    modified["four_stage_custody"]["stage_4_one_time_truth_scoring"] = "authorized"
    with pytest.raises(XJTURuleValidationError, match="custody stage"):
        validate_xjtu_rule_payload(modified, structure)
