"""Validation and receipt writer for LifeTwin protocol V2.1/A31."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any, Mapping

from lifetwin.experiments.q1_protocol_v2_a30 import validate_protocol_a30


DIRECTORY = Path("research/early_cycle_shift/q1_protocol_v2")
A31_JSON = DIRECTORY / (
    "PROTOCOL_V2_1_AMENDMENT_A31_STANFORD_PREFIX_SUFFIX_SELECTION_"
    "FIREWALL_20260824.json"
)
A31_MD = DIRECTORY / (
    "PROTOCOL_V2_1_AMENDMENT_A31_STANFORD_PREFIX_SUFFIX_SELECTION_"
    "FIREWALL_20260824.md"
)
A31_RECEIPT = DIRECTORY / "PROTOCOL_V2_1_AMENDMENT_A31_RECEIPT.json"
A31_MANIFEST = DIRECTORY / "PROTOCOL_V2_1_A31_EFFECTIVE_MANIFEST.json"
A31_RUN_ID = "STANFORD_PREFIX_SUFFIX_FIREWALL_INTERVAL_SUPPORT_V2_1_A31_A1"


class ProtocolA31ValidationError(ValueError):
    """Raised when a frozen A31 selection-firewall rule drifts."""


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _equal(actual: Any, expected: Any, label: str) -> None:
    if actual != expected:
        raise ProtocolA31ValidationError(f"A31 {label} drifted")


def _bools(
    mapping: Mapping[str, Any],
    keys: tuple[str, ...],
    expected: bool,
    label: str,
) -> None:
    for key in keys:
        if mapping.get(key) is not expected:
            raise ProtocolA31ValidationError(f"A31 {label} drifted: {key}")


def validate_a31_payload(payload: Mapping[str, Any]) -> None:
    """Fail closed if the A31 prefix/suffix separation is weakened."""

    _equal(
        payload.get("timing_class"),
        "post_A30_execution_start_after_member_ordinal_1_progress_pre_A30_"
        "aggregate_pre_A30_COMPLETE_pre_A31_implementation",
        "timing disclosure",
    )
    known = payload.get("known_at_freeze", {})
    for key, expected in {
        "A30_run_started_at": "2026-08-24T13:12:21+08:00",
        "A30_member_ordinal_progress_seen": 1,
        "defect": (
            "suffix_record_QC_after_position_100_contributes_to_global_semantic_"
            "pass_and_can_remove_an_otherwise_valid_position_1_to_100_prefix_row"
        ),
    }.items():
        _equal(known.get(key), expected, f"known {key}")
    _bools(
        known,
        (
            "A30_implementation_defect_identified_by_code_review",
        ),
        True,
        "known positive disclosure",
    )
    _bools(
        known,
        (
            "A30_member_identity_seen_in_modeling_path",
            "A30_numeric_value_seen_in_modeling_path",
            "A30_endpoint_or_support_count_seen",
            "A30_aggregate_or_COMPLETE_seen",
            "A30_prefix_membership_is_suffix_invariant",
            "A30_prefix_is_model_eligible",
            "source_or_model_performance_result_seen",
        ),
        False,
        "known unseen or invalid disclosure",
    )

    a30 = payload.get("A30_natural_close_and_interpretation", {})
    _bools(
        a30,
        (
            "A30_must_close_naturally",
            "A30_outputs_if_atomically_completed_are_diagnostic_only",
            "A30_endpoint_and_QC_aggregate_may_inform_only_post_close_diagnostic_reporting",
        ),
        True,
        "A30 preservation",
    )
    _bools(
        a30,
        (
            "terminate_or_overwrite_A30",
            "A30_prefix_release_may_enter_any_training_or_model_input_manifest",
            "A30_completion_or_internal_pass_increases_model_ready_family_count",
            "A30_completion_or_internal_pass_increases_holdout_count",
        ),
        False,
        "A30 evidence boundary",
    )

    cohort = payload.get("intention_to_include_prefix_cohort", {})
    _equal(
        cohort.get("identity_universe"),
        "all_181_unique_regular_members_proven_by_A26",
        "identity universe",
    )
    _equal(
        cohort.get("prefix_feature_eligibility_may_depend_only_on"),
        [
            "frozen_member_identity_and_archive_membership",
            "root_metadata_required_for_prefix_interpretation",
            "cycle_data_positions_1_through_100_inclusive",
        ],
        "prefix-only eligibility allowlist",
    )
    _equal(
        cohort.get("prefix_feature_eligibility_may_not_depend_on"),
        [
            "cycle_data_position_101_or_later",
            "post_landmark_followup_length",
            "post_landmark_numeric_or_semantic_QC",
            "event_or_censor_status",
            "first_crossing_or_recovery_after_position_100",
            "endpoint_variant_or_support_gate_result",
        ],
        "prefix eligibility denylist",
    )
    _bools(
        cohort,
        (
            "identity_ledger_must_contain_all_181_members",
            "prefix_ineligible_members_remain_in_181_member_prefix_qualification_ledger",
            "prefix_feature_rows_are_emitted_only_for_prefix_only_eligible_members",
            "prefix_ineligibility_terminal_reason_must_be_unique",
        ),
        True,
        "ITT prefix ledger",
    )

    firewall = payload.get("prefix_suffix_physical_and_logical_firewall", {})
    for key, expected in {
        "prefix_QC_scope": (
            "root_prefix_metadata_plus_cycle_data_positions_1_to_100_only"
        ),
        "prefix_reference_scope": (
            "positions_1_to_10_only_with_frozen_10_of_10_requirement"
        ),
        "prefix_feature_scope": "positions_1_to_100_only",
        "suffix_QC_scope": "position_101_onward_and_endpoint_followup",
        "join_key": "anonymous_cell_hash",
    }.items():
        _equal(firewall.get(key), expected, f"firewall {key}")
    _bools(
        firewall,
        (
            "suffix_QC_or_endpoint_failure_may_change_endpoint_and_flow_outputs",
            "prefix_and_endpoint_outputs_use_separate_status_fields",
        ),
        True,
        "firewall permitted separation",
    )
    _bools(
        firewall,
        (
            "suffix_QC_or_endpoint_failure_may_delete_or_mutate_prefix_row",
            "raw_identity_export_allowed",
            "future_label_or_followup_field_in_prefix_allowed",
        ),
        False,
        "firewall prohibition",
    )

    attacks = payload.get("mandatory_suffix_invariance_attacks", {})
    _equal(
        set(attacks.get("mutations_after_position_100", [])),
        {
            "finite_value_to_NaN",
            "nonnegative_capacity_to_negative",
            "truncate_all_followup_after_position_100",
            "change_first_crossing_timing",
            "add_or_remove_post_crossing_recovery",
            "change_post_landmark_cycle_number_duplicate_or_decrease",
        },
        "suffix attack set",
    )
    _equal(
        set(attacks.get("must_remain_byte_identical", [])),
        {
            "prefix_feature_row_count",
            "sorted_prefix_member_hashes",
            "each_serialized_prefix_row",
            "prefix_release_sha256",
        },
        "suffix invariants",
    )
    _equal(
        attacks.get("negative_control"),
        "a_position_100_or_earlier_QC_mutation_must_be_able_to_change_prefix_"
        "eligibility_or_prefix_bytes",
        "negative control",
    )

    boundary = payload.get("A31_execution_and_authorization_boundary", {})
    for key, expected in {
        "A31_run_id": A31_RUN_ID,
        "Stanford_support_increment_if_future_pass": 1,
        "Stanford_comparable_increment_under_A31": 0,
        "corrected_endpoint_model_ready_family_count_before_A31_execution": 0,
    }.items():
        _equal(boundary.get(key), expected, f"boundary {key}")
    _bools(
        boundary,
        ("A31_implementation_and_test_lock_required_before_execution",),
        True,
        "execution requirement",
    )
    _bools(
        boundary,
        (
            "A31_may_start_before_A30_atomic_close",
            "training_authorized",
            "RWTH_numeric_qualification_authorized",
            "Tongji_individual_truth_or_scoring_authorized",
            "holdout_prediction_commitment_authorized",
            "holdout_scoring_authorized",
            "tests_hashes_or_atomic_completion_equal_scientific_support",
        ),
        False,
        "authorization boundary",
    )


def validate_protocol_a31(workspace_root: Path) -> dict[str, Any]:
    """Validate A31 and bind it to the immutable A30 chain."""

    root = workspace_root.resolve()
    parent = validate_protocol_a30(root)
    payload = json.loads((root / A31_JSON).read_text(encoding="utf-8"))
    validate_a31_payload(payload)
    _equal(
        payload.get("parent_effective_protocol_chain_sha256"),
        parent["effective_protocol_chain_sha256"],
        "parent chain",
    )
    files = {
        A31_JSON.as_posix(): _sha256(root / A31_JSON),
        A31_MD.as_posix(): _sha256(root / A31_MD),
    }
    bundle = hashlib.sha256(
        json.dumps(files, sort_keys=True, separators=(",", ":")).encode()
    ).hexdigest()
    effective = hashlib.sha256(
        json.dumps(
            {"parent": parent["effective_protocol_chain_sha256"], "A31": bundle},
            sort_keys=True,
            separators=(",", ":"),
        ).encode()
    ).hexdigest()
    return {
        "protocol_id": "LIFETWIN_Q1_V2_1_A31_20260824",
        "decision": "separate_prefix_eligibility_from_all_post_position_100_information",
        "parent_effective_protocol_chain_sha256": parent[
            "effective_protocol_chain_sha256"
        ],
        "amendment_a31_bundle_sha256": bundle,
        "effective_protocol_chain_sha256": effective,
        "files": files,
        "assertions": {
            "frozen_after_A30_start_before_A30_aggregate": True,
            "A30_prefix_is_diagnostic_only": True,
            "prefix_eligibility_is_positions_1_to_100_only": True,
            "suffix_invariance_attacks_are_mandatory": True,
            "training_or_holdout_access_authorized": False,
        },
    }


def write_protocol_a31_receipts(workspace_root: Path) -> dict[str, Any]:
    """Write deterministic A31 receipt and effective manifest."""

    root = workspace_root.resolve()
    result = validate_protocol_a31(root)
    (root / A31_RECEIPT).write_text(
        json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    manifest = {
        "protocol_id": result["protocol_id"],
        "effective_protocol_chain_sha256": result["effective_protocol_chain_sha256"],
        "parent_effective_protocol_chain_sha256": result[
            "parent_effective_protocol_chain_sha256"
        ],
        "amendment_a31_bundle_sha256": result["amendment_a31_bundle_sha256"],
        "run_id": A31_RUN_ID,
        "A30_run_continues_to_natural_diagnostic_close": True,
        "A30_prefix_is_model_eligible": False,
        "identity_ledger_expected_members": 181,
        "prefix_eligibility_scope": "identity_plus_positions_1_to_100_only",
        "support_increment_if_future_pass": 1,
        "comparable_increment_under_A31": 0,
        "training_authorized": False,
        "holdout_numeric_access_or_scoring_authorized": False,
    }
    (root / A31_MANIFEST).write_text(
        json.dumps(manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    return result
