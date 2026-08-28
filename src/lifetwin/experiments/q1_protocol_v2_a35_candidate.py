"""Pure validator for the non-effective LifeTwin V2.1/A35 candidate.

The validator reads only the candidate and its explicitly bound planning,
algorithm, and A34 protocol-chain files.  It does not read a source dataset,
write a receipt, create an effective manifest, or update a current pointer.
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any, Mapping

from lifetwin.data.multi_source_left_truncation import (
    DENSE_EXACT_P100,
    SPARSE_RPT_EXACT_OR_BRACKET,
    STAGE_DENOMINATORS,
    STANDARD_VARIANTS,
    TERMINAL_REASONS,
)


PROTOCOL_DIRECTORY = Path("research/early_cycle_shift/q1_protocol_v2")
OUTPUT_DIRECTORY = Path("research/early_cycle_shift/q1_v2_outputs")
A35_CANDIDATE_JSON = PROTOCOL_DIRECTORY / (
    "PROTOCOL_V2_1_AMENDMENT_A35_DEVELOPMENT_P100_LEFT_TRUNCATION_"
    "RECERTIFICATION_CANDIDATE_20260824.json"
)
A35_CANDIDATE_MD = PROTOCOL_DIRECTORY / (
    "PROTOCOL_V2_1_AMENDMENT_A35_DEVELOPMENT_P100_LEFT_TRUNCATION_"
    "RECERTIFICATION_CANDIDATE_20260824.md"
)
INPUT_PLAN_JSON = OUTPUT_DIRECTORY / (
    "DEVELOPMENT_P100_LEFT_TRUNCATION_RECERTIFICATION_INPUT_PLAN_20260824.json"
)
INPUT_PLAN_MD = OUTPUT_DIRECTORY / (
    "DEVELOPMENT_P100_LEFT_TRUNCATION_RECERTIFICATION_INPUT_PLAN_20260824.md"
)
A34_EFFECTIVE_MANIFEST = (
    PROTOCOL_DIRECTORY / "PROTOCOL_V2_1_A34_EFFECTIVE_MANIFEST.json"
)
PURE_KERNEL = Path("src/lifetwin/data/multi_source_left_truncation.py")

A34_CHAIN_SHA256 = "eb383af6f0b29304e9ca12912d45e4ade248919584bb141e15ff7db6553326f9"
A34_MANIFEST_SHA256 = "f394e308f84eb5997758a0da8a762bf9ff8c4e7752b71bd6b94cf863a6637052"
INPUT_PLAN_JSON_SHA256 = (
    "d4381171e1aac88ebb59b3edf454b2d619523f98c223ee6563a6be91c01e2a0c"
)
INPUT_PLAN_MD_SHA256 = (
    "844c5779aae3a808d14591092cdb1e8d1f5f3da3c598e2caad7ca537d30fae7b"
)
PURE_KERNEL_SHA256 = "4df144bd9da30a0391a78c6e8c39534c92a5e49ca11b49032e6d767525505a46"

SOURCE_ORDER = (
    "MICHIGAN_BATTERY_LAB_NMC",
    "MATR_A123_FASTCHARGE",
    "UCONN_ISU_ILCC_AGING",
)
RUN_IDS = {
    "MICHIGAN_BATTERY_LAB_NMC": (
        "MICHIGAN_P100_LEFT_TRUNCATION_RECERTIFICATION_V2_1_A35_A1"
    ),
    "MATR_A123_FASTCHARGE": ("MATR_P100_LEFT_TRUNCATION_RECERTIFICATION_V2_1_A35_A1"),
    "UCONN_ISU_ILCC_AGING": ("ISU_P100_LEFT_TRUNCATION_RECERTIFICATION_V2_1_A35_A1"),
}
ITT_COUNTS = {
    "MICHIGAN_BATTERY_LAB_NMC": 40,
    "MATR_A123_FASTCHARGE": 135,
    "UCONN_ISU_ILCC_AGING": 251,
}


class ProtocolA35CandidateValidationError(ValueError):
    """Raised when the non-effective A35 candidate contract drifts."""


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def _equal(actual: Any, expected: Any, label: str) -> None:
    if actual != expected:
        raise ProtocolA35CandidateValidationError(f"A35 candidate {label} drifted")


def _mapping(value: Any, label: str) -> Mapping[str, Any]:
    if not isinstance(value, Mapping):
        raise ProtocolA35CandidateValidationError(
            f"A35 candidate {label} must be a mapping"
        )
    return value


def _exact_keys(mapping: Mapping[str, Any], expected: set[str], label: str) -> None:
    if set(mapping) != expected:
        raise ProtocolA35CandidateValidationError(f"A35 candidate {label} keys drifted")


def _exact_mapping(actual: Any, expected: Mapping[str, Any], label: str) -> None:
    mapping = _mapping(actual, label)
    _exact_keys(mapping, set(expected), label)
    _equal(dict(mapping), dict(expected), label)


def _expected_variants() -> list[dict[str, Any]]:
    return [
        {
            "endpoint_variant_id": variant_id,
            "threshold_fraction": threshold,
            "persistence_required": persistence,
        }
        for variant_id, threshold, persistence in STANDARD_VARIANTS
    ]


def _expected_source_rules() -> list[dict[str, Any]]:
    return [
        {
            "source_family_id": "MICHIGAN_BATTERY_LAB_NMC",
            "execution_order": 1,
            "evidence_role": (
                "post_result_mechanical_development_correction_not_confirmation"
            ),
            "ITT_physical_cell_count": 40,
            "input_mode": (
                "hash_locked_released_visit_rows_without_raw_archive_reopen"
            ),
            "input_paths": [
                "research/early_cycle_shift/q1_v2_outputs/"
                "michigan_formation_qualification_v2_a1/"
                "capacity_observations_development_only.csv",
                "research/early_cycle_shift/q1_v2_outputs/"
                "michigan_formation_qualification_v2_a1/"
                "cell_qualification_development_only.csv",
            ],
            "landmark_mode": DENSE_EXACT_P100,
            "landmark_coordinate": 100,
            "event_search_start_coordinate": 11,
            "measurement_class": (
                "BatteryLife_v11_published_standardized_discharge_capacity"
            ),
            "coordinate_class": (
                "BatteryLife_v11_published_standardized_post_cleaning_cycle_coordinate"
            ),
            "reference_rule": (
                "median_of_eligible_capacities_at_exact_positions_1_through_10"
            ),
            "reference_completeness_rule": "10_of_10_exact_positions_required",
            "raw_development_archive_reread_required": False,
            "all_40_ITT_cells_retained_in_every_variant_flow": True,
            "interpolation_extrapolation_smoothing_or_monotonic_repair_allowed": (
                False
            ),
        },
        {
            "source_family_id": "MATR_A123_FASTCHARGE",
            "execution_order": 2,
            "evidence_role": ("post_result_development_correction_not_confirmation"),
            "ITT_physical_cell_count": 135,
            "input_mode": (
                "hash_locked_reread_of_all_140_BEEP_structure_JSON_segments"
            ),
            "input_paths": [
                "all_140_hash_locked_BEEP_structure_JSON_segments",
                "research/early_cycle_shift/MATR_CAMPAIGN_ASSIGNMENT_V0.csv",
                "research/early_cycle_shift/MATR_FASTCHARGE_SNAPSHOT_MANIFEST_V0.json",
            ],
            "landmark_mode": DENSE_EXACT_P100,
            "landmark_coordinate": 100,
            "event_search_start_coordinate": 1,
            "measurement_class": (
                "BEEP_summary_per_recorded_cycle_discharge_capacity_Ah"
            ),
            "coordinate_class": (
                "one_based_chronological_concatenated_BEEP_summary_position"
            ),
            "reference_rule": "published_fixed_nominal_1p1_Ah",
            "reference_completeness_rule": "fixed_nominal_reference_available",
            "raw_development_archive_reread_required": True,
            "all_135_ITT_cells_retained_in_every_variant_flow": True,
            "cycles_interpolated_payload_must_remain_unparsed": True,
            "interpolation_extrapolation_smoothing_or_monotonic_repair_allowed": (
                False
            ),
        },
        {
            "source_family_id": "UCONN_ISU_ILCC_AGING",
            "execution_order": 3,
            "evidence_role": ("post_result_development_correction_not_confirmation"),
            "ITT_physical_cell_count": 251,
            "input_mode": (
                "hash_locked_paired_streaming_reread_of_Cycling_and_RPT_archives"
            ),
            "input_paths": [
                "D:/LFPData/ISU_ILCC_Figshare_v2_raw/Cycling_json.zip",
                "D:/LFPData/ISU_ILCC_Figshare_v2_raw/RPT_json.zip",
                "research/early_cycle_shift/ISU_ILCC_RAW_ARCHIVE_SNAPSHOT_V0.json",
                "research/early_cycle_shift/ISU_ILCC_RAW_ARCHIVE_INVENTORY_V1.json",
            ],
            "landmark_mode": SPARSE_RPT_EXACT_OR_BRACKET,
            "landmark_coordinate": 100,
            "event_search_start_coordinate": 1,
            "measurement_class": "raw_sparse_RPT_C5_discharge_capacity_Ah",
            "coordinate_class": (
                "RPT_timestamp_mapped_to_documented_raw_cycling_position"
            ),
            "reference_rule": "published_rated_0p25_Ah",
            "reference_completeness_rule": "fixed_rated_reference_available",
            "raw_development_archive_reread_required": True,
            "all_251_ITT_cells_retained_in_every_variant_flow": True,
            "exact_or_two_sided_above_risk_confirmation_required": True,
            "inspection_interval_width_distribution_required": True,
            "manufactured_exact_p100_observation_allowed": False,
            "interpolation_extrapolation_smoothing_or_monotonic_repair_allowed": (
                False
            ),
        },
    ]


def validate_a35_candidate_payload(payload: Mapping[str, Any]) -> None:
    """Validate all decision-bearing fields without reading source data."""

    _exact_keys(
        payload,
        {
            "schema_version",
            "protocol_candidate_id",
            "candidate_created_at",
            "classification",
            "status",
            "timing_and_predecessor_boundary",
            "bound_planning_and_algorithm_evidence",
            "candidate_only_boundary",
            "fixed_execution_contract",
            "standard_endpoint_variants",
            "variant_lock",
            "identity_and_ITT_contract",
            "mutually_exclusive_flow_contract",
            "source_rules",
            "support_comparability_and_training_boundary",
            "future_execution_output_contract",
            "claim_boundary",
        },
        "top-level",
    )
    _equal(
        payload.get("schema_version"),
        "lifetwin.q1_protocol_v2_1.a35_candidate.v0.1",
        "schema version",
    )
    _equal(
        payload.get("protocol_candidate_id"),
        "LIFETWIN_Q1_V2_1_A35_CANDIDATE_20260824",
        "candidate ID",
    )
    _equal(payload.get("candidate_created_at"), "2026-08-24T23:02:35+08:00", "time")
    _equal(
        payload.get("classification"),
        "prospective_candidate_for_post_result_development_only_p100_left_"
        "truncation_recertification",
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
            "A34_effective_manifest_path": A34_EFFECTIVE_MANIFEST.as_posix(),
            "A34_effective_manifest_sha256": A34_MANIFEST_SHA256,
            "not_effective_until_A34_atomic_close_and_forward_receipt": True,
            "A34_outcome_may_change_A35_source_order_thresholds_variants_or_rules": (
                False
            ),
            "A34_process_may_be_stopped_restarted_or_modified_by_this_candidate": (
                False
            ),
        },
        "timing boundary",
    )
    _exact_mapping(
        payload.get("bound_planning_and_algorithm_evidence"),
        {
            "input_plan_json_path": INPUT_PLAN_JSON.as_posix(),
            "input_plan_json_sha256": INPUT_PLAN_JSON_SHA256,
            "input_plan_md_path": INPUT_PLAN_MD.as_posix(),
            "input_plan_md_sha256": INPUT_PLAN_MD_SHA256,
            "pure_left_truncation_kernel_path": PURE_KERNEL.as_posix(),
            "pure_left_truncation_kernel_sha256_at_candidate_creation": (
                PURE_KERNEL_SHA256
            ),
            "kernel_reference_is_not_an_implementation_lock_or_execution_"
            "authorization": True,
        },
        "bound evidence",
    )
    _exact_mapping(
        payload.get("candidate_only_boundary"),
        {
            "effective_protocol_created": False,
            "protocol_receipt_created": False,
            "effective_manifest_created": False,
            "implementation_lock_created": False,
            "source_adapter_implemented": False,
            "source_data_opened_or_read_by_candidate_creation": False,
            "endpoint_recertification_executed": False,
            "A34_or_any_current_pointer_changed": False,
            "training_authorized": False,
            "holdout_access_prediction_commitment_or_scoring_authorized": False,
            "Tongji_RWTH_or_other_holdout_accessed": False,
        },
        "candidate-only boundary",
    )
    _exact_mapping(
        payload.get("fixed_execution_contract"),
        {
            "source_family_order": list(SOURCE_ORDER),
            "attempt_each_source_once_in_fixed_order": True,
            "a_source_failure_must_be_preserved_and_cannot_be_retried_under_same_"
            "run_id": True,
            "earlier_source_results_may_change_later_source_rules": False,
            "earlier_source_results_may_change_thresholds_variants_references_or_"
            "support_gate": False,
            "continue_to_next_source_after_prior_scientific_failure_if_execution_"
            "remains_safe": True,
            "all_inputs_are_previously_opened_development_sources": True,
            "holdout_sources_in_execution_contract": [],
            "run_ids": RUN_IDS,
        },
        "execution contract",
    )
    _equal(
        payload.get("standard_endpoint_variants"),
        _expected_variants(),
        "standard variants",
    )
    _exact_mapping(
        payload.get("variant_lock"),
        {
            "exactly_four_standard_variants_required_for_every_ITT_cell": True,
            "variant_specific_risk_sets_and_flows_required": True,
            "result_dependent_threshold_variant_persistence_or_reference_changes_"
            "forbidden": True,
            "interpolation_extrapolation_smoothing_monotonic_repair_or_"
            "manufactured_landmark_forbidden": True,
            "additional_reference_sensitivity_executed_under_A35": False,
        },
        "variant lock",
    )
    _exact_mapping(
        payload.get("identity_and_ITT_contract"),
        {
            "one_row_per_physical_cell_per_standard_variant": True,
            "all_source_ITT_cells_must_receive_one_mutually_exclusive_terminal_"
            "reason_per_variant": True,
            "future_endpoint_identity_field": "anonymous_cell_key",
            "future_endpoint_rows_may_export_plain_cell_id_or_physical_cell_id": (
                False
            ),
            "anonymous_key_algorithm": (
                "HMAC_SHA256_over_source_family_id_and_normalized_physical_cell_id"
            ),
            "run_salt_requirement": (
                "new_32_byte_random_salt_created_after_forward_receipt_before_"
                "source_access_with_only_salt_sha256_exported"
            ),
            "same_physical_cell_has_same_anonymous_key_across_four_variants_"
            "within_source_run": True,
            "source_ITT_physical_cell_counts": ITT_COUNTS,
        },
        "identity and ITT contract",
    )
    _exact_mapping(
        payload.get("mutually_exclusive_flow_contract"),
        {
            "terminal_reason_priority": list(TERMINAL_REASONS),
            "stage_denominators": list(STAGE_DENOMINATORS),
            "terminal_reasons_are_unique_per_cell_variant": True,
            "stage_denominators_must_be_nonincreasing": True,
            "terminal_conservation_equation": (
                "total_physical_cells == sum(mutually_exclusive_terminal_reason_counts)"
            ),
            "risk_conservation_equation": (
                "at_risk == interval_event + right_censored"
            ),
            "both_equations_required_for_each_source_and_each_variant": True,
            "pre_p100_and_at_p100_crossings_are_distinct_terminal_reasons": True,
        },
        "flow contract",
    )
    _equal(payload.get("source_rules"), _expected_source_rules(), "source rules")
    _exact_mapping(
        payload.get("support_comparability_and_training_boundary"),
        {
            "primary_support_gate_variant": "primary_80",
            "minimum_primary_at_risk_cells_per_source": 25,
            "minimum_primary_interval_events_per_source": 25,
            "all_variant_support_counts_reported_without_selecting_the_most_"
            "favorable_variant": True,
            "support_gate_pass_does_not_equal_measurement_comparability": True,
            "support_gate_pass_does_not_equal_model_performance": True,
            "support_qualified_family_increment_if_primary_gate_passes": 1,
            "analysis_eligible_comparable_family_increment_under_A35": 0,
            "separate_pre_model_measurement_construct_gate_required": True,
            "model_ready_family_count_remains_zero_under_A35": True,
            "training_No_Go_under_A35": True,
            "prediction_commitment_No_Go_under_A35": True,
            "holdout_scoring_No_Go_under_A35": True,
            "separate_forward_protocol_required_before_model_training": True,
        },
        "support/comparability boundary",
    )
    _exact_mapping(
        payload.get("future_execution_output_contract"),
        {
            "new_immutable_output_path_per_source_required": True,
            "RUN_STARTED_reservation_before_source_payload_access_required": True,
            "same_run_id_retry_resume_or_overwrite_forbidden": True,
            "required_payload_files": [
                "cell_interval_endpoints_development_only.jsonl",
                "aggregate_recertification.json",
                "recertification_report.md",
                "payload_manifest.json",
            ],
            "terminal_marker_written_last": (
                "exactly_one_of_COMPLETE.json_or_FAILED.json"
            ),
            "payload_manifest_must_bind_relative_path_size_and_sha256": True,
            "historical_outputs_overwritten_or_relabelled": False,
            "minimum_endpoint_fields": [
                "source_family_id",
                "anonymous_cell_key",
                "endpoint_variant_id",
                "landmark_mode",
                "landmark_coordinate",
                "reference_capacity_Ah",
                "threshold_fraction",
                "persistence_required",
                "terminal_reason",
                "first_variant_event_coordinate",
                "first_variant_event_confirmation_coordinate",
                "at_risk",
                "event_observed",
                "censor_type",
                "left_bound_coordinate",
                "right_bound_coordinate",
                "right_censor_bound",
                "event_interval_width",
            ],
        },
        "future output contract",
    )
    _exact_mapping(
        payload.get("claim_boundary"),
        {
            "A35_candidate_or_future_computation_is_model_performance_evidence": (
                False
            ),
            "A35_support_pass_would_be_external_independent_or_blinded_validation": (
                False
            ),
            "A35_may_rewrite_historical_A5_A6_A7_or_V1_results": False,
            "allowed_future_label": (
                "post_result_development_only_left_truncation_recertification"
            ),
            "current_corrected_endpoint_model_ready_development_family_count": 0,
            "current_interval_holdout_family_count": 0,
            "JCR_Q1_readiness_reached_by_this_candidate": False,
        },
        "claim boundary",
    )


def validate_protocol_a35_candidate(workspace_root: Path) -> dict[str, Any]:
    """Validate the candidate and frozen evidence; never write protocol state."""

    root = workspace_root.resolve()
    candidate_path = root / A35_CANDIDATE_JSON
    candidate_md_path = root / A35_CANDIDATE_MD
    payload = json.loads(candidate_path.read_text(encoding="utf-8"))
    validate_a35_candidate_payload(payload)

    evidence = payload["bound_planning_and_algorithm_evidence"]
    for label, relative_path_key, expected_hash_key in (
        ("input plan JSON", "input_plan_json_path", "input_plan_json_sha256"),
        ("input plan MD", "input_plan_md_path", "input_plan_md_sha256"),
    ):
        path = root / evidence[relative_path_key]
        if not path.is_file():
            raise ProtocolA35CandidateValidationError(
                f"A35 candidate {label} is missing"
            )
        _equal(_sha256(path), evidence[expected_hash_key], f"{label} hash")

    # The kernel digest is explicitly a creation-time observation, not a final
    # implementation lock. A35R1 supersedes this candidate before it can become
    # effective and requires forward delayed-entry code and a new lock.
    kernel_path = root / evidence["pure_left_truncation_kernel_path"]
    if not kernel_path.is_file():
        raise ProtocolA35CandidateValidationError(
            "A35 candidate pure left-truncation kernel is missing"
        )

    timing = payload["timing_and_predecessor_boundary"]
    a34_manifest_path = root / timing["A34_effective_manifest_path"]
    _equal(_sha256(a34_manifest_path), A34_MANIFEST_SHA256, "A34 manifest hash")
    a34_manifest = json.loads(a34_manifest_path.read_text(encoding="utf-8"))
    _equal(
        a34_manifest.get("effective_protocol_chain_sha256"),
        A34_CHAIN_SHA256,
        "A34 chain on disk",
    )

    markdown = candidate_md_path.read_text(encoding="utf-8")
    for required_text in (
        "while A34 was still running",
        "A34 result had not been seen",
        "not effective until A34 closes atomically",
        "Michigan (40 ITT cells)",
        "MATR (135 ITT cells)",
        "ISU-ILCC (251 ITT cells)",
        "Training, prediction commitment, and holdout scoring remain",
        "No-Go under A35",
    ):
        if required_text not in markdown:
            raise ProtocolA35CandidateValidationError(
                f"A35 candidate markdown boundary missing: {required_text}"
            )

    return {
        "protocol_candidate_id": payload["protocol_candidate_id"],
        "validation_status": "candidate_validated_not_effective",
        "candidate_json_sha256": _sha256(candidate_path),
        "candidate_md_sha256": _sha256(candidate_md_path),
        "bound_A34_effective_protocol_chain_sha256": A34_CHAIN_SHA256,
        "source_family_order": list(SOURCE_ORDER),
        "standard_variant_ids": [item[0] for item in STANDARD_VARIANTS],
        "training_authorized": False,
        "holdout_access_or_scoring_authorized": False,
        "data_read_by_validator": False,
        "receipt_or_pointer_written_by_validator": False,
    }
