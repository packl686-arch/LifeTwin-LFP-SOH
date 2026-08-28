"""Validation and receipt writer for LifeTwin protocol V2.1/A29."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any, Mapping

from lifetwin.experiments.q1_protocol_v2_a28 import validate_protocol_a28


DIRECTORY = Path("research/early_cycle_shift/q1_protocol_v2")
A29_JSON = DIRECTORY / (
    "PROTOCOL_V2_1_AMENDMENT_A29_STANFORD_FLOW_AND_PROCESSED_"
    "SEQUENCE_COORDINATE_ERRATUM_20260824.json"
)
A29_MD = DIRECTORY / (
    "PROTOCOL_V2_1_AMENDMENT_A29_STANFORD_FLOW_AND_PROCESSED_"
    "SEQUENCE_COORDINATE_ERRATUM_20260824.md"
)
A29_RECEIPT = DIRECTORY / "PROTOCOL_V2_1_AMENDMENT_A29_RECEIPT.json"
A29_MANIFEST = DIRECTORY / "PROTOCOL_V2_1_A29_EFFECTIVE_MANIFEST.json"
A26_DIRECTORY = Path(
    "research/early_cycle_shift/q1_v2_outputs/"
    "stanford_edge_path_alias_v2_1_a26_a1"
)
A26_EVIDENCE = {
    A26_DIRECTORY / "stanford_edge_path_alias_audit.json": (
        "f55de41202cf0c14330ec89febd40075b42989673e718009f78441cdf78ac066"
    ),
    A26_DIRECTORY / "manifest.json": (
        "40429eb7cb4097b5ab1a0018dcaabc02b04db9463b55007e2f4222c7d62d69c4"
    ),
    A26_DIRECTORY / "COMPLETE.json": (
        "9f56a595745f715f390b8322b327a2b8466eb4d970d652b772cb1be45b13c3a4"
    ),
}


class ProtocolA29ValidationError(ValueError):
    """Raised when the frozen A29 correction drifts."""


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _equal(actual: Any, expected: Any, label: str) -> None:
    if actual != expected:
        raise ProtocolA29ValidationError(f"A29 {label} drifted")


def _bools(
    mapping: Mapping[str, Any],
    keys: tuple[str, ...],
    expected: bool,
    label: str,
) -> None:
    for key in keys:
        if mapping.get(key) is not expected:
            raise ProtocolA29ValidationError(f"A29 {label} drifted: {key}")


def validate_a29_payload(payload: Mapping[str, Any]) -> None:
    """Fail closed when a critical pre-numeric A29 rule changes."""

    _equal(
        payload.get("timing_class"),
        "post_A26_atomic_static_pass_after_initial_pure_endpoint_source_creation_"
        "pre_A28_implementation_lock_pre_tests_pre_any_Stanford_numeric_access",
        "timing",
    )
    known = payload.get("known_at_freeze", {})
    _bools(
        known,
        (
            "A26_atomic_execution_completed",
            "A28_initial_pure_endpoint_source_created",
            "A28_terminal_reason_overlap_identified",
            "already_spent_cycles_present_in_A26_static_inventory_for_all_181_members",
        ),
        True,
        "known positive disclosure",
    )
    _bools(
        known,
        (
            "A28_implementation_lock_exists",
            "A28_engineering_test_receipt_exists",
            "A28_or_A29_numeric_execution_started",
            "Stanford_numeric_values_endpoint_counts_or_already_spent_cycles_values_seen",
            "already_spent_cycles_numeric_values_seen",
            "Stanford_support_or_measurement_comparability_result_seen",
            "V2_interval_model_or_strong_baseline_result_seen",
        ),
        False,
        "known unseen disclosure",
    )
    for key, expected in {
        "A26_completed_members": 181,
        "A26_expected_members": 181,
        "A26_cross_role_alias_member_count": 0,
        "A26_unresolved_reconstruction_callsite_count": 0,
        "A26_result_sha256": A26_EVIDENCE[
            A26_DIRECTORY / "stanford_edge_path_alias_audit.json"
        ],
        "A26_manifest_sha256": A26_EVIDENCE[A26_DIRECTORY / "manifest.json"],
        "A26_completion_marker_sha256": A26_EVIDENCE[
            A26_DIRECTORY / "COMPLETE.json"
        ],
        "effective_holdout_count": 0,
    }.items():
        _equal(known.get(key), expected, f"known {key}")

    corrections = payload.get("A28_forward_corrections", {})
    _bools(
        corrections,
        (
            "A28_non_mutually_exclusive_flow_field_list_is_superseded",
            "A28_missing_already_spent_cycles_numeric_semantics_is_superseded",
            "A28_other_support_comparability_QC_reference_firewall_and_authorization_rules_remain_in_force",
            "A28_files_receipt_effective_manifest_and_initial_source_history_remain_immutable",
            "A29_requires_new_run_id",
        ),
        True,
        "A28 forward correction",
    )
    _bools(
        corrections,
        ("A28_run_id_may_be_executed",),
        False,
        "A28 retired run",
    )

    flow = payload.get("mutually_exclusive_flow_contract", {})
    expected_priority = [
        "semantic_QC_fail",
        "reference_incomplete",
        "missing_exact_p100",
        "crossing_before_p100",
        "crossing_at_p100",
        "p100_not_above_without_prior_variant_event",
        "no_post_p100_followup",
        "at_risk",
    ]
    _equal(flow.get("terminal_reason_priority"), expected_priority, "flow priority")
    _equal(
        flow.get("terminal_reason_count_equation"),
        "total_physical_cells=semantic_QC_fail+reference_incomplete+"
        "missing_exact_p100+crossing_before_p100+crossing_at_p100+"
        "p100_not_above_without_prior_variant_event+no_post_p100_followup+"
        "at_risk",
        "flow equation",
    )
    _equal(
        flow.get("at_risk_count_equation"),
        "at_risk=interval_event+right_censored",
        "risk equation",
    )
    _equal(
        flow.get("monotonic_stage_denominators"),
        [
            "total_physical_cells",
            "after_semantic_QC",
            "after_reference_complete",
            "after_exact_p100",
            "after_crossing_before_p100_exclusion",
            "after_crossing_at_p100_exclusion",
            "after_p100_above_requirement",
            "after_post_p100_followup_requirement",
            "at_risk",
        ],
        "stage denominator order",
    )
    _bools(
        flow,
        (
            "one_and_only_one_terminal_reason_per_physical_cell",
            "stage_denominators_must_be_nonincreasing",
            "primary_persistence_threshold79_threshold81_and_reference_sensitivity_have_separate_flows",
        ),
        True,
        "flow requirement",
    )
    _bools(
        flow,
        (
            "a_cell_may_occupy_more_than_one_terminal_reason_within_one_variant",
            "terminal_reason_selection_may_depend_on_dictionary_iteration_order",
        ),
        False,
        "flow exclusion",
    )

    coordinate = payload.get("processed_sequence_coordinate_contract", {})
    for key, expected in {
        "root_field": "already_spent_cycles",
        "valid_value_type": "exact_non_boolean_finite_nonnegative_integer",
        "main_coordinate_name": "processed_sequence_position",
        "main_landmark_name": "processed_sequence_position_100",
        "main_reference_window": "processed_sequence_positions_1_through_10",
    }.items():
        _equal(coordinate.get(key), expected, f"coordinate {key}")
    _bools(
        coordinate,
        (
            "field_required_for_each_member",
            "main_coordinate_is_one_based_cycle_data_list_position",
            "nonzero_or_heterogeneous_values_keep_measurement_comparability_blocked",
            "future_total_cycle_sensitivity_requires_primary_processing_semantics_evidence_and_new_pre_model_protocol",
        ),
        True,
        "coordinate requirement",
    )
    _bools(
        coordinate,
        (
            "individual_member_value_output_allowed",
            "already_spent_cycles_added_to_main_coordinate",
            "stored_cycle_number_used_to_shift_or_reorder_main_coordinate",
            "nonzero_or_heterogeneous_values_change_A29_support_role",
            "may_describe_position_100_as_physical_cycle_100",
            "total_cycle_coordinate_sensitivity_authorized_under_A29",
        ),
        False,
        "coordinate boundary",
    )
    required_attacks = {
        "already_spent_cycles_boolean",
        "already_spent_cycles_negative",
        "already_spent_cycles_fractional",
        "already_spent_cycles_nonfinite",
        "already_spent_cycles_missing",
        "already_spent_cycles_heterogeneous_without_coordinate_shift",
    }
    _equal(
        set(coordinate.get("required_attack_fixtures", [])),
        required_attacks,
        "already-spent attack set",
    )

    boundary = payload.get("execution_and_authorization_boundary", {})
    _equal(
        boundary.get("A29_run_id"),
        "STANFORD_NUMERIC_QC_INTERVAL_SUPPORT_V2_1_A29_A1",
        "run id",
    )
    _equal(
        boundary.get("measurement_comparability_increment_under_A29"),
        0,
        "comparability increment",
    )
    _bools(
        boundary,
        (
            "A26_static_prerequisite_satisfied",
            "A29_implementation_and_test_lock_required_before_numeric_execution",
            "A29_numeric_execution_authorized_only_after_lock",
        ),
        True,
        "execution requirement",
    )
    _bools(
        boundary,
        (
            "A28_run_id_may_be_executed",
            "training_authorized",
            "pooled_or_LODO_modeling_authorized",
            "RWTH_numeric_qualification_authorized",
            "Tongji_individual_truth_or_scoring_authorized",
            "holdout_prediction_commitment_authorized",
            "holdout_scoring_authorized",
            "tests_or_hashes_equal_scientific_support",
        ),
        False,
        "authorization boundary",
    )


def validate_protocol_a29(workspace_root: Path) -> dict[str, Any]:
    """Validate A29 and bind it to A28 plus the completed A26 evidence."""

    root = workspace_root.resolve()
    parent = validate_protocol_a28(root)
    payload = json.loads((root / A29_JSON).read_text(encoding="utf-8"))
    validate_a29_payload(payload)
    _equal(
        payload.get("parent_effective_protocol_chain_sha256"),
        parent["effective_protocol_chain_sha256"],
        "parent chain",
    )
    for relative, expected in A26_EVIDENCE.items():
        actual = _sha256(root / relative)
        _equal(actual, expected, f"A26 evidence {relative.name}")
    files = {
        A29_JSON.as_posix(): _sha256(root / A29_JSON),
        A29_MD.as_posix(): _sha256(root / A29_MD),
    }
    bundle = hashlib.sha256(
        json.dumps(files, sort_keys=True, separators=(",", ":")).encode()
    ).hexdigest()
    effective = hashlib.sha256(
        json.dumps(
            {"parent": parent["effective_protocol_chain_sha256"], "A29": bundle},
            sort_keys=True,
            separators=(",", ":"),
        ).encode()
    ).hexdigest()
    return {
        "protocol_id": "LIFETWIN_Q1_V2_1_A29_20260824",
        "decision": (
            "supersede_A28_ambiguous_flow_and_lock_processed_sequence_"
            "coordinate_semantics_before_numeric_access"
        ),
        "parent_effective_protocol_chain_sha256": parent[
            "effective_protocol_chain_sha256"
        ],
        "amendment_a29_bundle_sha256": bundle,
        "effective_protocol_chain_sha256": effective,
        "files": files,
        "A26_evidence_sha256": {
            path.as_posix(): digest for path, digest in A26_EVIDENCE.items()
        },
        "assertions": {
            "frozen_before_any_Stanford_numeric_access": True,
            "initial_pure_endpoint_source_disclosed": True,
            "terminal_flow_is_mutually_exclusive": True,
            "main_coordinate_is_processed_sequence_position": True,
            "already_spent_cycles_does_not_shift_main_coordinate": True,
            "A28_run_retired_unexecuted": True,
            "training_or_holdout_access_authorized": False,
        },
    }


def write_protocol_a29_receipts(workspace_root: Path) -> dict[str, Any]:
    """Write deterministic A29 receipt and effective manifest."""

    root = workspace_root.resolve()
    result = validate_protocol_a29(root)
    (root / A29_RECEIPT).write_text(
        json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    manifest = {
        "protocol_id": result["protocol_id"],
        "effective_protocol_chain_sha256": result["effective_protocol_chain_sha256"],
        "parent_effective_protocol_chain_sha256": result[
            "parent_effective_protocol_chain_sha256"
        ],
        "amendment_a29_bundle_sha256": result["amendment_a29_bundle_sha256"],
        "run_id": "STANFORD_NUMERIC_QC_INTERVAL_SUPPORT_V2_1_A29_A1",
        "A26_atomic_static_pass_bound": True,
        "A28_run_id_retired_without_execution": True,
        "mutually_exclusive_flow_required": True,
        "main_coordinate": "processed_sequence_position",
        "support_increment_if_pass": 1,
        "comparable_increment_under_A29": 0,
        "training_authorized": False,
        "holdout_numeric_access_or_scoring_authorized": False,
    }
    (root / A29_MANIFEST).write_text(
        json.dumps(manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    return result
