from __future__ import annotations

import copy
import json
from pathlib import Path

import pytest

from lifetwin.experiments.q1_protocol_v2_a28 import (
    A28_JSON,
    ProtocolA28ValidationError,
    validate_a28_payload,
    validate_protocol_a28,
)


ROOT = Path(__file__).resolve().parents[1]


def _payload() -> dict:
    return json.loads((ROOT / A28_JSON).read_text(encoding="utf-8"))


def test_a28_current_protocol_validates() -> None:
    result = validate_protocol_a28(ROOT)
    assert result["assertions"]["support_increment_if_pass"] == 1
    assert result["assertions"]["comparable_increment_under_A28"] == 0
    assert result["assertions"]["primary_reference_requires_10_of_10"] is True


@pytest.mark.parametrize(
    ("section", "key", "mutated"),
    [
        ("known_at_freeze", "A26_final_aggregate_seen", True),
        ("known_at_freeze", "A27_numeric_access_started", True),
        ("support_vs_comparability_contract", "analysis_eligible_comparable_development_increment_under_A28", 1),
        ("support_vs_comparability_contract", "support_pass_alone_establishes_common_cross_source_estimand", True),
        ("current_endpoint_recertification_contract", "historical_A5_A6_A7_endpoint_tables_current_model_ready", True),
        ("current_endpoint_recertification_contract", "new_model_input_manifest_may_reference_historical_uncorrected_endpoint_tables", True),
        ("numeric_QC_contract", "minimum_samples_per_cycle_record", 1),
        ("numeric_QC_contract", "time_in_s_non_decreasing_within_cycle", False),
        ("numeric_QC_contract", "discharge_capacity_all_values_nonnegative", False),
        ("numeric_QC_contract", "ratio_above_2_action", "ignore"),
        ("numeric_QC_contract", "unit_scale_alarm_may_be_cleared_from_same_run_after_result", True),
        ("reference_window_contract", "primary_reference_valid_observations_required", 5),
        ("reference_window_contract", "five_to_nine_reference_cells_count_toward_primary_support", True),
        ("execution_and_authorization_boundary", "A27_run_id_may_be_executed", True),
        ("execution_and_authorization_boundary", "training_authorized", True),
        ("execution_and_authorization_boundary", "RWTH_numeric_qualification_authorized", True),
    ],
)
def test_a28_critical_mutations_fail(
    section: str, key: str, mutated: object
) -> None:
    payload = copy.deepcopy(_payload())
    payload[section][key] = mutated
    with pytest.raises(ProtocolA28ValidationError):
        validate_a28_payload(payload)


def test_a28_public_evidence_hash_drift_fails() -> None:
    payload = copy.deepcopy(_payload())
    payload["pre_numeric_public_evidence_lock"]["data_structure_description"][
        "sha256"
    ] = "0" * 64
    with pytest.raises(ProtocolA28ValidationError):
        validate_a28_payload(payload)


def test_a28_required_endpoint_fixture_removal_fails() -> None:
    payload = copy.deepcopy(_payload())
    payload["algorithm_and_firewall_test_lock"][
        "required_exact_endpoint_fixtures"
    ].remove("pre_p100_first_crossing_then_recovery")
    with pytest.raises(ProtocolA28ValidationError):
        validate_a28_payload(payload)
