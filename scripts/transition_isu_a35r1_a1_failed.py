"""Close the immutable ISU A1 execution failure and expose A2 as a new attempt."""

from __future__ import annotations

from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path


OUTPUT = Path("research/early_cycle_shift/q1_v2_outputs")
ROOT = Path("research/early_cycle_shift")


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def jb(value: object) -> bytes:
    return (json.dumps(value, ensure_ascii=False, indent=2, sort_keys=True) + "\n").encode("utf-8")


def atomic(path: Path, data: bytes) -> None:
    temporary = path.with_name(path.name + ".tmp")
    temporary.write_bytes(data)
    os.replace(temporary, path)


def main() -> int:
    state_pointer = json.loads((OUTPUT / "CURRENT_RESEARCH_STATE_POINTER.json").read_text(encoding="utf-8"))
    state = json.loads((OUTPUT / state_pointer["current_state_json"]).read_text(encoding="utf-8"))
    execution_pointer = json.loads((OUTPUT / "EXECUTION_STATUS_CURRENT_POINTER.json").read_text(encoding="utf-8"))
    execution = json.loads((OUTPUT / execution_pointer["current_status_json"]).read_text(encoding="utf-8"))
    endpoint_pointer = json.loads((OUTPUT / "ENDPOINT_RECERTIFICATION_CURRENT_POINTER.json").read_text(encoding="utf-8"))
    endpoint = json.loads((OUTPUT / endpoint_pointer["current_status_json"]).read_text(encoding="utf-8"))
    source_pointer = json.loads((OUTPUT / "SOURCE_GATE_CURRENT_POINTER.json").read_text(encoding="utf-8"))
    source = json.loads((OUTPUT / source_pointer["current_status_json"]).read_text(encoding="utf-8"))
    failed = OUTPUT / "isu35r1a1/FAILED.json"
    failed_payload = json.loads(failed.read_text(encoding="utf-8"))
    if failed_payload.get("run_id") != "ISU_P100_DELAYED_ENTRY_RECERTIFICATION_V2_1_A35R1_A1" or failed_payload.get("details", {}).get("scientific_support_gate_status") != "not_evaluable_execution_failure":
        raise RuntimeError("ISU A1 immutable failure marker is not the expected execution failure")
    now = datetime.now(timezone.utc).astimezone().isoformat()
    failed_relative = str(failed.resolve().relative_to(Path.cwd().resolve())).replace("\\", "/")
    state.update({"schema_version": "lifetwin.current_research_state.v2.1.a35r1.isu_a1_failed_a2_pending", "state": "A35R1_isu_a1_failed_a2_pending", "status_time": now, "in_flight_execution": None, "latest_terminal_attempt": "ISU_P100_DELAYED_ENTRY_RECERTIFICATION_V2_1_A35R1_A1", "next_fixed_source": "UCONN_ISU_ILCC_AGING", "next_fixed_run_id": "ISU_P100_DELAYED_ENTRY_RECERTIFICATION_V2_1_A35R1_A2", "execution_a1_failure": {"path": failed_relative, "sha256": sha(failed), "scientific_gate_status": "not_evaluable_execution_failure", "payload_access_before_failure": True}})
    execution.update({"schema_version": "lifetwin.execution_status.v2.1.a35r1.isu_a1_failed_a2_pending", "execution_status": "isu_a1_failed_a2_pending", "status_time": now, "in_flight_execution": None, "latest_terminal_attempt": "ISU_P100_DELAYED_ENTRY_RECERTIFICATION_V2_1_A35R1_A1", "next_fixed_run_id": "ISU_P100_DELAYED_ENTRY_RECERTIFICATION_V2_1_A35R1_A2"})
    endpoint.update({"schema_version": "lifetwin.endpoint_recertification_status.v2.1.a35r1.isu_a1_failed_a2_pending", "status_time": now, "endpoint_status": "A35R1_matr_completed_ISU_A1_failed_A2_pending"})
    endpoint["source_status"]["UCONN_ISU_ILCC_AGING"] = {"computation_status": "failed_execution_before_payload_access", "scientific_support_gate_status": "not_evaluable_execution_failure", "analysis_eligible_comparable_family_increment": 0, "corrected_model_ready_family_increment": 0, "measurement_comparability_status": "not_evaluated", "a2_forward_repair_pending": True}
    source.update({"schema_version": "lifetwin.current_source_gate_status.v2.1.a35r1.isu_a1_failed_a2_pending", "status_time": now, "ISU_A35R1_A1_terminal_failure": {"run_id": "ISU_P100_DELAYED_ENTRY_RECERTIFICATION_V2_1_A35R1_A1", "failed_path": failed_relative, "failed_sha256": sha(failed), "payload_access_before_failure": True, "support_count_increment": 0, "scientific_gate_status": "not_evaluable_execution_failure"}, "ISU_A35R1_A2_pending": True})
    protocol = json.loads((ROOT / "q1_protocol_v2/PROTOCOL_CURRENT_POINTER.json").read_text(encoding="utf-8"))
    protocol.update({"current_state_status": "isu_a1_failed_a2_pending", "current_state_transition_id": "A35R1_ISU_A1_FAILED_A2_PENDING_20260826", "in_flight_execution": None, "next_fixed_source": "UCONN_ISU_ILCC_AGING", "next_fixed_run_id": "ISU_P100_DELAYED_ENTRY_RECERTIFICATION_V2_1_A35R1_A2", "latest_terminal_attempt": "ISU_P100_DELAYED_ENTRY_RECERTIFICATION_V2_1_A35R1_A1", "execution_status": "isu_a1_failed_a2_pending", "scientific_evidence_increased_by_pointer_update": False})
    files = [("CURRENT_RESEARCH_STATE_V2_1_A35R1_ISU_A1_FAILED_A2_PENDING_20260826.json", state, "# A35R1 current state | ISU A1 failed, A2 pending\n\n- A1 failed before payload access because of an execution-verifier mismatch; it is immutable and not a scientific result.\n- A2 is a new forward repair; no ISU support or model result exists.\n"), ("CURRENT_EXECUTION_STATUS_V2_1_A35R1_ISU_A1_FAILED_A2_PENDING_20260826.json", execution, "# A35R1 execution | ISU A1 failed, A2 pending\n\n- Same run ID is never retried.\n"), ("CURRENT_ENDPOINT_RECERTIFICATION_STATUS_V2_1_A35R1_ISU_A1_FAILED_A2_PENDING_20260826.json", endpoint, "# A35R1 endpoint | ISU A1 failed, A2 pending\n\n- Scientific support remains not evaluated.\n"), ("CURRENT_SOURCE_GATE_STATUS_V2_1_A35R1_ISU_A1_FAILED_A2_PENDING_20260826.json", source, "# A35R1 source gate | ISU A1 failed, A2 pending\n\n- Counts remain support 5, historical comparable 3, model-ready 0, holdout 0.\n")]
    for name, value, md in files:
        atomic(OUTPUT / name, jb(value)); atomic(OUTPUT / (name[:-5] + ".md"), md.encode("utf-8"))
    # Point all current views at the new terminal/pending snapshots.
    for pointer_path, json_name in ((OUTPUT / "CURRENT_RESEARCH_STATE_POINTER.json", files[0][0]), (OUTPUT / "EXECUTION_STATUS_CURRENT_POINTER.json", files[1][0]), (OUTPUT / "ENDPOINT_RECERTIFICATION_CURRENT_POINTER.json", files[2][0]), (OUTPUT / "SOURCE_GATE_CURRENT_POINTER.json", files[3][0])):
        pointer = json.loads(pointer_path.read_text(encoding="utf-8")); md_name = json_name[:-5] + ".md"; pointer["current_status_json"] = json_name; pointer["current_status_markdown"] = md_name; pointer["execution_status"] = "isu_a1_failed_a2_pending"; pointer["sha256"] = {json_name: sha(OUTPUT / json_name), md_name: sha(OUTPUT / md_name)}; pointer["scientific_evidence_increased_by_pointer_update"] = False; atomic(pointer_path, jb(pointer))
    atomic(ROOT / "q1_protocol_v2/PROTOCOL_CURRENT_POINTER.json", jb(protocol))
    atomic(ROOT / "CURRENT_STATUS.md", (f"# LifeTwin A35R1 当前状态｜ISU A1 失败、A2 待执行\n\n状态时间：`{now}`\n\n- ISU A1 在 payload 访问前因执行器快照验证器不匹配而 FAILED；这是工程执行失败，不是科学失败、零事件或来源不合格。\n- A1 同一 run ID 永不重试；A2 是带日期的前向执行修复。\n- 当前支持合格来源 5 个，历史可比来源 3 个，校正后模型就绪来源 0 个，区间内部留出 0 个。\n- 训练、预测承诺、留出数值访问和评分仍为 No-Go；JCR Q1 仍未达到。\n").encode("utf-8"))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
