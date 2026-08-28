from __future__ import annotations

import copy
import json
from pathlib import Path

import pytest

from lifetwin.experiments.q1_sdu_interval_rule import (
    RULE_JSON,
    STRUCTURE_JSON,
    SDURuleValidationError,
    validate_sdu_interval_rule,
    validate_sdu_rule_payload,
)


ROOT = Path(__file__).resolve().parents[1]


def test_current_sdu_rule_is_pre_numeric_and_training_closed() -> None:
    receipt = validate_sdu_interval_rule(ROOT)
    assert receipt["assertions"]["numeric_unseen_at_rule_freeze"] is True
    assert receipt["assertions"]["interval_endpoint_primary"] is True
    assert receipt["assertions"]["training_authorized"] is False


def test_sdu_rule_cannot_enable_sorting() -> None:
    payload = json.loads((ROOT / RULE_JSON).read_text(encoding="utf-8"))
    structure = json.loads((ROOT / STRUCTURE_JSON).read_text(encoding="utf-8"))
    modified = copy.deepcopy(payload)
    modified["raw_order_contract"]["sort_rows"] = True
    with pytest.raises(SDURuleValidationError, match="forbidden"):
        validate_sdu_rule_payload(modified, structure)


def test_sdu_rule_cannot_lower_interval_event_gate() -> None:
    payload = json.loads((ROOT / RULE_JSON).read_text(encoding="utf-8"))
    structure = json.loads((ROOT / STRUCTURE_JSON).read_text(encoding="utf-8"))
    modified = copy.deepcopy(payload)
    modified["scientific_gate"]["minimum_p100_interval_events"] = 10
    with pytest.raises(SDURuleValidationError, match="event gate"):
        validate_sdu_rule_payload(modified, structure)
