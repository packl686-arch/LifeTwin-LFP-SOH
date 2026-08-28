from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any, Mapping

from lifetwin.data.sdu_interval_qualification_v2 import (
    EXPECTED_HEADER,
    EXPECTED_MD5,
    EXPECTED_MEMBER_IDENTITY,
    EXPECTED_MEMBERS,
    EXPECTED_SHA256,
    EXPECTED_SIZE,
)
from lifetwin.experiments.q1_interval_evaluation_lock import (
    validate_interval_evaluation_lock,
)
from lifetwin.experiments.q1_protocol_v2_a4 import validate_protocol_a4


PROTOCOL_DIR = Path("research/early_cycle_shift/q1_protocol_v2")
RULE_JSON = PROTOCOL_DIR / "SDU_PRIMARY_INTERVAL_QUALIFICATION_RULE_V2_1_A4_20260824.json"
RULE_MARKDOWN = PROTOCOL_DIR / "SDU_PRIMARY_INTERVAL_QUALIFICATION_RULE_V2_1_A4_20260824.md"
STRUCTURE_JSON = PROTOCOL_DIR / "SDU_RAW_STRUCTURE_AUDIT_PRENUMERIC_20260824.json"
RECEIPT_JSON = PROTOCOL_DIR / "SDU_PRIMARY_INTERVAL_QUALIFICATION_RULE_V2_1_A4_RECEIPT.json"


class SDURuleValidationError(ValueError):
    """Raised when the frozen SDU A4 rule or its code drifts."""


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def validate_sdu_rule_payload(
    payload: Mapping[str, Any], structure: Mapping[str, Any]
) -> None:
    if payload.get("role") != "development_only":
        raise SDURuleValidationError("SDU role must be development-only")
    timing = payload.get("timing", {})
    if timing.get("numeric_data_row_seen") is not False:
        raise SDURuleValidationError("SDU rule must precede numeric rows")
    if timing.get("individual_capacity_or_L80_seen") is not False:
        raise SDURuleValidationError("SDU rule must precede individual outcomes")
    archive = payload.get("archive_contract", {})
    expected_archive = {
        "size_bytes": EXPECTED_SIZE,
        "md5": EXPECTED_MD5,
        "sha256": EXPECTED_SHA256,
        "member_count": len(EXPECTED_MEMBERS),
        "member_identity_sha256": EXPECTED_MEMBER_IDENTITY,
    }
    for key, expected in expected_archive.items():
        if archive.get(key) != expected:
            raise SDURuleValidationError(f"SDU archive contract drift: {key}")
    if tuple(payload.get("header_contract", ())) != EXPECTED_HEADER:
        raise SDURuleValidationError("SDU header contract drifted")
    order = payload.get("raw_order_contract", {})
    for key in (
        "sort_rows",
        "renumber_cycles",
        "interpolate_missing_cycles",
        "repair_or_replace_cycles",
    ):
        if order.get(key) is not False:
            raise SDURuleValidationError(f"forbidden SDU transformation: {key}")
    endpoint = payload.get("endpoint", {})
    if endpoint.get("landmark") != 100:
        raise SDURuleValidationError("SDU primary landmark drifted")
    if endpoint.get("minimum_reference_observations") != 5:
        raise SDURuleValidationError("SDU reference minimum drifted")
    if endpoint.get("threshold_fraction") != 0.8:
        raise SDURuleValidationError("SDU L80 threshold drifted")
    gate = payload.get("scientific_gate", {})
    if gate.get("minimum_p100_at_risk_cells") != 25:
        raise SDURuleValidationError("SDU at-risk gate drifted")
    if gate.get("minimum_p100_interval_events") != 25:
        raise SDURuleValidationError("SDU interval-event gate drifted")
    if gate.get("threshold_lowering_allowed") is not False:
        raise SDURuleValidationError("SDU threshold lowering cannot be allowed")
    boundary = structure.get("access_boundary", {})
    for key in ("numeric_data_row_read", "capacity_value_read", "cycle_index_value_read"):
        if boundary.get(key) is not False:
            raise SDURuleValidationError(f"pre-numeric structure boundary violated: {key}")


def validate_sdu_interval_rule(workspace_root: Path) -> dict[str, Any]:
    root = workspace_root.resolve()
    a4 = validate_protocol_a4(root)
    interval_lock = validate_interval_evaluation_lock(root)
    payload = json.loads((root / RULE_JSON).read_text(encoding="utf-8"))
    structure = json.loads((root / STRUCTURE_JSON).read_text(encoding="utf-8"))
    validate_sdu_rule_payload(payload, structure)
    if payload.get("effective_protocol_chain_sha256") != a4[
        "effective_protocol_chain_sha256"
    ]:
        raise SDURuleValidationError("SDU rule effective-chain mismatch")
    if payload.get("interval_score_lock_bundle_sha256") != interval_lock[
        "bundle_sha256"
    ]:
        raise SDURuleValidationError("SDU interval-score lock mismatch")
    declared = payload.get("implementation_sha256", {})
    if not declared:
        raise SDURuleValidationError("SDU implementation hashes missing")
    actual: dict[str, str] = {}
    for relative, expected in declared.items():
        actual[relative] = _sha256(root / relative)
        if actual[relative] != expected:
            raise SDURuleValidationError(f"SDU implementation hash mismatch: {relative}")
    files = {
        RULE_JSON.as_posix(): _sha256(root / RULE_JSON),
        RULE_MARKDOWN.as_posix(): _sha256(root / RULE_MARKDOWN),
        STRUCTURE_JSON.as_posix(): _sha256(root / STRUCTURE_JSON),
        **actual,
    }
    canonical = json.dumps(files, sort_keys=True, separators=(",", ":")).encode()
    return {
        "rule_id": payload["rule_id"],
        "decision": "sdu_numeric_qualification_may_run_once_development_only",
        "effective_protocol_chain_sha256": a4[
            "effective_protocol_chain_sha256"
        ],
        "interval_score_lock_bundle_sha256": interval_lock["bundle_sha256"],
        "rule_bundle_sha256": hashlib.sha256(canonical).hexdigest(),
        "files": files,
        "assertions": {
            "numeric_unseen_at_rule_freeze": True,
            "raw_order_preserved": True,
            "interval_endpoint_primary": True,
            "development_only": True,
            "training_authorized": False,
            "holdout_scoring_authorized": False,
        },
    }


def write_sdu_interval_rule_receipt(workspace_root: Path) -> dict[str, Any]:
    receipt = validate_sdu_interval_rule(workspace_root)
    (workspace_root.resolve() / RECEIPT_JSON).write_text(
        json.dumps(receipt, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    return receipt
