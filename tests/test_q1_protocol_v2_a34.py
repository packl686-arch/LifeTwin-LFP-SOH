from __future__ import annotations

import copy
import json
from pathlib import Path

import pytest

from lifetwin.experiments.q1_protocol_v2_a34 import (
    A34_JSON,
    ProtocolA34ValidationError,
    validate_a34_payload,
    validate_protocol_a34,
)


ROOT = Path(__file__).resolve().parents[1]


def _payload() -> dict[str, object]:
    return json.loads((ROOT / A34_JSON).read_text(encoding="utf-8"))


def test_a34_protocol_binds_interrupted_a33_and_validates() -> None:
    result = validate_protocol_a34(ROOT)
    assert result["protocol_id"] == "LIFETWIN_Q1_V2_1_A34_20260824"
    assert result["assertions"]["A33_interruption_preserved"]
    assert result["assertions"]["A33_run_not_retried_or_resumed"]
    assert not result["assertions"]["training_or_holdout_access_authorized"]


@pytest.mark.parametrize(
    ("section", "field", "value"),
    [
        ("known_at_freeze", "A33_aggregate_or_individual_output_seen", True),
        ("known_at_freeze", "A33_last_public_progress_ordinal_observed", 181),
        ("A34_recovery_contract", "A33_run_id_may_be_retried_resumed_or_reused", True),
        ("A34_recovery_contract", "A34_may_load_or_resume_partial_A33_state", True),
        (
            "scientific_contract_inherited_without_relaxation",
            "analysis_eligible_comparable_increment_under_A34",
            1,
        ),
        (
            "scientific_contract_inherited_without_relaxation",
            "training_authorized",
            True,
        ),
    ],
)
def test_a34_mutations_fail_closed(
    section: str, field: str, value: object
) -> None:
    payload = copy.deepcopy(_payload())
    payload[section][field] = value
    with pytest.raises(ProtocolA34ValidationError):
        validate_a34_payload(payload)


def test_a34_interruption_hash_cannot_drift() -> None:
    payload = copy.deepcopy(_payload())
    payload["bound_interruption_evidence"]["failed_sha256"] = "0" * 64
    with pytest.raises(ProtocolA34ValidationError):
        validate_a34_payload(payload)
