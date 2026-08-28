from pathlib import Path

import pytest

from lifetwin.experiments.q1_protocol_v2_a39_candidate import (
    ProtocolA39CandidateValidationError,
    validate_a39_file,
    validate_a39_payload,
)


ROOT = Path(__file__).resolve().parents[1]


def test_a39_farasis_coordinate_audit_is_candidate_only() -> None:
    validate_a39_file(ROOT)


def test_a39_rejects_endpoint_creation() -> None:
    import json

    payload = json.loads(
        (ROOT / "research/early_cycle_shift/q1_protocol_v2/"
         "PROTOCOL_V2_1_AMENDMENT_A39_FARASIS_COORDINATE_AUDIT_20260826.json")
        .read_text(encoding="utf-8")
    )
    payload["outputs_allowed"]["endpoint_events_or_l80"] = True
    with pytest.raises(ProtocolA39CandidateValidationError):
        validate_a39_payload(payload)
