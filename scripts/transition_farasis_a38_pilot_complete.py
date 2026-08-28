"""Record Farasis A38 aggregate semantics pilot completion; no science count changes."""

from __future__ import annotations

from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path

ROOT = Path("research/early_cycle_shift")
OUT = ROOT / "q1_v2_outputs"
PROTO = ROOT / "q1_protocol_v2"
STATE_NAME = "CURRENT_RESEARCH_STATE_V2_1_A35R1_FARASIS_SEMANTICS_PILOT_COMPLETE_20260826.json"
EXEC_NAME = "CURRENT_EXECUTION_STATUS_V2_1_A35R1_FARASIS_SEMANTICS_PILOT_COMPLETE_20260826.json"
ENDPOINT_NAME = "CURRENT_ENDPOINT_RECERTIFICATION_STATUS_V2_1_A35R1_FARASIS_SEMANTICS_PILOT_COMPLETE_20260826.json"
SOURCE_NAME = "CURRENT_SOURCE_GATE_STATUS_V2_1_A35R1_FARASIS_SEMANTICS_PILOT_COMPLETE_20260826.json"
PILOT = OUT / "farasis38a1/pilot_semantics_aggregate.json"
COMPLETE = OUT / "farasis38a1/COMPLETE.json"
NEXT_RUN = "FARASIS_A39_COORDINATE_AUDIT_V2_1_A1"


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def dump(value: object) -> bytes:
    return (json.dumps(value, ensure_ascii=False, indent=2, sort_keys=True) + "\n").encode("utf-8")


def atomic(path: Path, data: bytes) -> None:
    temporary = path.with_name(path.name + ".tmp")
    temporary.write_bytes(data)
    os.replace(temporary, path)


def current(pointer: str, field: str) -> dict:
    pointer_payload = json.loads((OUT / pointer).read_text(encoding="utf-8"))
    return json.loads((OUT / pointer_payload[field]).read_text(encoding="utf-8"))


