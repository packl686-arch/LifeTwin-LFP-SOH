"""Validation and receipt writer for LifeTwin protocol V2.1/A24."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any, Mapping

from lifetwin.experiments.q1_protocol_v2_a23 import validate_protocol_a23


DIRECTORY = Path("research/early_cycle_shift/q1_protocol_v2")
A24_JSON = DIRECTORY / "PROTOCOL_V2_1_AMENDMENT_A24_STANFORD_RECONSTRUCTION_CALLSITE_CORRECTION_20260824.json"
A24_MD = DIRECTORY / "PROTOCOL_V2_1_AMENDMENT_A24_STANFORD_RECONSTRUCTION_CALLSITE_CORRECTION_20260824.md"
A24_RECEIPT = DIRECTORY / "PROTOCOL_V2_1_AMENDMENT_A24_RECEIPT.json"
A24_MANIFEST = DIRECTORY / "PROTOCOL_V2_1_A24_EFFECTIVE_MANIFEST.json"


class ProtocolA24ValidationError(ValueError):
    """Raised when A24 callsite definitions drift."""


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def validate_a24_payload(payload: Mapping[str, Any]) -> None:
    expected_timing = (
        "during_A23_execution_after_member20_progress_pre_A23_final_aggregate_"
        "pre_A24_implementation_pre_callsite_archive_scan"
    )
    if payload.get("timing_class") != expected_timing:
        raise ProtocolA24ValidationError("A24 timing drifted")
    known = payload.get("known_at_freeze", {})
    if known.get("A23_final_aggregate_seen") is not False:
        raise ProtocolA24ValidationError("A24 final-result disclosure drifted")
    if known.get("A23_reconstruction_classifier_does_not_bind_each_callsite_to_callable_or_receiver_provenance") is not True:
        raise ProtocolA24ValidationError("A24 callsite defect disclosure drifted")
    if known.get("A23_must_complete_unchanged_and_reconstruction_part_is_inventory_only") is not True:
        raise ProtocolA24ValidationError("A23 immutable interpretation drifted")

    contract = payload.get("callsite_static_contract", {})
    known_globals = {
        "numpy._core.multiarray._reconstruct", "numpy.core.multiarray._reconstruct",
        "numpy.dtype", "numpy.ndarray",
    }
    callables = {
        "numpy._core.multiarray._reconstruct", "numpy.core.multiarray._reconstruct", "numpy.dtype"
    }
    exact_sets = {
        "known_global_references": known_globals,
        "allowlisted_reduce_callables": callables,
        "allowlisted_newobj_classes": set(),
        "allowlisted_build_receiver_producers": callables,
    }
    for key, expected in exact_sets.items():
        if set(contract.get(key, [])) != expected:
            raise ProtocolA24ValidationError(f"A24 exact set drifted: {key}")
    exact_scalars = {
        "inherits_A23_hierarchical_field_and_path_contract_exactly": True,
        "reduce_requirement": "callable_at_each_REDUCE_must_resolve_to_allowlisted_global_including_through_memo",
        "reduce_output_provenance": "reconstructed_by_exact_resolved_callable",
        "build_requirement": "receiver_at_each_BUILD_must_resolve_to_object_reconstructed_by_allowlisted_build_receiver_producer",
        "newobj_requirement": "class_at_each_NEWOBJ_or_NEWOBJ_EX_must_resolve_to_allowlisted_class_including_through_memo",
        "obj_inst_action": "fail_closed_as_unexpected_reconstruction_callsite",
        "unresolved_or_wrong_kind_callsite_action": "fail_closed_before_deserialization",
        "unknown_global_or_reference_action": "fail_closed_before_deserialization",
        "dependency_pass_wording": "allowlisted_callsites_resolved_without_execution_not_safe_deserialization",
        "not_malicious_wording_forbidden": True,
        "every_reconstruction_callsite_reports_total_resolved_unresolved_counts": True,
        "dependency_gate_requires_zero_unresolved_callsites": True,
        "unlisted_reads_or_outputs_are_forbidden": True,
    }
    for key, expected in exact_scalars.items():
        if contract.get(key) != expected:
            raise ProtocolA24ValidationError(f"A24 scalar drifted: {key}")
    rule = payload.get("post_audit_rule", {})
    if rule.get("A23_reconstruction_dependency_result_is_inventory_only_regardless_of_internal_label") is not True:
        raise ProtocolA24ValidationError("A23 reconstruction interpretation drifted")
    if rule.get("Stanford_development_family_count_increment") != 0:
        raise ProtocolA24ValidationError("A24 source-count rule drifted")
    for key in (
        "numeric_semantic_access_authorized", "training_authorized",
        "holdout_prediction_commitment_authorized", "holdout_scoring_authorized",
    ):
        if payload.get(key) is not False:
            raise ProtocolA24ValidationError(f"A24 authorization drifted: {key}")


def validate_protocol_a24(workspace_root: Path) -> dict[str, Any]:
    root = workspace_root.resolve()
    parent = validate_protocol_a23(root)
    payload = json.loads((root / A24_JSON).read_text(encoding="utf-8"))
    validate_a24_payload(payload)
    if payload.get("parent_effective_protocol_chain_sha256") != parent["effective_protocol_chain_sha256"]:
        raise ProtocolA24ValidationError("A24 parent chain drifted")
    files = {
        A24_JSON.as_posix(): _sha256(root / A24_JSON),
        A24_MD.as_posix(): _sha256(root / A24_MD),
    }
    bundle = hashlib.sha256(
        json.dumps(files, sort_keys=True, separators=(",", ":")).encode()
    ).hexdigest()
    effective = hashlib.sha256(
        json.dumps(
            {"parent": parent["effective_protocol_chain_sha256"], "A24": bundle},
            sort_keys=True,
            separators=(",", ":"),
        ).encode()
    ).hexdigest()
    return {
        "protocol_id": "LIFETWIN_Q1_V2_1_A24_20260824",
        "decision": "after_A23_closes_hierarchical_and_callsite_static_audit_may_run_once",
        "parent_effective_protocol_chain_sha256": parent["effective_protocol_chain_sha256"],
        "amendment_a24_bundle_sha256": bundle,
        "effective_protocol_chain_sha256": effective,
        "files": files,
        "assertions": {
            "frozen_before_A23_final_aggregate": True,
            "A23_reconstruction_inventory_only": True,
            "each_reconstruction_callsite_requires_resolved_provenance": True,
            "no_not_malicious_wording": True,
            "numeric_semantic_access_authorized": False,
            "source_count_increment": 0,
            "training_authorized": False,
        },
    }


def write_protocol_a24_receipts(workspace_root: Path) -> dict[str, Any]:
    root = workspace_root.resolve()
    result = validate_protocol_a24(root)
    (root / A24_RECEIPT).write_text(
        json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    manifest = {
        "protocol_id": result["protocol_id"],
        "effective_protocol_chain_sha256": result["effective_protocol_chain_sha256"],
        "parent_effective_protocol_chain_sha256": result["parent_effective_protocol_chain_sha256"],
        "amendment_a24_bundle_sha256": result["amendment_a24_bundle_sha256"],
        "run_id": "STANFORD_HIERARCHICAL_SCHEMA_AND_CALLSITE_AUDIT_V2_1_A24_A1",
        "A23_reconstruction_inventory_only": True,
        "numeric_semantic_access_authorized": False,
        "source_count_increment": 0,
        "training_authorized": False,
    }
    (root / A24_MANIFEST).write_text(
        json.dumps(manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    return result
