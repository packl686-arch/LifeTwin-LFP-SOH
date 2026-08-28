"""Validation and receipt writer for LifeTwin protocol V2.1/A33."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any, Mapping

from lifetwin.experiments.q1_protocol_v2_a32 import validate_protocol_a32


DIRECTORY = Path("research/early_cycle_shift/q1_protocol_v2")
A33_JSON = DIRECTORY / (
    "PROTOCOL_V2_1_AMENDMENT_A33_STANFORD_MODULE_ENTRYPOINT_REPAIR_20260824.json"
)
A33_MD = DIRECTORY / (
    "PROTOCOL_V2_1_AMENDMENT_A33_STANFORD_MODULE_ENTRYPOINT_REPAIR_20260824.md"
)
A33_RECEIPT = DIRECTORY / "PROTOCOL_V2_1_AMENDMENT_A33_RECEIPT.json"
A33_MANIFEST = DIRECTORY / "PROTOCOL_V2_1_A33_EFFECTIVE_MANIFEST.json"
A33_RUN_ID = (
    "STANFORD_POSITIONAL_PREFIX_SUFFIX_FIREWALL_INTERVAL_SUPPORT_V2_1_A33_A1"
)


class ProtocolA33ValidationError(ValueError):
    """Raised when the frozen A33 mechanical repair drifts."""


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _equal(actual: Any, expected: Any, label: str) -> None:
    if actual != expected:
        raise ProtocolA33ValidationError(f"A33 {label} drifted")


def _bools(
    mapping: Mapping[str, Any], keys: tuple[str, ...], expected: bool, label: str
) -> None:
    for key in keys:
        if mapping.get(key) is not expected:
            raise ProtocolA33ValidationError(f"A33 {label} drifted: {key}")


def validate_a33_payload(payload: Mapping[str, Any]) -> None:
    _equal(
        payload.get("timing_class"),
        "post_A30_diagnostic_COMPLETE_post_A32_A1_pre_main_execution_failure_"
        "pre_A33_real_archive_access",
        "timing disclosure",
    )
    _equal(
        payload.get("classification"),
        "forward_post_result_mechanical_entrypoint_repair_without_scientific_"
        "engine_change",
        "classification",
    )
    known = payload.get("known_at_freeze", {})
    for key, expected in {
        "A30_prefix_row_count": 0,
        "A30_endpoint_row_count": 181,
        "A30_semantic_QC_failure_member_count": 181,
        "A30_scientific_support_gate_status": "failed",
        "A32_A1_computation_status": "failed_before_main",
        "A32_A1_failure_class": "entrypoint_import_resolution_failure",
    }.items():
        _equal(known.get(key), expected, f"known {key}")
    _bools(
        known,
        (
            "A32_A1_failed_run_id_will_not_be_retried",
            "A31_run_id_remains_unexecuted",
        ),
        True,
        "known preservation",
    )
    _bools(
        known,
        (
            "A30_result_is_model_eligible",
            "A32_A1_archive_or_member_bytes_read",
            "A32_A1_numeric_or_endpoint_seen",
            "A32_A1_scientific_gate_evaluated",
        ),
        False,
        "known negative boundary",
    )

    evidence = payload.get("bound_failure_evidence", {})
    _equal(
        evidence.get("path"),
        "research/early_cycle_shift/q1_v2_outputs/"
        "stanford_positional_prefix_suffix_firewall_interval_support_v2_1_"
        "a32_a1/FAILED.json",
        "failure evidence path",
    )
    _equal(
        evidence.get("sha256"),
        "acdf29204fb43eb898e6902ec524a87d705625a7e995bcac5a78ce9486ff245e",
        "failure evidence hash",
    )

    repair = payload.get("A33_mechanical_repair_contract", {})
    _equal(repair.get("new_run_id"), A33_RUN_ID, "new run ID")
    _equal(
        repair.get("required_entrypoint_form"),
        "python_-m_scripts.audit_stanford_positional_prefix_suffix_firewall_a33",
        "entrypoint form",
    )
    _bools(
        repair,
        (
            "A32_locked_scientific_engine_reused_without_edit",
            "A33_runner_and_protocol_must_be_new_files",
            "A33_implementation_hash_lock_required_before_execution",
            "module_import_smoke_test_required_before_execution",
        ),
        True,
        "repair positive contract",
    )
    _bools(
        repair,
        (
            "direct_file_entrypoint_for_A33_allowed",
            "A32_protocol_and_implementation_files_may_be_modified",
            "A32_failed_output_may_be_overwritten_or_removed",
            "A32_run_id_may_be_reused",
            "module_import_smoke_test_may_read_archive_or_numeric_payload",
        ),
        False,
        "repair negative contract",
    )

    science = payload.get("scientific_contract_inherited_without_relaxation", {})
    for key, expected in {
        "identity_universe": "all_181_unique_regular_members_proven_by_A26",
        "prefix_eligibility_scope": "identity_plus_positions_1_to_100_only",
        "join_key": "anonymous_cell_hash",
        "support_increment_if_future_gate_passes": 1,
        "analysis_eligible_comparable_increment_under_A33": 0,
        "corrected_endpoint_model_ready_family_count_before_A33": 0,
        "interval_internal_holdout_family_count_before_A33": 0,
    }.items():
        _equal(science.get(key), expected, f"science {key}")
    _bools(
        science,
        (
            "cycle_data_element_position_and_kind_preserved",
            "post_position_100_nonmapping_element_cannot_delete_or_mutate_prefix",
            "prefix_and_endpoint_outputs_physically_separate",
        ),
        True,
        "science positive boundary",
    )
    _bools(
        science,
        (
            "raw_identity_export_allowed",
            "pickle_object_reconstruction_or_deserialization_allowed",
            "training_authorized",
            "holdout_numeric_access_prediction_commitment_or_scoring_authorized",
            "tests_hashes_or_completion_equal_scientific_support",
        ),
        False,
        "science authorization boundary",
    )


def validate_protocol_a33(workspace_root: Path) -> dict[str, Any]:
    root = workspace_root.resolve()
    parent = validate_protocol_a32(root)
    payload = json.loads((root / A33_JSON).read_text(encoding="utf-8"))
    validate_a33_payload(payload)
    _equal(
        payload.get("parent_effective_protocol_chain_sha256"),
        parent["effective_protocol_chain_sha256"],
        "parent chain",
    )
    evidence = payload["bound_failure_evidence"]
    _equal(
        _sha256(root / evidence["path"]),
        evidence["sha256"],
        "failure evidence on disk",
    )
    files = {
        A33_JSON.as_posix(): _sha256(root / A33_JSON),
        A33_MD.as_posix(): _sha256(root / A33_MD),
    }
    bundle = hashlib.sha256(
        json.dumps(files, sort_keys=True, separators=(",", ":")).encode()
    ).hexdigest()
    effective = hashlib.sha256(
        json.dumps(
            {"parent": parent["effective_protocol_chain_sha256"], "A33": bundle},
            sort_keys=True,
            separators=(",", ":"),
        ).encode()
    ).hexdigest()
    return {
        "protocol_id": "LIFETWIN_Q1_V2_1_A33_20260824",
        "decision": "module_safe_entrypoint_new_run_same_locked_A32_scientific_engine",
        "parent_effective_protocol_chain_sha256": parent[
            "effective_protocol_chain_sha256"
        ],
        "amendment_a33_bundle_sha256": bundle,
        "effective_protocol_chain_sha256": effective,
        "files": files,
        "assertions": {
            "A32_failed_run_preserved": True,
            "A33_module_entrypoint_required": True,
            "A32_scientific_engine_unchanged": True,
            "training_or_holdout_access_authorized": False,
        },
    }


def write_protocol_a33_receipts(workspace_root: Path) -> dict[str, Any]:
    root = workspace_root.resolve()
    result = validate_protocol_a33(root)
    (root / A33_RECEIPT).write_text(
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
        "amendment_a33_bundle_sha256": result["amendment_a33_bundle_sha256"],
        "run_id": A33_RUN_ID,
        "required_entrypoint": (
            "python -m scripts.audit_stanford_positional_prefix_suffix_firewall_a33"
        ),
        "A32_failed_run_preserved": True,
        "A32_scientific_engine_unchanged": True,
        "support_increment_if_future_pass": 1,
        "comparable_increment_under_A33": 0,
        "training_authorized": False,
        "holdout_numeric_access_or_scoring_authorized": False,
    }
    (root / A33_MANIFEST).write_text(
        json.dumps(manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    return result
