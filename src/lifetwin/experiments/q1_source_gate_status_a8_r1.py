"""Canonical A8 R1 gate separating support count from comparability."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

from lifetwin.experiments.q1_source_gate_status_a5 import A5SourceGateStatusError
from lifetwin.experiments.q1_source_gate_status_a8 import build_a8_source_gate_status


STATUS_JSON = "CURRENT_SOURCE_GATE_STATUS_V2_1_A8_R1_20260824.json"
STATUS_MD = "CURRENT_SOURCE_GATE_STATUS_V2_1_A8_R1_20260824.md"
POINTER = "SOURCE_GATE_CURRENT_POINTER.json"
SDU_CONSTRUCT_AUDIT_SHA256 = (
    "c968ace0771d1cbcbb02270eefce1382a01fe45a6ea576f173fe0f30ef3bd284"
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


def build_a8_r1_source_gate_status(project_root: str | Path) -> dict[str, Any]:
    root = Path(project_root).resolve()
    status = build_a8_source_gate_status(root)
    audit_path = (
        root
        / "research"
        / "early_cycle_shift"
        / "q1_v2_outputs"
        / "sdu_a8_postclose_measurement_construct_audit_20260824"
        / "measurement_construct_audit.json"
    )
    _require(
        _sha256(audit_path) == SDU_CONSTRUCT_AUDIT_SHA256,
        "SDU construct-audit hash drifted",
    )
    audit = _json(audit_path)
    _require(audit["physical_member_count"] == 86, "SDU audit member count drifted")
    _require(audit["protocol_count"] == 16, "SDU audit protocol count drifted")
    protocols = audit["protocols"]
    eligible = sum(int(item["eligible_capacity_cycle_count"]) for item in protocols)
    routine = sum(int(item["a8_routine_cycle_count"]) for item in protocols)
    rpt = sum(int(item["a8_rpt_cycle_count"]) for item in protocols)
    linked_routine = sum(
        int(item["capacity_step_routine_cycle_count"]) for item in protocols
    )
    linked_rpt = sum(int(item["capacity_step_rpt_cycle_count"]) for item in protocols)
    unresolved = sum(
        int(item["capacity_step_unresolved_cycle_count"]) for item in protocols
    )
    mixed = sum(int(item["mixed_negative_current_cycle_count"]) for item in protocols)
    cross: dict[str, int] = {}
    for item in protocols:
        for key, value in item["classification_cross_counts"].items():
            cross[key] = cross.get(key, 0) + int(value)
    _require(
        (eligible, routine, rpt, linked_routine, linked_rpt, unresolved, mixed)
        == (49181, 36514, 12667, 13560, 1, 35620, 9918),
        "SDU construct totals drifted",
    )
    _require(
        cross.get("rpt_to_rpt") == 1 and cross.get("rpt_to_routine") == 9894,
        "SDU construct cross-tab drifted",
    )
    for row in status["source_rows"]:
        if row["source_family_id"] == "SDU_MULTI_STAGE_NMC":
            row.update(
                {
                    "frozen_role": "development_measurement_diagnostic",
                    "interval_scientific_gate_status": (
                        "operational_routine_capacity_support_passed_but_"
                        "cross_source_measurement_comparability_not_established"
                    ),
                    "counts_toward_A5_interval_gate": False,
                    "A5_interval_gate_contribution": 0,
                    "A8_operational_support_count_contribution": 1,
                    "measurement_comparability_status": (
                        "not_established_post_result_construct_audit"
                    ),
                    "analysis_eligibility": "withheld_pending_forward_RPT_or_protocol_conditioned_contract",
                    "construct_audit_artifact": audit_path.relative_to(root).as_posix(),
                    "eligibility_decision_timing": "post_A8_support_result",
                    "confirmatory_evidence": False,
                }
            )
            break
    status["counts"]["interval_support_qualified_development_families"] = 4
    status["counts"]["interval_analysis_eligible_comparable_development_families"] = 3
    status["counts"]["interval_recertified_development_families"] = 3
    status["schema_version"] = "lifetwin.current_source_gate_status.v2.1.a8.r1"
    status["SDU_A8_construct_interpretation"] = {
        "timing": "post_A8_support_result_descriptive_audit",
        "A8_result_preserved": True,
        "operational_support_status": "passed_66_at_risk_66_events",
        "measurement_comparability_status": "not_established",
        "eligible_cycles": eligible,
        "A8_mean_current_routine_cycles": routine,
        "A8_mean_current_RPT_cycles": rpt,
        "capacity_step_routine_cycles": linked_routine,
        "capacity_step_RPT_cycles": linked_rpt,
        "capacity_step_unresolved_cycles": unresolved,
        "capacity_step_unresolved_fraction": unresolved / eligible,
        "mixed_negative_current_cycles": mixed,
        "mixed_negative_current_fraction": mixed / eligible,
        "A8_RPT_to_capacity_step_RPT": cross["rpt_to_rpt"],
        "A8_RPT_to_capacity_step_routine": cross["rpt_to_routine"],
        "protocol_count": 16,
        "protocols_count_as_source_families": 1,
        "source_family_count_increment_for_analysis": 0,
        "model_performance_evidence": False,
    }
    status["formal_training_authorized"] = False
    status["formal_holdout_prediction_commitment_authorized"] = False
    status["formal_holdout_scoring_authorized"] = False
    status["decision"] = (
        "A8_R1_support_count_4_but_comparable_analysis_count_3_and_holdout_0_"
        "training_prediction_and_scoring_no_go"
    )
    return status


def render_a8_r1_source_gate_markdown(status: dict[str, Any]) -> str:
    counts = status["counts"]
    lines = [
        "# LifeTwin 当前来源门（V2.1/A8 R1）",
        "",
        "> 这是唯一当前来源门；A8 支持快照及更早文件均为 historical / superseded。",
        "",
        f"- 通过 25/25 支持数量的 development：{counts['interval_support_qualified_development_families']}。",
        f"- 暂时具备分析可比性的 development：{counts['interval_analysis_eligible_comparable_development_families']} / 4。",
        f"- process-sealed internal holdout：{counts['interval_recertified_process_sealed_internal_holdout_families']} / 2。",
        "- 训练、预测承诺和评分：`No-Go`。",
        "- SDU A8 原 66/66/0 支持结果保留，但只对应 routine/operational-capacity crossing。",
        "- 构念审计：49,181 个循环中容量关联 Step 仅 1 个保留 RPT 分类，35,620 个无法绑定；跨来源测量可比性未建立。",
        "- 16 个 SDU protocol 始终只算一个 family；审计是 post-result 描述，不是预注册门。",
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
            "支持计数、构念审计、测试或哈希均不是模型性能。当前仍缺 1 个可比开发来源、2 个过程封存内部留出及任何 A8 模型结果。",
            "",
        ]
    )
    return "\n".join(lines)


def validate_a8_r1_source_gate_files(project_root: str | Path) -> dict[str, Any]:
    root = Path(project_root).resolve()
    output = root / "research" / "early_cycle_shift" / "q1_v2_outputs"
    status_path = output / STATUS_JSON
    markdown_path = output / STATUS_MD
    pointer_path = output / POINTER
    for path in (status_path, markdown_path, pointer_path):
        _require(path.is_file(), f"A8 R1 source-gate file missing: {path.name}")
    status = _json(status_path)
    rebuilt = build_a8_r1_source_gate_status(root)
    for key in (
        "effective_protocol_sha256",
        "estimand",
        "counts",
        "formal_training_authorized",
        "SDU_A8_construct_interpretation",
        "decision",
    ):
        _require(status[key] == rebuilt[key], f"A8 R1 source gate drift: {key}")
    pointer = _json(pointer_path)
    is_current = (
        pointer["current_status_json"] == STATUS_JSON
        and pointer["current_status_markdown"] == STATUS_MD
    )
    if is_current:
        _require(
            pointer["sha256"][STATUS_JSON] == _sha256(status_path),
            "A8 R1 JSON hash drift",
        )
        _require(
            pointer["sha256"][STATUS_MD] == _sha256(markdown_path),
            "A8 R1 MD hash drift",
        )
        evidence_role = "current"
    else:
        supersedes = set(pointer.get("supersedes", []))
        _require(
            {STATUS_JSON, STATUS_MD}.issubset(supersedes),
            "A8 R1 files are neither current nor explicitly superseded",
        )
        evidence_role = "historical_superseded"
    if evidence_role == "current":
        authoritative = (
            root / "research" / "early_cycle_shift" / "CURRENT_STATUS.md"
        ).read_text(encoding="utf-8")
        _require(
            pointer["current_status_json"] in authoritative,
            "CURRENT_STATUS does not name the pointer-selected current gate",
        )
    return {
        "computation_status": "completed",
        "scientific_gate_status": "comparability_and_holdout_requirements_unmet",
        "counts": status["counts"],
        "evidence_role": evidence_role,
        "training_authorized": False,
    }
