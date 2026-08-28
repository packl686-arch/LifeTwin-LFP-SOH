"""Validation for the frozen SDU primary-use diagnostic schedule audit."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any, Mapping

from lifetwin.data.sdu_interval_qualification_v2 import (
    EXPECTED_MEMBER_IDENTITY,
    EXPECTED_SHA256,
    EXPECTED_SIZE,
)


PROTOCOL_DIR = Path("research/early_cycle_shift/q1_protocol_v2")
RULE_JSON = PROTOCOL_DIR / "SDU_PRIMARY_DIAGNOSTIC_SCHEDULE_AUDIT_RULE_20260824.json"
RULE_MD = PROTOCOL_DIR / "SDU_PRIMARY_DIAGNOSTIC_SCHEDULE_AUDIT_RULE_20260824.md"
EVIDENCE_JSON = PROTOCOL_DIR / "SDU_OFFICIAL_MEASUREMENT_EVIDENCE_SNAPSHOT_20260824.json"
EVIDENCE_MD = PROTOCOL_DIR / "SDU_OFFICIAL_MEASUREMENT_EVIDENCE_SNAPSHOT_20260824.md"
RECEIPT = PROTOCOL_DIR / "SDU_PRIMARY_DIAGNOSTIC_SCHEDULE_AUDIT_RULE_RECEIPT.json"
EXPECTED_EVIDENCE_JSON_SHA256 = (
    "6181a90c9a483cb314ed90b3db7f8709cd0a0309acd2d7f37d2d6c6b6548a495"
)
EXPECTED_EVIDENCE_MD_SHA256 = (
    "f7724b227803e0093502efe758ed0254aa58bf0dd99d4e7180316319306861be"
)


class SDUPrimaryScheduleAuditRuleError(ValueError):
    """Raised when the frozen primary-use schedule-audit rule drifts."""


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def validate_sdu_primary_schedule_audit_payload(payload: Mapping[str, Any]) -> None:
    if payload.get("run_id") != "SDU_PRIMARY_DIAGNOSTIC_SCHEDULE_AUDIT_20260824":
        raise SDUPrimaryScheduleAuditRuleError("schedule audit run ID drifted")
    if payload.get("timing") != "post_A8_result_post_construct_audit":
        raise SDUPrimaryScheduleAuditRuleError("post-result timing drifted")
    known = payload.get("known_at_freeze", {})
    for key, expected in (
        ("A8_primary_at_risk", 66),
        ("A8_primary_interval_events", 66),
        ("A8_primary_first_crossing_recovery", 43),
        ("A8_construct_eligible_cycles", 49181),
        ("A8_construct_mean_current_RPT_cycles", 12667),
    ):
        if known.get(key) != expected:
            raise SDUPrimaryScheduleAuditRuleError(f"known result drifted: {key}")
    archive = payload.get("archive", {})
    for key, expected in (
        ("size_bytes", EXPECTED_SIZE),
        ("sha256", EXPECTED_SHA256),
        ("member_identity_sha256", EXPECTED_MEMBER_IDENTITY),
        ("member_count", 86),
    ):
        if archive.get(key) != expected:
            raise SDUPrimaryScheduleAuditRuleError(f"archive drifted: {key}")
    evidence = payload.get("official_evidence", {})
    if evidence.get("snapshot_json_sha256") != EXPECTED_EVIDENCE_JSON_SHA256:
        raise SDUPrimaryScheduleAuditRuleError("official evidence JSON drifted")
    if evidence.get("snapshot_markdown_sha256") != EXPECTED_EVIDENCE_MD_SHA256:
        raise SDUPrimaryScheduleAuditRuleError("official evidence Markdown drifted")
    if evidence.get("second_life_mapping_assumed_for_primary") is not False:
        raise SDUPrimaryScheduleAuditRuleError("second-life mapping was overextended")
    method = payload.get("audit_method", {})
    if method.get("schedule_modulus") != 5:
        raise SDUPrimaryScheduleAuditRuleError("schedule modulus drifted")
    if method.get("RPT_current_band_A") != [-0.51, -0.45]:
        raise SDUPrimaryScheduleAuditRuleError("RPT current band drifted")
    if method.get("capacity_step_inspected") != 15:
        raise SDUPrimaryScheduleAuditRuleError("capacity step drifted")
    gate = payload.get("frozen_structure_gate", {})
    if gate.get("minimum_each_protocol_dominant_RPT_residue_share") != 0.9:
        raise SDUPrimaryScheduleAuditRuleError("residue dominance threshold drifted")
    if gate.get("minimum_each_protocol_RPT_to_step15_capacity_binding_rate") != 0.9:
        raise SDUPrimaryScheduleAuditRuleError("Step 15 binding threshold drifted")
    output = payload.get("output_contract", {})
    if output.get("protocol_residue_row_count") != 80:
        raise SDUPrimaryScheduleAuditRuleError("protocol-residue row count drifted")
    for key in (
        "individual_member_rows_allowed",
        "individual_cycle_rows_allowed",
        "A8_endpoint_recalculation_allowed",
        "A9_endpoint_creation_allowed_in_this_run",
        "source_family_count_increment_allowed",
        "training_authorized",
        "holdout_scoring_authorized",
    ):
        if payload.get(key, output.get(key)) is not False:
            raise SDUPrimaryScheduleAuditRuleError(f"schedule audit guard drifted: {key}")


def validate_sdu_primary_schedule_audit_rule(workspace_root: Path) -> dict[str, Any]:
    root = workspace_root.resolve()
    payload = json.loads((root / RULE_JSON).read_text(encoding="utf-8"))
    validate_sdu_primary_schedule_audit_payload(payload)
    for path, expected in (
        (EVIDENCE_JSON, EXPECTED_EVIDENCE_JSON_SHA256),
        (EVIDENCE_MD, EXPECTED_EVIDENCE_MD_SHA256),
    ):
        if _sha256(root / path) != expected:
            raise SDUPrimaryScheduleAuditRuleError(f"official evidence bytes drifted: {path}")
    declared = payload.get("implementation_sha256", {})
    if not declared:
        raise SDUPrimaryScheduleAuditRuleError("implementation hashes missing")
    actual: dict[str, str] = {}
    for relative, expected in declared.items():
        actual[relative] = _sha256(root / relative)
        if actual[relative] != expected:
            raise SDUPrimaryScheduleAuditRuleError(f"implementation drift: {relative}")
    files = {
        RULE_JSON.as_posix(): _sha256(root / RULE_JSON),
        RULE_MD.as_posix(): _sha256(root / RULE_MD),
        EVIDENCE_JSON.as_posix(): _sha256(root / EVIDENCE_JSON),
        EVIDENCE_MD.as_posix(): _sha256(root / EVIDENCE_MD),
        **actual,
    }
    bundle = hashlib.sha256(
        json.dumps(files, sort_keys=True, separators=(",", ":")).encode()
    ).hexdigest()
    return {
        "rule_id": payload["rule_id"],
        "run_id": payload["run_id"],
        "decision": "one_aggregate_schedule_audit_may_run_no_A8_or_A9_endpoint_change",
        "rule_bundle_sha256": bundle,
        "files": files,
        "assertions": {
            "post_result_timing_disclosed": True,
            "official_scope_guarded": True,
            "aggregate_only": True,
            "A8_preserved": True,
            "A9_not_created": True,
            "training_authorized": False,
            "holdout_scoring_authorized": False,
        },
    }


def write_sdu_primary_schedule_audit_receipt(workspace_root: Path) -> dict[str, Any]:
    root = workspace_root.resolve()
    result = validate_sdu_primary_schedule_audit_rule(root)
    (root / RECEIPT).write_text(
        json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    return result
