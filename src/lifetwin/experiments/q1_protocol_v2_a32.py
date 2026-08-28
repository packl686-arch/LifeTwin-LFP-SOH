"""Validation and receipt writer for LifeTwin protocol V2.1/A32."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any, Mapping

from lifetwin.experiments.q1_protocol_v2_a31 import validate_protocol_a31


DIRECTORY = Path("research/early_cycle_shift/q1_protocol_v2")
A32_JSON = DIRECTORY / (
    "PROTOCOL_V2_1_AMENDMENT_A32_STANFORD_POSITIONAL_PREFIX_SUFFIX_"
    "FIREWALL_20260824.json"
)
A32_MD = DIRECTORY / (
    "PROTOCOL_V2_1_AMENDMENT_A32_STANFORD_POSITIONAL_PREFIX_SUFFIX_"
    "FIREWALL_20260824.md"
)
A32_RECEIPT = DIRECTORY / "PROTOCOL_V2_1_AMENDMENT_A32_RECEIPT.json"
A32_MANIFEST = DIRECTORY / "PROTOCOL_V2_1_A32_EFFECTIVE_MANIFEST.json"
A32_RUN_ID = (
    "STANFORD_POSITIONAL_PREFIX_SUFFIX_FIREWALL_INTERVAL_SUPPORT_"
    "V2_1_A32_A1"
)


class ProtocolA32ValidationError(ValueError):
    """Raised when the frozen A32 positional firewall drifts."""


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _equal(actual: Any, expected: Any, label: str) -> None:
    if actual != expected:
        raise ProtocolA32ValidationError(f"A32 {label} drifted")


def _bools(
    mapping: Mapping[str, Any],
    keys: tuple[str, ...],
    expected: bool,
    label: str,
) -> None:
    for key in keys:
        if mapping.get(key) is not expected:
            raise ProtocolA32ValidationError(f"A32 {label} drifted: {key}")


def validate_a32_payload(payload: Mapping[str, Any]) -> None:
    """Fail closed if positional suffix invariance is weakened."""

    _equal(
        payload.get("timing_class"),
        "post_A31_implementation_lock_pre_A31_execution_during_A30_"
        "diagnostic_member_ordinal_120_pre_A30_aggregate_pre_A30_COMPLETE",
        "timing disclosure",
    )
    known = payload.get("known_at_freeze", {})
    for key, expected in {
        "A30_run_started_at": "2026-08-24T13:12:21+08:00",
        "A30_member_ordinal_progress_seen": 120,
        "A31_targeted_tests_passed": 62,
        "defect": (
            "A31_checks_pathless_full_cycle_data_nonmapping_counts_before_"
            "prefix_construction_so_a_post_position_100_None_scalar_or_list_"
            "can_still_abort_or_remove_an_otherwise_invariant_prefix"
        ),
        "A26_real_archive_static_structure_result_known": (
            "181_of_181_cycle_data_elements_were_mapping_in_the_fixed_archive"
        ),
    }.items():
        _equal(known.get(key), expected, f"known {key}")
    _bools(
        known,
        (
            "A31_protocol_and_implementation_locked",
            "A31_defect_identified_by_code_review_and_synthetic_counterexample",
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
            "A31_real_archive_execution_started",
            "Stanford_numeric_endpoint_support_or_model_result_seen",
        ),
        False,
        "known unseen disclosure",
    )

    retirement = payload.get("A31_forward_retirement", {})
    _bools(
        retirement,
        (
            "A31_files_and_engineering_receipt_remain_immutable",
            "A31_run_id_will_not_be_reused",
            "A31_engineering_tests_remain_engineering_only",
        ),
        True,
        "A31 preservation",
    )
    _bools(
        retirement,
        ("A31_real_archive_execution_authorized_under_A32",),
        False,
        "A31 execution retirement",
    )

    contract = payload.get("A32_position_preserving_sequence_contract", {})
    _equal(
        contract.get("identity_universe"),
        "all_181_unique_regular_members_proven_by_A26",
        "identity universe",
    )
    _equal(
        contract.get("allowed_element_kind_labels"),
        [
            "mapping_reference",
            "nonmapping_container_reference",
            "numeric_scalar",
            "boolean_scalar",
            "none_scalar",
            "string_or_other_builtin_scalar",
        ],
        "element kind labels",
    )
    _equal(
        contract.get("position_101_or_later_nonmapping_element_action"),
        "record_suffix_structure_failure_without_deleting_or_mutating_"
        "prefix_ledger_or_prefix_row",
        "suffix nonmapping action",
    )
    _equal(
        contract.get("endpoint_action_when_any_suffix_element_is_nonmapping"),
        "semantic_QC_fail_with_unique_member_level_failure_code_and_conserved_"
        "endpoint_flow",
        "endpoint structural action",
    )
    _equal(
        contract.get("prefix_feature_eligibility_may_depend_only_on"),
        [
            "frozen_member_identity_and_archive_membership",
            "root_metadata_required_for_prefix_interpretation",
            "cycle_data_positions_1_through_100_inclusive",
        ],
        "prefix allowlist",
    )
    _equal(
        contract.get("prefix_feature_eligibility_may_not_depend_on"),
        [
            "cycle_data_position_101_or_later_element_kind",
            "post_landmark_followup_length",
            "post_landmark_numeric_or_semantic_QC",
            "event_or_censor_status",
            "endpoint_variant_or_support_gate_result",
        ],
        "prefix denylist",
    )
    _bools(
        contract,
        (
            "parser_must_preserve_each_cycle_data_sequence_position_and_element_kind",
            "positions_1_to_100_each_must_be_mapping_reference",
            "prefix_qualification_ledger_must_preserve_all_181_intended_members",
            "prefix_and_endpoint_outputs_physically_separate",
        ),
        True,
        "positional contract",
    )
    _bools(
        contract,
        ("raw_identity_export_allowed",),
        False,
        "identity firewall",
    )

    scope = payload.get("fail_closed_scope_boundary", {})
    _equal(
        scope.get("guaranteed_suffix_invariance_scope"),
        "valid_nonexecuting_builtin_pickle_container_stream_with_frozen_root_"
        "identity_and_positions_1_to_100_bytes",
        "scope boundary",
    )
    _bools(
        scope,
        (
            "archive_or_pickle_corruption_may_fail_whole_member_or_run",
            "forbidden_reconstruction_or_external_reference_opcode_may_fail_"
            "whole_member_or_run",
            "trailing_bytes_after_pickle_STOP_may_fail_whole_member_or_run",
            "A32_does_not_claim_invariance_to_arbitrary_byte_corruption_or_"
            "unsafe_pickle_programs",
        ),
        True,
        "fail-closed scope",
    )
    _bools(
        scope,
        ("pickle_object_reconstruction_or_deserialization_executed",),
        False,
        "nonexecuting parser",
    )

    attacks = payload.get("mandatory_suffix_invariance_attacks", {})
    _equal(
        set(attacks.get("mutations_after_position_100", [])),
        {
            "mapping_record_to_None",
            "mapping_record_to_numeric_scalar",
            "mapping_record_to_list_container",
            "mapping_record_to_string_scalar",
            "finite_value_to_NaN_inside_mapping",
            "nonnegative_capacity_to_negative_inside_mapping",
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
        attacks.get("negative_controls"),
        [
            "a_position_100_or_earlier_mapping_to_None_must_change_prefix_"
            "eligibility",
            "a_position_100_or_earlier_numeric_QC_mutation_must_be_able_to_"
            "change_prefix_bytes_or_eligibility",
        ],
        "negative controls",
    )

    boundary = payload.get("A30_and_A32_execution_boundary", {})
    for key, expected in {
        "A32_run_id": A32_RUN_ID,
        "Stanford_support_increment_if_future_pass": 1,
        "Stanford_comparable_increment_under_A32": 0,
        "corrected_endpoint_model_ready_family_count_before_A32_execution": 0,
    }.items():
        _equal(boundary.get(key), expected, f"boundary {key}")
    _bools(
        boundary,
        (
            "A30_must_close_naturally",
            "A32_implementation_and_test_lock_required_before_execution",
        ),
        True,
        "execution prerequisites",
    )
    _bools(
        boundary,
        (
            "A30_prefix_is_model_eligible",
            "A32_may_start_before_A30_atomic_close",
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


def validate_protocol_a32(workspace_root: Path) -> dict[str, Any]:
    """Validate A32 and bind it to the immutable A31 chain."""

    root = workspace_root.resolve()
    parent = validate_protocol_a31(root)
    payload = json.loads((root / A32_JSON).read_text(encoding="utf-8"))
    validate_a32_payload(payload)
    _equal(
        payload.get("parent_effective_protocol_chain_sha256"),
        parent["effective_protocol_chain_sha256"],
        "parent chain",
    )
    files = {
        A32_JSON.as_posix(): _sha256(root / A32_JSON),
        A32_MD.as_posix(): _sha256(root / A32_MD),
    }
    bundle = hashlib.sha256(
        json.dumps(files, sort_keys=True, separators=(",", ":")).encode()
    ).hexdigest()
    effective = hashlib.sha256(
        json.dumps(
            {"parent": parent["effective_protocol_chain_sha256"], "A32": bundle},
            sort_keys=True,
            separators=(",", ":"),
        ).encode()
    ).hexdigest()
    return {
        "protocol_id": "LIFETWIN_Q1_V2_1_A32_20260824",
        "decision": (
            "preserve_cycle_data_element_position_and_kind_before_prefix_"
            "eligibility"
        ),
        "parent_effective_protocol_chain_sha256": parent[
            "effective_protocol_chain_sha256"
        ],
        "amendment_a32_bundle_sha256": bundle,
        "effective_protocol_chain_sha256": effective,
        "files": files,
        "assertions": {
            "frozen_before_A31_real_archive_execution": True,
            "A31_run_id_retired_unexecuted": True,
            "A30_prefix_is_diagnostic_only": True,
            "sequence_position_and_element_kind_preserved": True,
            "suffix_nonmapping_attacks_are_mandatory": True,
            "training_or_holdout_access_authorized": False,
        },
    }


def write_protocol_a32_receipts(workspace_root: Path) -> dict[str, Any]:
    """Write deterministic A32 receipt and effective manifest."""

    root = workspace_root.resolve()
    result = validate_protocol_a32(root)
    (root / A32_RECEIPT).write_text(
        json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    manifest = {
        "protocol_id": result["protocol_id"],
        "effective_protocol_chain_sha256": result[
            "effective_protocol_chain_sha256"
        ],
        "parent_effective_protocol_chain_sha256": result[
            "parent_effective_protocol_chain_sha256"
        ],
        "amendment_a32_bundle_sha256": result[
            "amendment_a32_bundle_sha256"
        ],
        "run_id": A32_RUN_ID,
        "A30_run_continues_to_natural_diagnostic_close": True,
        "A30_prefix_is_model_eligible": False,
        "A31_run_id_retired_without_execution": True,
        "identity_ledger_expected_members": 181,
        "prefix_eligibility_scope": "identity_plus_positions_1_to_100_only",
        "cycle_data_element_position_and_kind_preserved": True,
        "support_increment_if_future_pass": 1,
        "comparable_increment_under_A32": 0,
        "training_authorized": False,
        "holdout_numeric_access_or_scoring_authorized": False,
    }
    (root / A32_MANIFEST).write_text(
        json.dumps(manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    return result
