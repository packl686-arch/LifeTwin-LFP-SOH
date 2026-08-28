"""Validation and receipt writer for LifeTwin protocol V2.1/A23."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any, Mapping

from lifetwin.experiments.q1_protocol_v2_a22 import validate_protocol_a22


DIRECTORY = Path("research/early_cycle_shift/q1_protocol_v2")
A23_JSON = DIRECTORY / "PROTOCOL_V2_1_AMENDMENT_A23_STANFORD_HIERARCHICAL_SCHEMA_CORRECTION_20260824.json"
A23_MD = DIRECTORY / "PROTOCOL_V2_1_AMENDMENT_A23_STANFORD_HIERARCHICAL_SCHEMA_CORRECTION_20260824.md"
A23_RECEIPT = DIRECTORY / "PROTOCOL_V2_1_AMENDMENT_A23_RECEIPT.json"
A23_MANIFEST = DIRECTORY / "PROTOCOL_V2_1_A23_EFFECTIVE_MANIFEST.json"


class ProtocolA23ValidationError(ValueError):
    """Raised when A23 hierarchical definitions drift."""


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def validate_a23_payload(payload: Mapping[str, Any]) -> None:
    expected_timing = (
        "during_A22_execution_after_member40_progress_pre_A22_final_aggregate_"
        "pre_A23_implementation_pre_hierarchical_archive_scan"
    )
    if payload.get("timing_class") != expected_timing:
        raise ProtocolA23ValidationError("A23 timing drifted")
    known = payload.get("known_at_freeze", {})
    if known.get("A22_final_aggregate_seen") is not False:
        raise ProtocolA23ValidationError("A23 final-result disclosure drifted")
    if known.get("A22_proves_mapping_key_position_but_discards_parent_child_path") is not True:
        raise ProtocolA23ValidationError("A23 path defect disclosure drifted")
    if known.get("A22_must_complete_unchanged_and_be_reclassified_as_pathless_mapping_key_inventory") is not True:
        raise ProtocolA23ValidationError("A22 immutable interpretation drifted")

    contract = payload.get("hierarchical_static_contract", {})
    root_required = {"cell_id", "cycle_data", "nominal_capacity_in_Ah"}
    root_optional = {
        "SOC_interval", "already_spent_cycles", "anode_material", "cathode_material",
        "charge_protocol", "depth_of_charge", "depth_of_discharge", "description",
        "discharge_protocol", "electrolyte_material", "form_factor", "max_current_limit_in_A",
        "max_voltage_limit_in_V", "min_current_limit_in_A", "min_voltage_limit_in_V", "reference",
    }
    cycle_required = {
        "cycle_number", "current_in_A", "discharge_capacity_in_Ah", "time_in_s"
    }
    cycle_optional = {
        "charge_capacity_in_Ah", "internal_resistance_in_ohm", "temperature_in_C", "voltage_in_V"
    }
    forbidden = {
        "batterylife_split", "batterylife_test", "batterylife_train", "batterylife_validation",
        "cycle_life", "end_of_life", "eol", "l80", "label", "life", "lifetime",
        "remaining_useful_life", "rul", "target", "third_party_split_label",
    }
    globals_allowed = {
        "numpy._core.multiarray._reconstruct", "numpy.core.multiarray._reconstruct",
        "numpy.dtype", "numpy.ndarray",
    }
    exact_sets = {
        "root_required_mapping_keys": root_required,
        "root_optional_allowed_mapping_keys": root_optional,
        "cycle_record_required_mapping_keys": cycle_required,
        "cycle_record_optional_allowed_mapping_keys": cycle_optional,
        "forbidden_outcome_or_split_mapping_keys_normalized_recursive": forbidden,
        "known_reconstruction_globals": globals_allowed,
    }
    for key, expected in exact_sets.items():
        if set(contract.get(key, [])) != expected:
            raise ProtocolA23ValidationError(f"A23 exact set drifted: {key}")
    groups = [root_required, root_optional, cycle_required, cycle_optional, forbidden]
    for index, left in enumerate(groups):
        for right in groups[index + 1 :]:
            if left & right:
                raise ProtocolA23ValidationError("A23 field groups overlap")

    exact_scalars = {
        "root_object_must_be_mapping": True,
        "cycle_data_must_be_direct_root_value": True,
        "cycle_data_container_type": "list",
        "cycle_data_must_be_nonempty": True,
        "every_direct_cycle_data_element_must_be_mapping": True,
        "every_cycle_record_must_contain_all_required_cycle_keys": True,
        "misplaced_known_task_key_action": "fail_hierarchical_schema_contract",
        "unknown_string_mapping_key_at_any_depth_action": "block_numeric_access_pending_new_outcome_free_review",
        "nonstring_mapping_key_at_any_depth_action": "block_numeric_access",
        "forbidden_key_at_any_depth_action": "fail_closed_as_leakage_risk",
        "unknown_global_action": "fail_closed_before_deserialization",
        "optional_key_missing_action": "report_layer_specific_coverage_only",
        "unlisted_reads_or_outputs_are_forbidden": True,
    }
    for key, expected in exact_scalars.items():
        if contract.get(key) != expected:
            raise ProtocolA23ValidationError(f"A23 scalar drifted: {key}")

    rule = payload.get("post_audit_rule", {})
    if rule.get("A22_output_is_pathless_mapping_key_and_reconstruction_inventory_regardless_of_internal_gate_label") is not True:
        raise ProtocolA23ValidationError("A22 interpretation drifted")
    if rule.get("Stanford_development_family_count_increment") != 0:
        raise ProtocolA23ValidationError("A23 source-count rule drifted")
    for key in (
        "numeric_semantic_access_authorized", "training_authorized",
        "holdout_prediction_commitment_authorized", "holdout_scoring_authorized",
    ):
        if payload.get(key) is not False:
            raise ProtocolA23ValidationError(f"A23 authorization drifted: {key}")


def validate_protocol_a23(workspace_root: Path) -> dict[str, Any]:
    root = workspace_root.resolve()
    parent = validate_protocol_a22(root)
    payload = json.loads((root / A23_JSON).read_text(encoding="utf-8"))
    validate_a23_payload(payload)
    if payload.get("parent_effective_protocol_chain_sha256") != parent["effective_protocol_chain_sha256"]:
        raise ProtocolA23ValidationError("A23 parent chain drifted")
    files = {
        A23_JSON.as_posix(): _sha256(root / A23_JSON),
        A23_MD.as_posix(): _sha256(root / A23_MD),
    }
    bundle = hashlib.sha256(
        json.dumps(files, sort_keys=True, separators=(",", ":")).encode()
    ).hexdigest()
    effective = hashlib.sha256(
        json.dumps(
            {"parent": parent["effective_protocol_chain_sha256"], "A23": bundle},
            sort_keys=True,
            separators=(",", ":"),
        ).encode()
    ).hexdigest()
    return {
        "protocol_id": "LIFETWIN_Q1_V2_1_A23_20260824",
        "decision": "after_A22_closes_path_aware_hierarchical_static_audit_may_run_once",
        "parent_effective_protocol_chain_sha256": parent["effective_protocol_chain_sha256"],
        "amendment_a23_bundle_sha256": bundle,
        "effective_protocol_chain_sha256": effective,
        "files": files,
        "assertions": {
            "frozen_before_A22_final_aggregate": True,
            "A22_pathless_inventory_only": True,
            "root_and_cycle_record_layers_separate": True,
            "cycle_data_nonempty_direct_list_of_mappings": True,
            "forbidden_keys_block_recursively": True,
            "numeric_semantic_access_authorized": False,
            "source_count_increment": 0,
            "training_authorized": False,
        },
    }


def write_protocol_a23_receipts(workspace_root: Path) -> dict[str, Any]:
    root = workspace_root.resolve()
    result = validate_protocol_a23(root)
    (root / A23_RECEIPT).write_text(
        json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    manifest = {
        "protocol_id": result["protocol_id"],
        "effective_protocol_chain_sha256": result["effective_protocol_chain_sha256"],
        "parent_effective_protocol_chain_sha256": result["parent_effective_protocol_chain_sha256"],
        "amendment_a23_bundle_sha256": result["amendment_a23_bundle_sha256"],
        "run_id": "STANFORD_HIERARCHICAL_SCHEMA_AUDIT_V2_1_A23_A1",
        "A22_pathless_inventory_only": True,
        "numeric_semantic_access_authorized": False,
        "source_count_increment": 0,
        "training_authorized": False,
    }
    (root / A23_MANIFEST).write_text(
        json.dumps(manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    return result
