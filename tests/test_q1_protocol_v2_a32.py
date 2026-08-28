from __future__ import annotations

import copy
import json
from pathlib import Path

import pytest

from lifetwin.experiments.q1_protocol_v2_a32 import (
    A32_JSON,
    ProtocolA32ValidationError,
    validate_a32_payload,
    validate_protocol_a32,
)


ROOT = Path(__file__).resolve().parents[1]


def _payload() -> dict[str, object]:
    return json.loads((ROOT / A32_JSON).read_text(encoding="utf-8"))


def test_a32_frozen_protocol_validates_and_binds_parent() -> None:
    result = validate_protocol_a32(ROOT)
    assert result["protocol_id"] == "LIFETWIN_Q1_V2_1_A32_20260824"
    assert result["assertions"]["sequence_position_and_element_kind_preserved"]
    assert not result["assertions"]["training_or_holdout_access_authorized"]


@pytest.mark.parametrize(
    ("section", "field", "value"),
    [
        (
            "known_at_freeze",
            "A30_endpoint_or_support_count_seen",
            True,
        ),
        (
            "A31_forward_retirement",
            "A31_real_archive_execution_authorized_under_A32",
            True,
        ),
        (
            "A32_position_preserving_sequence_contract",
            "parser_must_preserve_each_cycle_data_sequence_position_and_element_kind",
            False,
        ),
        (
            "A32_position_preserving_sequence_contract",
            "position_101_or_later_nonmapping_element_action",
            "abort_whole_member",
        ),
        (
            "fail_closed_scope_boundary",
            "pickle_object_reconstruction_or_deserialization_executed",
            True,
        ),
        (
            "A30_and_A32_execution_boundary",
            "Stanford_comparable_increment_under_A32",
            1,
        ),
        (
            "A30_and_A32_execution_boundary",
            "training_authorized",
            True,
        ),
    ],
)
def test_a32_mutations_fail_closed(
    section: str, field: str, value: object
) -> None:
    payload = copy.deepcopy(_payload())
    payload[section][field] = value
    with pytest.raises(ProtocolA32ValidationError):
        validate_a32_payload(payload)


def test_a32_suffix_structural_attack_set_is_exact() -> None:
    payload = copy.deepcopy(_payload())
    attacks = payload["mandatory_suffix_invariance_attacks"]
    attacks["mutations_after_position_100"].remove("mapping_record_to_None")
    with pytest.raises(ProtocolA32ValidationError):
        validate_a32_payload(payload)


def test_a32_prefix_denylist_cannot_drop_element_kind() -> None:
    payload = copy.deepcopy(_payload())
    contract = payload["A32_position_preserving_sequence_contract"]
    contract["prefix_feature_eligibility_may_not_depend_on"].remove(
        "cycle_data_position_101_or_later_element_kind"
    )
    with pytest.raises(ProtocolA32ValidationError):
        validate_a32_payload(payload)
