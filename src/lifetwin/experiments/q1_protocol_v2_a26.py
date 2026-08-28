"""Validation and receipt writer for LifeTwin protocol V2.1/A26."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any, Mapping

from lifetwin.experiments.q1_protocol_v2_a25 import validate_protocol_a25


DIRECTORY = Path("research/early_cycle_shift/q1_protocol_v2")
A26_JSON = DIRECTORY / (
    "PROTOCOL_V2_1_AMENDMENT_A26_STANFORD_EDGE_PATH_ALIAS_CORRECTION_20260824.json"
)
A26_MD = DIRECTORY / (
    "PROTOCOL_V2_1_AMENDMENT_A26_STANFORD_EDGE_PATH_ALIAS_CORRECTION_20260824.md"
)
A26_RECEIPT = DIRECTORY / "PROTOCOL_V2_1_AMENDMENT_A26_RECEIPT.json"
A26_MANIFEST = DIRECTORY / "PROTOCOL_V2_1_A26_EFFECTIVE_MANIFEST.json"


class ProtocolA26ValidationError(ValueError):
    """Raised when the frozen A26 edge-path contract drifts."""


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def validate_a26_payload(payload: Mapping[str, Any]) -> None:
    expected_timing = (
        "during_A25_execution_after_member100_progress_pre_A25_final_aggregate_"
        "pre_A26_implementation_pre_numeric_access"
    )
    if payload.get("timing_class") != expected_timing:
        raise ProtocolA26ValidationError("A26 timing disclosure drifted")
    known = payload.get("known_at_freeze", {})
    expected_known = {
        "A25_execution_started": True,
        "A25_last_seen_completed_member_ordinal": 100,
        "A25_expected_member_count": 181,
        "A25_final_aggregate_seen": False,
        "A25_completion_marker_seen": False,
        "A25_existing_role_router_uses_protocol_container_ID_membership": True,
        "A25_existing_parser_temporarily_monkey_patches_A24_module_callback": True,
        "synthetic_cross_role_alias_counterexample_seen": True,
        "Stanford_numeric_semantics_endpoint_support_or_measurement_comparability_seen": False,
        "V2_interval_model_prediction_seen": False,
    }
    for key, expected in expected_known.items():
        if known.get(key) != expected:
            raise ProtocolA26ValidationError(f"A26 known-at-freeze drifted: {key}")

    contract = payload.get("edge_path_role_contract", {})
    expected_contract = {
        "run_id": "STANFORD_EDGE_PATH_ALIAS_AND_CALLSITE_AUDIT_V2_1_A26_A1",
        "inherits_A25_root_cycle_and_protocol_field_vocabularies": True,
        "inherits_A24_per_callsite_allowlist_without_import_time_or_runtime_global_mutation": True,
        "role_assignment_unit": (
            "parent_container_ID_plus_current_mapping_key_plus_child_container_ID_edge"
        ),
        "cycle_list_role_requires_current_parent_is_root_and_current_key_is_cycle_data_and_child_is_bound_cycle_data_value": True,
        "protocol_list_role_requires_current_parent_is_root_and_current_key_is_charge_protocol_or_discharge_protocol_and_child_is_that_keys_bound_value": True,
        "container_previously_seen_through_a_protocol_edge_does_not_change_role_of_an_auxiliary_edge": True,
        "visited_identity_must_include_semantic_path_role": True,
        "charge_and_discharge_may_share_the_same_protocol_list": True,
        "protocol_list_or_entry_also_reachable_from_description_reference_or_other_auxiliary_edge_action": "fail_closed_cross_role_alias",
        "protocol_entry_also_reachable_from_cycle_path_action": "fail_closed_cross_role_alias",
        "cycle_list_or_cycle_record_also_reachable_from_protocol_or_auxiliary_path_action": "fail_closed_cross_role_alias",
        "six_protocol_condition_fields_legal_only_at_direct_protocol_entry_mapping": True,
        "current_in_A_and_voltage_in_V_at_protocol_entry_do_not_satisfy_cycle_record": True,
        "forbidden_outcome_or_split_key_at_any_depth_action": "fail_closed",
        "unknown_key_outside_exact_frozen_vocabularies_action": "fail_closed",
        "cross_role_alias_counts_required_in_aggregate": True,
    }
    for key, expected in expected_contract.items():
        if contract.get(key) != expected:
            raise ProtocolA26ValidationError(f"A26 edge-path contract drifted: {key}")

    side_effect = payload.get("interpreter_side_effect_contract", {})
    expected_side_effect = {
        "A26_may_mutate_a24_module_globals": False,
        "hierarchy_callback_must_be_explicit_argument_or_A26_local_interpreter": True,
        "a24_hierarchy_callback_object_identity_must_match_before_and_after_A26_calls": True,
        "concurrent_A24_and_A26_fixture_results_must_remain_protocol_specific": True,
        "pickle_reconstruction_or_deserialization_executed": False,
        "numeric_opcode_arguments_interpreted_or_exported": False,
    }
    for key, expected in expected_side_effect.items():
        if side_effect.get(key) != expected:
            raise ProtocolA26ValidationError(f"A26 side-effect contract drifted: {key}")

    historical = payload.get("historical_interpretation", {})
    for key in (
        "A25_run_must_continue_to_natural_close",
        "A25_files_and_final_result_remain_immutable",
        "A25_if_completed_pass_may_only_mean_no_alias_was_detected_by_its_ID_based_router",
        "A25_does_not_prove_absence_of_cross_role_alias",
        "A26_must_complete_before_any_numeric_access",
        "processed_selected_181_cell_cohort_wording_persists",
        "third_party_BatteryLife_split_firewall_persists",
    ):
        if historical.get(key) is not True:
            raise ProtocolA26ValidationError(f"A26 historical boundary drifted: {key}")
    if historical.get("Stanford_development_family_count_increment") != 0:
        raise ProtocolA26ValidationError("A26 source increment drifted")
    for key in (
        "numeric_semantic_access_authorized",
        "training_authorized",
        "holdout_prediction_commitment_authorized",
        "holdout_scoring_authorized",
    ):
        if payload.get(key) is not False:
            raise ProtocolA26ValidationError(f"A26 authorization drifted: {key}")


def validate_protocol_a26(workspace_root: Path) -> dict[str, Any]:
    root = workspace_root.resolve()
    parent = validate_protocol_a25(root)
    payload = json.loads((root / A26_JSON).read_text(encoding="utf-8"))
    validate_a26_payload(payload)
    if (
        payload.get("parent_effective_protocol_chain_sha256")
        != parent["effective_protocol_chain_sha256"]
    ):
        raise ProtocolA26ValidationError("A26 parent chain drifted")
    files = {
        A26_JSON.as_posix(): _sha256(root / A26_JSON),
        A26_MD.as_posix(): _sha256(root / A26_MD),
    }
    bundle = hashlib.sha256(
        json.dumps(files, sort_keys=True, separators=(",", ":")).encode()
    ).hexdigest()
    effective = hashlib.sha256(
        json.dumps(
            {"parent": parent["effective_protocol_chain_sha256"], "A26": bundle},
            sort_keys=True,
            separators=(",", ":"),
        ).encode()
    ).hexdigest()
    return {
        "protocol_id": "LIFETWIN_Q1_V2_1_A26_20260824",
        "decision": "let_A25_close_immutably_then_run_edge_path_alias_and_callsite_audit_once_before_numeric_access",
        "parent_effective_protocol_chain_sha256": parent[
            "effective_protocol_chain_sha256"
        ],
        "amendment_a26_bundle_sha256": bundle,
        "effective_protocol_chain_sha256": effective,
        "files": files,
        "assertions": {
            "frozen_before_A25_final_aggregate": True,
            "edge_role_not_container_membership": True,
            "cross_role_alias_fail_closed": True,
            "A24_module_global_mutation_forbidden": True,
            "numeric_semantic_access_authorized": False,
            "source_count_increment": 0,
            "training_authorized": False,
        },
    }


def write_protocol_a26_receipts(workspace_root: Path) -> dict[str, Any]:
    root = workspace_root.resolve()
    result = validate_protocol_a26(root)
    (root / A26_RECEIPT).write_text(
        json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    manifest = {
        "protocol_id": result["protocol_id"],
        "effective_protocol_chain_sha256": result["effective_protocol_chain_sha256"],
        "parent_effective_protocol_chain_sha256": result[
            "parent_effective_protocol_chain_sha256"
        ],
        "amendment_a26_bundle_sha256": result["amendment_a26_bundle_sha256"],
        "run_id": "STANFORD_EDGE_PATH_ALIAS_AND_CALLSITE_AUDIT_V2_1_A26_A1",
        "A25_must_close_immutably_before_A26_execution": True,
        "numeric_semantic_access_authorized": False,
        "source_count_increment": 0,
        "training_authorized": False,
    }
    (root / A26_MANIFEST).write_text(
        json.dumps(manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    return result
