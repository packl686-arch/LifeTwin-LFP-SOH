"""Freeze and validate the post-close SDU A6 identity/clock structure audit."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any, Mapping

from lifetwin.experiments.q1_protocol_v2_a6 import validate_protocol_a6


PROTOCOL_DIR = Path("research/early_cycle_shift/q1_protocol_v2")
RULE_JSON = PROTOCOL_DIR / "SDU_FULLFILE_STRUCTURE_RULE_A6_20260824.json"
RULE_MARKDOWN = PROTOCOL_DIR / "SDU_FULLFILE_STRUCTURE_RULE_A6_20260824.md"
RECEIPT_JSON = PROTOCOL_DIR / "SDU_FULLFILE_STRUCTURE_RULE_A6_RECEIPT.json"
IMPLEMENTATION_FILES = (
    "src/lifetwin/data/sdu_fullfile_structure_a6.py",
    "tests/test_sdu_fullfile_structure_a6.py",
    "scripts/audit_sdu_fullfile_structure_a6.py",
)


class SDUFullFileStructureRuleError(ValueError):
    """Raised when the frozen post-close structural audit rule drifts."""


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def build_sdu_fullfile_structure_rule(root: Path) -> dict[str, Any]:
    a6 = validate_protocol_a6(root.resolve())
    return {
        "rule_id": "SDU_FULLFILE_STRUCTURE_RULE_A6_20260824",
        "run_id": "SDU_FULLFILE_IDENTITY_CLOCK_A6_POSTCLOSE_A1",
        "effective_protocol_chain_sha256": a6["effective_protocol_chain_sha256"],
        "source_family_id": "SDU_MULTI_STAGE_NMC",
        "role": "development_only_post_A6_structure_audit",
        "timing": {
            "SDU_A1_identity_failure_known": True,
            "SDU_A5_identity_crosswalk_known": True,
            "SDU_A6_execution_failure_known": True,
            "SDU_A6_support_counts_available": False,
            "SDU_A6_model_results_seen": False,
        },
        "access_contract": {
            "all_86_primary_use_members_required": True,
            "selected_columns": list(
                ("Test_Time(s)", "Cycle_Index", "Battery_ID", "Protocol_ID")
            ),
            "capacity_current_voltage_energy_resistance_temperature_selected": False,
            "L80_or_imported_lifetime_selected": False,
            "second_life_archive_accessed": False,
            "full_file_Battery_ID_constancy_required": True,
            "full_file_Protocol_ID_constancy_required": True,
            "Battery_ID_and_Protocol_ID_must_match_frozen_crosswalk": True,
        },
        "structural_outputs": {
            "per_member_identity_and_reset_counts": True,
            "aggregate_reset_counts": True,
            "capacity_trajectory_or_endpoint_output": False,
            "scientific_25_25_gate_evaluated": False,
        },
        "effect": {
            "SDU_A6_retried_or_overwritten": False,
            "numeric_endpoint_qualification_authorized": False,
            "development_family_count_incremented": False,
            "training_authorized": False,
            "future_clock_segmentation_requires_new_dated_protocol": True,
        },
        "implementation_sha256": {
            relative: _sha256(root / relative) for relative in IMPLEMENTATION_FILES
        },
    }


def validate_sdu_fullfile_structure_payload(payload: Mapping[str, Any]) -> None:
    access = payload.get("access_contract", {})
    if access.get("selected_columns") != [
        "Test_Time(s)",
        "Cycle_Index",
        "Battery_ID",
        "Protocol_ID",
    ]:
        raise SDUFullFileStructureRuleError("selected structural columns drifted")
    for key in (
        "capacity_current_voltage_energy_resistance_temperature_selected",
        "L80_or_imported_lifetime_selected",
        "second_life_archive_accessed",
    ):
        if access.get(key) is not False:
            raise SDUFullFileStructureRuleError(f"forbidden access enabled: {key}")
    for key in (
        "all_86_primary_use_members_required",
        "full_file_Battery_ID_constancy_required",
        "full_file_Protocol_ID_constancy_required",
        "Battery_ID_and_Protocol_ID_must_match_frozen_crosswalk",
    ):
        if access.get(key) is not True:
            raise SDUFullFileStructureRuleError(f"required identity check missing: {key}")
    effect = payload.get("effect", {})
    for key in (
        "SDU_A6_retried_or_overwritten",
        "numeric_endpoint_qualification_authorized",
        "development_family_count_incremented",
        "training_authorized",
    ):
        if effect.get(key) is not False:
            raise SDUFullFileStructureRuleError(f"structural audit effect drift: {key}")
    if effect.get("future_clock_segmentation_requires_new_dated_protocol") is not True:
        raise SDUFullFileStructureRuleError("future segmentation must need a new protocol")


def validate_sdu_fullfile_structure_rule(root: Path) -> dict[str, Any]:
    workspace = root.resolve()
    a6 = validate_protocol_a6(workspace)
    payload = json.loads((workspace / RULE_JSON).read_text(encoding="utf-8"))
    validate_sdu_fullfile_structure_payload(payload)
    if payload.get("effective_protocol_chain_sha256") != a6[
        "effective_protocol_chain_sha256"
    ]:
        raise SDUFullFileStructureRuleError("effective A6 protocol hash drifted")
    for relative, expected in payload.get("implementation_sha256", {}).items():
        if _sha256(workspace / relative) != expected:
            raise SDUFullFileStructureRuleError(f"implementation drift: {relative}")
    files = {
        RULE_JSON.as_posix(): _sha256(workspace / RULE_JSON),
        RULE_MARKDOWN.as_posix(): _sha256(workspace / RULE_MARKDOWN),
        **payload["implementation_sha256"],
    }
    bundle = hashlib.sha256(
        json.dumps(files, sort_keys=True, separators=(",", ":")).encode()
    ).hexdigest()
    return {
        "decision": "SDU_A6_postclose_identity_clock_structure_audit_may_run_once",
        "rule_bundle_sha256": bundle,
        "effective_protocol_chain_sha256": a6["effective_protocol_chain_sha256"],
        "files": files,
        "training_authorized": False,
    }


def write_sdu_fullfile_structure_rule(root: Path) -> dict[str, Any]:
    workspace = root.resolve()
    payload = build_sdu_fullfile_structure_rule(workspace)
    (workspace / RULE_JSON).write_text(
        json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    (workspace / RULE_MARKDOWN).write_text(
        "\n".join(
            [
                "# SDU A6 关闭后的全文件身份与时钟结构审计规则",
                "",
                "本规则在 SDU A6 因全局 `Test_Time(s)` 非单调而关闭后冻结。它只读取",
                "86 个 primary-use CSV 的 `Test_Time(s)`、`Cycle_Index`、`Battery_ID`",
                "和 `Protocol_ID`，核验完整文件身份恒定并统计相邻行时钟/循环重置。",
                "",
                "它不选择容量、电流、电压、能量、内阻、温度、L80 或导入寿命标签；",
                "不重试 A6、不计算 25/25 门、不增加来源数，也不授权训练。任何后续",
                "分段时钟解释或数值端点工作均须另立带日期的新协议。",
                "",
            ]
        ),
        encoding="utf-8",
    )
    receipt = validate_sdu_fullfile_structure_rule(workspace)
    (workspace / RECEIPT_JSON).write_text(
        json.dumps(receipt, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    return receipt

