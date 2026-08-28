"""Validation and hashing for the A8 SDU coordinate-contract amendment."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any, Mapping

from lifetwin.experiments.q1_protocol_v2_a7 import validate_protocol_a7


PROTOCOL_DIRECTORY = Path("research/early_cycle_shift/q1_protocol_v2")
A8_JSON = PROTOCOL_DIRECTORY / "PROTOCOL_V2_1_AMENDMENT_A8_20260824.json"
A8_MARKDOWN = (
    PROTOCOL_DIRECTORY / "PROTOCOL_V2_1_AMENDMENT_A8_SDU_COORDINATE_20260824.md"
)
A8_RECEIPT = PROTOCOL_DIRECTORY / "PROTOCOL_V2_1_AMENDMENT_A8_RECEIPT.json"
A8_EFFECTIVE_MANIFEST = PROTOCOL_DIRECTORY / "PROTOCOL_V2_1_A8_EFFECTIVE_MANIFEST.json"


class ProtocolA8ValidationError(ValueError):
    """Raised when the forward SDU coordinate correction drifts."""


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def validate_a8_payload(payload: Mapping[str, Any]) -> None:
    known = payload.get("known_at_freeze", {})
    for key, expected in (
        ("current_countable_interval_development_families", 3),
        ("current_countable_interval_internal_holdout_families", 0),
        ("SDU_fullfile_identity_constant_member_count", 86),
        ("SDU_members_with_Test_Time_resets", 29),
        ("SDU_total_Test_Time_reset_boundaries", 59),
        ("SDU_members_with_Cycle_Index_resets", 0),
        ("SDU_unique_Protocol_ID_count", 16),
    ):
        if known.get(key) != expected:
            raise ProtocolA8ValidationError(f"A8 known fact drifted: {key}")
    for key in (
        "SDU_A1_execution_failed_identity_contract",
        "SDU_A6_execution_failed_global_Test_Time_contract",
    ):
        if known.get(key) is not True:
            raise ProtocolA8ValidationError(f"A8 must disclose {key}")
    if known.get("SDU_A1_or_A6_support_counts_exist") is not False:
        raise ProtocolA8ValidationError("A8 cannot invent SDU A1/A6 support")
    if known.get("SDU_capacity_or_endpoint_seen_in_postclose_structure_audit") is not False:
        raise ProtocolA8ValidationError("A8 structure audit crossed outcome boundary")
    if known.get("A7_model_predictions_seen") is not False:
        raise ProtocolA8ValidationError("A8 must precede A7 model predictions")

    estimand = payload.get("estimand_wording", {})
    if estimand.get("latent_physical_L80_equivalence_claim_allowed") is not False:
        raise ProtocolA8ValidationError("A8 cannot claim latent physical L80")
    contract = payload.get("SDU_identity_and_coordinate_contract", {})
    if contract.get("all_86_primary_use_members_required") is not True:
        raise ProtocolA8ValidationError("A8 cannot select SDU members")
    if contract.get("canonical_record_sequence") != (
        "raw CSV row order as stored in each hash-locked archive member"
    ):
        raise ProtocolA8ValidationError("A8 raw record order drifted")
    if contract.get("canonical_endpoint_coordinate") != "positive integral Cycle_Index":
        raise ProtocolA8ValidationError("A8 coordinate drifted")
    if contract.get("Cycle_Index_nondecreasing_in_raw_record_sequence_required") is not True:
        raise ProtocolA8ValidationError("A8 Cycle_Index guard removed")
    if contract.get("Test_Time_global_monotonicity_required") is not False:
        raise ProtocolA8ValidationError("A8 restored invalid global Test_Time contract")
    for key in ("sorting_by_Test_Time_allowed", "sorting_by_Cycle_Index_before_contract_check_allowed"):
        if contract.get(key) is not False:
            raise ProtocolA8ValidationError(f"A8 sorting forbidden: {key}")
    aggregation = contract.get("same_Cycle_Index_multiple_rows_rule", {})
    if aggregation.get("chunk_boundary_merge_required") is not True:
        raise ProtocolA8ValidationError("A8 must merge same-cycle rows across chunks")
    if contract.get("Protocol_ID_count") != 16 or contract.get("source_family_count") != 1:
        raise ProtocolA8ValidationError("A8 SDU family accounting drifted")
    if contract.get("Protocol_ID_may_be_counted_as_independent_family") is not False:
        raise ProtocolA8ValidationError("A8 permits protocol pseudo-replication")

    endpoint = payload.get("endpoint_contract", {})
    for key, expected in (
        ("primary_landmark", 100),
        ("exact_routine_Cycle_Index_100_required", True),
        ("minimum_reference_observations", 5),
        ("primary_threshold_fraction", 0.8),
        ("interpolation_allowed", False),
        ("extrapolation_allowed", False),
        ("imported_lifetime_label_allowed", False),
        ("future_observations_allowed_for_features", False),
    ):
        if endpoint.get(key) != expected:
            raise ProtocolA8ValidationError(f"A8 endpoint drifted: {key}")
    if endpoint.get("required_p100_interval_invariant") != (
        "every retained interval event has left_bound_coordinate greater_than_or_equal_to 100"
    ):
        raise ProtocolA8ValidationError("A8 p100 interval invariant drifted")

    attempt = payload.get("new_numeric_attempt", {})
    if attempt.get("run_id") != "SDU_INTERVAL_QUALIFICATION_V2_1_A8_A3":
        raise ProtocolA8ValidationError("A8 run ID drifted")
    if attempt.get("role") != "development_only":
        raise ProtocolA8ValidationError("A8 role drifted")
    for key in ("same_run_id_retry_allowed", "historical_A1_or_A6_retry_or_overwrite_allowed"):
        if attempt.get(key) is not False:
            raise ProtocolA8ValidationError(f"A8 history/retry guard drifted: {key}")
    for key, expected in (
        ("minimum_p100_at_risk_cells", 25),
        ("minimum_p100_interval_events", 25),
    ):
        if attempt.get(key) != expected:
            raise ProtocolA8ValidationError(f"A8 support gate drifted: {key}")
    if attempt.get("support_threshold_lowering_allowed") is not False:
        raise ProtocolA8ValidationError("A8 cannot lower support gate")
    if payload.get("training_authorized") is not False:
        raise ProtocolA8ValidationError("A8 cannot authorize training")
    if payload.get("holdout_scoring_authorized") is not False:
        raise ProtocolA8ValidationError("A8 cannot authorize scoring")


def validate_protocol_a8(workspace_root: Path) -> dict[str, Any]:
    root = workspace_root.resolve()
    a7 = validate_protocol_a7(root)
    payload = json.loads((root / A8_JSON).read_text(encoding="utf-8"))
    validate_a8_payload(payload)
    if payload.get("parent_effective_protocol_chain_sha256") != a7[
        "effective_protocol_chain_sha256"
    ]:
        raise ProtocolA8ValidationError("A8 parent chain mismatch")
    evidence = payload.get("frozen_evidence", {})
    for path_key, hash_key in (
        ("identity_crosswalk_path", "identity_crosswalk_sha256"),
        ("postclose_structure_aggregate_path", "postclose_structure_aggregate_sha256"),
        ("historical_A6_failed_attempt_path", "historical_A6_failed_attempt_sha256"),
    ):
        path = root / evidence[path_key]
        if _sha256(path) != evidence[hash_key]:
            raise ProtocolA8ValidationError(f"A8 evidence hash drifted: {path_key}")
    files = {
        A8_JSON.as_posix(): _sha256(root / A8_JSON),
        A8_MARKDOWN.as_posix(): _sha256(root / A8_MARKDOWN),
    }
    bundle = hashlib.sha256(
        json.dumps(files, sort_keys=True, separators=(",", ":")).encode()
    ).hexdigest()
    chain = {
        "parent_effective_protocol_chain_sha256": a7[
            "effective_protocol_chain_sha256"
        ],
        "amendment_a8_bundle_sha256": bundle,
    }
    effective = hashlib.sha256(
        json.dumps(chain, sort_keys=True, separators=(",", ":")).encode()
    ).hexdigest()
    return {
        "protocol_id": "LIFETWIN_Q1_V2_1_A8_20260824",
        "decision": "SDU_A8_coordinate_corrected_development_qualification_may_run_once_training_no_go",
        "parent_effective_protocol_chain_sha256": a7[
            "effective_protocol_chain_sha256"
        ],
        "amendment_a8_bundle_sha256": bundle,
        "effective_protocol_chain_sha256": effective,
        "files": files,
        "assertions": {
            "post_failure_timing_disclosed": True,
            "A1_and_A6_failures_preserved": True,
            "raw_order_and_Cycle_Index_coordinate_frozen": True,
            "Test_Time_stage_reset_only": True,
            "sixteen_protocols_one_source_family": True,
            "observation_defined_estimand": True,
            "training_authorized": False,
            "holdout_scoring_authorized": False,
        },
    }


def write_protocol_a8_receipts(workspace_root: Path) -> dict[str, Any]:
    root = workspace_root.resolve()
    result = validate_protocol_a8(root)
    (root / A8_RECEIPT).write_text(
        json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    manifest = {
        "protocol_id": result["protocol_id"],
        "effective_protocol_chain_sha256": result["effective_protocol_chain_sha256"],
        "chain": [
            {
                "stage": "A7_effective_parent",
                "sha256": result["parent_effective_protocol_chain_sha256"],
            },
            {
                "stage": "A8_SDU_coordinate_contract_forward_correction",
                "sha256": result["amendment_a8_bundle_sha256"],
            },
        ],
        "SDU_A1_and_A6_failures_preserved": True,
        "SDU_A8_run_id": "SDU_INTERVAL_QUALIFICATION_V2_1_A8_A3",
        "training_authorized": False,
        "holdout_scoring_authorized": False,
    }
    (root / A8_EFFECTIVE_MANIFEST).write_text(
        json.dumps(manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    return result
