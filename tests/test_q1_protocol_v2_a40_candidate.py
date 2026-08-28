from pathlib import Path

import pytest

from lifetwin.experiments.q1_protocol_v2_a40_candidate import ProtocolA40CandidateValidationError, validate_a40_file, validate_a40_payload


ROOT = Path(__file__).resolve().parents[1]


def test_a40_is_candidate_only() -> None:
    validate_a40_file(ROOT)


def test_a40_rejects_payload_access() -> None:
    import json

    payload = json.loads((ROOT / "research/early_cycle_shift/q1_protocol_v2/PROTOCOL_V2_1_AMENDMENT_A40_FARASIS_MEASUREMENT_CONSTRUCT_GATE_20260826.json").read_text(encoding="utf-8"))
    payload["allowed_evidence"]["raw_archive_payload"] = True
    with pytest.raises(ProtocolA40CandidateValidationError):
        validate_a40_payload(payload)
