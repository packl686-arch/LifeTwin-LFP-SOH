"""Freeze and validate the deterministic ISU A7 transform implementation."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any, Mapping

from lifetwin.experiments.q1_protocol_v2_a7 import validate_protocol_a7


PROTOCOL_DIR = Path("research/early_cycle_shift/q1_protocol_v2")
RULE_JSON = PROTOCOL_DIR / "ISU_INTERVAL_RECERTIFICATION_RULE_A7_20260824.json"
RULE_MARKDOWN = PROTOCOL_DIR / "ISU_INTERVAL_RECERTIFICATION_RULE_A7_20260824.md"
RECEIPT_JSON = PROTOCOL_DIR / "ISU_INTERVAL_RECERTIFICATION_RULE_A7_RECEIPT.json"
IMPLEMENTATION_FILES = (
    "src/lifetwin/data/isu_a6_postclose_landmark_audit.py",
    "src/lifetwin/data/isu_interval_recertification_a7.py",
    "tests/test_isu_interval_recertification_a7.py",
    "scripts/recertify_isu_interval_a7.py",
)


class ISUIntervalA7RuleError(ValueError):
    """Raised when the frozen ISU A7 transform rule drifts."""


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def build_isu_interval_a7_rule(root: Path) -> dict[str, Any]:
    workspace = root.resolve()
    a7 = validate_protocol_a7(workspace)
    return {
        "rule_id": "ISU_INTERVAL_RECERTIFICATION_RULE_A7_20260824",
        "run_id": "ISU_INTERVAL_RECERTIFICATION_A7_A1",
        "effective_protocol_chain_sha256": a7["effective_protocol_chain_sha256"],
        "source_family_id": "UCONN_ISU_ILCC_AGING",
        "role": "development_only",
        "input": {
            "path": "research/early_cycle_shift/q1_v2_outputs/isu_interval_recertification_a6_a1/cell_interval_endpoints_development_only.jsonl",
            "sha256": "90ebd51f9d858c5ae627eecb505b4e9a1d061002c0fcd1d5b22e2aa9c88f6425",
            "record_count": 251,
            "raw_archives_reopened": False,
        },
        "risk_classes_retained": [
            "exact_p100_above_confirmed",
            "post_p100_above_confirmed",
        ],
        "risk_classes_excluded": [
            "crossing_landmark_ambiguous",
            "no_post_landmark_followup",
            "prefix_incomplete",
            "not_at_risk_or_no_anchor",
            "unresolved_missing_left_bound",
            "unresolved_pre_p100_left_bound",
        ],
        "required_invariants": {
            "all_251_records_conserved": True,
            "retained_crossing_landmark_interval_count": 0,
            "future_observations_in_p100_features": False,
            "four_endpoint_variants": True,
        },
        "scientific_gate": {
            "minimum_p100_at_risk_cells": 25,
            "minimum_p100_interval_events": 25,
            "both_required": True,
            "threshold_reduction_allowed": False,
        },
        "implementation_sha256": {
            relative: _sha256(workspace / relative) for relative in IMPLEMENTATION_FILES
        },
        "post_result_forward_correction": True,
        "same_run_id_retry_allowed": False,
        "training_authorized": False,
    }


def validate_isu_interval_a7_payload(payload: Mapping[str, Any]) -> None:
    if payload.get("role") != "development_only":
        raise ISUIntervalA7RuleError("ISU A7 must remain development-only")
    input_contract = payload.get("input", {})
    if input_contract.get("record_count") != 251:
        raise ISUIntervalA7RuleError("ISU A7 record count drifted")
    if input_contract.get("raw_archives_reopened") is not False:
        raise ISUIntervalA7RuleError("ISU A7 cannot reopen raw archives")
    if payload.get("risk_classes_retained") != [
        "exact_p100_above_confirmed",
        "post_p100_above_confirmed",
    ]:
        raise ISUIntervalA7RuleError("ISU A7 retained risk classes drifted")
    invariants = payload.get("required_invariants", {})
    if invariants.get("retained_crossing_landmark_interval_count") != 0:
        raise ISUIntervalA7RuleError("ISU A7 crossing invariant drifted")
    if invariants.get("future_observations_in_p100_features") is not False:
        raise ISUIntervalA7RuleError("ISU A7 cannot use future features")
    gate = payload.get("scientific_gate", {})
    if gate.get("minimum_p100_at_risk_cells") != 25:
        raise ISUIntervalA7RuleError("ISU A7 at-risk gate drifted")
    if gate.get("minimum_p100_interval_events") != 25:
        raise ISUIntervalA7RuleError("ISU A7 event gate drifted")
    if payload.get("post_result_forward_correction") is not True:
        raise ISUIntervalA7RuleError("ISU A7 result timing is hidden")
    if payload.get("training_authorized") is not False:
        raise ISUIntervalA7RuleError("ISU A7 cannot authorize training")


def validate_isu_interval_a7_rule(root: Path) -> dict[str, Any]:
    workspace = root.resolve()
    a7 = validate_protocol_a7(workspace)
    payload = json.loads((workspace / RULE_JSON).read_text(encoding="utf-8"))
    validate_isu_interval_a7_payload(payload)
    if payload.get("effective_protocol_chain_sha256") != a7[
        "effective_protocol_chain_sha256"
    ]:
        raise ISUIntervalA7RuleError("effective A7 protocol hash drifted")
    input_path = workspace / payload["input"]["path"]
    if _sha256(input_path) != payload["input"]["sha256"]:
        raise ISUIntervalA7RuleError("ISU A7 input hash drifted")
    for relative, expected in payload["implementation_sha256"].items():
        if _sha256(workspace / relative) != expected:
            raise ISUIntervalA7RuleError(f"implementation drift: {relative}")
    files = {
        RULE_JSON.as_posix(): _sha256(workspace / RULE_JSON),
        RULE_MARKDOWN.as_posix(): _sha256(workspace / RULE_MARKDOWN),
        **payload["implementation_sha256"],
    }
    bundle = hashlib.sha256(
        json.dumps(files, sort_keys=True, separators=(",", ":")).encode()
    ).hexdigest()
    return {
        "decision": "ISU_A7_deterministic_forward_transform_may_run_once",
        "rule_bundle_sha256": bundle,
        "effective_protocol_chain_sha256": a7["effective_protocol_chain_sha256"],
        "files": files,
        "training_authorized": False,
    }


def write_isu_interval_a7_rule(root: Path) -> dict[str, Any]:
    workspace = root.resolve()
    payload = build_isu_interval_a7_rule(workspace)
    (workspace / RULE_JSON).write_text(
        json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    (workspace / RULE_MARKDOWN).write_text(
        "\n".join(
            [
                "# ISU A7 p100 风险集确定性转换规则",
                "",
                "本转换只读取 251 行哈希锁定的 A6 development-only 端点，不重开原始",
                "归档。仅保留 exact-p100-above 和 post-p100-above 两类风险确认记录；",
                "所有 `L < 100 < R`、无后续检查或无法确认的记录保留流量但退出主风险集。",
                "",
                "四个端点变体、25/25 门和 251 行守恒均不变。A7 是结果后的前向修正，",
                "不是确认性证据，也不授权训练或评分。",
                "",
            ]
        ),
        encoding="utf-8",
    )
    receipt = validate_isu_interval_a7_rule(workspace)
    (workspace / RECEIPT_JSON).write_text(
        json.dumps(receipt, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    return receipt

