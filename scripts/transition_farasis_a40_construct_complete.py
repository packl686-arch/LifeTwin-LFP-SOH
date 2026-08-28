from __future__ import annotations

from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path

ROOT = Path("research/early_cycle_shift")
OUT = ROOT / "q1_v2_outputs"
PROTO = ROOT / "q1_protocol_v2"
DECISION = OUT / "farasis40a1/measurement_construct_decision.json"
COMPLETE = OUT / "farasis40a1/COMPLETE.json"
NEXT_RUN = "D_LFPDATA_SOURCE_SELECTION_V2_1_A1"
STATE_NAME = "CURRENT_RESEARCH_STATE_V2_1_A35R1_FARASIS_A40_COMPLETE_20260826.json"
EXEC_NAME = "CURRENT_EXECUTION_STATUS_V2_1_A35R1_FARASIS_A40_COMPLETE_20260826.json"
ENDPOINT_NAME = "CURRENT_ENDPOINT_RECERTIFICATION_STATUS_V2_1_A35R1_FARASIS_A40_COMPLETE_20260826.json"
SOURCE_NAME = "CURRENT_SOURCE_GATE_STATUS_V2_1_A35R1_FARASIS_A40_COMPLETE_20260826.json"


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def dump(value: object) -> bytes:
    return (json.dumps(value, ensure_ascii=False, indent=2, sort_keys=True) + "\n").encode("utf-8")


def atomic(path: Path, payload: bytes) -> None:
    temporary = path.with_name(path.name + ".tmp"); temporary.write_bytes(payload); os.replace(temporary, path)


def current(pointer_name: str, field: str = "current_status_json") -> dict:
    pointer = json.loads((OUT / pointer_name).read_text(encoding="utf-8")); return json.loads((OUT / pointer[field]).read_text(encoding="utf-8"))


