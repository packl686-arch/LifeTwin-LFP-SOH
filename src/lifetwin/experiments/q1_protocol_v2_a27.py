"""Validation and receipt writer for LifeTwin protocol V2.1/A27."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any, Mapping

from lifetwin.experiments.q1_protocol_v2_a26 import validate_protocol_a26


DIRECTORY = Path("research/early_cycle_shift/q1_protocol_v2")
A27_JSON = DIRECTORY / (
    "PROTOCOL_V2_1_AMENDMENT_A27_STANFORD_NUMERIC_SEMANTIC_"
    "INTERVAL_QUALIFICATION_20260824.json"
)
A27_MD = DIRECTORY / (
    "PROTOCOL_V2_1_AMENDMENT_A27_STANFORD_NUMERIC_SEMANTIC_"
    "INTERVAL_QUALIFICATION_20260824.md"
)
A27_RECEIPT = DIRECTORY / "PROTOCOL_V2_1_AMENDMENT_A27_RECEIPT.json"
A27_MANIFEST = DIRECTORY / "PROTOCOL_V2_1_A27_EFFECTIVE_MANIFEST.json"


class ProtocolA27ValidationError(ValueError):
    """Raised when the frozen A27 numeric/endpoint contract drifts."""


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _require_equal(actual: Any, expected: Any, label: str) -> None:
    if actual != expected:
        raise ProtocolA27ValidationError(f"A27 {label} drifted")


def _require_false(mapping: Mapping[str, Any], keys: tuple[str, ...], label: str) -> None:
    for key in keys:
        if mapping.get(key) is not False:
            raise ProtocolA27ValidationError(f"A27 {label} drifted: {key}")


def _require_true(mapping: Mapping[str, Any], keys: tuple[str, ...], label: str) -> None:
    for key in keys:
        if mapping.get(key) is not True:
            raise ProtocolA27ValidationError(f"A27 {label} drifted: {key}")


def validate_a27_payload(payload: Mapping[str, Any]) -> None:
    _require_equal(
        payload.get("timing_class"),
        "during_A26_execution_after_member20_progress_pre_A26_final_aggregate_"
        "pre_Stanford_numeric_access_pre_interval_support_pre_model_lock",
        "timing disclosure",
    )
    known = payload.get("known_at_freeze", {})
    _require_true(
        known,
        (
            "A25_execution_completed",
            "A26_execution_started",
            "existing_generic_endpoint_helper_only_checks_exact_p100_capacity_not_pre_p100_first_crossing",
        ),
        "known-at-freeze positive disclosure",
    )
    _require_false(
        known,
        (
            "A26_final_aggregate_seen",
            "A26_completion_marker_seen",
            "Stanford_numeric_values_seen",
            "Stanford_endpoint_or_support_counts_seen",
            "Stanford_model_or_holdout_result_seen",
            "MATR_and_ISU_pre_p100_crossing_audit_seen",
        ),
        "known-at-freeze unseen disclosure",
    )
    for key, expected in {
        "A26_last_seen_completed_member_ordinal": 20,
        "A26_expected_member_count": 181,
        "Michigan_post_result_read_only_primary80_pre_p100_crossing_audit_count": 0,
        "Michigan_audit_denominator": 40,
        "current_analysis_eligible_comparable_development_family_count": 3,
        "current_effective_holdout_family_count": 0,
    }.items():
        _require_equal(known.get(key), expected, f"known-at-freeze {key}")

    prerequisite = payload.get("execution_prerequisites", {})
    _require_true(
        prerequisite,
        (
            "A26_must_atomically_complete",
            "A26_edge_path_alias_gate_must_pass",
            "A26_callsite_dependency_gate_must_have_zero_unresolved_callsites",
            "A26_output_and_completion_hashes_must_be_bound_before_A27_implementation_lock",
        ),
        "execution prerequisite",
    )
    for key, expected in {
        "archive_path": "D:/LFPData/BatteryLife_v11_Stanford_processed/Stanford.zip",
        "archive_size_bytes": 6534047028,
        "archive_sha256": (
            "0b79cbec6b28adebb0511df60f28cc8e9bf88eb13101cd660a744112de1e2548"
        ),
        "expected_processed_member_count": 181,
        "cohort_policy": "all_181_regular_processed_members_intention_to_qualify",
        "member_level_semantic_failure_action": (
            "fail_entire_run_without_selective_member_removal"
        ),
    }.items():
        _require_equal(prerequisite.get(key), expected, f"prerequisite {key}")

    safe = payload.get("safe_numeric_interpreter_contract", {})
    _require_false(
        safe,
        (
            "pickle_load_or_equivalent_object_deserialization_allowed",
            "GLOBAL_STACK_GLOBAL_REDUCE_NEWOBJ_NEWOBJ_EX_BUILD_OBJ_INST_executed",
            "network_access_allowed",
            "third_party_BatteryLife_train_val_test_split_fields_allowed_in_numeric_release",
            "imported_life_cycle_life_RUL_or_future_length_labels_allowed",
            "member_paths_raw_cell_tokens_or_original_identity_exported",
        ),
        "safe interpreter boundary",
    )
    _require_true(
        safe,
        (
            "streaming_nonexecuting_pickle_opcode_interpreter_required",
            "A26_exact_edge_path_schema_and_callsite_contract_inherited",
            "all_numeric_values_must_be_real_finite_and_non_boolean",
        ),
        "safe interpreter requirement",
    )

    coordinate = payload.get("coordinate_and_measurement_contract", {})
    for key, expected in {
        "source_family_id": "STANFORD_PROCESSED_SELECTED_181",
        "evidence_role": "development_only_processed_selected_cohort_sensitivity",
        "selection_boundary": "181_of_186_processed_selection_mechanism_unresolved",
        "coordinate_class": "BatteryLife_v11_processed_one_based_cycle_data_sequence",
        "measurement_class": (
            "BatteryLife_v11_processed_standardized_aging_"
            "discharge_capacity_per_recorded_cycle"
        ),
        "canonical_cycle_coordinate": "one_based_position_in_stored_cycle_data_sequence",
        "stored_cycle_number_role": "diagnostic_only_not_sort_fill_renumber_or_interpolate",
        "required_aligned_cycle_arrays": [
            "current_in_A",
            "voltage_in_V",
            "charge_capacity_in_Ah",
            "discharge_capacity_in_Ah",
            "time_in_s",
        ],
        "required_array_properties": "exact_list_nonempty_equal_length_finite_numeric",
        "per_cycle_capacity_definition": (
            "maximum_finite_nonnegative_discharge_capacity_in_Ah_"
            "within_that_stored_cycle_record"
        ),
        "nominal_capacity_expected_Ah": 0.24,
        "nominal_capacity_absolute_tolerance_Ah": 1e-12,
    }.items():
        _require_equal(coordinate.get(key), expected, f"coordinate contract {key}")
    _require_false(
        coordinate,
        ("population_representativeness_claim_allowed", "future_observations_allowed_in_p100_features"),
        "coordinate evidence boundary",
    )
    _require_true(coordinate, ("cycle_records_must_be_nonempty",), "cycle contract")

    endpoint = payload.get("reference_and_endpoint_contract", {})
    for key, expected in {
        "landmark_coordinate": 100,
        "primary_reference_capacity_Ah": (
            "median_per_cycle_capacity_for_sequence_coordinates_1_through_10"
        ),
        "minimum_valid_reference_observations": 5,
        "reference_sensitivity_capacity_Ah": 0.24,
        "primary_threshold_fraction": 0.8,
        "secondary_threshold_fractions": [0.79, 0.81],
        "primary_p100_left_truncation_rule": (
            "no_primary_first_crossing_at_or_before_coordinate_100_and_"
            "exact_coordinate_100_capacity_above_threshold"
        ),
        "threshold_variant_left_truncation_rule": (
            "for_each_threshold_no_same_variant_first_crossing_at_or_before_100_"
            "and_exact_100_capacity_above_that_threshold"
        ),
        "persistence_variant_left_truncation_rule": (
            "no_persistence_confirmed_crossing_at_or_before_100_and_exact_100_"
            "capacity_above_primary_threshold"
        ),
        "pre_p100_crossing_then_recovery_action": (
            "exclude_from_that_variant_p100_risk_set_and_count_explicitly"
        ),
    }.items():
        _require_equal(endpoint.get(key), expected, f"endpoint contract {key}")
    _require_true(
        endpoint,
        ("exact_p100_record_required", "post_p100_followup_required"),
        "endpoint requirement",
    )
    _require_false(
        endpoint,
        (
            "interpolation_extrapolation_smoothing_monotonic_repair_allowed",
            "crossing_landmark_interval_allowed_in_standard_p100_risk_set",
        ),
        "endpoint prohibition",
    )

    qualification = payload.get("qualification_and_output_contract", {})
    for key, expected in {
        "minimum_primary_p100_at_risk_cells": 25,
        "minimum_primary_interval_event_cells": 25,
        "support_family_count_increment_if_pass": 1,
        "analysis_eligible_comparable_development_count_increment_if_pass": 1,
        "holdout_family_count_increment": 0,
    }.items():
        _require_equal(qualification.get(key), expected, f"qualification {key}")
    _require_true(
        qualification,
        (
            "prefix_and_endpoint_outputs_must_be_physically_separate",
            "support_gate_pass_does_not_equal_measurement_comparability_model_accuracy_or_external_validation",
        ),
        "output separation",
    )
    _require_false(
        qualification,
        (
            "thresholds_may_be_lowered_after_result",
            "prefix_output_may_contain_followup_length_event_bounds_censor_status_or_future_statistics",
            "raw_trace_or_original_cell_ID_export_allowed",
        ),
        "qualification prohibition",
    )

    correction = payload.get("pre_model_generic_p100_left_truncation_correction", {})
    _require_equal(
        correction.get("applies_to"),
        ["Michigan", "MATR", "ISU-ILCC", "Stanford"],
        "generic correction source set",
    )
    _require_false(
        correction,
        (
            "existing_frozen_outputs_overwritten",
            "existing_results_reinterpreted_as_corrected_without_audit",
        ),
        "historical correction boundary",
    )
    _require_true(
        correction,
        (
            "MATR_and_ISU_audits_required",
            "Michigan_zero_of_40_read_only_finding_must_receive_hashed_reproducible_receipt",
            "direction_of_change_may_not_be_used_for_model_or_endpoint_selection",
        ),
        "pre-model correction requirement",
    )

    model = payload.get("model_and_holdout_boundary", {})
    _require_false(
        model,
        (
            "training_authorized_under_A27",
            "model_selection_authorized_under_A27",
            "RWTH_numeric_qualification_authorized_under_A27",
            "Tongji_individual_truth_or_scoring_authorized_under_A27",
            "holdout_prediction_commitment_authorized_under_A27",
            "holdout_scoring_authorized_under_A27",
        ),
        "model and holdout boundary",
    )


def validate_protocol_a27(workspace_root: Path) -> dict[str, Any]:
    root = workspace_root.resolve()
    parent = validate_protocol_a26(root)
    payload = json.loads((root / A27_JSON).read_text(encoding="utf-8"))
    validate_a27_payload(payload)
    _require_equal(
        payload.get("parent_effective_protocol_chain_sha256"),
        parent["effective_protocol_chain_sha256"],
        "parent chain",
    )
    files = {
        A27_JSON.as_posix(): _sha256(root / A27_JSON),
        A27_MD.as_posix(): _sha256(root / A27_MD),
    }
    bundle = hashlib.sha256(
        json.dumps(files, sort_keys=True, separators=(",", ":")).encode()
    ).hexdigest()
    effective = hashlib.sha256(
        json.dumps(
            {"parent": parent["effective_protocol_chain_sha256"], "A27": bundle},
            sort_keys=True,
            separators=(",", ":"),
        ).encode()
    ).hexdigest()
    return {
        "protocol_id": "LIFETWIN_Q1_V2_1_A27_20260824",
        "decision": (
            "after_A26_pass_run_one_181_member_nonexecuting_numeric_semantic_"
            "and_interval_support_qualification_before_any_model_lock"
        ),
        "parent_effective_protocol_chain_sha256": parent[
            "effective_protocol_chain_sha256"
        ],
        "amendment_a27_bundle_sha256": bundle,
        "effective_protocol_chain_sha256": effective,
        "files": files,
        "assertions": {
            "frozen_before_A26_final_aggregate": True,
            "A26_pass_required_before_numeric_access": True,
            "all_181_members_ITT": True,
            "p100_left_truncation_explicit": True,
            "prefix_endpoint_physical_separation": True,
            "source_support_gate": "25_at_risk_and_25_interval_events",
            "training_authorized": False,
            "holdout_numeric_access_or_scoring_authorized": False,
        },
    }


def write_protocol_a27_receipts(workspace_root: Path) -> dict[str, Any]:
    root = workspace_root.resolve()
    result = validate_protocol_a27(root)
    (root / A27_RECEIPT).write_text(
        json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    manifest = {
        "protocol_id": result["protocol_id"],
        "effective_protocol_chain_sha256": result["effective_protocol_chain_sha256"],
        "parent_effective_protocol_chain_sha256": result[
            "parent_effective_protocol_chain_sha256"
        ],
        "amendment_a27_bundle_sha256": result["amendment_a27_bundle_sha256"],
        "run_id": "STANFORD_NUMERIC_SEMANTIC_INTERVAL_QUALIFICATION_V2_1_A27_A1",
        "A26_atomic_pass_required_before_A27_implementation_or_execution": True,
        "all_181_members_intention_to_qualify": True,
        "minimum_primary_p100_at_risk_cells": 25,
        "minimum_primary_interval_event_cells": 25,
        "numeric_semantic_access_authorized_only_after_A26_pass": True,
        "training_authorized": False,
        "holdout_numeric_access_or_scoring_authorized": False,
    }
    (root / A27_MANIFEST).write_text(
        json.dumps(manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    return result
