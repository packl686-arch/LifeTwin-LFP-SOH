"""Validation and receipt writer for LifeTwin protocol V2.1/A34."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any, Mapping

from lifetwin.experiments.q1_protocol_v2_a33 import validate_protocol_a33


DIRECTORY = Path("research/early_cycle_shift/q1_protocol_v2")
A34_JSON = DIRECTORY / (
    "PROTOCOL_V2_1_AMENDMENT_A34_STANFORD_INTERRUPTION_RECOVERY_20260824.json"
)
A34_MD = DIRECTORY / (
    "PROTOCOL_V2_1_AMENDMENT_A34_STANFORD_INTERRUPTION_RECOVERY_20260824.md"
)
A34_RECEIPT = DIRECTORY / "PROTOCOL_V2_1_AMENDMENT_A34_RECEIPT.json"
A34_MANIFEST = DIRECTORY / "PROTOCOL_V2_1_A34_EFFECTIVE_MANIFEST.json"
A34_RUN_ID = (
    "STANFORD_POSITIONAL_PREFIX_SUFFIX_FIREWALL_INTERVAL_SUPPORT_V2_1_A34_A1"
)
A33_FAILURE_SHA256 = (
    "83d031b6f98a677ab4eb912ceb2b12fd80a398e8cdb02ba968ec7ad0dcec5cd1"
)
A33_CLOSURE_SHA256 = (
    "f184ec5e2424b9459fc1bd24d33a7b07c3df9b743302fef613ecb83aae5f3c5e"
)


class ProtocolA34ValidationError(ValueError):
    """Raised when the frozen A34 recovery contract drifts."""


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _equal(actual: Any, expected: Any, label: str) -> None:
    if actual != expected:
        raise ProtocolA34ValidationError(f"A34 {label} drifted")


def _bools(
    mapping: Mapping[str, Any], keys: tuple[str, ...], expected: bool, label: str
) -> None:
    for key in keys:
        if mapping.get(key) is not expected:
            raise ProtocolA34ValidationError(f"A34 {label} drifted: {key}")


def validate_a34_payload(payload: Mapping[str, Any]) -> None:
    _equal(
        payload.get("classification"),
        "forward_post_result_mechanical_execution_recovery_without_scientific_"
        "engine_or_gate_change",
        "classification",
    )
    known = payload.get("known_at_freeze", {})
    for key, expected in {
        "A30_prefix_row_count": 0,
        "A30_semantic_QC_failure_member_count": 181,
        "A30_scientific_support_gate_status": "failed",
        "A33_computation_status": "interrupted_during_restricted_member_processing",
        "A33_last_public_progress_ordinal_observed": 70,
        "A33_expected_member_count": 181,
        "A33_source_count_increment": 0,
        "corrected_endpoint_model_ready_development_families": 0,
        "interval_internal_holdout_families": 0,
    }.items():
        _equal(known.get(key), expected, f"known {key}")
    _bools(
        known,
        (
            "A33_COMPLETE_manifest_result_or_release_created",
            "A33_aggregate_or_individual_output_seen",
            "A33_exact_exit_code_or_OS_cause_observed",
            "A33_scientific_gate_evaluated",
        ),
        False,
        "known negative boundary",
    )
    _bools(
        known,
        ("A33_archive_member_bytes_accessed_inside_restricted_process",),
        True,
        "known positive boundary",
    )

    evidence = payload.get("bound_interruption_evidence", {})
    _equal(evidence.get("failed_sha256"), A33_FAILURE_SHA256, "failure hash")
    _equal(evidence.get("closure_sha256"), A33_CLOSURE_SHA256, "closure hash")

    recovery = payload.get("A34_recovery_contract", {})
    _equal(recovery.get("new_run_id"), A34_RUN_ID, "run ID")
    _equal(
        recovery.get("required_entrypoint_form"),
        "python_-m_scripts.audit_stanford_positional_prefix_suffix_firewall_a34",
        "entrypoint",
    )
    _bools(
        recovery,
        (
            "A32_locked_scientific_engine_reused_without_edit",
            "A34_protocol_runner_lock_and_output_must_use_new_files",
            "A34_implementation_hash_lock_required_before_execution",
            "module_import_smoke_test_required_before_execution",
            "unexpected_A34_interruption_must_fail_closed_without_same_run_retry",
        ),
        True,
        "recovery positive contract",
    )
    _bools(
        recovery,
        (
            "A33_run_id_may_be_retried_resumed_or_reused",
            "A33_failed_output_may_be_overwritten_removed_or_relabelled",
            "A34_may_load_or_resume_partial_A33_state",
            "A34_scientific_threshold_endpoint_feature_or_output_contract_changed",
        ),
        False,
        "recovery negative contract",
    )

    science = payload.get("scientific_contract_inherited_without_relaxation", {})
    for key, expected in {
        "identity_universe": "all_181_unique_regular_members_proven_by_A26",
        "cohort_role": "processed_selected_181_cell_development_cohort",
        "first_party_186_to_processed_181_boundary": "unresolved",
        "prefix_eligibility_scope": "identity_plus_positions_1_to_100_only",
        "join_key": "anonymous_cell_hash",
        "support_increment_if_future_gate_passes": 1,
        "analysis_eligible_comparable_increment_under_A34": 0,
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
            "tests_hashes_completion_or_interruption_recovery_equal_scientific_support",
        ),
        False,
        "science negative boundary",
    )


def validate_protocol_a34(workspace_root: Path) -> dict[str, Any]:
    root = workspace_root.resolve()
    parent = validate_protocol_a33(root)
    payload = json.loads((root / A34_JSON).read_text(encoding="utf-8"))
    validate_a34_payload(payload)
    _equal(
        payload.get("parent_effective_protocol_chain_sha256"),
        parent["effective_protocol_chain_sha256"],
        "parent chain",
    )
    evidence = payload["bound_interruption_evidence"]
    _equal(
        _sha256(root / evidence["failed_path"]),
        evidence["failed_sha256"],
        "failure evidence on disk",
    )
    _equal(
        _sha256(root / evidence["closure_path"]),
        evidence["closure_sha256"],
        "closure evidence on disk",
    )
    files = {
        A34_JSON.as_posix(): _sha256(root / A34_JSON),
        A34_MD.as_posix(): _sha256(root / A34_MD),
    }
    bundle = hashlib.sha256(
        json.dumps(files, sort_keys=True, separators=(",", ":")).encode()
    ).hexdigest()
    effective = hashlib.sha256(
        json.dumps(
            {"parent": parent["effective_protocol_chain_sha256"], "A34": bundle},
            sort_keys=True,
            separators=(",", ":"),
        ).encode()
    ).hexdigest()
    return {
        "protocol_id": "LIFETWIN_Q1_V2_1_A34_20260824",
        "decision": "new_run_after_interruption_same_locked_A32_scientific_engine",
        "parent_effective_protocol_chain_sha256": parent[
            "effective_protocol_chain_sha256"
        ],
        "amendment_a34_bundle_sha256": bundle,
        "effective_protocol_chain_sha256": effective,
        "files": files,
        "assertions": {
            "A33_interruption_preserved": True,
            "A33_run_not_retried_or_resumed": True,
            "A32_scientific_engine_unchanged": True,
            "training_or_holdout_access_authorized": False,
        },
    }


def write_protocol_a34_receipts(workspace_root: Path) -> dict[str, Any]:
    root = workspace_root.resolve()
    result = validate_protocol_a34(root)
    (root / A34_RECEIPT).write_text(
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
        "amendment_a34_bundle_sha256": result["amendment_a34_bundle_sha256"],
        "run_id": A34_RUN_ID,
        "required_entrypoint": (
            "python -m scripts.audit_stanford_positional_prefix_suffix_firewall_a34"
        ),
        "A33_interruption_preserved": True,
        "A33_run_retried_or_resumed": False,
        "A32_scientific_engine_unchanged": True,
        "support_increment_if_future_pass": 1,
        "comparable_increment_under_A34": 0,
        "training_authorized": False,
        "holdout_numeric_access_or_scoring_authorized": False,
    }
    (root / A34_MANIFEST).write_text(
        json.dumps(manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    return result