def main() -> int:
    if not DECISION.is_file() or not COMPLETE.is_file():
        raise RuntimeError("A40 terminal evidence missing")
    decision = json.loads(DECISION.read_text(encoding="utf-8")); body = decision.get("decision", {})
    if decision.get("run_id") != "FARASIS_A40_MEASUREMENT_CONSTRUCT_GATE_V2_1_A1" or body.get("physical_cycle_route") != "excluded_from_current_p100_main_analysis" or body.get("support_or_model_count_increment") != 0:
        raise RuntimeError("A40 decision boundary invalid")
    now = datetime.now(timezone.utc).astimezone().isoformat()
    state = current("CURRENT_RESEARCH_STATE_POINTER.json", "current_state_json"); execution = current("EXECUTION_STATUS_CURRENT_POINTER.json"); endpoint = current("ENDPOINT_RECERTIFICATION_CURRENT_POINTER.json"); source = current("SOURCE_GATE_CURRENT_POINTER.json")
    if execution.get("in_flight_execution", {}).get("run_id") != decision["run_id"]:
        raise RuntimeError("A40 is not current in-flight run")
    evidence = {"run_id": decision["run_id"], "complete_path": str(COMPLETE).replace("\\", "/"), "complete_sha256": sha(COMPLETE), "decision_path": str(DECISION).replace("\\", "/"), "decision_sha256": sha(DECISION), "physical_cycle_route": body["physical_cycle_route"], "efc_time_route": body["efc_time_route"], "raw_archive_payload_opened": False, "workbook_opened": False, "individual_rows_persisted": False, "endpoint_events_created": False, "support_or_model_count_increment": 0, "measurement_comparability_status": "physical_cycle_route_excluded_pending_any_new_cross_source_efc_time_protocol", "next_run_id": NEXT_RUN}
    for value in (state, execution, endpoint, source):
        value.update({"status_time": now, "in_flight_execution": None, "latest_completed_execution": decision["run_id"], "latest_terminal_attempt": decision["run_id"], "next_fixed_source": "D_LFPDATA_NEXT_COMPARABLE_SOURCE_SELECTION", "next_fixed_run_id": NEXT_RUN})
    state.update({"schema_version": "lifetwin.current_research_state.v2.1.a35r1.farasis_a40_complete", "state": "A35R1_farasis_measurement_construct_gate_complete_p100_excluded", "Farasis_A40_measurement_construct_evidence": evidence, "scientific_evidence_increased_by_state_transition_mechanics": False})
    execution.update({"schema_version": "lifetwin.execution_status.v2.1.a35r1.farasis_a40_complete", "execution_status": "farasis_measurement_construct_gate_complete_p100_excluded", "Farasis_A40_measurement_construct_evidence": evidence, "training_authorized": False, "holdout_numeric_access_authorized": False, "holdout_scoring_authorized": False})
    endpoint.update({"schema_version": "lifetwin.endpoint_recertification_status.v2.1.a35r1.farasis_a40_complete", "endpoint_status": "A35R1_farasis_measurement_construct_gate_complete_p100_excluded", "Farasis_A40_measurement_construct_evidence": evidence, "corrected_endpoint_model_ready_development_families": 0, "interval_internal_holdout_families": 0, "training_authorized": False})
    source.update({"schema_version": "lifetwin.current_source_gate_status.v2.1.a35r1.farasis_a40_complete", "Farasis_A40_measurement_construct_evidence": evidence, "Farasis_measurement_construct_pending": False, "Farasis_physical_cycle_main_route": "excluded", "Farasis_efc_time_separate_route": "not_activated", "scientific_evidence_increased_by_pointer_update": False})
    source["counts"] = dict(source["counts"]); source["counts"].update({"support_qualified_development_families": 4, "unique_support_qualified_source_families": 4, "current_generation_support_qualified_source_families": 3, "analysis_eligible_comparable_development_families": 3, "corrected_endpoint_model_ready_development_families": 0, "interval_internal_holdout_families": 0})
    entries = [(STATE_NAME, state, "# A35R1 current state | Farasis A40 complete\n\n- Farasis is excluded from the current physical-cycle/p100 main analysis. EFC/time remains a separate unactivated route.\n"), (EXEC_NAME, execution, "# A35R1 execution status | Farasis A40 complete\n\n- A40 is a metadata construct decision, not a source or model result.\n"), (ENDPOINT_NAME, endpoint, "# A35R1 endpoint status | Farasis p100 route excluded\n\n- No Farasis endpoint was created.\n"), (SOURCE_NAME, source, "# A35R1 source gate | Farasis A40 complete\n\n- Farasis physical-cycle route excluded; counts unchanged.\n")]
    for name, value, md in entries:
        atomic(OUT / name, dump(value)); atomic(OUT / (name[:-5] + ".md"), md.encode("utf-8"))
    for pointer_name, field, md_field, name in [("CURRENT_RESEARCH_STATE_POINTER.json", "current_state_json", "current_state_markdown", STATE_NAME), ("EXECUTION_STATUS_CURRENT_POINTER.json", "current_status_json", "current_status_markdown", EXEC_NAME), ("ENDPOINT_RECERTIFICATION_CURRENT_POINTER.json", "current_status_json", "current_status_markdown", ENDPOINT_NAME), ("SOURCE_GATE_CURRENT_POINTER.json", "current_status_json", "current_status_markdown", SOURCE_NAME)]:
        path = OUT / pointer_name; pointer = json.loads(path.read_text(encoding="utf-8")); pointer[field] = name; pointer[md_field] = name[:-5] + ".md"; pointer["execution_status"] = "farasis_measurement_construct_gate_complete_p100_excluded"; pointer["in_flight_execution"] = None; pointer["sha256"] = {name: sha(OUT / name), name[:-5] + ".md": sha(OUT / (name[:-5] + ".md"))}; pointer["scientific_evidence_increased_by_pointer_update"] = False; atomic(path, dump(pointer))
    protocol_path = PROTO / "PROTOCOL_CURRENT_POINTER.json"; protocol = json.loads(protocol_path.read_text(encoding="utf-8")); protocol.update({"current_state_status": "farasis_measurement_construct_gate_complete_p100_excluded", "execution_status": "farasis_measurement_construct_gate_complete_p100_excluded", "current_state_transition_id": "A35R1_FARASIS_A40_COMPLETE_20260826", "in_flight_execution": None, "latest_completed_execution": decision["run_id"], "latest_terminal_attempt": decision["run_id"], "next_fixed_source": "D_LFPDATA_NEXT_COMPARABLE_SOURCE_SELECTION", "next_fixed_run_id": NEXT_RUN, "scientific_evidence_increased_by_pointer_update": False}); atomic(protocol_path, dump(protocol))
    status = f"# LifeTwin A35R1 当前状态｜Farasis 测量构念门完成、physical-cycle/p100 主路线排除\n\n状态时间：`{now}`\n\n- A40 结论：physical-cycle/p100 主路线排除；EFC/time 只能作为新的独立路线，当前未激活。\n- A40 结论不是 Farasis 无寿命或零事件；它只说明当前原始表示没有可审计的物理循环等价坐标。A40 未读取 raw payload、workbook 或个体行，未生成端点/事件。\n- support/comparable/model-ready 增量 0；当前唯一支持合格来源家族 4 个，A35R1 本代 3 个，模型就绪 0 个，区间内部留出 0 个。\n- 下一步转向 D:/LFPData 的下一候选来源选择或模型就绪审计；训练、预测承诺、留出访问和留出评分仍为 No-Go；JCR Q1 仍未达到。\n\nq1_v2_current_effective_protocol = a35r1_\nq1_v2_latest_completed_execution = FARASIS_A40_MEASUREMENT_CONSTRUCT_GATE_V2_1_A1_\nq1_v2_in_flight_execution = none_\ncurrent_evidence_map = research/early_cycle_shift/reproducibility/CURRENT_EVIDENCE_MAP_POINTER.json\n"
    atomic(ROOT / "CURRENT_STATUS.md", status.encode("utf-8")); print(json.dumps({"execution_status": "farasis_measurement_construct_gate_complete_p100_excluded", "latest_completed_execution": decision["run_id"], "physical_cycle_route": "excluded", "support_or_model_count_increment": 0}, ensure_ascii=False, indent=2)); return 0


if __name__ == "__main__":
    raise SystemExit(main())
