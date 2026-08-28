"""Publish A39 coordinate diagnostics without increasing any science count."""

from __future__ import annotations

from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path

ROOT = Path("research/early_cycle_shift")
OUT = ROOT / "q1_v2_outputs"
PROTO = ROOT / "q1_protocol_v2"
AGG = OUT / "farasis39a1/coordinate_audit_aggregate.json"
COMPLETE = OUT / "farasis39a1/COMPLETE.json"
NEXT_RUN = "FARASIS_A40_MEASUREMENT_CONSTRUCT_GATE_V2_1_A1"
STATE_NAME = "CURRENT_RESEARCH_STATE_V2_1_A35R1_FARASIS_A39_COMPLETE_20260826.json"
EXEC_NAME = "CURRENT_EXECUTION_STATUS_V2_1_A35R1_FARASIS_A39_COMPLETE_20260826.json"
ENDPOINT_NAME = "CURRENT_ENDPOINT_RECERTIFICATION_STATUS_V2_1_A35R1_FARASIS_A39_COMPLETE_20260826.json"
SOURCE_NAME = "CURRENT_SOURCE_GATE_STATUS_V2_1_A35R1_FARASIS_A39_COMPLETE_20260826.json"


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def dump(value: object) -> bytes:
    return (json.dumps(value, ensure_ascii=False, indent=2, sort_keys=True) + "\n").encode("utf-8")


def atomic(path: Path, payload: bytes) -> None:
    temporary = path.with_name(path.name + ".tmp")
    temporary.write_bytes(payload)
    os.replace(temporary, path)


def current(pointer_name: str, field: str = "current_status_json") -> dict:
    pointer = json.loads((OUT / pointer_name).read_text(encoding="utf-8"))
    return json.loads((OUT / pointer[field]).read_text(encoding="utf-8"))


