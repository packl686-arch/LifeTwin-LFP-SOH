from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any, Mapping

from lifetwin.data.xjtu_interval_qualification_v2 import EXPOSED_MEMBER
from lifetwin.experiments.q1_protocol_v2_a5 import validate_protocol_a5


PROTOCOL_DIR = Path("research/early_cycle_shift/q1_protocol_v2")
RULE_JSON = PROTOCOL_DIR / "XJTU_A5_ITT_AND_SENSITIVITY_RULE_20260824.json"
RULE_MARKDOWN = PROTOCOL_DIR / "XJTU_A5_ITT_AND_SENSITIVITY_RULE_20260824.md"
RECEIPT_JSON = PROTOCOL_DIR / "XJTU_A5_ITT_AND_SENSITIVITY_RULE_RECEIPT.json"


class XJTUA5RuleValidationError(ValueError):
    """Raised when the XJTU A5 ITT/sensitivity rule drifts."""


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def validate_xjtu_a5_payload(payload: Mapping[str, Any]) -> None:
    timing = payload.get("timing", {})
    if timing.get("A4_A1_started") is not True:
        raise XJTUA5RuleValidationError("A5 must disclose A4/A1 start")
    if timing.get("A4_A1_aggregate_result_seen_by_rule_designer") is not False:
        raise XJTUA5RuleValidationError("A5 rule must be pre-A4/A1 aggregate exposure")
    if timing.get("A4_A1_individual_truth_seen_by_rule_designer") is not False:
        raise XJTUA5RuleValidationError("A5 rule cannot follow individual truth exposure")
    primary = payload.get("primary_cohort", {})
    if primary.get("count") != 55 or primary.get("proxy_exposed_member_included") is not True:
        raise XJTUA5RuleValidationError("XJTU A5 primary cohort must be 55-cell ITT")
    if primary.get("proxy_exposed_member") != EXPOSED_MEMBER:
        raise XJTUA5RuleValidationError("XJTU A5 proxy-exposed member changed")
    sensitivity = payload.get("sensitivity_cohort", {})
    if sensitivity.get("count") != 54 or sensitivity.get("primary") is not False:
        raise XJTUA5RuleValidationError("XJTU A5 54-cell cohort must be sensitivity")
    relation = payload.get("A4_A1_relationship", {})
    if relation.get("A4_A1_must_close_before_A5_A2") is not True:
        raise XJTUA5RuleValidationError("A5/A2 cannot precede A4/A1 closure")
    if relation.get("A4_A1_files_overwritten") is not False:
        raise XJTUA5RuleValidationError("A4/A1 files cannot be overwritten")
    if relation.get("A4_A1_values_may_change_A5_algorithm") is not False:
        raise XJTUA5RuleValidationError("A4/A1 result cannot change A5 algorithm")
    variants = payload.get("endpoint_variants", [])
    observed = [
        (
            item.get("id"),
            item.get("threshold_fraction"),
            item.get("persistence_required"),
            item.get("role"),
        )
        for item in variants
    ]
    expected = [
        ("primary_first_crossing_80", 0.8, False, "primary"),
        ("sensitivity_persistence_confirmed_80", 0.8, True, "sensitivity"),
        ("sensitivity_first_crossing_79", 0.79, False, "sensitivity"),
        ("sensitivity_first_crossing_81", 0.81, False, "sensitivity"),
    ]
    if observed != expected:
        raise XJTUA5RuleValidationError("XJTU A5 endpoint variants drifted")
    gate = payload.get("scientific_gate", {})
    if gate.get("minimum_p100_at_risk_cells") != 25:
        raise XJTUA5RuleValidationError("XJTU A5 at-risk gate drifted")
    if gate.get("minimum_p100_interval_events") != 25:
        raise XJTUA5RuleValidationError("XJTU A5 event gate drifted")
    if gate.get("threshold_reduction_allowed") is not False:
        raise XJTUA5RuleValidationError("XJTU A5 threshold cannot be reduced")
    output = payload.get("output_contract", {})
    if output.get("ambiguous_top_level_status_allowed") is not False:
        raise XJTUA5RuleValidationError("XJTU A5 ambiguous status reopened")
    if output.get("individual_truth_to_modeling_path") is not False:
        raise XJTUA5RuleValidationError("XJTU A5 truth cannot reach modeling path")
    if payload.get("same_run_id_retry_allowed") is not False:
        raise XJTUA5RuleValidationError("XJTU A5/A2 retry cannot be enabled")
    if payload.get("training_authorized") is not False:
        raise XJTUA5RuleValidationError("XJTU A5 rule cannot authorize training")
    if payload.get("holdout_scoring_authorized") is not False:
        raise XJTUA5RuleValidationError("XJTU A5 rule cannot authorize scoring")


def validate_xjtu_a5_rule(workspace_root: Path) -> dict[str, Any]:
    root = workspace_root.resolve()
    a5 = validate_protocol_a5(root)
    payload = json.loads((root / RULE_JSON).read_text(encoding="utf-8"))
    validate_xjtu_a5_payload(payload)
    if payload.get("effective_A5_protocol_chain_sha256") != a5[
        "effective_protocol_chain_sha256"
    ]:
        raise XJTUA5RuleValidationError("XJTU A5 effective-chain mismatch")
    declared = payload.get("implementation_sha256", {})
    if not declared:
        raise XJTUA5RuleValidationError("XJTU A5 implementation hashes missing")
    actual: dict[str, str] = {}
    for relative, expected in declared.items():
        actual[relative] = _sha256(root / relative)
        if actual[relative] != expected:
            raise XJTUA5RuleValidationError(
                f"XJTU A5 implementation hash mismatch: {relative}"
            )
    files = {
        RULE_JSON.as_posix(): _sha256(root / RULE_JSON),
        RULE_MARKDOWN.as_posix(): _sha256(root / RULE_MARKDOWN),
        **actual,
    }
    canonical = json.dumps(files, sort_keys=True, separators=(",", ":")).encode()
    return {
        "rule_id": payload["rule_id"],
        "decision": "xjtu_A5_A2_may_run_once_after_A4_A1_closes_aggregate_only",
        "effective_A5_protocol_chain_sha256": a5["effective_protocol_chain_sha256"],
        "rule_bundle_sha256": hashlib.sha256(canonical).hexdigest(),
        "files": files,
        "assertions": {
            "A4_A1_aggregate_unseen_at_rule_freeze": True,
            "primary_55_cell_ITT": True,
            "sensitivity_54_cell_exclusion": True,
            "four_endpoint_variants_locked": True,
            "aggregate_only_repository_output": True,
            "training_authorized": False,
            "holdout_scoring_authorized": False,
        },
    }


def write_xjtu_a5_rule_receipt(workspace_root: Path) -> dict[str, Any]:
    root = workspace_root.resolve()
    receipt = validate_xjtu_a5_rule(root)
    (root / RECEIPT_JSON).write_text(
        json.dumps(receipt, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    return receipt
