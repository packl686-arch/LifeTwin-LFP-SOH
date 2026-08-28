"""Validation and hashing for the A10 RWTH sequence/container amendment."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any, Mapping

from lifetwin.experiments.q1_protocol_v2_a9 import validate_protocol_a9


PROTOCOL_DIRECTORY = Path("research/early_cycle_shift/q1_protocol_v2")
A10_JSON = (
    PROTOCOL_DIRECTORY
    / "PROTOCOL_V2_1_AMENDMENT_A10_RWTH_SEQUENCE_AND_CONTAINER_20260824.json"
)
A10_MARKDOWN = (
    PROTOCOL_DIRECTORY
    / "PROTOCOL_V2_1_AMENDMENT_A10_RWTH_SEQUENCE_AND_CONTAINER_20260824.md"
)
A10_RECEIPT = PROTOCOL_DIRECTORY / "PROTOCOL_V2_1_AMENDMENT_A10_RECEIPT.json"
A10_EFFECTIVE_MANIFEST = PROTOCOL_DIRECTORY / "PROTOCOL_V2_1_A10_EFFECTIVE_MANIFEST.json"


class ProtocolA10ValidationError(ValueError):
    """Raised when the forward RWTH sequence or container lock drifts."""


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def validate_a10_payload(payload: Mapping[str, Any]) -> None:
    correction = payload.get("forward_correction", {})
    if correction.get("historical_value") is not True:
        raise ProtocolA10ValidationError("A10 must preserve the A9 historical value")
    if correction.get("current_value") is not False:
        raise ProtocolA10ValidationError("A10 sequence correction drifted")
    if correction.get("A9_may_be_described_as_complete_preregistration") is not False:
        raise ProtocolA10ValidationError("A10 overstates A9 registration")

    known = payload.get("known_at_freeze", {})
    expected_known = {
        "interval_support_qualified_development_families": 4,
        "interval_analysis_eligible_comparable_development_families": 3,
        "interval_internal_holdout_families": 0,
        "RWTH_raw_archive_acquired": True,
        "RWTH_archive_size_bytes": 5_444_154_862,
        "RWTH_archive_sha256": (
            "fec386d79321f4d38f521ec65964f526fc16e1fd230f390389db0a722769d85f"
        ),
        "RWTH_leading_magic_hex": "504b0304",
        "RWTH_http_status_or_response_headers_exposed_by_browser": False,
        "RWTH_ZIP_structure_integrity_verified": False,
        "RWTH_member_names_seen": False,
        "RWTH_CSV_headers_or_rows_seen": False,
        "RWTH_numeric_values_seen": False,
        "RWTH_individual_outcomes_seen": False,
        "RWTH_aggregate_at_risk_or_event_counts_seen": False,
        "RWTH_prediction_commitment_exists": False,
        "development_only_model_lock_exists": False,
    }
    for key, expected in expected_known.items():
        if known.get(key) != expected:
            raise ProtocolA10ValidationError(f"A10 known fact drifted: {key}")

    role = payload.get("source_role_lock", {})
    if role.get("source_family_id") != "RWTH_NMC":
        raise ProtocolA10ValidationError("A10 source drifted")
    if role.get("frozen_role") != "process_sealed_internal_holdout_candidate":
        raise ProtocolA10ValidationError("A10 RWTH role drifted")
    if role.get("source_family_count") != 1:
        raise ProtocolA10ValidationError("A10 permits RWTH source splitting")
    for key in (
        "role_change_to_development_allowed",
        "role_change_after_structure_or_qualification_failure_allowed",
        "source_may_be_called_external_blinded_or_independent_external_validation",
    ):
        if role.get(key) is not False:
            raise ProtocolA10ValidationError(f"A10 role guard drifted: {key}")

    contract = payload.get("byte_and_container_integrity_contract", {})
    if contract.get("run_id") != "RWTH_RAW_BYTE_AND_CONTAINER_VALIDATION_V2_1_A10_A1":
        raise ProtocolA10ValidationError("A10 container run ID drifted")
    if contract.get("input_archive") != (
        "D:/LFPData/_lifetwin_custody/"
        "RWTH_RAW_ACQUISITION_V2_1_A9_A1/Rawdata.zip"
    ):
        raise ProtocolA10ValidationError("A10 archive path drifted")
    required_forbidden = {
        "decode or return ZIP member names",
        "extract or open ZIP member payloads",
        "read CSV headers or rows",
        "read cell features or labels",
        "derive individual or aggregate endpoint support",
        "copy archive into the modeling path",
    }
    if not required_forbidden.issubset(
        set(contract.get("forbidden_reads_or_outputs", []))
    ):
        raise ProtocolA10ValidationError("A10 container boundary weakened")
    if contract.get("missing_browser_HTTP_headers_must_be_reported_as_not_exposed") is not True:
        raise ProtocolA10ValidationError("A10 permits invented HTTP metadata")

    sequence = payload.get("prospective_sequence_lock", {})
    expected_stages = [
        "validate_RWTH_byte_identity_and_ZIP_container_without_member_names",
        "freeze_separate_outcome_free_schema_and_identity_feasibility_rule_before_any_member_access",
        "obtain_fourth_independent_measurement_comparable_development_family_without_RWTH_or_SDU_routine_endpoint",
        "freeze_complete_development_only_model_and_evaluation_contract_by_hash",
        "generate_sealed_predictions_for_all_first_party_declared_RWTH_cell_IDs_before_endpoint_eligibility_release_when_technically_feasible",
        "custodian_applies_frozen_RWTH_endpoint_eligibility_and_returns_only_minimum_source_eligibility_bit_to_modeling_path",
        "custodian_scores_only_after_prediction_commitment_and releases_frozen_aggregate_results",
    ]
    if sequence.get("ordered_stages") != expected_stages:
        raise ProtocolA10ValidationError("A10 prospective stage order drifted")
    required_candidates = {
        "STANFORD_FORMATION_NMC_full_representation",
        "FARASIS_COMMERCIAL_NMC_raw_RPT",
        "CALCE_LIFETIME",
    }
    if set(sequence.get("fourth_development_family_candidates_under_frozen_registry", [])) != required_candidates:
        raise ProtocolA10ValidationError("A10 development candidate set drifted")
    for key in (
        "fourth_development_family_must_precede_RWTH_endpoint_qualification",
        "model_lock_must_precede_RWTH_at_risk_or_event_aggregate",
        "prediction_commitment_should_precede_RWTH_scored_subset_selection",
    ):
        if sequence.get(key) is not True:
            raise ProtocolA10ValidationError(f"A10 sequencing guard removed: {key}")
    for key in (
        "RWTH_may_supply_fourth_development_family",
        "SDU_A8_routine_endpoint_may_supply_fourth_comparable_development_family",
        "qualification_thresholds_may_be_lowered_after_visibility",
        "qualification_failure_may_trigger_role_change",
    ):
        if sequence.get(key) is not False:
            raise ProtocolA10ValidationError(f"A10 no-go drifted: {key}")

    required_model_components = {
        "candidate models and strong baselines",
        "source-family equal weighting",
        "common inspection sparsity and leave-one-measurement-class sensitivities",
        "calibration and risk-coverage metrics",
        "multiplicity handling",
        "identifiability-first rejection rule",
    }
    if not required_model_components.issubset(
        set(payload.get("future_model_lock_minimum_components", []))
    ):
        raise ProtocolA10ValidationError("A10 future model lock is incomplete")

    for key in (
        "member_listing_authorized",
        "numeric_access_authorized",
        "RWTH_qualification_authorized",
        "training_authorized",
        "holdout_prediction_commitment_authorized",
        "holdout_scoring_authorized",
    ):
        if payload.get(key) is not False:
            raise ProtocolA10ValidationError(f"A10 authorization drifted: {key}")


def validate_protocol_a10(workspace_root: Path) -> dict[str, Any]:
    root = workspace_root.resolve()
    a9 = validate_protocol_a9(root)
    payload = json.loads((root / A10_JSON).read_text(encoding="utf-8"))
    validate_a10_payload(payload)
    if payload.get("parent_effective_protocol_chain_sha256") != a9[
        "effective_protocol_chain_sha256"
    ]:
        raise ProtocolA10ValidationError("A10 parent chain mismatch")
    known = payload["known_at_freeze"]
    snapshot = root / known["source_gate_snapshot"]
    if _sha256(snapshot) != known["source_gate_snapshot_sha256"]:
        raise ProtocolA10ValidationError("A10 source-gate snapshot drifted")
    for relative_path, expected_hash in payload.get("implementation_lock", {}).items():
        if _sha256(root / relative_path) != expected_hash:
            raise ProtocolA10ValidationError(
                f"A10 implementation hash drifted: {relative_path}"
            )
    files = {
        A10_JSON.as_posix(): _sha256(root / A10_JSON),
        A10_MARKDOWN.as_posix(): _sha256(root / A10_MARKDOWN),
    }
    bundle = hashlib.sha256(
        json.dumps(files, sort_keys=True, separators=(",", ":")).encode()
    ).hexdigest()
    chain = {
        "parent_effective_protocol_chain_sha256": a9[
            "effective_protocol_chain_sha256"
        ],
        "amendment_a10_bundle_sha256": bundle,
    }
    effective = hashlib.sha256(
        json.dumps(chain, sort_keys=True, separators=(",", ":")).encode()
    ).hexdigest()
    return {
        "protocol_id": "LIFETWIN_Q1_V2_1_A10_20260824",
        "decision": "RWTH_byte_and_container_integrity_may_run_without_member_names_all_endpoint_model_and_scoring_actions_no_go",
        "parent_effective_protocol_chain_sha256": a9[
            "effective_protocol_chain_sha256"
        ],
        "amendment_a10_bundle_sha256": bundle,
        "effective_protocol_chain_sha256": effective,
        "files": files,
        "assertions": {
            "post_acquisition_pre_container_timing_disclosed": True,
            "A9_historical_sequence_error_preserved_and_corrected_forward": True,
            "RWTH_holdout_role_irreversible": True,
            "member_names_or_payloads_authorized": False,
            "fourth_development_family_required_before_RWTH_qualification": True,
            "model_lock_required_before_RWTH_qualification_aggregate": True,
            "training_authorized": False,
            "holdout_scoring_authorized": False,
        },
    }


def write_protocol_a10_receipts(workspace_root: Path) -> dict[str, Any]:
    root = workspace_root.resolve()
    result = validate_protocol_a10(root)
    (root / A10_RECEIPT).write_text(
        json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    manifest = {
        "protocol_id": result["protocol_id"],
        "effective_protocol_chain_sha256": result["effective_protocol_chain_sha256"],
        "chain": [
            {
                "stage": "A9_effective_parent",
                "sha256": result["parent_effective_protocol_chain_sha256"],
            },
            {
                "stage": "A10_RWTH_sequence_erratum_and_container_integrity_lock",
                "sha256": result["amendment_a10_bundle_sha256"],
            },
        ],
        "RWTH_container_validation_run_id": (
            "RWTH_RAW_BYTE_AND_CONTAINER_VALIDATION_V2_1_A10_A1"
        ),
        "source_gate_snapshot": (
            "CURRENT_SOURCE_GATE_STATUS_V2_1_A8_R2_20260824.json"
        ),
        "member_listing_authorized": False,
        "numeric_access_authorized": False,
        "RWTH_qualification_authorized": False,
        "training_authorized": False,
        "holdout_scoring_authorized": False,
    }
    (root / A10_EFFECTIVE_MANIFEST).write_text(
        json.dumps(manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    return result
