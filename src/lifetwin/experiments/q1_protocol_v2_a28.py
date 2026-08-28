"""Validation and receipt writer for LifeTwin protocol V2.1/A28."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any, Mapping

from lifetwin.experiments.q1_protocol_v2_a27 import validate_protocol_a27


DIRECTORY = Path("research/early_cycle_shift/q1_protocol_v2")
A28_JSON = DIRECTORY / (
    "PROTOCOL_V2_1_AMENDMENT_A28_STANFORD_SUPPORT_COMPARABILITY_"
    "NUMERIC_QC_ERRATUM_20260824.json"
)
A28_MD = DIRECTORY / (
    "PROTOCOL_V2_1_AMENDMENT_A28_STANFORD_SUPPORT_COMPARABILITY_"
    "NUMERIC_QC_ERRATUM_20260824.md"
)
A28_RECEIPT = DIRECTORY / "PROTOCOL_V2_1_AMENDMENT_A28_RECEIPT.json"
A28_MANIFEST = DIRECTORY / "PROTOCOL_V2_1_A28_EFFECTIVE_MANIFEST.json"


class ProtocolA28ValidationError(ValueError):
    """Raised when the frozen A28 correction drifts."""


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _equal(actual: Any, expected: Any, label: str) -> None:
    if actual != expected:
        raise ProtocolA28ValidationError(f"A28 {label} drifted")


def _bools(
    mapping: Mapping[str, Any],
    keys: tuple[str, ...],
    expected: bool,
    label: str,
) -> None:
    for key in keys:
        if mapping.get(key) is not expected:
            raise ProtocolA28ValidationError(f"A28 {label} drifted: {key}")


def validate_a28_payload(payload: Mapping[str, Any]) -> None:
    _equal(
        payload.get("timing_class"),
        "during_A26_execution_after_member70_progress_pre_A26_final_"
        "pre_A27_implementation_pre_any_Stanford_numeric_access",
        "timing",
    )
    known = payload.get("known_at_freeze", {})
    _bools(
        known,
        (
            "A26_execution_running",
            "A27_protocol_effective",
            "A27_support_pass_and_comparable_increment_conflict_identified",
            "generic_p100_left_truncation_defect_identified",
        ),
        True,
        "known positive disclosure",
    )
    _bools(
        known,
        (
            "A26_final_aggregate_seen",
            "A26_completion_marker_seen",
            "A27_implementation_lock_exists",
            "A27_numeric_access_started",
            "Stanford_numeric_values_or_endpoint_counts_seen",
            "Michigan_hashed_variant_recertification_complete",
            "MATR_hashed_variant_recertification_complete",
            "ISU_hashed_variant_recertification_complete",
            "V2_interval_model_or_strong_baseline_result_seen",
        ),
        False,
        "known unseen disclosure",
    )
    for key, expected in {
        "A26_last_seen_completed_member_ordinal": 70,
        "A26_expected_member_count": 181,
        "current_A8_R2_support_qualified_development_count": 4,
        "current_A8_R2_analysis_eligible_comparable_count": 3,
        "current_A28_corrected_endpoint_model_ready_count": 0,
        "effective_holdout_count": 0,
    }.items():
        _equal(known.get(key), expected, f"known {key}")

    evidence = payload.get("pre_numeric_public_evidence_lock", {})
    _equal(
        evidence.get("BatteryLife_repository_commit"),
        "3b17bb53202e10711deae0448c91f84144bb3dd9",
        "public evidence commit",
    )
    expected_hashes = {
        "data_structure_description": (
            "bca6f9e06da4140f2d23b4f706580f646c110662a6911018c807cd0bab37e770"
        ),
        "capacity_recording_description": (
            "e99e48d0d58e7a0967e0f31c8faf24aeb6cddba0b56aecf5421229859b9b73be"
        ),
        "version11_update_description": (
            "3d451b98765d405475de3f2824e5fe6d2bca2bc8a436f82e547ab03ef0d261e1"
        ),
    }
    for key, expected in expected_hashes.items():
        _equal(evidence.get(key, {}).get("sha256"), expected, f"{key} hash")
    _bools(
        evidence,
        ("hard_capacity_upper_bound_proven_from_these_sources",),
        False,
        "public evidence boundary",
    )

    corrections = payload.get("A27_forward_corrections", {})
    _bools(
        corrections,
        (
            "A27_analysis_eligible_comparable_development_count_increment_if_pass_is_superseded",
            "A27_minimum_valid_reference_observations_5_is_superseded_for_primary",
            "A27_other_numeric_endpoint_and_firewall_rules_remain_in_force_unless_explicitly_changed_here",
            "A27_files_receipt_and_effective_manifest_remain_immutable",
            "A27_was_not_executed",
        ),
        True,
        "A27 correction",
    )

    support = payload.get("support_vs_comparability_contract", {})
    for key, expected in {
        "support_qualified_provisional_development_increment_if_pass": 1,
        "analysis_eligible_comparable_development_increment_under_A28": 0,
    }.items():
        _equal(support.get(key), expected, f"support/comparability {key}")
    _bools(
        support,
        (
            "support_pass_alone_establishes_common_cross_source_estimand",
            "support_pass_alone_authorizes_pooled_or_LODO_modeling",
        ),
        False,
        "support non-implication",
    )
    _bools(
        support,
        (
            "measurement_construct_harmonization_required_before_comparable_increment",
            "future_comparable_count_update_requires_new_pre_model_protocol",
            "leave_one_measurement_class_and_leave_Stanford_out_required_if_future_comparable_gate_passes",
        ),
        True,
        "harmonization gate",
    )

    recert = payload.get("current_endpoint_recertification_contract", {})
    _bools(
        recert,
        (
            "historical_frozen_outputs_overwritten",
            "historical_A5_A6_A7_endpoint_tables_current_model_ready",
            "new_model_input_manifest_may_reference_historical_uncorrected_endpoint_tables",
            "direction_or_magnitude_of_recertification_change_may_select_endpoint_or_model",
        ),
        False,
        "recertification boundary",
    )
    _equal(
        recert.get("corrected_endpoint_model_ready_family_count_at_freeze"),
        0,
        "corrected endpoint count",
    )
    _equal(
        recert.get("sources_requiring_hashed_recertification"),
        ["Michigan", "MATR", "ISU-ILCC", "Stanford"],
        "recertification source order",
    )
    _bools(
        recert,
        ("flow_conservation_required", "Michigan_zero_of_40_finding_requires_hashed_reproduction"),
        True,
        "recertification requirements",
    )

    qc = payload.get("numeric_QC_contract", {})
    for key, expected in {
        "minimum_samples_per_cycle_record": 2,
        "stored_nominal_capacity_Ah": 0.24,
        "stored_nominal_absolute_tolerance_Ah": 1e-12,
        "predeclared_max_capacity_over_nominal_ratio_bins": [
            "[0,0.5)",
            "[0.5,1.25]",
            "(1.25,2.0]",
            "(2.0,infinity)",
        ],
        "ratio_above_2_action": (
            "unit_scale_alarm_and_measurement_semantic_gate_blocked_"
            "without_selective_cell_removal"
        ),
        "cycle_number_type": "exact_non_boolean_integer",
    }.items():
        _equal(qc.get(key), expected, f"numeric QC {key}")
    _bools(
        qc,
        (
            "all_required_arrays_exact_lists",
            "all_required_arrays_equal_length_within_cycle",
            "all_required_values_real_finite_non_boolean",
            "time_in_s_non_decreasing_within_cycle",
            "time_in_s_must_have_positive_span_within_cycle",
            "charge_capacity_all_values_nonnegative",
            "discharge_capacity_all_values_nonnegative",
            "per_cycle_discharge_capacity_maximum_must_be_positive",
            "cycle_number_duplicate_decrease_and_forward_gap_counts_required",
        ),
        True,
        "numeric QC requirement",
    )
    _bools(
        qc,
        (
            "source_backed_hard_physical_upper_bound_available",
            "unit_scale_alarm_may_be_cleared_from_same_run_after_result",
            "stored_cycle_number_used_to_sort_fill_renumber_or_interpolate",
        ),
        False,
        "numeric QC boundary",
    )

    reference = payload.get("reference_window_contract", {})
    _equal(
        reference.get("primary_reference_required_positions"),
        list(range(1, 11)),
        "reference positions",
    )
    _equal(
        reference.get("primary_reference_valid_observations_required"),
        10,
        "reference count",
    )
    _bools(
        reference,
        (
            "five_to_nine_reference_cells_count_toward_primary_support",
            "reference_sensitivity_may_change_primary_model_selection",
        ),
        False,
        "reference boundary",
    )

    tests = payload.get("algorithm_and_firewall_test_lock", {})
    required_fixtures = {
        "pre_p100_first_crossing_then_recovery",
        "first_crossing_exactly_at_p100",
        "first_crossing_at_p101",
        "multi_coordinate_gap_interval_L_R",
        "never_crossed_right_censor",
        "single_crossing_then_recovery_vs_persistence_confirmed_crossing",
        "independent_79_80_81_variant_risk_sets",
        "nominal_reference_sensitivity",
    }
    if set(tests.get("required_exact_endpoint_fixtures", [])) != required_fixtures:
        raise ProtocolA28ValidationError("A28 endpoint fixture set drifted")
    if "unit_magnification_ratio_above_2" not in tests.get(
        "required_QC_attack_fixtures", []
    ):
        raise ProtocolA28ValidationError("A28 unit attack fixture drifted")
    _equal(
        tests.get("prefix_endpoint_join_key"),
        "protocol_salted_anonymous_cell_hash_only",
        "anonymous join key",
    )
    _bools(
        tests,
        ("raw_or_third_party_cell_identity_in_either_release", "tests_passed_equal_scientific_gate_passed"),
        False,
        "test evidence boundary",
    )

    boundary = payload.get("execution_and_authorization_boundary", {})
    _bools(
        boundary,
        (
            "A26_atomic_pass_required_before_A28_implementation_lock",
            "A28_requires_new_run_id",
            "A28_numeric_execution_authorized_after_implementation_and_test_lock",
        ),
        True,
        "execution requirement",
    )
    _bools(
        boundary,
        (
            "A27_run_id_may_be_executed",
            "training_authorized",
            "pooled_or_LODO_modeling_authorized",
            "RWTH_numeric_qualification_authorized",
            "Tongji_individual_truth_or_scoring_authorized",
            "holdout_prediction_commitment_authorized",
            "holdout_scoring_authorized",
        ),
        False,
        "authorization boundary",
    )


def validate_protocol_a28(workspace_root: Path) -> dict[str, Any]:
    root = workspace_root.resolve()
    parent = validate_protocol_a27(root)
    payload = json.loads((root / A28_JSON).read_text(encoding="utf-8"))
    validate_a28_payload(payload)
    _equal(
        payload.get("parent_effective_protocol_chain_sha256"),
        parent["effective_protocol_chain_sha256"],
        "parent chain",
    )
    files = {
        A28_JSON.as_posix(): _sha256(root / A28_JSON),
        A28_MD.as_posix(): _sha256(root / A28_MD),
    }
    bundle = hashlib.sha256(
        json.dumps(files, sort_keys=True, separators=(",", ":")).encode()
    ).hexdigest()
    effective = hashlib.sha256(
        json.dumps(
            {"parent": parent["effective_protocol_chain_sha256"], "A28": bundle},
            sort_keys=True,
            separators=(",", ":"),
        ).encode()
    ).hexdigest()
    return {
        "protocol_id": "LIFETWIN_Q1_V2_1_A28_20260824",
        "decision": (
            "supersede_A27_comparable_increment_and_incomplete_reference_then_"
            "lock_QC_recertification_and_algorithm_tests_before_numeric_access"
        ),
        "parent_effective_protocol_chain_sha256": parent[
            "effective_protocol_chain_sha256"
        ],
        "amendment_a28_bundle_sha256": bundle,
        "effective_protocol_chain_sha256": effective,
        "files": files,
        "assertions": {
            "frozen_before_A26_final_and_Stanford_numeric_access": True,
            "A27_run_retired_unexecuted": True,
            "support_increment_if_pass": 1,
            "comparable_increment_under_A28": 0,
            "corrected_endpoint_model_ready_count_at_freeze": 0,
            "primary_reference_requires_10_of_10": True,
            "numeric_QC_and_unit_alarm_locked": True,
            "training_or_holdout_access_authorized": False,
        },
    }


def write_protocol_a28_receipts(workspace_root: Path) -> dict[str, Any]:
    root = workspace_root.resolve()
    result = validate_protocol_a28(root)
    (root / A28_RECEIPT).write_text(
        json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    manifest = {
        "protocol_id": result["protocol_id"],
        "effective_protocol_chain_sha256": result["effective_protocol_chain_sha256"],
        "parent_effective_protocol_chain_sha256": result[
            "parent_effective_protocol_chain_sha256"
        ],
        "amendment_a28_bundle_sha256": result["amendment_a28_bundle_sha256"],
        "run_id": "STANFORD_NUMERIC_QC_INTERVAL_SUPPORT_V2_1_A28_A1",
        "A26_atomic_pass_required_before_A28_implementation_or_execution": True,
        "A27_run_id_retired_without_execution": True,
        "support_increment_if_pass": 1,
        "comparable_increment_under_A28": 0,
        "training_authorized": False,
        "holdout_numeric_access_or_scoring_authorized": False,
    }
    (root / A28_MANIFEST).write_text(
        json.dumps(manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    return result
