from __future__ import annotations

import copy
import json
from pathlib import Path

import pytest

from lifetwin.experiments.q1_protocol_v2_a31 import (
    A31_JSON,
    ProtocolA31ValidationError,
    validate_a31_payload,
    validate_protocol_a31,
)


ROOT = Path(__file__).resolve().parents[1]


def _payload() -> dict:
    return json.loads((ROOT / A31_JSON).read_text(encoding="utf-8"))


def test_a31_current_protocol_validates() -> None:
    result = validate_protocol_a31(ROOT)
    assert result["assertions"]["A30_prefix_is_diagnostic_only"] is True
    assert result["assertions"]["prefix_eligibility_is_positions_1_to_100_only"]


@pytest.mark.parametrize(
    ("section", "key", "mutated"),
    [
        ("known_at_freeze", "A30_aggregate_or_COMPLETE_seen", True),
        ("known_at_freeze", "A30_prefix_is_model_eligible", True),
        (
            "A30_natural_close_and_interpretation",
            "terminate_or_overwrite_A30",
            True,
        ),
        (
            "A30_natural_close_and_interpretation",
            "A30_prefix_release_may_enter_any_training_or_model_input_manifest",
            True,
        ),
        (
            "prefix_suffix_physical_and_logical_firewall",
            "suffix_QC_or_endpoint_failure_may_delete_or_mutate_prefix_row",
            True,
        ),
        (
            "prefix_suffix_physical_and_logical_firewall",
            "future_label_or_followup_field_in_prefix_allowed",
            True,
        ),
        (
            "A31_execution_and_authorization_boundary",
            "A31_may_start_before_A30_atomic_close",
            True,
        ),
        (
            "A31_execution_and_authorization_boundary",
            "training_authorized",
            True,
        ),
    ],
)
def test_a31_critical_boolean_mutations_fail(
    section: str, key: str, mutated: object
) -> None:
    payload = copy.deepcopy(_payload())
    payload[section][key] = mutated
    with pytest.raises(ProtocolA31ValidationError):
        validate_a31_payload(payload)


def test_a31_suffix_is_forbidden_from_prefix_eligibility_allowlist() -> None:
    payload = copy.deepcopy(_payload())
    payload["intention_to_include_prefix_cohort"][
        "prefix_feature_eligibility_may_depend_only_on"
    ].append("post_landmark_followup_length")
    with pytest.raises(ProtocolA31ValidationError):
        validate_a31_payload(payload)


def test_a31_required_suffix_attack_cannot_be_removed() -> None:
    payload = copy.deepcopy(_payload())
    payload["mandatory_suffix_invariance_attacks"][
        "mutations_after_position_100"
    ].remove("truncate_all_followup_after_position_100")
    with pytest.raises(ProtocolA31ValidationError):
        validate_a31_payload(payload)
