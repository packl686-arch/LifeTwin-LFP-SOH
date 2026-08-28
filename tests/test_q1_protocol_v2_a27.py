from __future__ import annotations

import copy
import json
from pathlib import Path

import pytest

from lifetwin.experiments.q1_protocol_v2_a27 import (
    A27_JSON,
    ProtocolA27ValidationError,
    validate_a27_payload,
    validate_protocol_a27,
)


ROOT = Path(__file__).resolve().parents[1]


def _payload() -> dict:
    return json.loads((ROOT / A27_JSON).read_text(encoding="utf-8"))


def test_a27_current_protocol_validates() -> None:
    result = validate_protocol_a27(ROOT)
    assert result["assertions"]["p100_left_truncation_explicit"] is True
    assert result["assertions"]["training_authorized"] is False


@pytest.mark.parametrize(
    ("section", "key", "mutated"),
    [
        ("execution_prerequisites", "archive_size_bytes", 1),
        ("execution_prerequisites", "expected_processed_member_count", 180),
        ("safe_numeric_interpreter_contract", "pickle_load_or_equivalent_object_deserialization_allowed", True),
        ("safe_numeric_interpreter_contract", "third_party_BatteryLife_train_val_test_split_fields_allowed_in_numeric_release", True),
        ("coordinate_and_measurement_contract", "future_observations_allowed_in_p100_features", True),
        ("coordinate_and_measurement_contract", "canonical_cycle_coordinate", "stored_cycle_number"),
        ("reference_and_endpoint_contract", "primary_p100_left_truncation_rule", "exact_p100_only"),
        ("reference_and_endpoint_contract", "interpolation_extrapolation_smoothing_monotonic_repair_allowed", True),
        ("qualification_and_output_contract", "minimum_primary_p100_at_risk_cells", 1),
        ("qualification_and_output_contract", "minimum_primary_interval_event_cells", 1),
        ("qualification_and_output_contract", "prefix_and_endpoint_outputs_must_be_physically_separate", False),
        ("model_and_holdout_boundary", "training_authorized_under_A27", True),
        ("model_and_holdout_boundary", "RWTH_numeric_qualification_authorized_under_A27", True),
        ("model_and_holdout_boundary", "Tongji_individual_truth_or_scoring_authorized_under_A27", True),
    ],
)
def test_a27_critical_mutations_fail(
    section: str, key: str, mutated: object
) -> None:
    payload = copy.deepcopy(_payload())
    payload[section][key] = mutated
    with pytest.raises(ProtocolA27ValidationError):
        validate_a27_payload(payload)


def test_a27_cannot_claim_a26_final_was_seen_at_freeze() -> None:
    payload = copy.deepcopy(_payload())
    payload["known_at_freeze"]["A26_final_aggregate_seen"] = True
    with pytest.raises(ProtocolA27ValidationError):
        validate_a27_payload(payload)


def test_a27_cannot_overwrite_historical_outputs() -> None:
    payload = copy.deepcopy(_payload())
    correction = payload["pre_model_generic_p100_left_truncation_correction"]
    correction["existing_frozen_outputs_overwritten"] = True
    with pytest.raises(ProtocolA27ValidationError):
        validate_a27_payload(payload)
