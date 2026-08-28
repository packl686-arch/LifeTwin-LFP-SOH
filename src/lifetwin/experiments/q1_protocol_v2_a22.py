"""Validation and receipt writer for LifeTwin protocol V2.1/A22."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any, Mapping

from lifetwin.experiments.q1_protocol_v2_a21 import validate_protocol_a21


DIRECTORY = Path("research/early_cycle_shift/q1_protocol_v2")
A22_JSON = DIRECTORY / "PROTOCOL_V2_1_AMENDMENT_A22_STANFORD_MAPPING_KEY_AND_RECONSTRUCTION_CORRECTION_20260824.json"
A22_MD = DIRECTORY / "PROTOCOL_V2_1_AMENDMENT_A22_STANFORD_MAPPING_KEY_AND_RECONSTRUCTION_CORRECTION_20260824.md"
A22_RECEIPT = DIRECTORY / "PROTOCOL_V2_1_AMENDMENT_A22_RECEIPT.json"
A22_MANIFEST = DIRECTORY / "PROTOCOL_V2_1_A22_EFFECTIVE_MANIFEST.json"


class ProtocolA22ValidationError(ValueError):
    """Raised when A22 corrected definitions drift."""


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def validate_a22_payload(payload: Mapping[str, Any]) -> None:
    if payload.get("timing_class") != "during_A21_execution_after_member50_progress_pre_A21_final_aggregate_pre_A22_implementation_pre_corrected_archive_scan":
        raise ProtocolA22ValidationError("A22 timing drifted")
    known = payload.get("known_at_freeze", {})
    if known.get("A21_final_aggregate_seen") is not False or known.get("A21_parser_counts_documented_strings_without_proving_mapping_key_position") is not True:
        raise ProtocolA22ValidationError("A22 known-information disclosure drifted")
    contract = payload.get("corrected_static_contract", {})
    required = {
        "cell_id",
        "cycle_data",
        "cycle_number",
        "current_in_A",
        "discharge_capacity_in_Ah",
        "time_in_s",
        "nominal_capacity_in_Ah",
    }
    optional = {
        "voltage_in_V", "charge_capacity_in_Ah", "temperature_in_C", "internal_resistance_in_ohm",
        "form_factor", "anode_material", "cathode_material", "electrolyte_material", "depth_of_charge",
        "depth_of_discharge", "already_spent_cycles", "max_voltage_limit_in_V", "min_voltage_limit_in_V",
        "max_current_limit_in_A", "min_current_limit_in_A", "reference", "description", "charge_protocol",
        "discharge_protocol", "SOC_interval",
    }
    forbidden = {
        "cycle_life", "life", "lifetime", "l80", "label", "target", "remaining_useful_life", "rul",
        "end_of_life", "eol", "batterylife_split", "batterylife_train", "batterylife_validation",
        "batterylife_test", "third_party_split_label",
    }
    globals_allowed = {
        "numpy.core.multiarray._reconstruct",
        "numpy._core.multiarray._reconstruct",
        "numpy.ndarray",
        "numpy.dtype",
    }
    if set(contract.get("required_core_mapping_keys", [])) != required:
        raise ProtocolA22ValidationError("A22 required keys drifted")
    if set(contract.get("optional_allowed_mapping_keys", [])) != optional:
        raise ProtocolA22ValidationError("A22 optional keys drifted")
    if set(contract.get("forbidden_outcome_or_split_mapping_keys_normalized", [])) != forbidden:
        raise ProtocolA22ValidationError("A22 forbidden keys drifted")
    if set(contract.get("known_reconstruction_globals", [])) != globals_allowed:
        raise ProtocolA22ValidationError("A22 reconstruction allowlist drifted")
    if required & optional or required & forbidden or optional & forbidden:
        raise ProtocolA22ValidationError("A22 field groups overlap")
    scalar_expected = {
        "unknown_mapping_key_action": "block_numeric_access_pending_new_outcome_free_review",
        "missing_required_key_action": "fail_schema_contract",
        "forbidden_key_action": "fail_closed_as_leakage_risk",
        "optional_key_missing_action": "report_coverage_only",
        "unknown_global_action": "fail_closed_before_deserialization",
        "unlisted_reads_or_outputs_are_forbidden": True,
    }
    for key, expected in scalar_expected.items():
        if contract.get(key) != expected:
            raise ProtocolA22ValidationError(f"A22 scalar drifted: {key}")
    rule = payload.get("post_audit_rule", {})
    if rule.get("A21_output_is_inventory_only_regardless_of_its_internal_gate_label") is not True or rule.get("Stanford_development_family_count_increment") != 0:
        raise ProtocolA22ValidationError("A22 post-audit rule drifted")
    for key in ("numeric_semantic_access_authorized", "training_authorized", "holdout_prediction_commitment_authorized", "holdout_scoring_authorized"):
        if payload.get(key) is not False:
            raise ProtocolA22ValidationError(f"A22 authorization drifted: {key}")


def validate_protocol_a22(workspace_root: Path) -> dict[str, Any]:
    root = workspace_root.resolve()
    parent = validate_protocol_a21(root)
    payload = json.loads((root / A22_JSON).read_text(encoding="utf-8"))
    validate_a22_payload(payload)
    if payload.get("parent_effective_protocol_chain_sha256") != parent["effective_protocol_chain_sha256"]:
        raise ProtocolA22ValidationError("A22 parent chain drifted")
    files = {A22_JSON.as_posix(): _sha256(root / A22_JSON), A22_MD.as_posix(): _sha256(root / A22_MD)}
    bundle = hashlib.sha256(json.dumps(files, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
    effective = hashlib.sha256(json.dumps({"parent": parent["effective_protocol_chain_sha256"], "A22": bundle}, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
    return {
        "protocol_id": "LIFETWIN_Q1_V2_1_A22_20260824",
        "decision": "after_A21_closes_corrected_mapping_key_and_reconstruction_audit_may_run_once",
        "parent_effective_protocol_chain_sha256": parent["effective_protocol_chain_sha256"],
        "amendment_a22_bundle_sha256": bundle,
        "effective_protocol_chain_sha256": effective,
        "files": files,
        "assertions": {
            "frozen_before_A21_final_aggregate": True,
            "A21_inventory_only": True,
            "mapping_key_position_proof_required": True,
            "field_groups_disjoint": True,
            "ordinary_known_reconstruction_not_automatically_malicious": True,
            "numeric_semantic_access_authorized": False,
            "source_count_increment": 0,
            "training_authorized": False,
        },
    }


def write_protocol_a22_receipts(workspace_root: Path) -> dict[str, Any]:
    root = workspace_root.resolve()
    result = validate_protocol_a22(root)
    (root / A22_RECEIPT).write_text(json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    manifest = {
        "protocol_id": result["protocol_id"],
        "effective_protocol_chain_sha256": result["effective_protocol_chain_sha256"],
        "parent_effective_protocol_chain_sha256": result["parent_effective_protocol_chain_sha256"],
        "amendment_a22_bundle_sha256": result["amendment_a22_bundle_sha256"],
        "run_id": "STANFORD_MAPPING_KEY_AND_RECONSTRUCTION_AUDIT_V2_1_A22_A1",
        "A21_inventory_only": True,
        "numeric_semantic_access_authorized": False,
        "source_count_increment": 0,
        "training_authorized": False,
    }
    (root / A22_MANIFEST).write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return result
