"""Validator for the non-effective A35R1 delayed-entry candidate erratum."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any, Mapping

from lifetwin.experiments.q1_protocol_v2_a35_candidate import (
    A34_CHAIN_SHA256,
    A34_EFFECTIVE_MANIFEST,
    A34_MANIFEST_SHA256,
    A35_CANDIDATE_JSON,
    A35_CANDIDATE_MD,
    validate_a35_candidate_payload,
)


PROTOCOL_DIRECTORY = Path("research/early_cycle_shift/q1_protocol_v2")
A35R1_CANDIDATE_JSON = PROTOCOL_DIRECTORY / (
    "PROTOCOL_V2_1_AMENDMENT_A35R1_DELAYED_ENTRY_AND_INSPECTION_PROCESS_"
    "CANDIDATE_ERRATUM_20260824.json"
)
A35R1_CANDIDATE_MD = PROTOCOL_DIRECTORY / (
    "PROTOCOL_V2_1_AMENDMENT_A35R1_DELAYED_ENTRY_AND_INSPECTION_PROCESS_"
    "CANDIDATE_ERRATUM_20260824.md"
)
A35_CANDIDATE_JSON_SHA256 = (
    "49c89f6247ebe8629c5ec715578652817ba6d806e40ef0aae87c78bf2278304e"
)
A35_CANDIDATE_MD_SHA256 = (
    "680863f70e91c5347784642f3a4b8193cf6625ef07e393bc001e524e91d48893"
)

ENTRY_FIELDS = (
    "entry_mode",
    "entry_absolute_coordinate",
    "entry_remaining_coordinate",
    "left_risk_confirmation_anchor_coordinate",
    "right_risk_confirmation_anchor_coordinate",
)


class ProtocolA35R1CandidateValidationError(ValueError):
    """Raised when the non-effective A35R1 candidate erratum drifts."""


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def _equal(actual: Any, expected: Any, label: str) -> None:
    if actual != expected:
        raise ProtocolA35R1CandidateValidationError(f"A35R1 candidate {label} drifted")


def _mapping(value: Any, label: str) -> Mapping[str, Any]:
    if not isinstance(value, Mapping):
        raise ProtocolA35R1CandidateValidationError(
            f"A35R1 candidate {label} must be a mapping"
        )
    return value


def _exact_mapping(actual: Any, expected: Mapping[str, Any], label: str) -> None:
    mapping = _mapping(actual, label)
    if set(mapping) != set(expected) or dict(mapping) != dict(expected):
        raise ProtocolA35R1CandidateValidationError(f"A35R1 candidate {label} drifted")


def validate_a35r1_candidate_payload(payload: Mapping[str, Any]) -> None:
    """Validate every decision-bearing A35R1 field without data access."""

    expected_top_level = {
        "schema_version",
        "protocol_candidate_id",
        "candidate_created_at",
        "classification",
        "status",
        "timing_and_predecessor_boundary",
        "superseded_candidate_binding",
        "implementation_hash_boundary",
        "defect_and_correction",
        "required_endpoint_entry_fields",
        "entry_mode_contract",
        "time_origin_and_likelihood_contract",
        "training_and_scoring_implementation_requirements",
        "synthetic_tests_required_before_any_source_execution",
        "inspection_and_coarsening_contract",
        "output_schema_erratum",
        "candidate_only_boundary",
    }
    if set(payload) != expected_top_level:
        raise ProtocolA35R1CandidateValidationError(
            "A35R1 candidate top-level keys drifted"
        )
    _equal(
        payload.get("schema_version"),
        "lifetwin.q1_protocol_v2_1.a35r1_candidate_erratum.v0.1",
        "schema version",
    )
    _equal(
        payload.get("protocol_candidate_id"),
        "LIFETWIN_Q1_V2_1_A35R1_CANDIDATE_20260824",
        "candidate ID",
    )
    _equal(payload.get("candidate_created_at"), "2026-08-24T23:10:16+08:00", "time")
    _equal(
        payload.get("classification"),
        "forward_candidate_erratum_for_sparse_landmark_delayed_entry_and_"
        "inspection_process",
        "classification",
    )
    _equal(
        payload.get("status"),
        "candidate_only_not_effective_no_receipt_no_execution",
        "status",
    )
    _exact_mapping(
        payload.get("timing_and_predecessor_boundary"),
        {
            "candidate_created_while_A34_running": True,
            "A34_result_not_seen": True,
            "A34_result_manifest_or_payload_opened": False,
            "A34_terminal_status_at_candidate_creation": (
                "running_no_COMPLETE_or_FAILED_marker"
            ),
            "A34_effective_protocol_chain_sha256": A34_CHAIN_SHA256,
            "not_effective_until_A34_atomic_close_and_forward_receipt": True,
            "A34_outcome_may_change_A35R1_rules": False,
            "A34_process_may_be_stopped_restarted_or_modified_by_A35R1": False,
        },
        "timing boundary",
    )
    _exact_mapping(
        payload.get("superseded_candidate_binding"),
        {
            "superseded_candidate_id": ("LIFETWIN_Q1_V2_1_A35_CANDIDATE_20260824"),
            "superseded_candidate_json_path": A35_CANDIDATE_JSON.as_posix(),
            "superseded_candidate_json_sha256": A35_CANDIDATE_JSON_SHA256,
            "superseded_candidate_md_path": A35_CANDIDATE_MD.as_posix(),
            "superseded_candidate_md_sha256": A35_CANDIDATE_MD_SHA256,
            "A35_original_candidate_status": ("superseded_before_effective_by_A35R1"),
            "A35_original_candidate_overwritten": False,
            "A35_original_candidate_may_be_made_effective_without_A35R1": False,
            "all_nonconflicting_A35_source_order_variant_ITT_identity_flow_"
            "support_and_No_Go_rules_inherited": True,
        },
        "superseded candidate binding",
    )
    _exact_mapping(
        payload.get("implementation_hash_boundary"),
        {
            "A35_pure_kernel_hash_is_historical_candidate_evidence_not_a_final_"
            "delayed_entry_implementation_lock": True,
            "corrected_endpoint_kernel_hash": "pending_not_locked",
            "corrected_time_origin_hash": "pending_not_locked",
            "corrected_AFT_hash": "pending_not_locked",
            "corrected_discrete_time_hash": "pending_not_locked",
            "corrected_per_row_scoring_hash": "pending_not_locked",
            "final_implementation_hashes_may_be_bound_only_after_forward_code_"
            "correction_tests_and_A34_atomic_close": True,
        },
        "implementation hash boundary",
    )
    _exact_mapping(
        payload.get("defect_and_correction"),
        {
            "defect": (
                "sparse_two_sided_above_risk_confirmation_uses_the_first_post_"
                "p100_anchor_as_delayed_entry_but_A35_did_not_require_a_row_"
                "specific_entry_denominator"
            ),
            "scientific_consequence_if_uncorrected": (
                "treating_a_cell_as_at_risk_from_p100_when_risk_was_only_"
                "confirmed_at_a_later_RPT_anchor_biases_interval_and_right_"
                "censor_likelihoods"
            ),
            "exact_p100_entry_remaining_coordinate": 0,
            "two_sided_sparse_entry_remaining_rule": (
                "right_risk_confirmation_anchor_coordinate_minus_landmark_coordinate"
            ),
            "future_observations_used_to_confirm_delayed_entry_may_become_"
            "prediction_features": False,
            "A35_source_order_thresholds_variants_ITT_counts_and_terminal_flow_"
            "changed": False,
        },
        "defect correction",
    )
    _equal(
        payload.get("required_endpoint_entry_fields"),
        list(ENTRY_FIELDS),
        "entry fields",
    )
    _exact_mapping(
        payload.get("entry_mode_contract"),
        {
            "exact_p100": {
                "entry_mode": "exact_p100_entry",
                "entry_absolute_coordinate": 100,
                "entry_remaining_coordinate": 0,
                "left_risk_confirmation_anchor_coordinate": 100,
                "right_risk_confirmation_anchor_coordinate": 100,
                "applies_to": [
                    "MICHIGAN_BATTERY_LAB_NMC",
                    "MATR_A123_FASTCHARGE",
                    "UCONN_ISU_ILCC_AGING_when_an_exact_qualified_RPT_at_p100_"
                    "is_above_variant_threshold",
                ],
            },
            "sparse_two_sided_above": {
                "entry_mode": "sparse_two_sided_delayed_entry",
                "entry_absolute_coordinate_rule": (
                    "right_risk_confirmation_anchor_coordinate"
                ),
                "entry_remaining_coordinate_rule": (
                    "right_risk_confirmation_anchor_coordinate_minus_100"
                ),
                "left_anchor_rule": (
                    "left_risk_confirmation_anchor_coordinate_less_than_100"
                ),
                "right_anchor_rule": (
                    "right_risk_confirmation_anchor_coordinate_greater_than_100"
                ),
                "both_anchor_capacities_must_be_above_variant_threshold": True,
                "applies_to": [
                    "UCONN_ISU_ILCC_AGING_without_an_exact_qualified_RPT_at_p100"
                ],
            },
            "excluded_cell_entry_fields": "null_and_not_scoreable",
            "at_risk_cell_entry_fields_must_be_complete": True,
        },
        "entry modes",
    )
    _exact_mapping(
        payload.get("time_origin_and_likelihood_contract"),
        {
            "primary_model_time_basis": "remaining_coordinate_from_p100",
            "absolute_to_remaining_rule": (
                "remaining_coordinate_equals_absolute_coordinate_minus_100"
            ),
            "entry_event_and_censor_coordinates_must_share_one_declared_basis": True,
            "event_order_constraint": (
                "entry_E_less_than_or_equal_to_left_L_less_than_right_R"
            ),
            "right_censor_order_constraint": ("entry_E_less_than_or_equal_to_censor_C"),
            "event_conditional_probability": "(S(L)-S(R))/S(E)",
            "event_negative_log_likelihood": "-log((S(L)-S(R))/S(E))",
            "right_censor_conditional_probability": "S(C)/S(E)",
            "right_censor_negative_log_likelihood": "-log(S(C)/S(E))",
            "exact_p100_remaining_basis_requires_S_at_zero_equal_one": True,
            "numerator_and_denominator_use_same_fitted_survival_function_and_time_"
            "basis": True,
            "single_prelocked_numerical_epsilon_for_all_models_sources_and_rows_"
            "required": True,
            "unconditional_p100_likelihood_for_sparse_delayed_entry_forbidden": True,
        },
        "likelihood contract",
    )
    _exact_mapping(
        payload.get("training_and_scoring_implementation_requirements"),
        {
            "interval_AFT_training_must_accept_row_specific_entry": True,
            "discrete_time_training_must_accept_row_specific_entry": True,
            "per_row_interval_scoring_must_accept_row_specific_entry": True,
            "right_censor_scoring_must_accept_row_specific_entry": True,
            "time_origin_conversion_must_emit_and_validate_both_absolute_and_"
            "remaining_entry": True,
            "source_family_equal_weighting_requirement_inherited": True,
            "LODO_source_isolation_requirement_inherited": True,
            "entry_or_inspection_gap_from_post_p100_may_be_used_as_prefix_"
            "prediction_feature": False,
            "implementation_lock_and_synthetic_delayed_entry_tests_required_"
            "before_source_execution": True,
            "training_authorized_under_A35R1": False,
            "holdout_scoring_authorized_under_A35R1": False,
        },
        "training/scoring requirements",
    )
    _equal(
        payload.get("synthetic_tests_required_before_any_source_execution"),
        [
            "exact_p100_entry_has_E_absolute_100_and_E_remaining_0",
            "sparse_two_sided_entry_uses_right_anchor_not_p100",
            "event_conditional_probability_divides_by_S_of_E",
            "right_censor_conditional_probability_divides_by_S_of_E",
            "E_greater_than_L_fails_closed",
            "E_greater_than_C_fails_closed",
            "absolute_and_remaining_coordinate_round_trip_is_exact",
            "changing_entry_while_holding_L_R_or_C_fixed_changes_likelihood",
            "entry_and_inspection_fields_are_absent_from_prefix_features",
            "dense_E_zero_reduces_to_the_standard_remaining_time_likelihood",
        ],
        "synthetic tests",
    )
    _exact_mapping(
        payload.get("inspection_and_coarsening_contract"),
        {
            "primary_assumption_name": (
                "coarsening_at_random_conditional_on_frozen_observed_source_and_"
                "prelandmark_covariates"
            ),
            "primary_assumption": (
                "conditional_on_frozen_source_and_prelandmark_covariates_the_"
                "realized_post_p100_inspection_process_is_independent_of_the_"
                "latent_threshold_crossing_time_within_each_observed_interval"
            ),
            "assumption_is_empirically_proven_by_A35R1": False,
            "planned_vs_realized_schedule_audit_required_before_model_"
            "interpretation": True,
            "required_planned_schedule_fields": [
                "source_family_id",
                "documented_or_protocol_planned_inspection_cadence",
                "planned_schedule_provenance",
                "coordinate_and_measurement_class",
            ],
            "required_realized_schedule_aggregates": [
                "qualified_visit_count_distribution",
                "pre_p100_gap_distribution",
                "entry_delay_distribution",
                "post_entry_inspection_gap_distribution",
                "event_interval_width_distribution",
                "missed_or_delayed_visit_count_if_identifiable",
                "right_censor_followup_distribution",
            ],
            "audit_stratification": [
                "source_family",
                "endpoint_variant",
                "entry_mode",
            ],
            "individual_identity_or_outcome_rows_exported_by_schedule_audit": False,
            "realized_post_p100_schedule_or_interval_width_used_as_prediction_"
            "feature": False,
            "source_family_equal_evaluation_and_source_specific_schedule_"
            "reporting_required": True,
            "common_inspection_schedule_coarsening_sensitivity_must_be_frozen_"
            "before_model_results": True,
            "if_CAR_is_implausible_or_schedule_sensitivity_changes_direction": (
                "restrict_claim_to_measurement_process_specific_description_and_"
                "block_pooled_comparability"
            ),
        },
        "inspection/coarsening contract",
    )
    _exact_mapping(
        payload.get("output_schema_erratum"),
        {
            "A35_minimum_endpoint_fields_inherited": True,
            "A35R1_required_entry_fields_added": list(ENTRY_FIELDS),
            "entry_fields_must_appear_in_endpoint_schema_training_manifest_"
            "scoring_manifest_and_family_aggregate_diagnostics": True,
            "entry_fields_do_not_authorize_export_of_plain_cell_identity": True,
        },
        "output schema erratum",
    )
    _exact_mapping(
        payload.get("candidate_only_boundary"),
        {
            "effective_protocol_created": False,
            "protocol_receipt_created": False,
            "effective_manifest_created": False,
            "implementation_lock_created": False,
            "source_data_opened_or_read_by_A35R1_creation": False,
            "A34_or_any_current_pointer_changed": False,
            "training_or_prediction_commitment_or_holdout_scoring_authorized": (False),
            "current_corrected_endpoint_model_ready_development_family_count": 0,
            "current_interval_holdout_family_count": 0,
            "scientific_result_or_JCR_Q1_readiness_created": False,
        },
        "candidate-only boundary",
    )


def validate_protocol_a35r1_candidate(workspace_root: Path) -> dict[str, Any]:
    """Validate A35R1 and its preserved candidate ancestry without source data."""

    root = workspace_root.resolve()
    a35_json_path = root / A35_CANDIDATE_JSON
    a35_md_path = root / A35_CANDIDATE_MD
    _equal(_sha256(a35_json_path), A35_CANDIDATE_JSON_SHA256, "A35 JSON hash")
    _equal(_sha256(a35_md_path), A35_CANDIDATE_MD_SHA256, "A35 MD hash")
    validate_a35_candidate_payload(
        json.loads(a35_json_path.read_text(encoding="utf-8"))
    )

    a34_manifest_path = root / A34_EFFECTIVE_MANIFEST
    _equal(_sha256(a34_manifest_path), A34_MANIFEST_SHA256, "A34 manifest hash")
    a34_manifest = json.loads(a34_manifest_path.read_text(encoding="utf-8"))
    _equal(
        a34_manifest.get("effective_protocol_chain_sha256"),
        A34_CHAIN_SHA256,
        "A34 chain",
    )

    candidate_json_path = root / A35R1_CANDIDATE_JSON
    candidate_md_path = root / A35R1_CANDIDATE_MD
    payload = json.loads(candidate_json_path.read_text(encoding="utf-8"))
    validate_a35r1_candidate_payload(payload)
    markdown = candidate_md_path.read_text(encoding="utf-8")
    for required_text in (
        "while A34 was still",
        "No A34 result, manifest, or payload had been seen",
        "must never become effective by itself",
        "historical candidate evidence only",
        "(S(L) − S(R)) / S(E)",
        "S(C) / S(E)",
        "coarsening at random",
        "training, prediction",
        "remain No-Go",
    ):
        if required_text not in markdown:
            raise ProtocolA35R1CandidateValidationError(
                f"A35R1 markdown boundary missing: {required_text}"
            )

    return {
        "protocol_candidate_id": payload["protocol_candidate_id"],
        "validation_status": "candidate_erratum_validated_not_effective",
        "superseded_A35_candidate_json_sha256": A35_CANDIDATE_JSON_SHA256,
        "candidate_json_sha256": _sha256(candidate_json_path),
        "candidate_md_sha256": _sha256(candidate_md_path),
        "bound_A34_effective_protocol_chain_sha256": A34_CHAIN_SHA256,
        "corrected_implementation_hashes_locked": False,
        "training_authorized": False,
        "holdout_access_or_scoring_authorized": False,
        "data_read_by_validator": False,
        "receipt_or_pointer_written_by_validator": False,
    }
