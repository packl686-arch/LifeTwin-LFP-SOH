from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any, Mapping

from lifetwin.experiments.q1_protocol_v2_a5 import validate_protocol_a5


PROTOCOL_DIR = Path("research/early_cycle_shift/q1_protocol_v2")
RULE_JSON = PROTOCOL_DIR / "SDU_IDENTITY_CROSSWALK_RULE_A5_20260824.json"
RULE_MARKDOWN = PROTOCOL_DIR / "SDU_IDENTITY_CROSSWALK_RULE_A5_20260824.md"
RECEIPT_JSON = PROTOCOL_DIR / "SDU_IDENTITY_CROSSWALK_RULE_A5_RECEIPT.json"


class SDUIdentityA5RuleError(ValueError):
    """Raised when the outcome-free SDU identity rule drifts."""


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def validate_sdu_identity_payload(payload: Mapping[str, Any]) -> None:
    timing = payload.get("timing", {})
    if timing.get("SDU_A1_execution_failure_known") is not True:
        raise SDUIdentityA5RuleError("SDU A1 failure must remain disclosed")
    if timing.get("SDU_A1_endpoint_or_support_result_exists") is not False:
        raise SDUIdentityA5RuleError("SDU A1 cannot gain an endpoint result")
    access = payload.get("access_contract", {})
    if access.get("records_per_member") != 1:
        raise SDUIdentityA5RuleError("SDU identity audit must read one record")
    if access.get("selected_fields") != ["Battery_ID", "Protocol_ID"]:
        raise SDUIdentityA5RuleError("SDU selected identity fields drifted")
    for key in (
        "other_fields_converted_to_numeric",
        "capacity_current_voltage_cycle_or_L80_semantically_parsed",
        "additional_records_read",
        "second_life_archive_accessed",
    ):
        if access.get(key) is not False:
            raise SDUIdentityA5RuleError(f"SDU identity boundary crossed: {key}")
    checks = payload.get("crosswalk_checks", {})
    if checks.get("all_86_members_required") is not True:
        raise SDUIdentityA5RuleError("SDU 86-member completeness drifted")
    if checks.get("filename_equals_Battery_ID_is_required") is not False:
        raise SDUIdentityA5RuleError("SDU filename equality cannot be assumed")
    effect = payload.get("effect", {})
    for key in (
        "SDU_A1_retried_or_overwritten",
        "scientific_25_25_gate_evaluated",
        "development_family_count_incremented",
        "new_numeric_qualification_authorized",
        "minimum_25_25_gate_may_be_lowered",
    ):
        if effect.get(key) is not False:
            raise SDUIdentityA5RuleError(f"SDU identity audit effect drift: {key}")
    if effect.get("future_numeric_work_requires_new_dated_protocol") is not True:
        raise SDUIdentityA5RuleError("future SDU numeric work must require new protocol")
    if payload.get("same_run_id_retry_allowed") is not False:
        raise SDUIdentityA5RuleError("SDU identity run retry cannot be enabled")
    if payload.get("training_authorized") is not False:
        raise SDUIdentityA5RuleError("SDU identity audit cannot authorize training")


def validate_sdu_identity_a5_rule(workspace_root: Path) -> dict[str, Any]:
    root = workspace_root.resolve()
    a5 = validate_protocol_a5(root)
    payload = json.loads((root / RULE_JSON).read_text(encoding="utf-8"))
    validate_sdu_identity_payload(payload)
    if payload.get("effective_A5_protocol_chain_sha256") != a5[
        "effective_protocol_chain_sha256"
    ]:
        raise SDUIdentityA5RuleError("SDU identity A5 chain mismatch")
    declared = payload.get("implementation_sha256", {})
    actual: dict[str, str] = {}
    for relative, expected in declared.items():
        actual[relative] = _sha256(root / relative)
        if actual[relative] != expected:
            raise SDUIdentityA5RuleError(f"SDU identity implementation drift: {relative}")
    files = {
        RULE_JSON.as_posix(): _sha256(root / RULE_JSON),
        RULE_MARKDOWN.as_posix(): _sha256(root / RULE_MARKDOWN),
        **actual,
    }
    bundle = hashlib.sha256(
        json.dumps(files, sort_keys=True, separators=(",", ":")).encode()
    ).hexdigest()
    return {
        "decision": "SDU_identity_crosswalk_may_run_once_outcome_free_only",
        "rule_bundle_sha256": bundle,
        "files": files,
        "assertions": {
            "one_record_per_86_members": True,
            "identity_fields_only": True,
            "SDU_A1_not_retried": True,
            "scientific_gate_not_evaluated": True,
            "training_authorized": False,
        },
    }


def write_sdu_identity_a5_receipt(workspace_root: Path) -> dict[str, Any]:
    root = workspace_root.resolve()
    receipt = validate_sdu_identity_a5_rule(root)
    (root / RECEIPT_JSON).write_text(
        json.dumps(receipt, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    return receipt
