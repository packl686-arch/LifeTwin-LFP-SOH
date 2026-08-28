import copy
import json
from pathlib import Path

import pytest

from lifetwin.experiments.q1_protocol_v2_a7 import (
    A7_JSON,
    ProtocolA7ValidationError,
    validate_a7_payload,
    validate_protocol_a7,
)


ROOT = Path(__file__).resolve().parents[1]


def _payload() -> dict:
    return json.loads((ROOT / A7_JSON).read_text(encoding="utf-8"))


def test_a7_freezes_observation_defined_estimand_and_training_no_go() -> None:
    result = validate_protocol_a7(ROOT)
    assert result["assertions"]["observation_defined_estimand"]
    assert result["assertions"]["crossing_landmark_excluded"]
    assert result["assertions"]["training_authorized"] is False


def test_a7_cannot_allow_future_features() -> None:
    payload = copy.deepcopy(_payload())
    payload["p100_risk_set_correction"][
        "future_observations_allowed_for_features"
    ] = True
    with pytest.raises(ProtocolA7ValidationError, match="future observations"):
        validate_a7_payload(payload)


def test_a7_cannot_lower_event_gate() -> None:
    payload = copy.deepcopy(_payload())
    payload["ISU_forward_transform"]["minimum_p100_interval_events"] = 24
    with pytest.raises(ProtocolA7ValidationError, match="minimum_p100_interval_events"):
        validate_a7_payload(payload)

