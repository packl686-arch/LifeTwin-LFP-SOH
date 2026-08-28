from __future__ import annotations

import copy
import json
from pathlib import Path

import pytest

from lifetwin.experiments.q1_protocol_v2_a33 import (
    A33_JSON,
    ProtocolA33ValidationError,
    validate_a33_payload,
    validate_protocol_a33,
)


ROOT = Path(__file__).resolve().parents[1]


def _payload() -> dict[str, object]:
    return json.loads((ROOT / A33_JSON).read_text(encoding="utf-8"))


def test_a33_protocol_validates_and_binds_a32_failure() -> None:
    result = validate_protocol_a33(ROOT)
    assert result["protocol_id"] == "LIFETWIN_Q1_V2_1_A33_20260824"
    assert result["assertions"]["A32_failed_run_preserved"]
    assert not result["assertions"]["training_or_holdout_access_authorized"]


@pytest.mark.parametrize(
    ("section", "field", "value"),
    [
        ("known_at_freeze", "A32_A1_archive_or_member_bytes_read", True),
        ("known_at_freeze", "A30_prefix_row_count", 1),
        ("A33_mechanical_repair_contract", "A32_run_id_may_be_reused", True),
        (
            "A33_mechanical_repair_contract",
            "direct_file_entrypoint_for_A33_allowed",
            True,
        ),
        (
            "scientific_contract_inherited_without_relaxation",
            "analysis_eligible_comparable_increment_under_A33",
            1,
        ),
        (
            "scientific_contract_inherited_without_relaxation",
            "training_authorized",
            True,
        ),
    ],
)
def test_a33_mutations_fail_closed(
    section: str, field: str, value: object
) -> None:
    payload = copy.deepcopy(_payload())
    payload[section][field] = value
    with pytest.raises(ProtocolA33ValidationError):
        validate_a33_payload(payload)


def test_a33_failure_hash_cannot_drift() -> None:
    payload = copy.deepcopy(_payload())
    payload["bound_failure_evidence"]["sha256"] = "0" * 64
    with pytest.raises(ProtocolA33ValidationError):
        validate_a33_payload(payload)
