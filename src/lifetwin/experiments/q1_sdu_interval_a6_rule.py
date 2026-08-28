"""Validation for the frozen SDU A6 identity-corrected source rule."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any, Mapping

from lifetwin.data.sdu_interval_qualification_a6 import (
    EXPECTED_CROSSWALK_SHA256,
)
from lifetwin.data.sdu_interval_qualification_v2 import (
    EXPECTED_MEMBER_IDENTITY,
    EXPECTED_MEMBERS,
    EXPECTED_SHA256,
    EXPECTED_SIZE,
)
from lifetwin.experiments.q1_protocol_v2_a6 import validate_protocol_a6


PROTOCOL_DIR = Path("research/early_cycle_shift/q1_protocol_v2")
RULE_JSON = PROTOCOL_DIR / "SDU_INTERVAL_QUALIFICATION_RULE_A6_20260824.json"
RULE_MD = PROTOCOL_DIR / "SDU_INTERVAL_QUALIFICATION_RULE_A6_20260824.md"
RECEIPT = PROTOCOL_DIR / "SDU_INTERVAL_QUALIFICATION_RULE_A6_RECEIPT.json"


class SDUA6RuleValidationError(ValueError):
    """Raised when the SDU A6 source rule drifts."""


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def validate_sdu_a6_rule_payload(payload: Mapping[str, Any]) -> None:
    if payload.get("run_id") != "SDU_INTERVAL_QUALIFICATION_V2_1_A6_A2":
        raise SDUA6RuleValidationError("SDU A6 run ID drifted")
    if payload.get("role") != "development_only":
        raise SDUA6RuleValidationError("SDU A6 role drifted")
    timing = payload.get("timing", {})
    if timing.get("A1_execution_failure_known") is not True:
        raise SDUA6RuleValidationError("SDU A6 must disclose A1 failure")
    if timing.get("A1_support_counts_available") is not False:
        raise SDUA6RuleValidationError("SDU A6 cannot invent A1 support")
    if timing.get("A6_numeric_row_seen") is not False:
        raise SDUA6RuleValidationError("SDU A6 rule must precede numeric access")
    archive = payload.get("archive", {})
    for key, expected in (
        ("size_bytes", EXPECTED_SIZE),
        ("sha256", EXPECTED_SHA256),
        ("member_count", len(EXPECTED_MEMBERS)),
        ("member_identity_sha256", EXPECTED_MEMBER_IDENTITY),
    ):
        if archive.get(key) != expected:
            raise SDUA6RuleValidationError(f"SDU A6 archive drift: {key}")
    identity = payload.get("identity", {})
    if identity.get("crosswalk_sha256") != EXPECTED_CROSSWALK_SHA256:
        raise SDUA6RuleValidationError("SDU A6 crosswalk hash drifted")
    if identity.get("physical_key") != "Battery_ID":
        raise SDUA6RuleValidationError("SDU A6 physical key drifted")
    if identity.get("member_name_must_equal_Battery_ID") is not False:
        raise SDUA6RuleValidationError("SDU A6 filename identity restored")
    for key in (
        "Battery_ID_required_constant_across_entire_member",
        "Protocol_ID_required_constant_across_entire_member",
        "Battery_ID_must_equal_crosswalk_value",
        "Protocol_ID_must_equal_crosswalk_value",
    ):
        if identity.get(key) is not True:
            raise SDUA6RuleValidationError(f"SDU A6 identity guard drift: {key}")
    heterogeneity = payload.get("within_source_heterogeneity", {})
    if heterogeneity.get("observed_Protocol_ID_count") != 16:
        raise SDUA6RuleValidationError("SDU protocol count drifted")
    if heterogeneity.get("source_family_count") != 1:
        raise SDUA6RuleValidationError("SDU protocols split into families")
    if heterogeneity.get("protocols_may_be_counted_as_independent_source_families") is not False:
        raise SDUA6RuleValidationError("SDU protocol pseudo-replication allowed")
    endpoint = payload.get("endpoint", {})
    if endpoint.get("minimum_reference_observations") != 5:
        raise SDUA6RuleValidationError("SDU A6 reference gate drifted")
    if endpoint.get("landmark") != 100 or endpoint.get("primary_threshold_fraction") != 0.8:
        raise SDUA6RuleValidationError("SDU A6 endpoint drifted")
    gate = payload.get("scientific_gate", {})
    if gate.get("minimum_p100_at_risk_cells") != 25:
        raise SDUA6RuleValidationError("SDU A6 at-risk gate drifted")
    if gate.get("minimum_p100_interval_events") != 25:
        raise SDUA6RuleValidationError("SDU A6 event gate drifted")
    if gate.get("threshold_lowering_allowed") is not False:
        raise SDUA6RuleValidationError("SDU A6 threshold lowering allowed")
    if payload.get("historical_A1_retried_or_overwritten") is not False:
        raise SDUA6RuleValidationError("SDU A1 history erased")
    if payload.get("same_run_id_retry_allowed") is not False:
        raise SDUA6RuleValidationError("SDU A6 retry allowed")
    if payload.get("training_authorized") is not False:
        raise SDUA6RuleValidationError("SDU A6 cannot authorize training")


def validate_sdu_interval_a6_rule(workspace_root: Path) -> dict[str, Any]:
    root = workspace_root.resolve()
    protocol = validate_protocol_a6(root)
    payload = json.loads((root / RULE_JSON).read_text(encoding="utf-8"))
    validate_sdu_a6_rule_payload(payload)
    if payload.get("effective_protocol_chain_sha256") != protocol[
        "effective_protocol_chain_sha256"
    ]:
        raise SDUA6RuleValidationError("SDU A6 effective chain mismatch")
    crosswalk = root / payload["identity"]["crosswalk_path"]
    if _sha256(crosswalk) != EXPECTED_CROSSWALK_SHA256:
        raise SDUA6RuleValidationError("SDU A6 crosswalk bytes drifted")
    declared = payload.get("implementation_sha256", {})
    if not declared:
        raise SDUA6RuleValidationError("SDU A6 implementation hashes missing")
    actual: dict[str, str] = {}
    for relative, expected in declared.items():
        actual[relative] = _sha256(root / relative)
        if actual[relative] != expected:
            raise SDUA6RuleValidationError(f"SDU A6 implementation drift: {relative}")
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
        "decision": "SDU_A6_identity_corrected_numeric_qualification_may_run_once_development_only",
        "effective_protocol_chain_sha256": protocol[
            "effective_protocol_chain_sha256"
        ],
        "rule_bundle_sha256": bundle,
        "files": files,
        "assertions": {
            "full_member_identity_constancy_required": True,
            "Battery_ID_physical_key": True,
            "sixteen_protocols_one_source_family": True,
            "A1_failure_preserved": True,
            "training_authorized": False,
            "holdout_scoring_authorized": False,
        },
    }


def write_sdu_interval_a6_receipt(workspace_root: Path) -> dict[str, Any]:
    root = workspace_root.resolve()
    result = validate_sdu_interval_a6_rule(root)
    (root / RECEIPT).write_text(
        json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    return result
