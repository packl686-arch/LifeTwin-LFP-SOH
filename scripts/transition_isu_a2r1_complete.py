"""Publish ISU A2R1 terminal state and open outcome-free D:/LFPData inventory."""

from __future__ import annotations

from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path


ROOT = Path("research/early_cycle_shift")
OUT = ROOT / "q1_v2_outputs"
RUN = OUT / "isu35r1a2r1"
RUN_ID = "ISU_P100_DELAYED_ENTRY_RECERTIFICATION_V2_1_A35R1_A2R1"
NEXT_SOURCE = "D_LFPDATA_SOURCE_INVENTORY"
NEXT_RUN = "D_LFPDATA_SOURCE_INVENTORY_V0_20260826"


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
    aggregate = json.loads((RUN / "aggregate_recertification.json").read_text(encoding="utf-8"))
    complete = json.loads((RUN / "COMPLETE.json").read_text(encoding="utf-8"))
    if complete.get("event") != "COMPLETE" or aggregate.get("run_id") != RUN_ID:
        raise RuntimeError("ISU A2R1 terminal output is missing or mismatched")
    primary = aggregate["primary_support_gate"]
    if (primary["observed_at_risk"], primary["observed_interval_events"], aggregate["variant_flows"]["primary_80"]["right_censored"]) != (189, 174, 15):
        raise RuntimeError("unexpected ISU A2R1 primary flow")
    now = datetime.now(timezone.utc).astimezone().isoformat()
    state = current("CURRENT_RESEARCH_STATE_POINTER.json", "current_state_json")
    evidence = {
        "run_id": RUN_ID,
        "aggregate_path": "research/early_cycle_shift/q1_v2_outputs/isu35r1a2r1/aggregate_recertification.json",
        "aggregate_sha256": sha(RUN / "aggregate_recertification.json"),
        "complete_path": "research/early_cycle_shift/q1_v2_outputs/isu35r1a2r1/COMPLETE.json",
        "complete_sha256": sha(RUN / "COMPLETE.json"),
        "primary_at_risk": 189,
        "primary_interval_events": 174,
        "primary_right_censored": 15,
        "scientific_support_gate_status": primary["scientific_support_gate_status"],
        "analysis_eligible_comparable_family_increment": 0,
        "corrected_model_ready_family_increment": 0,
        "measurement_comparability_status": "blocked_pending_schedule_and_construct_sensitivity",
        "planned_schedule_provenance": aggregate["inspection_process_diagnostics"]["planned_schedule_provenance"],
        "common_schedule_sensitivity_executed": False,
        "model_performance_evidence": False,
    }
    state.update({"schema_version": "lifetwin.current_research_state.v2.1.a35r1.isu_a2r1_completed_source_inventory_pending", "state": "A35R1_isu_a2r1_completed_source_inventory_pending", "status_time": now, "in_flight_execution": None, "latest_completed_execution": RUN_ID, "latest_terminal_attempt": RUN_ID, "next_fixed_source": NEXT_SOURCE, "next_fixed_run_id": NEXT_RUN, "remaining_fixed_source_order": [NEXT_SOURCE], "support_qualified_development_families": 6, "ISU_A35R1_A2R1_terminal_evidence": evidence, "scientific_evidence_increased_by_state_transition_mechanics": False})
    execution = current("EXECUTION_STATUS_CURRENT_POINTER.json", "current_status_json")
    execution.update({"schema_version": "lifetwin.execution_status.v2.1.a35r1.isu_a2r1_completed_source_inventory_pending", "execution_status": "isu_a2r1_completed_source_inventory_pending", "status_time": now, "in_flight_execution": None, "latest_completed_execution": RUN_ID, "latest_terminal_attempt": RUN_ID, "next_fixed_source": NEXT_SOURCE, "next_fixed_run_id": NEXT_RUN, "remaining_fixed_source_order": [NEXT_SOURCE], "support_qualified_development_families": 6, "ISU_A35R1_A2R1_terminal_evidence": evidence})
    endpoint = current("ENDPOINT_RECERTIFICATION_CURRENT_POINTER.json", "current_status_json")
    endpoint.update({"schema_version": "lifetwin.endpoint_recertification_status.v2.1.a35r1.isu_a2r1_completed_source_inventory_pending", "status_time": now, "endpoint_status": "A35R1_three_source_support_complete_source_inventory_pending", "support_qualified_development_families": 6, "source_status": {**endpoint["source_status"], "UCONN_ISU_ILCC_AGING": {"computation_status": "completed", "scientific_support_gate_status": primary["scientific_support_gate_status"], "primary_at_risk": 189, "primary_interval_events": 174, "primary_right_censored": 15, "analysis_eligible_comparable_family_increment": 0, "corrected_model_ready_family_increment": 0, "measurement_comparability_status": "blocked_pending_schedule_and_construct_sensitivity", "planned_schedule_provenance": aggregate["inspection_process_diagnostics"]["planned_schedule_provenance"], "common_schedule_sensitivity_executed": False}}, "scientific_evidence_increased_by_pointer_update": False})
    source = current("SOURCE_GATE_CURRENT_POINTER.json", "current_status_json")
    source.update({"schema_version": "lifetwin.current_source_gate_status.v2.1.a35r1.isu_a2r1_completed_source_inventory_pending", "status_time": now, "counts": {**source.get("counts", {}), "support_qualified_development_families": 6}, "ISU_A35R1_A2R1_terminal_evidence": evidence, "ISU_A35R1_A2R1_pending": False, "D_LFPDATA_SOURCE_INVENTORY_pending": True, "decision": "three_source_support_gates_closed_but_measurement_comparability_and_inspection_process_unestablished; comparable_0_model_ready_0_training_no_go", "scientific_evidence_increased_by_pointer_update": False})
    protocol_path = ROOT / "q1_protocol_v2/PROTOCOL_CURRENT_POINTER.json"
    protocol = json.loads(protocol_path.read_text(encoding="utf-8"))
    protocol.update({"current_state_status": "isu_a2r1_completed_source_inventory_pending", "current_state_transition_id": "A35R1_ISU_A2R1_COMPLETE_SOURCE_INVENTORY_PENDING_20260826", "execution_status": "isu_a2r1_completed_source_inventory_pending", "in_flight_execution": None, "latest_completed_execution": RUN_ID, "latest_terminal_attempt": RUN_ID, "next_fixed_source": NEXT_SOURCE, "next_fixed_run_id": NEXT_RUN, "scientific_evidence_increased_by_pointer_update": False})
    entries = [("CURRENT_RESEARCH_STATE_V2_1_A35R1_ISU_A2R1_COMPLETE_SOURCE_INVENTORY_PENDING_20260826.json", state, "# A35R1 current state | three-source support complete\n\n- MATR, Michigan and ISU support computations are complete.\n- All three remain measurement/schedule-comparability blocked; corrected model-ready count is 0.\n- The next action is an outcome-free inventory of D:/LFPData, not a model run.\n"), ("CURRENT_EXECUTION_STATUS_V2_1_A35R1_ISU_A2R1_COMPLETE_SOURCE_INVENTORY_PENDING_20260826.json", execution, "# A35R1 execution status | ISU A2R1 complete\n\n- ISU A2R1 completed as a support-only computation.\n- No V2 model, LODO, holdout score or strong baseline exists.\n"), ("CURRENT_ENDPOINT_RECERTIFICATION_STATUS_V2_1_A35R1_ISU_A2R1_COMPLETE_SOURCE_INVENTORY_PENDING_20260826.json", endpoint, "# A35R1 endpoint status | three-source support complete\n\n- ISU primary flow: 189 at risk / 174 interval events / 15 right-censored.\n- Support is not measurement comparability or model evidence.\n"), ("CURRENT_SOURCE_GATE_STATUS_V2_1_A35R1_ISU_A2R1_COMPLETE_SOURCE_INVENTORY_PENDING_20260826.json", source, "# A35R1 source gate | three-source support complete\n\n- Support-qualified families: 6; comparable/model-ready increments: 0; holdout: 0.\n- D:/LFPData inventory is pending and outcome-free.\n")]
    for name, value, md in entries:
        atomic(OUT / name, jb(value)); atomic(OUT / (name[:-5] + ".md"), md.encode("utf-8"))
    for pointer_name, field, md_field, name in [("CURRENT_RESEARCH_STATE_POINTER.json", "current_state_json", "current_state_markdown", entries[0][0]), ("EXECUTION_STATUS_CURRENT_POINTER.json", "current_status_json", "current_status_markdown", entries[1][0]), ("ENDPOINT_RECERTIFICATION_CURRENT_POINTER.json", "current_status_json", "current_status_markdown", entries[2][0]), ("SOURCE_GATE_CURRENT_POINTER.json", "current_status_json", "current_status_markdown", entries[3][0])]:
        path = OUT / pointer_name; p = json.loads(path.read_text(encoding="utf-8")); md = name[:-5] + ".md"
        p[field] = name; p[md_field] = md; p["execution_status"] = "isu_a2r1_completed_source_inventory_pending"; p["in_flight_execution"] = None; p["sha256"] = {name: sha(OUT / name), md: sha(OUT / md)}; p["scientific_evidence_increased_by_pointer_update"] = False
        atomic(path, jb(p))
    atomic(protocol_path, jb(protocol))
    atomic(ROOT / "CURRENT_STATUS.md", (f"# LifeTwin A35R1 当前状态｜三来源支持计算完成、D:/LFPData 待盘点\n\n状态时间：`{now}`\n\n- MATR A2：nominal 1.1 Ah，134 at-risk、83 interval events、51 right-censored；支持门通过，比较/模型增量 0。\n- Michigan：40 at-risk、40 interval events、0 right-censored；支持门通过，比较/模型增量 0。\n- ISU A2R1：189 at-risk、174 interval events、15 right-censored；支持门通过，比较/模型增量 0。\n- 三个来源的 planned schedule/CAR/共同日程敏感性尚未完成，不能把支持计数写成测量可比或预测性能。\n- 当前支持合格来源 6 个，历史可比来源 3 个，校正后模型就绪来源 0 个，区间内部留出 0 个。\n- 下一步是对 D:/LFPData 做只读、无结局的来源库存与血缘盘点；不会把新增文件直接混入已冻结运行。\n- 训练、预测承诺、留出数值访问和评分仍为 No-Go；Tongji 仍为 process-sealed internal holdout with aggregate qualification exposure；JCR Q1 仍未达到。\n\nq1_v2_current_effective_protocol = a35r1_\nq1_v2_latest_completed_execution = isu_a2r1_support_completed_\nq1_v2_latest_terminal_attempt = isu_a2r1_support_completed_\nq1_v2_in_flight_execution = none_\n").encode("utf-8"))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
