"""Validation and receipt writer for LifeTwin protocol V2.1/A25."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any, Mapping

from lifetwin.experiments.q1_protocol_v2_a24 import validate_protocol_a24


DIRECTORY = Path("research/early_cycle_shift/q1_protocol_v2")
A25_JSON = DIRECTORY / "PROTOCOL_V2_1_AMENDMENT_A25_STANFORD_PROTOCOL_ENTRY_ROLE_CORRECTION_20260824.json"
A25_MD = DIRECTORY / "PROTOCOL_V2_1_AMENDMENT_A25_STANFORD_PROTOCOL_ENTRY_ROLE_CORRECTION_20260824.md"
A25_RECEIPT = DIRECTORY / "PROTOCOL_V2_1_AMENDMENT_A25_RECEIPT.json"
A25_MANIFEST = DIRECTORY / "PROTOCOL_V2_1_A25_EFFECTIVE_MANIFEST.json"
HUST_SCHEMA = Path("research/early_cycle_shift/HUST_RESTRICTED_SCHEMA_PROBE_V0.json")


class ProtocolA25ValidationError(ValueError):
    """Raised when A25 protocol-role definitions drift."""


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _key_digest(value: str) -> str:
    return hashlib.sha256(
        json.dumps([value], ensure_ascii=True, separators=(",", ":")).encode()
    ).hexdigest()


def validate_a25_payload(payload: Mapping[str, Any], *, hust_payload: Mapping[str, Any]) -> None:
    expected_timing = (
        "during_A23_execution_after_member160_progress_pre_A23_final_aggregate_"
        "pre_A24_execution_pre_A25_implementation"
    )
    if payload.get("timing_class") != expected_timing:
        raise ProtocolA25ValidationError("A25 timing drifted")
    known = payload.get("known_at_freeze", {})
    if known.get("A23_final_aggregate_seen") is not False or known.get("A24_execution_started") is not False:
        raise ProtocolA25ValidationError("A25 timing disclosure drifted")
    if known.get("preexisting_HUST_schema_predates_A23_and_A24") is not True:
        raise ProtocolA25ValidationError("A25 preexisting evidence disclosure drifted")

    expected_protocol_fields = {
        "current_in_A", "end_soc", "end_voltage_in_V", "power_in_W",
        "rate_in_C", "start_soc", "start_voltage_in_V", "voltage_in_V",
    }
    schema = hust_payload.get("schema", {})
    for role in ("charge_protocol_variants", "discharge_protocol_variants"):
        variants = schema.get(role, [])
        if len(variants) != 1 or set(variants[0].get("keys", [])) != expected_protocol_fields:
            raise ProtocolA25ValidationError("preexisting HUST protocol vocabulary drifted")

    expected_six = expected_protocol_fields - {"current_in_A", "voltage_in_V"}
    mapping = payload.get("anonymous_hash_to_preexisting_protocol_field_receipt", {})
    if set(mapping.values()) != expected_six or len(mapping) != 6:
        raise ProtocolA25ValidationError("A25 anonymous hash mapping drifted")
    if {_key_digest(value): value for value in expected_six} != dict(mapping):
        raise ProtocolA25ValidationError("A25 anonymous key digest evidence drifted")

    contract = payload.get("protocol_entry_hierarchy_contract", {})
    if set(contract.get("protocol_root_keys", [])) != {"charge_protocol", "discharge_protocol"}:
        raise ProtocolA25ValidationError("A25 protocol root roles drifted")
    if set(contract.get("protocol_entry_required_mapping_keys", [])) != expected_protocol_fields:
        raise ProtocolA25ValidationError("A25 protocol-entry fields drifted")
    if contract.get("protocol_entry_optional_allowed_mapping_keys") != []:
        raise ProtocolA25ValidationError("A25 protocol-entry optional set drifted")
    exact_scalars = {
        "inherits_A23_root_and_cycle_record_contract": True,
        "inherits_A24_per_callsite_provenance_contract": True,
        "protocol_root_keys_remain_optional_but_if_present_must_satisfy_full_role_contract": True,
        "protocol_container_must_be_direct_root_value": True,
        "protocol_container_type": "list",
        "protocol_container_must_be_nonempty": True,
        "every_direct_protocol_element_must_be_mapping": True,
        "current_and_voltage_in_protocol_entry_do_not_satisfy_cycle_record": True,
        "six_condition_fields_are_legal_only_in_protocol_entry": True,
        "protocol_field_at_root_cycle_record_or_auxiliary_action": "fail_as_misplaced_role",
        "unknown_key_not_matching_preexisting_exact_vocabulary_action": "fail_closed",
        "forbidden_outcome_or_split_key_at_any_depth_action": "fail_closed",
        "A24_run_id_action": "retired_without_execution_due_to_known_preexecution_hierarchy_role_omission",
        "unlisted_reads_or_outputs_are_forbidden": True,
    }
    for key, expected in exact_scalars.items():
        if contract.get(key) != expected:
            raise ProtocolA25ValidationError(f"A25 scalar drifted: {key}")
    rule = payload.get("post_audit_rule", {})
    if rule.get("A24_run_must_not_execute") is not True or rule.get("Stanford_development_family_count_increment") != 0:
        raise ProtocolA25ValidationError("A25 post-audit rule drifted")
    for key in (
        "numeric_semantic_access_authorized", "training_authorized",
        "holdout_prediction_commitment_authorized", "holdout_scoring_authorized",
    ):
        if payload.get(key) is not False:
            raise ProtocolA25ValidationError(f"A25 authorization drifted: {key}")


def validate_protocol_a25(workspace_root: Path) -> dict[str, Any]:
    root = workspace_root.resolve()
    parent = validate_protocol_a24(root)
    payload = json.loads((root / A25_JSON).read_text(encoding="utf-8"))
    hust_path = root / HUST_SCHEMA
    hust_payload = json.loads(hust_path.read_text(encoding="utf-8"))
    validate_a25_payload(payload, hust_payload=hust_payload)
    if payload.get("parent_effective_protocol_chain_sha256") != parent["effective_protocol_chain_sha256"]:
        raise ProtocolA25ValidationError("A25 parent chain drifted")
    known = payload["known_at_freeze"]
    if known.get("preexisting_HUST_schema_sha256") != _sha256(hust_path):
        raise ProtocolA25ValidationError("A25 preexisting HUST hash drifted")
    files = {
        A25_JSON.as_posix(): _sha256(root / A25_JSON),
        A25_MD.as_posix(): _sha256(root / A25_MD),
        HUST_SCHEMA.as_posix(): _sha256(hust_path),
    }
    bundle = hashlib.sha256(
        json.dumps(files, sort_keys=True, separators=(",", ":")).encode()
    ).hexdigest()
    effective = hashlib.sha256(
        json.dumps(
            {"parent": parent["effective_protocol_chain_sha256"], "A25": bundle},
            sort_keys=True,
            separators=(",", ":"),
        ).encode()
    ).hexdigest()
    return {
        "protocol_id": "LIFETWIN_Q1_V2_1_A25_20260824",
        "decision": "retire_A24_unexecuted_then_after_A23_closes_run_protocol_role_and_callsite_static_audit_once",
        "parent_effective_protocol_chain_sha256": parent["effective_protocol_chain_sha256"],
        "amendment_a25_bundle_sha256": bundle,
        "effective_protocol_chain_sha256": effective,
        "files": files,
        "assertions": {
            "frozen_before_A23_final_aggregate": True,
            "A24_retired_before_execution": True,
            "six_hashes_match_preexisting_protocol_vocabulary": True,
            "protocol_and_cycle_roles_separate": True,
            "numeric_semantic_access_authorized": False,
            "source_count_increment": 0,
            "training_authorized": False,
        },
    }


def write_protocol_a25_receipts(workspace_root: Path) -> dict[str, Any]:
    root = workspace_root.resolve()
    result = validate_protocol_a25(root)
    (root / A25_RECEIPT).write_text(
        json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    manifest = {
        "protocol_id": result["protocol_id"],
        "effective_protocol_chain_sha256": result["effective_protocol_chain_sha256"],
        "parent_effective_protocol_chain_sha256": result["parent_effective_protocol_chain_sha256"],
        "amendment_a25_bundle_sha256": result["amendment_a25_bundle_sha256"],
        "run_id": "STANFORD_HIERARCHICAL_SCHEMA_PROTOCOL_ROLE_AND_CALLSITE_AUDIT_V2_1_A25_A1",
        "A24_retired_without_execution": True,
        "numeric_semantic_access_authorized": False,
        "source_count_increment": 0,
        "training_authorized": False,
    }
    (root / A25_MANIFEST).write_text(
        json.dumps(manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    return result
