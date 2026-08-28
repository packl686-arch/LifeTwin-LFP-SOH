"""Publish the MATR nominal-reference A2 terminal state and open a rebuilt ISU A2 candidate.

The A2 result is support-only: it does not increase comparable/model-ready counts.
The earlier A1 reference inconsistency and ISU A1 execution failure remain immutable.
"""

from __future__ import annotations

from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path


ROOT = Path("research/early_cycle_shift")
OUT = ROOT / "q1_v2_outputs"
RUN = OUT / "matr35r1a2"
RUN_ID = "MATR_P100_DELAYED_ENTRY_RECERTIFICATION_V2_1_A35R1_A2"
NEXT_ISU_RUN_ID = "ISU_P100_DELAYED_ENTRY_RECERTIFICATION_V2_1_A35R1_A2R1"


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def jb(value: object) -> bytes:
    return (json.dumps(value, ensure_ascii=False, indent=2, sort_keys=True) + "\n").encode("utf-8")


def atomic(path: Path, data: bytes) -> None:
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_bytes(data)
    os.replace(tmp, path)


def current(pointer: str, field: str) -> dict:
    p = json.loads((OUT / pointer).read_text(encoding="utf-8"))
    return json.loads((OUT / p[field]).read_text(encoding="utf-8"))


def main() -> int:
    complete = json.loads((RUN / "COMPLETE.json").read_text(encoding="utf-8"))
    aggregate = json.loads((RUN / "aggregate_recertification.json").read_text(encoding="utf-8"))
    if complete.get("event") != "COMPLETE" or aggregate.get("run_id") != RUN_ID:
        raise RuntimeError("MATR A2 terminal output is missing or mismatched")
    if aggregate.get("reference_rule") != "frozen_nominal_1p1_Ah" or aggregate.get("reference_capacity_Ah") != 1.1:
        raise RuntimeError("MATR A2 reference rule is not the frozen nominal rule")
    primary = aggregate["primary_support_gate"]
    if (primary["observed_at_risk"], primary["observed_interval_events"], aggregate["variant_flows"]["primary_80"]["right_censored"]) != (134, 83, 51):
        raise RuntimeError("unexpected MATR A2 primary flow")
    now = datetime.now(timezone.utc).astimezone().isoformat()
    state = current("CURRENT_RESEARCH_STATE_POINTER.json", "current_state_json")
    state.update({
        "schema_version": "lifetwin.current_research_state.v2.1.a35r1.matr_a2_completed_isu_a2r1_pending",
        "state": "A35R1_matr_a2_completed_isu_a2r1_pending",
        "status_time": now,
        "in_flight_execution": None,
        "latest_completed_execution": RUN_ID,
        "latest_terminal_attempt": RUN_ID,
        "next_fixed_source": "UCONN_ISU_ILCC_AGING",
        "next_fixed_run_id": NEXT_ISU_RUN_ID,
        "remaining_fixed_source_order": ["UCONN_ISU_ILCC_AGING"],
        "support_qualified_development_families": 5,
        "MATR_A35R1_A2_terminal_evidence": {
            "run_id": RUN_ID,
            "aggregate_path": "research/early_cycle_shift/q1_v2_outputs/matr35r1a2/aggregate_recertification.json",
            "aggregate_sha256": sha(RUN / "aggregate_recertification.json"),
            "complete_path": "research/early_cycle_shift/q1_v2_outputs/matr35r1a2/COMPLETE.json",
            "complete_sha256": sha(RUN / "COMPLETE.json"),
            "reference_rule": "frozen_nominal_1p1_Ah",
            "primary_at_risk": 134,
            "primary_interval_events": 83,
            "primary_right_censored": 51,
            "scientific_support_gate_status": primary["scientific_support_gate_status"],
            "analysis_eligible_comparable_family_increment": 0,
            "corrected_model_ready_family_increment": 0,
            "measurement_comparability_status": "blocked_pending_schedule_and_construct_sensitivity",
            "planned_schedule_provenance": aggregate["inspection_process_diagnostics"]["planned_schedule_provenance"],
            "common_schedule_sensitivity_executed": False,
            "model_performance_evidence": False,
        },
        "scientific_evidence_increased_by_state_transition_mechanics": False,
    })
    execution = current("EXECUTION_STATUS_CURRENT_POINTER.json", "current_status_json")
    execution.update({
        "schema_version": "lifetwin.execution_status.v2.1.a35r1.matr_a2_completed_isu_a2r1_pending",
        "execution_status": "matr_a2_completed_isu_a2r1_pending",
        "status_time": now,
        "in_flight_execution": None,
        "latest_completed_execution": RUN_ID,
        "latest_terminal_attempt": RUN_ID,
        "next_fixed_source": "UCONN_ISU_ILCC_AGING",
        "next_fixed_run_id": NEXT_ISU_RUN_ID,
        "remaining_fixed_source_order": ["UCONN_ISU_ILCC_AGING"],
        "support_qualified_development_families": 5,
        "MATR_A35R1_A2_terminal_evidence": state["MATR_A35R1_A2_terminal_evidence"],
        "same_run_id_retry_resume_or_overwrite": False,
    })
    endpoint = current("ENDPOINT_RECERTIFICATION_CURRENT_POINTER.json", "current_status_json")
    endpoint.update({
        "schema_version": "lifetwin.endpoint_recertification_status.v2.1.a35r1.matr_a2_completed_isu_a2r1_pending",
        "status_time": now,
        "endpoint_status": "A35R1_matr_a2_completed_ISU_A2R1_pending",
        "source_status": {
            "MICHIGAN_BATTERY_LAB_NMC": {
                "computation_status": "completed", "scientific_support_gate_status": "passed_support_gate",
                "primary_at_risk": 40, "primary_interval_events": 40, "primary_right_censored": 0,
                "analysis_eligible_comparable_family_increment": 0, "corrected_model_ready_family_increment": 0,
                "measurement_comparability_status": "blocked_pending_schedule_and_construct_sensitivity",
                "common_schedule_sensitivity_executed": False,
            },
            "MATR_A123_FASTCHARGE": {
                "computation_status": "completed", "scientific_support_gate_status": primary["scientific_support_gate_status"],
                "primary_at_risk": 134, "primary_interval_events": 83, "primary_right_censored": 51,
                "reference_capacity_Ah": 1.1, "reference_rule": "frozen_nominal_1p1_Ah",
                "analysis_eligible_comparable_family_increment": 0, "corrected_model_ready_family_increment": 0,
                "measurement_comparability_status": "blocked_pending_schedule_and_construct_sensitivity",
                "planned_schedule_provenance": aggregate["inspection_process_diagnostics"]["planned_schedule_provenance"],
                "common_schedule_sensitivity_executed": False,
            },
            "UCONN_ISU_ILCC_AGING": {
                "computation_status": "A1_failed_A2R1_rebuild_pending",
                "scientific_support_gate_status": "not_evaluated",
                "analysis_eligible_comparable_family_increment": 0,
                "corrected_model_ready_family_increment": 0,
                "measurement_comparability_status": "not_evaluated",
            },
        },
        "support_qualified_development_families": 5,
        "historical_interval_analysis_eligible_comparable_development_families": 3,
        "corrected_endpoint_model_ready_development_families": 0,
        "interval_internal_holdout_families": 0,
        "scientific_evidence_increased_by_pointer_update": False,
    })
    source = current("SOURCE_GATE_CURRENT_POINTER.json", "current_status_json")
    source.update({
        "schema_version": "lifetwin.current_source_gate_status.v2.1.a35r1.matr_a2_completed_isu_a2r1_pending",
        "status_time": now,
        "counts": {**source.get("counts", {}), "support_qualified_development_families": 5},
        "MATR_A35R1_A2_terminal_evidence": state["MATR_A35R1_A2_terminal_evidence"],
        "MATR_A35R1_A2_pending": False,
        "ISU_A35R1_A2R1_pending": True,
        "decision": "MATR_A2_support_gate_passed_but_measurement_comparability_and_inspection_process_unestablished; comparable_0_model_ready_0_training_no_go",
        "scientific_evidence_increased_by_pointer_update": False,
    })
    protocol_path = ROOT / "q1_protocol_v2/PROTOCOL_CURRENT_POINTER.json"
    protocol = json.loads(protocol_path.read_text(encoding="utf-8"))
    protocol.update({
        "current_state_status": "matr_a2_completed_isu_a2r1_pending",
        "current_state_transition_id": "A35R1_MATR_A2_COMPLETE_ISU_A2R1_PENDING_20260826",
        "execution_status": "matr_a2_completed_isu_a2r1_pending",
        "in_flight_execution": None,
        "latest_completed_execution": RUN_ID,
        "latest_terminal_attempt": RUN_ID,
        "next_fixed_source": "UCONN_ISU_ILCC_AGING",
        "next_fixed_run_id": NEXT_ISU_RUN_ID,
        "scientific_evidence_increased_by_pointer_update": False,
    })
    entries = [
        ("CURRENT_RESEARCH_STATE_V2_1_A35R1_MATR_A2_COMPLETE_ISU_A2R1_PENDING_20260826.json", state, "# A35R1 current state | MATR A2 complete, ISU A2R1 pending\n\n- MATR A2 nominal-reference recertification is complete.\n- It passed the support count gate only; comparable/model-ready increments remain 0.\n- ISU A1 execution failure is immutable; ISU A2R1 is a rebuilt candidate and has not started.\n"),
        ("CURRENT_EXECUTION_STATUS_V2_1_A35R1_MATR_A2_COMPLETE_ISU_A2R1_PENDING_20260826.json", execution, "# A35R1 execution status | MATR A2 complete, ISU A2R1 pending\n\n- MATR A2 computation completed with a nominal reference rule.\n- No training, prediction commitment, or holdout scoring was performed.\n"),
        ("CURRENT_ENDPOINT_RECERTIFICATION_STATUS_V2_1_A35R1_MATR_A2_COMPLETE_ISU_A2R1_PENDING_20260826.json", endpoint, "# A35R1 endpoint status | MATR A2 complete, ISU A2R1 pending\n\n- MATR primary flow: 134 at risk / 83 interval events / 51 right-censored.\n- This is endpoint support evidence, not model evidence.\n"),
        ("CURRENT_SOURCE_GATE_STATUS_V2_1_A35R1_MATR_A2_COMPLETE_ISU_A2R1_PENDING_20260826.json", source, "# A35R1 source gate | MATR A2 complete, ISU A2R1 pending\n\n- Support-qualified families: 5; comparable/model-ready increments: 0; holdout: 0.\n"),
    ]
    for name, value, md in entries:
        atomic(OUT / name, jb(value)); atomic(OUT / (name[:-5] + ".md"), md.encode("utf-8"))
    specs = [
        ("CURRENT_RESEARCH_STATE_POINTER.json", "current_state_json", "current_state_markdown", entries[0][0]),
        ("EXECUTION_STATUS_CURRENT_POINTER.json", "current_status_json", "current_status_markdown", entries[1][0]),
        ("ENDPOINT_RECERTIFICATION_CURRENT_POINTER.json", "current_status_json", "current_status_markdown", entries[2][0]),
        ("SOURCE_GATE_CURRENT_POINTER.json", "current_status_json", "current_status_markdown", entries[3][0]),
    ]
    for pointer_file, json_field, md_field, name in specs:
        path = OUT / pointer_file; p = json.loads(path.read_text(encoding="utf-8")); md_name = name[:-5] + ".md"
        p[json_field] = name; p[md_field] = md_name; p["execution_status"] = "matr_a2_completed_isu_a2r1_pending"; p["in_flight_execution"] = None; p["sha256"] = {name: sha(OUT / name), md_name: sha(OUT / md_name)}; p["scientific_evidence_increased_by_pointer_update"] = False
        atomic(path, jb(p))
    atomic(protocol_path, jb(protocol))
    atomic(ROOT / "CURRENT_STATUS.md", (f"# LifeTwin A35R1 当前状态｜MATR A2 完成、ISU A2R1 待执行\n\n状态时间：`{now}`\n\n- MATR A2 已完成 nominal 1.1 Ah 前向重认证：135 个 ITT 中 134 个进入风险集、83 个区间事件、51 个右删失。该结果是观察定义端点的支持门结果，不是模型性能或确认性证据。\n- A2 修复了 A1 的 reference rule 内部矛盾；A1 旧结果保留但不用于当前科学主张。\n- MATR 支持数量门通过，但计划巡检来源、CAR/非信息性巡检假设和共同日程敏感性仍未建立；可比增量为 0、模型就绪增量为 0。\n- 当前支持合格来源 5 个，历史可比来源 3 个，校正后模型就绪来源 0 个，区间内部留出 0 个。\n- ISU A1 是执行器失败，不是零事件或科学门失败；ISU A2R1 是修复后的新候选，尚未执行。\n- 训练、预测承诺、留出数值访问和评分仍为 No-Go；Tongji 仍为同任务 process-sealed internal holdout with aggregate qualification exposure，不称外部/盲法验证。\n- JCR Q1 仍未达到。\n\nq1_v2_current_effective_protocol = a35r1_\nq1_v2_latest_completed_execution = matr_a2_nominal_reference_completed_\nq1_v2_latest_terminal_attempt = matr_a2_nominal_reference_completed_\nq1_v2_in_flight_execution = none_\n").encode("utf-8"))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