def main() -> int:
    if not AGG.is_file() or not COMPLETE.is_file():
        raise RuntimeError("A39 terminal evidence missing")
    aggregate = json.loads(AGG.read_text(encoding="utf-8"))
    if aggregate.get("run_id") != "FARASIS_A39_COORDINATE_AUDIT_V2_1_A1" or aggregate.get("representative_count") != 8 or aggregate.get("endpoint_events_created") is not False or aggregate.get("support_or_model_count_increment") != 0:
        raise RuntimeError("A39 boundary invalid")
    now = datetime.now(timezone.utc).astimezone().isoformat()
    state = current("CURRENT_RESEARCH_STATE_POINTER.json", "current_state_json")
    execution = current("EXECUTION_STATUS_CURRENT_POINTER.json")
    endpoint = current("ENDPOINT_RECERTIFICATION_CURRENT_POINTER.json")
    source = current("SOURCE_GATE_CURRENT_POINTER.json")
    if execution.get("in_flight_execution", {}).get("run_id") != aggregate["run_id"]:
        raise RuntimeError("A39 is not the current in-flight run")
    blocked = sum(1 for value in aggregate.get("cell_type_aggregate", {}).values() if value.get("coordinate_candidate_status") == "blocked_nonmonotonic_or_missing")
    evidence = {
        "run_id": aggregate["run_id"],
        "complete_path": str(COMPLETE).replace("\\", "/"),
        "complete_sha256": sha(COMPLETE),
        "aggregate_path": str(AGG).replace("\\", "/"),
        "aggregate_sha256": sha(AGG),
        "representative_count": 8,
        "blocked_coordinate_representative_count": blocked,
        "raw_order_and_stable_sorted_views_reported": True,
        "individual_rows_persisted": False,
        "endpoint_events_created": False,
        "reference_capacity_or_risk_set_created": False,
        "support_or_model_count_increment": 0,
        "measurement_comparability_status": "not_evaluated_coordinate_diagnostic_only",
        "next_run_id": NEXT_RUN,
    }
    for value in (state, execution, endpoint, source):
        value["status_time"] = now
        value["in_flight_execution"] = None
        value["latest_completed_execution"] = aggregate["run_id"]
        value["latest_terminal_attempt"] = aggregate["run_id"]
        value["next_fixed_source"] = "FARASIS_COMMERCIAL_NMC"
        value["next_fixed_run_id"] = NEXT_RUN
    state.update({"schema_version": "lifetwin.current_research_state.v2.1.a35r1.farasis_a39_complete", "state": "A35R1_farasis_coordinate_audit_complete_measurement_construct_pending", "Farasis_A39_coordinate_audit_evidence": evidence, "scientific_evidence_increased_by_state_transition_mechanics": False})
    execution.update({"schema_version": "lifetwin.execution_status.v2.1.a35r1.farasis_a39_complete", "execution_status": "farasis_coordinate_audit_complete_measurement_construct_pending", "Farasis_A39_coordinate_audit_evidence": evidence, "training_authorized": False, "holdout_numeric_access_authorized": False, "holdout_scoring_authorized": False})
    endpoint.update({"schema_version": "lifetwin.endpoint_recertification_status.v2.1.a35r1.farasis_a39_complete", "endpoint_status": "A35R1_farasis_coordinate_audit_complete_measurement_construct_pending", "Farasis_A39_coordinate_audit_evidence": evidence, "corrected_endpoint_model_ready_development_families": 0, "interval_internal_holdout_families": 0, "training_authorized": False})
    source.update({"schema_version": "lifetwin.current_source_gate_status.v2.1.a35r1.farasis_a39_complete", "Farasis_A39_coordinate_audit_evidence": evidence, "Farasis_coordinate_audit_pending": False, "Farasis_measurement_construct_pending": True, "scientific_evidence_increased_by_pointer_update": False})
    source["counts"] = dict(source["counts"])
    source["counts"].update({"support_qualified_development_families": 4, "unique_support_qualified_source_families": 4, "current_generation_support_qualified_source_families": 3, "analysis_eligible_comparable_development_families": 3, "corrected_endpoint_model_ready_development_families": 0, "interval_internal_holdout_families": 0})
    overlays = list(source.get("active_source_overlays", []))
    overlays.append({"overlay_id": "LIFETWIN_Q1_V2_1_A39_FARASIS_COORDINATE_AUDIT_20260826", "manifest_path": "research/early_cycle_shift/q1_protocol_v2/PROTOCOL_V2_1_A39_FARASIS_COORDINATE_AUDIT_EFFECTIVE_MANIFEST_20260826.json", "manifest_sha256": sha(PROTO / "PROTOCOL_V2_1_A39_FARASIS_COORDINATE_AUDIT_EFFECTIVE_MANIFEST_20260826.json"), "receipt_path": "research/early_cycle_shift/q1_protocol_v2/PROTOCOL_V2_1_A39_FARASIS_COORDINATE_AUDIT_EFFECTIVE_RECEIPT_20260826.json", "receipt_sha256": sha(PROTO / "PROTOCOL_V2_1_A39_FARASIS_COORDINATE_AUDIT_EFFECTIVE_RECEIPT_20260826.json"), "role": "aggregate_coordinate_diagnostic_no_support_increment"})
    source["active_source_overlays"] = overlays
    entries = [
        (STATE_NAME, state, "# A35R1 current state | Farasis A39 complete\n\n- A39 completed an aggregate coordinate diagnostic over eight A38 representatives. No endpoint, risk set, or support/model increment was produced.\n- A40 measurement-construct review is pending.\n"),
        (EXEC_NAME, execution, "# A35R1 execution status | Farasis A39 complete\n\n- A39 is a terminal diagnostic computation, not a science qualification or model result.\n"),
        (ENDPOINT_NAME, endpoint, "# A35R1 endpoint status | Farasis measurement construct pending\n\n- No Farasis p100/L80 endpoint has been created.\n"),
        (SOURCE_NAME, source, "# A35R1 source gate | Farasis A39 complete\n\n- Four unique support families; three current-generation support computations; zero model-ready; zero holdout.\n"),
    ]
    for name, value, md in entries:
        atomic(OUT / name, dump(value)); atomic(OUT / (name[:-5] + ".md"), md.encode("utf-8"))
    for pointer_name, field, md_field, name in [
        ("CURRENT_RESEARCH_STATE_POINTER.json", "current_state_json", "current_state_markdown", STATE_NAME),
        ("EXECUTION_STATUS_CURRENT_POINTER.json", "current_status_json", "current_status_markdown", EXEC_NAME),
        ("ENDPOINT_RECERTIFICATION_CURRENT_POINTER.json", "current_status_json", "current_status_markdown", ENDPOINT_NAME),
        ("SOURCE_GATE_CURRENT_POINTER.json", "current_status_json", "current_status_markdown", SOURCE_NAME),
    ]:
        path = OUT / pointer_name; pointer = json.loads(path.read_text(encoding="utf-8")); pointer[field] = name; pointer[md_field] = name[:-5] + ".md"; pointer["execution_status"] = "farasis_coordinate_audit_complete_measurement_construct_pending"; pointer["in_flight_execution"] = None; pointer["sha256"] = {name: sha(OUT / name), name[:-5] + ".md": sha(OUT / (name[:-5] + ".md"))}; pointer["scientific_evidence_increased_by_pointer_update"] = False; atomic(path, dump(pointer))
    protocol_path = PROTO / "PROTOCOL_CURRENT_POINTER.json"; protocol = json.loads(protocol_path.read_text(encoding="utf-8")); protocol.update({"current_state_status": "farasis_coordinate_audit_complete_measurement_construct_pending", "execution_status": "farasis_coordinate_audit_complete_measurement_construct_pending", "current_state_transition_id": "A35R1_FARASIS_A39_COMPLETE_20260826", "in_flight_execution": None, "latest_completed_execution": aggregate["run_id"], "latest_terminal_attempt": aggregate["run_id"], "next_fixed_source": "FARASIS_COMMERCIAL_NMC", "next_fixed_run_id": NEXT_RUN, "scientific_evidence_increased_by_pointer_update": False}); atomic(protocol_path, dump(protocol))
    status = f"# LifeTwin A35R1 当前状态｜Farasis A39 坐标审计完成、测量构念门待开始\n\n状态时间：`{now}`\n\n- A39 已完成：对 8 个 A38 代表文件输出原始行序与稳定排序两套聚合坐标诊断；其中 {blocked}/8 个代表的候选坐标因吞吐量非单调/缺乏物理循环等问题被标为 diagnostic blocked。\n- 这不是“Farasis 无寿命”或“零事件”结论；A39 没有生成 p100/L80、参考容量、风险集、事件或个体输出，support/comparable/model-ready 增量仍为 0。\n- 下一固定任务是 Farasis 测量构念门 `{NEXT_RUN}`，需先决定 physical-cycle / EFC-time separate route / excluded，不得把 throughput、step 或 time 自动改名为 p100。\n- 当前唯一支持合格来源家族 4 个；A35R1 本代支持计算 3 个；校正后模型就绪 0 个；区间内部留出 0 个。训练、预测承诺、留出访问和评分仍为 No-Go；JCR Q1 仍未达到。\n\nq1_v2_current_effective_protocol = a35r1_\nq1_v2_latest_completed_execution = FARASIS_A39_COORDINATE_AUDIT_V2_1_A1_\nq1_v2_in_flight_execution = none_\ncurrent_evidence_map = research/early_cycle_shift/reproducibility/CURRENT_EVIDENCE_MAP_POINTER.json\n"
    atomic(ROOT / "CURRENT_STATUS.md", status.encode("utf-8"))
    print(json.dumps({"execution_status": "farasis_coordinate_audit_complete_measurement_construct_pending", "latest_completed_execution": aggregate["run_id"], "blocked_representatives": blocked, "support_or_model_count_increment": 0}, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
