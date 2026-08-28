"""Validation for the frozen SDU A8 raw-order Cycle_Index rule."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any, Mapping

from lifetwin.data.sdu_interval_qualification_a6 import EXPECTED_CROSSWALK_SHA256
from lifetwin.data.sdu_interval_qualification_v2 import (
    EXPECTED_MEMBER_IDENTITY,
    EXPECTED_MEMBERS,
    EXPECTED_SHA256,
    EXPECTED_SIZE,
)
from lifetwin.experiments.q1_protocol_v2_a8 import validate_protocol_a8


PROTOCOL_DIR = Path("research/early_cycle_shift/q1_protocol_v2")
RULE_JSON = PROTOCOL_DIR / "SDU_INTERVAL_QUALIFICATION_RULE_A8_20260824.json"
RULE_MD = PROTOCOL_DIR / "SDU_INTERVAL_QUALIFICATION_RULE_A8_20260824.md"
RECEIPT = PROTOCOL_DIR / "SDU_INTERVAL_QUALIFICATION_RULE_A8_RECEIPT.json"
STRUCTURE_AGGREGATE_SHA256 = (
    "98a822c1cab07d8485d511b955224d5a1124952E25622429b29dfbfa23a98bf1".lower()
)


class SDUA8RuleValidationError(ValueError):
    """Raised when the SDU A8 source rule drifts."""


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def validate_sdu_a8_rule_payload(payload: Mapping[str, Any]) -> None:
    if payload.get("run_id") != "SDU_INTERVAL_QUALIFICATION_V2_1_A8_A3":
        raise SDUA8RuleValidationError("SDU A8 run ID drifted")
    if payload.get("role") != "development_only":
        raise SDUA8RuleValidationError("SDU A8 role drifted")
    timing = payload.get("timing", {})
    for key in ("A1_execution_failure_known", "A6_execution_failure_known"):
        if timing.get(key) is not True:
            raise SDUA8RuleValidationError(f"SDU A8 must disclose {key}")
    if timing.get("A1_or_A6_support_counts_available") is not False:
        raise SDUA8RuleValidationError("SDU A8 cannot invent old support counts")
    if timing.get("A8_capacity_or_endpoint_seen_before_rule_freeze") is not False:
        raise SDUA8RuleValidationError("SDU A8 rule froze after numeric access")

    archive = payload.get("archive", {})
    for key, expected in (
        ("size_bytes", EXPECTED_SIZE),
        ("sha256", EXPECTED_SHA256),
        ("member_count", len(EXPECTED_MEMBERS)),
        ("member_identity_sha256", EXPECTED_MEMBER_IDENTITY),
    ):
        if archive.get(key) != expected:
            raise SDUA8RuleValidationError(f"SDU A8 archive drift: {key}")
    identity = payload.get("identity", {})
    if identity.get("crosswalk_sha256") != EXPECTED_CROSSWALK_SHA256:
        raise SDUA8RuleValidationError("SDU A8 crosswalk hash drifted")
    if identity.get("physical_key") != "Battery_ID":
        raise SDUA8RuleValidationError("SDU A8 physical key drifted")
    for key in (
        "Battery_ID_required_constant_across_entire_member",
        "Protocol_ID_required_constant_across_entire_member",
        "all_86_members_required",
    ):
        if identity.get(key) is not True:
            raise SDUA8RuleValidationError(f"SDU A8 identity guard drift: {key}")

    coordinate = payload.get("coordinate", {})
    if coordinate.get("record_sequence") != "raw_CSV_row_order_no_sorting":
        raise SDUA8RuleValidationError("SDU A8 record sequence drifted")
    if coordinate.get("endpoint_coordinate") != "positive_integral_Cycle_Index":
        raise SDUA8RuleValidationError("SDU A8 coordinate drifted")
    if coordinate.get("Cycle_Index_nondecreasing_required") is not True:
        raise SDUA8RuleValidationError("SDU A8 Cycle_Index guard removed")
    if coordinate.get("Test_Time_global_monotonicity_required") is not False:
        raise SDUA8RuleValidationError("SDU A8 invalid Test_Time guard restored")
    if coordinate.get("expected_members_with_Test_Time_resets") != 29:
        raise SDUA8RuleValidationError("SDU A8 reset-member count drifted")
    if coordinate.get("expected_Test_Time_reset_boundaries") != 59:
        raise SDUA8RuleValidationError("SDU A8 reset-boundary count drifted")
    for key in ("sorting_allowed", "clock_repair_allowed", "clock_segmentation_allowed"):
        if coordinate.get(key) is not False:
            raise SDUA8RuleValidationError(f"SDU A8 coordinate manipulation allowed: {key}")

    aggregation = payload.get("same_cycle_aggregation", {})
    if aggregation.get("capacity") != "maximum_finite_nonnegative_Discharge_Capacity_Ah":
        raise SDUA8RuleValidationError("SDU A8 capacity aggregation drifted")
    if aggregation.get("negative_current") != "arithmetic_mean_all_finite_negative_Current_A":
        raise SDUA8RuleValidationError("SDU A8 current aggregation drifted")
    if aggregation.get("merge_across_chunks") is not True:
        raise SDUA8RuleValidationError("SDU A8 chunk merge removed")

    endpoint = payload.get("endpoint", {})
    for key, expected in (
        ("landmark", 100),
        ("exact_routine_landmark_required", True),
        ("minimum_reference_observations", 5),
        ("primary_threshold_fraction", 0.8),
        ("interpolation", False),
        ("extrapolation", False),
    ):
        if endpoint.get(key) != expected:
            raise SDUA8RuleValidationError(f"SDU A8 endpoint drifted: {key}")
    heterogeneity = payload.get("within_source_heterogeneity", {})
    if heterogeneity.get("Protocol_ID_count") != 16:
        raise SDUA8RuleValidationError("SDU A8 protocol count drifted")
    if heterogeneity.get("source_family_count") != 1:
        raise SDUA8RuleValidationError("SDU A8 protocols split into families")
    gate = payload.get("scientific_gate", {})
    if gate.get("minimum_p100_at_risk_cells") != 25:
        raise SDUA8RuleValidationError("SDU A8 at-risk gate drifted")
    if gate.get("minimum_p100_interval_events") != 25:
        raise SDUA8RuleValidationError("SDU A8 event gate drifted")
    if gate.get("threshold_lowering_allowed") is not False:
        raise SDUA8RuleValidationError("SDU A8 threshold lowering allowed")
    for key in (
        "historical_A1_retried_or_overwritten",
        "historical_A6_retried_or_overwritten",
        "same_run_id_retry_allowed",
        "training_authorized",
        "holdout_scoring_authorized",
    ):
        if payload.get(key) is not False:
            raise SDUA8RuleValidationError(f"SDU A8 status guard drifted: {key}")


def validate_sdu_interval_a8_rule(workspace_root: Path) -> dict[str, Any]:
    root = workspace_root.resolve()
    protocol = validate_protocol_a8(root)
    payload = json.loads((root / RULE_JSON).read_text(encoding="utf-8"))
    validate_sdu_a8_rule_payload(payload)
    if payload.get("effective_protocol_chain_sha256") != protocol[
        "effective_protocol_chain_sha256"
    ]:
        raise SDUA8RuleValidationError("SDU A8 effective chain mismatch")
    crosswalk = root / payload["identity"]["crosswalk_path"]
    if _sha256(crosswalk) != EXPECTED_CROSSWALK_SHA256:
        raise SDUA8RuleValidationError("SDU A8 crosswalk bytes drifted")
    structure = root / payload["coordinate"]["structure_aggregate_path"]
    if _sha256(structure) != STRUCTURE_AGGREGATE_SHA256:
        raise SDUA8RuleValidationError("SDU A8 structure evidence drifted")
    declared = payload.get("implementation_sha256", {})
    if not declared:
        raise SDUA8RuleValidationError("SDU A8 implementation hashes missing")
    actual: dict[str, str] = {}
    for relative, expected in declared.items():
        actual[relative] = _sha256(root / relative)
        if actual[relative] != expected:
            raise SDUA8RuleValidationError(f"SDU A8 implementation drift: {relative}")
    files = {
        RULE_JSON.as_posix(): _sha256(root / RULE_JSON),
        RULE_MD.as_posix(): _sha256(root / RULE_MD),
        **actual,
    }
    bundle = hashlib.sha256(
        json.dumps(files, sort_keys=True, separators=(",", ":")).encode()
    ).hexdigest()
    return {
        "rule_id": payload["rule_id"],
        "run_id": payload["run_id"],
        "decision": "SDU_A8_raw_order_Cycle_Index_numeric_qualification_may_run_once_development_only",
        "effective_protocol_chain_sha256": protocol[
            "effective_protocol_chain_sha256"
        ],
        "rule_bundle_sha256": bundle,
        "files": files,
        "assertions": {
            "A1_and_A6_failures_preserved": True,
            "full_member_identity_constancy_required": True,
            "raw_order_Cycle_Index_contract": True,
            "Test_Time_stage_reset_only": True,
            "same_cycle_aggregation_frozen": True,
            "sixteen_protocols_one_source_family": True,
            "training_authorized": False,
            "holdout_scoring_authorized": False,
        },
    }


def write_sdu_interval_a8_receipt(workspace_root: Path) -> dict[str, Any]:
    root = workspace_root.resolve()
    result = validate_sdu_interval_a8_rule(root)
    (root / RECEIPT).write_text(
        json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    return result
