from pathlib import Path
import json

import pytest

from lifetwin.experiments.q1_protocol_v2_a37_candidate import (
    ProtocolA37CandidateValidationError,
    validate_a37_file,
    validate_a37_payload,
)


def test_a37_farasis_candidate_is_forward_only() -> None:
    validate_a37_file(Path(__file__).resolve().parents[1])


def test_a37_rejects_reference_rule_that_can_use_post_landmark_observations() -> None:
    root = Path(__file__).resolve().parents[1]
    payload = json.loads(
        (root / "research/early_cycle_shift/q1_protocol_v2/"
         "PROTOCOL_V2_1_AMENDMENT_A37_FARASIS_INTERVAL_QUALIFICATION_CANDIDATE_20260826.json")
        .read_text(encoding="utf-8")
    )
    payload["endpoint_contract"]["reference_observations_must_be_at_or_before_landmark"] = False
    with pytest.raises(ProtocolA37CandidateValidationError):
        validate_a37_payload(payload)


def test_a37_rejects_reference_rescue_after_insufficient_prefix() -> None:
    root = Path(__file__).resolve().parents[1]
    payload = json.loads(
        (root / "research/early_cycle_shift/q1_protocol_v2/"
         "PROTOCOL_V2_1_AMENDMENT_A37_FARASIS_INTERVAL_QUALIFICATION_CANDIDATE_20260826.json")
        .read_text(encoding="utf-8")
    )
    payload["endpoint_contract"]["reference_incomplete_action"] = "use_post_landmark_observations"
    with pytest.raises(ProtocolA37CandidateValidationError):
        validate_a37_payload(payload)
