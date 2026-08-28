"""Validation for the frozen SDU A8 post-close construct audit."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any, Mapping

from lifetwin.data.sdu_a8_measurement_construct_audit import (
    EXPECTED_ENDPOINT_ROWS_SHA256,
)
from lifetwin.data.sdu_interval_qualification_v2 import (
    EXPECTED_MEMBER_IDENTITY,
    EXPECTED_SHA256,
    EXPECTED_SIZE,
)


PROTOCOL_DIR = Path("research/early_cycle_shift/q1_protocol_v2")
RULE_JSON = PROTOCOL_DIR / "SDU_A8_POSTCLOSE_MEASUREMENT_CONSTRUCT_AUDIT_RULE_20260824.json"
RULE_MD = PROTOCOL_DIR / "SDU_A8_POSTCLOSE_MEASUREMENT_CONSTRUCT_AUDIT_RULE_20260824.md"
RECEIPT = PROTOCOL_DIR / "SDU_A8_POSTCLOSE_MEASUREMENT_CONSTRUCT_AUDIT_RULE_RECEIPT.json"


class SDUA8ConstructAuditRuleError(ValueError):
    """Raised when the post-close construct-audit rule drifts."""


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def validate_sdu_a8_construct_audit_payload(payload: Mapping[str, Any]) -> None:
    if payload.get("run_id") != "SDU_A8_POSTCLOSE_MEASUREMENT_CONSTRUCT_AUDIT_20260824":
        raise SDUA8ConstructAuditRuleError("construct audit run ID drifted")
    if payload.get("timing") != "post_A8_support_result_seen":
        raise SDUA8ConstructAuditRuleError("construct audit timing drifted")
    known = payload.get("known_at_freeze", {})
    for key, expected in (
        ("A8_primary_at_risk", 66),
        ("A8_primary_interval_events", 66),
        ("A8_primary_right_censored", 0),
        ("A8_primary_first_crossing_recovery", 43),
    ):
        if known.get(key) != expected:
            raise SDUA8ConstructAuditRuleError(f"known A8 result drifted: {key}")
    archive = payload.get("archive", {})
    for key, expected in (
        ("size_bytes", EXPECTED_SIZE),
        ("sha256", EXPECTED_SHA256),
        ("member_identity_sha256", EXPECTED_MEMBER_IDENTITY),
        ("member_count", 86),
    ):
        if archive.get(key) != expected:
            raise SDUA8ConstructAuditRuleError(f"archive drifted: {key}")
    endpoint = payload.get("A8_endpoint_rows", {})
    if endpoint.get("sha256") != EXPECTED_ENDPOINT_ROWS_SHA256:
        raise SDUA8ConstructAuditRuleError("A8 endpoint hash drifted")
    audit = payload.get("audit_method", {})
    if audit.get("RPT_current_band_A") != [-0.51, -0.45]:
        raise SDUA8ConstructAuditRuleError("RPT band drifted")
    if audit.get("mixed_current_range_strictly_greater_A") != 0.1:
        raise SDUA8ConstructAuditRuleError("mixed-current threshold drifted")
    if audit.get("capacity_linked_step_rule") != (
        "negative_current_mean_in_Step_Index_of_last_raw_row_attaining_cycle_maximum_capacity"
    ):
        raise SDUA8ConstructAuditRuleError("capacity-linked rule drifted")
    output = payload.get("output_contract", {})
    if output.get("protocol_row_count") != 16:
        raise SDUA8ConstructAuditRuleError("protocol output count drifted")
    for key in (
        "individual_member_rows_allowed",
        "individual_cycle_rows_allowed",
        "sixteen_independent_hypothesis_tests_allowed",
        "A8_endpoint_recalculation_allowed",
        "source_family_count_increment_allowed",
        "training_authorized",
        "holdout_scoring_authorized",
    ):
        if payload.get(key, output.get(key)) is not False:
            raise SDUA8ConstructAuditRuleError(f"construct audit guard drifted: {key}")


def validate_sdu_a8_construct_audit_rule(workspace_root: Path) -> dict[str, Any]:
    root = workspace_root.resolve()
    payload = json.loads((root / RULE_JSON).read_text(encoding="utf-8"))
    validate_sdu_a8_construct_audit_payload(payload)
    endpoint_path = root / payload["A8_endpoint_rows"]["path"]
    if _sha256(endpoint_path) != EXPECTED_ENDPOINT_ROWS_SHA256:
        raise SDUA8ConstructAuditRuleError("A8 endpoint bytes drifted")
    declared = payload.get("implementation_sha256", {})
    if not declared:
        raise SDUA8ConstructAuditRuleError("construct audit implementation hashes missing")
    actual: dict[str, str] = {}
    for relative, expected in declared.items():
        actual[relative] = _sha256(root / relative)
        if actual[relative] != expected:
            raise SDUA8ConstructAuditRuleError(f"implementation drift: {relative}")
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
        "decision": "postclose_protocol_aggregate_construct_audit_may_run_once_no_endpoint_recalculation",
        "rule_bundle_sha256": bundle,
        "files": files,
        "assertions": {
            "post_result_timing_disclosed": True,
            "A8_preserved": True,
            "protocol_aggregate_only": True,
            "sixteen_protocols_one_source_family": True,
            "training_authorized": False,
            "holdout_scoring_authorized": False,
        },
    }


def write_sdu_a8_construct_audit_receipt(workspace_root: Path) -> dict[str, Any]:
    root = workspace_root.resolve()
    result = validate_sdu_a8_construct_audit_rule(root)
    (root / RECEIPT).write_text(
        json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    return result