def main() -> int:
    if not PILOT.is_file() or not COMPLETE.is_file():
        raise RuntimeError("Farasis A38 pilot terminal evidence missing")
    pilot = json.loads(PILOT.read_text(encoding="utf-8"))
    if pilot.get("run_id") != "FARASIS_A38_RAW_SEMANTICS_PILOT_V2_1_A1" or pilot.get("individual_rows_persisted") is not False or pilot.get("support_or_model_count_increment") != 0:
        raise RuntimeError("Farasis A38 pilot boundary invalid")
    now = datetime.now(timezone.utc).astimezone().isoformat()
    state = current("CURRENT_RESEARCH_STATE_POINTER.json", "current_state_json")
    execution = current("EXECUTION_STATUS_CURRENT_POINTER.json", "current_status_json")
    endpoint = current("ENDPOINT_RECERTIFICATION_CURRENT_POINTER.json", "current_status_json")
    source = current("SOURCE_GATE_CURRENT_POINTER.json", "current_status_json")
    evidence = {"run_id": pilot["run_id"], "complete_path": str(COMPLETE).replace("\\", "/"), "complete_sha256": sha(COMPLETE), "aggregate_path": str(PILOT).replace("\\", "/"), "aggregate_sha256": sha(PILOT), "representative_count": pilot["representative_count"], "individual_rows_persisted": False, "endpoint_events_created": False, "support_or_model_count_increment": 0, "rpt_and_step_counts_are_descriptive_only": True, "next_run_id": NEXT_RUN}
    state.update({"schema_version": "lifetwin.current_research_state.v2.1.a35r1.farasis_semantics_pilot_complete", "state": "A35R1_farasis_semantics_pilot_complete_coordinate_audit_pending", "status_time": now, "in_flight_execution": None, "latest_completed_execution": pilot["run_id"], "latest_terminal_attempt": pilot["run_id"], "next_fixed_source": "FARASIS_COMMERCIAL_NMC", "next_fixed_run_id": NEXT_RUN, "remaining_fixed_source_order": ["FARASIS_COMMERCIAL_NMC"], "Farasis_A38_semantics_pilot_evidence": evidence, "support_qualified_development_families": 4, "current_generation_support_qualified_development_families": 3, "corrected_endpoint_model_ready_development_families": 0, "interval_internal_holdout_families": 0, "scientific_evidence_increased_by_state_transition_mechanics": False})
    execution.update({"schema_version": "lifetwin.execution_status.v2.1.a35r1.farasis_semantics_pilot_complete", "execution_status": "farasis_semantics_pilot_complete_coordinate_audit_pending", "status_time": now, "in_flight_execution": None, "latest_completed_execution": pilot["run_id"], "next_fixed_source": "FARASIS_COMMERCIAL_NMC", "next_fixed_run_id": NEXT_RUN, "Farasis_A38_semantics_pilot_evidence": evidence, "training_authorized": False, "holdout_numeric_access_authorized": False, "holdout_scoring_authorized": False})
    endpoint.update({"schema_version": "lifetwin.endpoint_recertification_status.v2.1.a35r1.farasis_semantics_pilot_complete", "status_time": now, "endpoint_status": "A35R1_farasis_semantics_pilot_complete_coordinate_audit_pending", "latest_completed_execution": pilot["run_id"], "next_fixed_run_id": NEXT_RUN, "Farasis_A38_semantics_pilot_evidence": evidence, "corrected_endpoint_model_ready_development_families": 0, "interval_internal_holdout_families": 0, "training_authorized": False})
    source.update({"schema_version": "lifetwin.current_source_gate_status.v2.1.a35r1.farasis_semantics_pilot_complete", "status_time": now, "Farasis_A38_semantics_pilot_evidence": evidence, "Farasis_coordinate_audit_pending": True, "scientific_evidence_increased_by_pointer_update": False})
    source["counts"].update({"support_qualified_development_families": 4, "unique_support_qualified_source_families": 4, "current_generation_support_qualified_source_families": 3, "analysis_eligible_comparable_development_families": 3, "corrected_endpoint_model_ready_development_families": 0, "interval_internal_holdout_families": 0})
    protocol_path = PROTO / "PROTOCOL_CURRENT_POINTER.json"; protocol = json.loads(protocol_path.read_text(encoding="utf-8")); protocol.update({"current_state_status": "farasis_semantics_pilot_complete_coordinate_audit_pending", "current_state_transition_id": "A35R1_FARASIS_A38_SEMANTICS_PILOT_COMPLETE_20260826", "execution_status": "farasis_semantics_pilot_complete_coordinate_audit_pending", "in_flight_execution": None, "next_fixed_source": "FARASIS_COMMERCIAL_NMC", "next_fixed_run_id": NEXT_RUN, "scientific_evidence_increased_by_pointer_update": False})
    entries = [(STATE_NAME, state, "# A35R1 current state | Farasis semantics pilot complete\n\n- A38 read all rows of eight path-selected representatives only to produce aggregate schema/segment counts. No individual rows were persisted and no endpoint qualification was performed.\n- Farasis support/comparability/model-ready increment remains 0.\n- Next fixed run is a new coordinate-audit protocol.\n"), (EXEC_NAME, execution, "# A35R1 execution status | Farasis semantics pilot complete\n\n- A38 is a semantics pilot, not a support or model result.\n"), (ENDPOINT_NAME, endpoint, "# A35R1 endpoint status | Farasis coordinate audit pending\n\n- No Farasis endpoint events or L80 support count exists.\n"), (SOURCE_NAME, source, "# A35R1 source gate | Farasis semantics pilot\n\n- Unique support families 4; current-generation support families 3; model-ready 0; holdout 0.\n")]
    for name, value, md in entries:
        atomic(OUT / name, dump(value)); atomic(OUT / (name[:-5] + ".md"), md.encode("utf-8"))
    for pointer_name, field, md_field, name in [("CURRENT_RESEARCH_STATE_POINTER.json", "current_state_json", "current_state_markdown", STATE_NAME), ("EXECUTION_STATUS_CURRENT_POINTER.json", "current_status_json", "current_status_markdown", EXEC_NAME), ("ENDPOINT_RECERTIFICATION_CURRENT_POINTER.json", "current_status_json", "current_status_markdown", ENDPOINT_NAME), ("SOURCE_GATE_CURRENT_POINTER.json", "current_status_json", "current_status_markdown", SOURCE_NAME)]:
        path = OUT / pointer_name; pointer = json.loads(path.read_text(encoding="utf-8")); pointer[field] = name; pointer[md_field] = name[:-5] + ".md"; pointer["execution_status"] = "farasis_semantics_pilot_complete_coordinate_audit_pending"; pointer["in_flight_execution"] = None; pointer["sha256"] = {name: sha(OUT / name), name[:-5] + ".md": sha(OUT / (name[:-5] + ".md"))}; pointer["scientific_evidence_increased_by_pointer_update"] = False; atomic(path, dump(pointer))
    atomic(protocol_path, dump(protocol))
    status = "\n".join([f"# LifeTwin A35R1 当前状态｜Farasis 语义试点完成、坐标审计待开始", "", f"状态时间：`{now}`", "", "- 当前唯一支持合格来源家族 4 个（MATR、ISU、Michigan、SDU）；A35R1 本代支持计算 3 个唯一家族。重认证次数不增加 family count。", "- Farasis A38 语义试点：8 个 path-selected 代表文件；字段、行数、RPT/step 分段和电流符号仅作聚合诊断，未保存个体行，未生成 L80/事件，support/comparable/model-ready 增量 0。", "- 试点显示 RPT distinct count 约 13–41、step distinct count 约 25–496；这只是观测结构描述，不能当作 p100 坐标或寿命结论。", "- 下一固定任务是新的 Farasis 坐标审计协议；训练、预测承诺、留出访问和评分仍为 No-Go。", "- Tongji 仍是 process-sealed internal holdout with aggregate qualification exposure；JCR Q1 仍未达到。", "", "q1_v2_current_effective_protocol = a35r1_", "q1_v2_latest_completed_execution = FARASIS_A38_RAW_SEMANTICS_PILOT_V2_1_A1_", "q1_v2_in_flight_execution = none_", "current_evidence_map = research/early_cycle_shift/reproducibility/CURRENT_EVIDENCE_MAP_POINTER.json", ""])
    atomic(ROOT / "CURRENT_STATUS.md", (status + "\n").encode("utf-8")); return 0


if __name__ == "__main__": raise SystemExit(main())
