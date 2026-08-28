"""Canonical A8 R2 gate after the SDU primary schedule audit."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

from lifetwin.experiments.q1_source_gate_status_a5 import A5SourceGateStatusError
from lifetwin.experiments.q1_source_gate_status_a8_r1 import (
    STATUS_JSON as A8_R1_STATUS_JSON,
    STATUS_MD as A8_R1_STATUS_MD,
    build_a8_r1_source_gate_status,
)


STATUS_JSON = "CURRENT_SOURCE_GATE_STATUS_V2_1_A8_R2_20260824.json"
STATUS_MD = "CURRENT_SOURCE_GATE_STATUS_V2_1_A8_R2_20260824.md"
POINTER = "SOURCE_GATE_CURRENT_POINTER.json"
SDU_SCHEDULE_AUDIT_SHA256 = (
    "72261c66eef3d3773e017c530ac644d9911b3e14b2be76836fd89e50aa9e7c7b"
)


def _require(condition: bool, message: str) -> None:
    if not condition:
        raise A5SourceGateStatusError(message)


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _json(path: Path) -> dict[str, Any]:
    value = json.loads(path.read_text(encoding="utf-8"))
    _require(isinstance(value, dict), f"expected JSON object: {path}")
    return value


def build_a8_r2_source_gate_status(project_root: str | Path) -> dict[str, Any]:
    root = Path(project_root).resolve()
    status = build_a8_r1_source_gate_status(root)
    audit_path = (
        root
        / "research"
        / "early_cycle_shift"
        / "q1_v2_outputs"
        / "sdu_primary_diagnostic_schedule_audit_20260824"
        / "primary_diagnostic_schedule_audit.json"
    )
    _require(
        _sha256(audit_path) == SDU_SCHEDULE_AUDIT_SHA256,
        "SDU primary schedule-audit hash drifted",
    )
    audit = _json(audit_path)
    _require(audit["physical_member_count"] == 86, "schedule member count drifted")
    _require(audit["protocol_count"] == 16, "schedule protocol count drifted")
    global_result = audit["global"]
    gate = audit["frozen_schedule_gate"]
    _require(global_result["raw_cycle_count"] == 49181, "schedule cycle count drifted")
    _require(
        global_result["a8_rpt_band_cycle_count"] == 12667,
        "schedule A8 RPT count drifted",
    )
    _require(
        global_result["dominant_a8_rpt_residue"] == 1,
        "schedule dominant residue drifted",
    )
    _require(
        global_result["a8_rpt_step15_terminal_capacity_overlap_count"] == 9903,
        "schedule Step 15 overlap drifted",
    )
    _require(gate["passed"] is False, "frozen schedule gate unexpectedly passed")
    _require(
        gate["interpretation"] == "insufficient_structure_for_A9_RPT_endpoint",
        "schedule interpretation drifted",
    )
    protocol14 = next(
        row for row in audit["protocols"] if str(row["scope_id"]) == "14"
    )
    _require(
        protocol14["a8_rpt_band_cycle_count"] == 3458,
        "protocol 14 RPT-band count drifted",
    )
    _require(
        protocol14["dominant_a8_rpt_residue_share"] == 694 / 3458,
        "protocol 14 dominance drifted",
    )
    for row in status["source_rows"]:
        if row["source_family_id"] == "SDU_MULTI_STAGE_NMC":
            row.update(
                {
                    "frozen_role": "development_measurement_diagnostic",
                    "analysis_eligibility": (
                        "withheld_after_frozen_primary_schedule_gate_failed"
                    ),
                    "measurement_comparability_status": (
                        "not_established_A8_construct_and_primary_schedule_gate_failed"
                    ),
                    "schedule_audit_artifact": audit_path.relative_to(root).as_posix(),
                    "schedule_audit_status": (
                        "common_modulo1_structure_but_frozen_all_protocol_gate_failed"
                    ),
                    "A9_endpoint_created": False,
                    "eligibility_decision_timing": (
                        "post_A8_post_construct_post_schedule_result"
                    ),
                    "A5_interval_gate_contribution": 0,
                    "counts_toward_A5_interval_gate": False,
                    "confirmatory_evidence": False,
                }
            )
            break
    status["schema_version"] = "lifetwin.current_source_gate_status.v2.1.a8.r2"
    status["SDU_primary_schedule_interpretation"] = {
        "timing": "post_A8_post_construct_aggregate_structure_audit",
        "A8_result_preserved": True,
        "A9_endpoint_created": False,
        "physical_member_count": 86,
        "protocol_count": 16,
        "protocols_count_as_source_families": 1,
        "eligible_cycles": 49181,
        "A8_RPT_band_cycles": 12667,
        "common_dominant_modulo_5_residue": 1,
        "global_dominant_residue_share": global_result[
            "dominant_a8_rpt_residue_share"
        ],
        "step15_terminal_capacity_cycles": 9905,
        "A8_RPT_step15_overlap_cycles": 9903,
        "global_step15_binding_rate": global_result[
            "a8_rpt_step15_terminal_capacity_binding_rate"
        ],
        "protocol14_RPT_band_cycles": 3458,
        "protocol14_dominant_share": protocol14["dominant_a8_rpt_residue_share"],
        "frozen_structure_gate_passed": False,
        "frozen_interpretation": "insufficient_structure_for_A9_RPT_endpoint",
        "source_family_count_increment_for_analysis": 0,
        "model_performance_evidence": False,
    }
    status["counts"]["interval_support_qualified_development_families"] = 4
    status["counts"]["interval_analysis_eligible_comparable_development_families"] = 3
    status["counts"]["interval_recertified_development_families"] = 3
    status["formal_training_authorized"] = False
    status["formal_holdout_prediction_commitment_authorized"] = False
    status["formal_holdout_scoring_authorized"] = False
    status["decision"] = (
        "A8_R2_support_count_4_comparable_count_3_holdout_0_SDU_schedule_gate_failed_"
        "training_prediction_and_scoring_no_go"
    )
    return status


def render_a8_r2_source_gate_markdown(status: dict[str, Any]) -> str:
    counts = status["counts"]
    lines = [
        "# LifeTwin 当前来源门（V2.1/A8 R2）",
        "",
        "> 这是唯一当前来源门；A8 R1 及更早文件均为 historical / superseded。",
        "",
        f"- 通过 25/25 支持数量的 development：{counts['interval_support_qualified_development_families']}。",
        f"- 暂时具备分析可比性的 development：{counts['interval_analysis_eligible_comparable_development_families']} / 4。",
        f"- process-sealed internal holdout：{counts['interval_recertified_process_sealed_internal_holdout_families']} / 2。",
        "- 训练、预测承诺和评分：`No-Go`。",
        "- SDU A8 的 66/66/0 routine-capacity 支持结果原样保留；它不等于可比 SOH/L80。",
        "- post-close schedule audit 覆盖 86 个电芯、16 个 protocol 和 49,181 个循环。共同主余数为 modulo 1，但冻结的全-protocol 90% 门失败。",
        "- 失败机制：protocol 14 的 3,458 个循环全落入 A8 RPT 电流带，五个余数近乎均分；其主余数与 Step 15 绑定率均约 0.201。",
        "- 本轮未创建 A9；SDU 仍只作 measurement-diagnostic family，分析贡献为 0。",
        "",
        "| source family | role | interval/construct status | analysis contribution |",
        "|---|---|---|---:|",
    ]
    for row in status["source_rows"]:
        lines.append(
            f"| {row['source_family_id']} | {row['frozen_role']} | "
            f"{row['interval_scientific_gate_status']} | "
            f"{row['A5_interval_gate_contribution']} |"
        )
    lines.extend(
        [
            "",
            "支持计数、结构审计、测试或哈希均不是模型性能。当前仍缺 1 个可比开发来源、2 个过程封存内部留出及任何 A8/A9 模型结果。",
            "",
        ]
    )
    return "\n".join(lines)


def validate_a8_r2_source_gate_files(project_root: str | Path) -> dict[str, Any]:
    root = Path(project_root).resolve()
    output = root / "research" / "early_cycle_shift" / "q1_v2_outputs"
    status_path = output / STATUS_JSON
    markdown_path = output / STATUS_MD
    pointer_path = output / POINTER
    for path in (status_path, markdown_path, pointer_path):
        _require(path.is_file(), f"A8 R2 source-gate file missing: {path.name}")
    status = _json(status_path)
    rebuilt = build_a8_r2_source_gate_status(root)
    for key in (
        "effective_protocol_sha256",
        "estimand",
        "counts",
        "formal_training_authorized",
        "SDU_primary_schedule_interpretation",
        "decision",
    ):
        _require(status[key] == rebuilt[key], f"A8 R2 source gate drift: {key}")
    pointer = _json(pointer_path)
    is_current = (
        pointer["current_status_json"] == STATUS_JSON
        and pointer["current_status_markdown"] == STATUS_MD
    )
    if is_current:
        _require(
            pointer["sha256"][STATUS_JSON] == _sha256(status_path),
            "A8 R2 JSON hash drift",
        )
        _require(
            pointer["sha256"][STATUS_MD] == _sha256(markdown_path),
            "A8 R2 MD hash drift",
        )
        evidence_role = "current"
    else:
        supersedes = set(pointer.get("supersedes", []))
        _require(
            {STATUS_JSON, STATUS_MD}.issubset(supersedes),
            "A8 R2 files are neither current nor explicitly superseded",
        )
        evidence_role = "historical_superseded"
    authoritative = (
        root / "research" / "early_cycle_shift" / "CURRENT_STATUS.md"
    ).read_text(encoding="utf-8")
    if evidence_role == "current":
        _require(STATUS_JSON in authoritative, "CURRENT_STATUS does not name A8 R2 gate")
    return {
        "computation_status": "completed",
        "scientific_gate_status": "comparability_and_holdout_requirements_unmet",
        "counts": status["counts"],
        "evidence_role": evidence_role,
        "training_authorized": False,
    }


def a8_r1_superseded_names() -> list[str]:
    return [A8_R1_STATUS_JSON, A8_R1_STATUS_MD]
