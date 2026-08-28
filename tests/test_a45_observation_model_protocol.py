from __future__ import annotations

from pathlib import Path

from lifetwin.experiments.a45_observation_model_protocol import validate_file


ROOT = Path(__file__).resolve().parents[1]
PROTOCOL = ROOT / "research/early_cycle_shift/q1_protocol_v2/PROTOCOL_V2_1_AMENDMENT_A45_SOURCE_SPECIFIC_OBSERVATION_MODEL_20260826.json"


def test_a45_protocol_is_locked_but_does_not_authorize_science() -> None:
    result = validate_file(PROTOCOL)
    assert result == {
        "protocol_id": "LIFETWIN_Q1_V2_1_A45_20260826",
        "validation_status": "passed",
        "current_comparable_family_count": 0,
        "training_authorized": False,
        "required_source_count": 3,
        "required_synthetic_test_count": 10,
    }
