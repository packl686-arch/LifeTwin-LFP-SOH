"""Atomically open the single-use ISU A2R1 execution."""

from __future__ import annotations

from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path


ROOT = Path("research/early_cycle_shift")
OUT = ROOT / "q1_v2_outputs"
RUN_ID = "ISU_P100_DELAYED_ENTRY_RECERTIFICATION_V2_1_A35R1_A2R1"
RUN_BASENAME = "isu35r1a2r1"
STATE_NAME = "CURRENT_RESEARCH_STATE_V2_1_A35R1_ISU_A2R1_RUNNING_20260826.json"
EXEC_NAME = "CURRENT_EXECUTION_STATUS_V2_1_A35R1_ISU_A2R1_RUNNING_20260826.json"
ENDPOINT_NAME = "CURRENT_ENDPOINT_RECERTIFICATION_STATUS_V2_1_A35R1_ISU_A2R1_RUNNING_20260826.json"
SOURCE_NAME = "CURRENT_SOURCE_GATE_STATUS_V2_1_A35R1_ISU_A2R1_RUNNING_20260826.json"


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
    state = current("CURRENT_RESEARCH_STATE_POINTER.json", "current_state_json")
    if state.get("state") != "A35R1_matr_a2_completed_isu_a2r1_pending" or state.get("next_fixed_run_id") != RUN_ID or state.get("in_flight_execution") is not None:
        raise RuntimeError("ISU A2R1 can only open from the immutable post-MATR-A2 pending state")
    now = datetime.now(timezone.utc).astimezone().isoformat()
    inflight = {"run_id": RUN_ID, "run_basename": RUN_BASENAME, "started_at": now, "status": "running"}
    state.update({"schema_version": "lifetwin.current_research_state.v2.1.a35r1.isu_a2r1_running", "state": "A35R1_isu_a2r1_running", "status_time": now, "in_flight_execution": inflight, "next_fixed_source": "UCONN_ISU_ILCC_AGING", "next_fixed_run_id": RUN_ID, "support_qualified_development_families": 5})
    execution = current("EXECUTION_STATUS_CURRENT_POINTER.json", "current_status_json")
    execution.update({"schema_version": "lifetwin.execution_status.v2.1.a35r1.isu_a2r1_running", "execution_status": "isu_a2r1_running", "status_time": now, "in_flight_execution": inflight, "next_fixed_source": "UCONN_ISU_ILCC_AGING", "next_fixed_run_id": RUN_ID, "support_qualified_development_families": 5})
    endpoint = current("ENDPOINT_RECERTIFICATION_CURRENT_POINTER.json", "current_status_json")
    endpoint.update({"schema_version": "lifetwin.endpoint_recertification_status.v2.1.a35r1.isu_a2r1_running", "status_time": now, "endpoint_status": "A35R1_matr_a2_completed_ISU_A2R1_running", "source_endpoint_recertification_execution_authorized": True})
    endpoint["source_status"]["UCONN_ISU_ILCC_AGING"] = {"computation_status": "running", "scientific_support_gate_status": "not_evaluated", "analysis_eligible_comparable_family_increment": 0, "corrected_model_ready_family_increment": 0, "measurement_comparability_status": "not_evaluated", "common_schedule_sensitivity_executed": False}
    source = current("SOURCE_GATE_CURRENT_POINTER.json", "current_status_json")
    source.update({"schema_version": "lifetwin.current_source_gate_status.v2.1.a35r1.isu_a2r1_running", "status_time": now, "ISU_A35R1_A2R1_execution": {"run_id": RUN_ID, "computation_status": "running", "scientific_gate_status": "not_evaluated", "support_count_increment": 0, "analysis_eligible_comparable_increment": 0, "model_ready_increment": 0}, "ISU_A35R1_A2R1_pending": False, "scientific_evidence_increased_by_pointer_update": False})
    protocol_path = ROOT / "q1_protocol_v2/PROTOCOL_CURRENT_POINTER.json"
    protocol = json.loads(protocol_path.read_text(encoding="utf-8"))
    protocol.update({"current_state_status": "isu_a2r1_running", "current_state_transition_id": "A35R1_ISU_A2R1_RUNNING_20260826", "execution_status": "isu_a2r1_running", "in_flight_execution": inflight, "next_fixed_source": "UCONN_ISU_ILCC_AGING", "next_fixed_run_id": RUN_ID, "scientific_evidence_increased_by_pointer_update": False})
    entries = [
        (STATE_NAME, state, "# A35R1 current state | ISU A2R1 running\n\n- ISU A2R1 is running under the post-MATR-A2 state.\n- A1 failed and the old A2 candidate was never executed; neither is a science result.\n"),
        (EXEC_NAME, execution, "# A35R1 execution status | ISU A2R1 running\n\n- One-time ISU A2R1 computation is in flight.\n- No model, prediction commitment, or holdout score is available.\n"),
        (ENDPOINT_NAME, endpoint, "# A35R1 endpoint status | ISU A2R1 running\n\n- ISU endpoint computation is in flight; scientific gate not evaluated.\n"),
        (SOURCE_NAME, source, "# A35R1 source gate | ISU A2R1 running\n\n- Support-qualified count remains 5; ISU contributes zero until a terminal result.\n"),
    ]
    for name, value, md in entries:
        atomic(OUT / name, jb(value)); atomic(OUT / (name[:-5] + ".md"), md.encode("utf-8"))
    specs = [("CURRENT_RESEARCH_STATE_POINTER.json", "current_state_json", "current_state_markdown", STATE_NAME), ("EXECUTION_STATUS_CURRENT_POINTER.json", "current_status_json", "current_status_markdown", EXEC_NAME), ("ENDPOINT_RECERTIFICATION_CURRENT_POINTER.json", "current_status_json", "current_status_markdown", ENDPOINT_NAME), ("SOURCE_GATE_CURRENT_POINTER.json", "current_status_json", "current_status_markdown", SOURCE_NAME)]
    for pointer_name, field, md_field, name in specs:
        path = OUT / pointer_name; p = json.loads(path.read_text(encoding="utf-8")); md_name = name[:-5] + ".md"
        p[field] = name; p[md_field] = md_name; p["execution_status"] = "isu_a2r1_running"; p["in_flight_execution"] = inflight; p["sha256"] = {name: sha(OUT / name), md_name: sha(OUT / md_name)}; p["scientific_evidence_increased_by_pointer_update"] = False
        atomic(path, jb(p))
    atomic(protocol_path, jb(protocol))
    atomic(ROOT / "CURRENT_STATUS.md", (f"# LifeTwin A35R1 当前状态｜ISU A2R1 正在运行\n\n状态时间：`{now}`\n\n- ISU A2R1 是在 MATR A2 完成后重新绑定状态的单次运行；A1 执行失败和未执行的旧 A2 候选均保持历史留痕。\n- 当前计算正在进行，尚无 ISU 终态或科学门结果。\n- 当前支持合格来源 5 个，历史可比来源 3 个，校正后模型就绪来源 0 个，区间内部留出 0 个。\n- 训练、预测承诺、留出数值访问和评分仍为 No-Go；JCR Q1 仍未达到。\n\nq1_v2_current_effective_protocol = a35r1_\nq1_v2_latest_completed_execution = matr_a2_nominal_reference_completed_\nq1_v2_latest_terminal_attempt = matr_a2_nominal_reference_completed_\nq1_v2_in_flight_execution = isu_a2r1_running_\n").encode("utf-8"))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
