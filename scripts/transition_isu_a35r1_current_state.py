"""Forward transition of all current views around the ISU A35R1 run."""

from __future__ import annotations

import argparse
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
from typing import Any


OUTPUT = Path("research/early_cycle_shift/q1_v2_outputs")
RESEARCH = Path("research/early_cycle_shift")


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def jb(value: object) -> bytes:
    return (json.dumps(value, ensure_ascii=False, indent=2, sort_keys=True) + "\n").encode("utf-8")


def atomic(path: Path, data: bytes) -> None:
    temporary = path.with_name(path.name + ".tmp")
    temporary.write_bytes(data)
    os.replace(temporary, path)


def read_current() -> tuple[dict[str, Any], dict[str, Any], dict[str, Any], dict[str, Any], dict[str, Any]]:
    state_pointer = json.loads((OUTPUT / "CURRENT_RESEARCH_STATE_POINTER.json").read_text(encoding="utf-8"))
    state = json.loads((OUTPUT / state_pointer["current_state_json"]).read_text(encoding="utf-8"))
    execution_pointer = json.loads((OUTPUT / "EXECUTION_STATUS_CURRENT_POINTER.json").read_text(encoding="utf-8"))
    execution = json.loads((OUTPUT / execution_pointer["current_status_json"]).read_text(encoding="utf-8"))
    endpoint_pointer = json.loads((OUTPUT / "ENDPOINT_RECERTIFICATION_CURRENT_POINTER.json").read_text(encoding="utf-8"))
    endpoint = json.loads((OUTPUT / endpoint_pointer["current_status_json"]).read_text(encoding="utf-8"))
    source_pointer = json.loads((OUTPUT / "SOURCE_GATE_CURRENT_POINTER.json").read_text(encoding="utf-8"))
    source = json.loads((OUTPUT / source_pointer["current_status_json"]).read_text(encoding="utf-8"))
    protocol_pointer = json.loads((RESEARCH / "q1_protocol_v2/PROTOCOL_CURRENT_POINTER.json").read_text(encoding="utf-8"))
    return state, execution, endpoint, source, protocol_pointer


def _write_pointer(pointer_path: Path, pointer: dict[str, Any], *, target_json: Path, target_md: Path, status: str) -> None:
    pointer["current_status_json"] = target_json.name
    pointer["current_status_markdown"] = target_md.name
    pointer["execution_status"] = status
    pointer["sha256"] = {target_json.name: sha(target_json), target_md.name: sha(target_md)}
    pointer["scientific_evidence_increased_by_pointer_update"] = False
    atomic(pointer_path, jb(pointer))


def transition_running(run_id: str) -> None:
    state, execution, endpoint, source, protocol_pointer = read_current()
    if state.get("next_fixed_source") != "UCONN_ISU_ILCC_AGING" or state.get("in_flight_execution") is not None:
        raise RuntimeError("current state is not a clean ISU-pending state")
    now = datetime.now(timezone.utc).astimezone().isoformat()
    inflight = {"run_id": run_id, "run_basename": "isu35r1a1", "status": "running", "started_at": now}
    state.update({"schema_version": "lifetwin.current_research_state.v2.1.a35r1.isu_running", "state": "A35R1_isu_running", "status_time": now, "in_flight_execution": inflight, "next_fixed_source": "UCONN_ISU_ILCC_AGING"})
    execution.update({"schema_version": "lifetwin.execution_status.v2.1.a35r1.isu_running", "execution_status": "isu_running", "status_time": now, "in_flight_execution": inflight, "latest_completed_execution": state.get("latest_completed_execution")})
    endpoint["schema_version"] = "lifetwin.endpoint_recertification_status.v2.1.a35r1.isu_running"
    endpoint["status_time"] = now
    endpoint["endpoint_status"] = "A35R1_matr_completed_ISU_running"
    endpoint["source_status"]["UCONN_ISU_ILCC_AGING"] = {"computation_status": "running", "scientific_support_gate_status": "not_evaluated", "analysis_eligible_comparable_family_increment": 0, "corrected_model_ready_family_increment": 0, "measurement_comparability_status": "not_evaluated", "planned_schedule_provenance": "not_evaluated", "common_schedule_sensitivity_executed": False}
    source["schema_version"] = "lifetwin.current_source_gate_status.v2.1.a35r1.isu_running"
    source["status_time"] = now
    source["ISU_A35R1_execution"] = {"run_id": run_id, "computation_status": "running", "scientific_gate_status": "not_evaluated", "support_count_increment": 0, "analysis_eligible_comparable_increment": 0, "model_ready_increment": 0, "holdout_increment": 0}
    protocol_pointer.update({"current_state_status": "isu_running", "current_state_transition_id": "A35R1_ISU_RUNNING_20260826", "in_flight_execution": inflight, "next_fixed_source": "UCONN_ISU_ILCC_AGING", "latest_completed_execution": state.get("latest_completed_execution"), "execution_status": "isu_running", "scientific_evidence_increased_by_pointer_update": False})
    state_name = "CURRENT_RESEARCH_STATE_V2_1_A35R1_ISU_RUNNING_20260826.json"; state_md_name = state_name[:-5] + ".md"
    execution_name = "CURRENT_EXECUTION_STATUS_V2_1_A35R1_ISU_RUNNING_20260826.json"; execution_md_name = execution_name[:-5] + ".md"
    endpoint_name = "CURRENT_ENDPOINT_RECERTIFICATION_STATUS_V2_1_A35R1_ISU_RUNNING_20260826.json"; endpoint_md_name = endpoint_name[:-5] + ".md"
    source_name = "CURRENT_SOURCE_GATE_STATUS_V2_1_A35R1_ISU_RUNNING_20260826.json"; source_md_name = source_name[:-5] + ".md"
    for name, value in ((state_name, state), (execution_name, execution), (endpoint_name, endpoint), (source_name, source)):
        atomic(OUTPUT / name, jb(value))
    atomic(OUTPUT / state_md_name, b"# A35R1 current state | ISU running\n\n- ISU is running under a reserved, non-retryable development-only run.\n- No scientific gate or model result is available yet.\n")
    atomic(OUTPUT / execution_md_name, b"# A35R1 execution status | ISU running\n\n- Lifecycle: running; terminal evidence does not yet exist.\n")
    atomic(OUTPUT / endpoint_md_name, b"# A35R1 endpoint status | ISU running\n\n- ISU endpoint computation is in flight; support, comparability and model readiness are not evaluated.\n")
    atomic(OUTPUT / source_md_name, b"# A35R1 source gate | ISU running\n\n- Counts remain support 5, historical comparable 3, model-ready 0, holdout 0.\n- This running state is not scientific evidence.\n")
    state_pointer = json.loads((OUTPUT / "CURRENT_RESEARCH_STATE_POINTER.json").read_text(encoding="utf-8")); state_pointer["current_state_json"] = state_name; state_pointer["current_state_markdown"] = state_md_name; state_pointer["sha256"] = {state_name: sha(OUTPUT / state_name), state_md_name: sha(OUTPUT / state_md_name)}; state_pointer["scientific_evidence_increased_by_pointer_update"] = False; atomic(OUTPUT / "CURRENT_RESEARCH_STATE_POINTER.json", jb(state_pointer))
    execution_pointer = json.loads((OUTPUT / "EXECUTION_STATUS_CURRENT_POINTER.json").read_text(encoding="utf-8")); _write_pointer(OUTPUT / "EXECUTION_STATUS_CURRENT_POINTER.json", execution_pointer, target_json=OUTPUT / execution_name, target_md=OUTPUT / execution_md_name, status="isu_running")
    endpoint_pointer = json.loads((OUTPUT / "ENDPOINT_RECERTIFICATION_CURRENT_POINTER.json").read_text(encoding="utf-8")); _write_pointer(OUTPUT / "ENDPOINT_RECERTIFICATION_CURRENT_POINTER.json", endpoint_pointer, target_json=OUTPUT / endpoint_name, target_md=OUTPUT / endpoint_md_name, status="isu_running")
    source_pointer = json.loads((OUTPUT / "SOURCE_GATE_CURRENT_POINTER.json").read_text(encoding="utf-8")); _write_pointer(OUTPUT / "SOURCE_GATE_CURRENT_POINTER.json", source_pointer, target_json=OUTPUT / source_name, target_md=OUTPUT / source_md_name, status="isu_running")
    atomic(RESEARCH / "q1_protocol_v2/PROTOCOL_CURRENT_POINTER.json", jb(protocol_pointer))
    atomic(RESEARCH / "CURRENT_STATUS.md", (f"# LifeTwin A35R1 当前状态｜ISU 正在运行\n\n状态时间：`{now}`\n\n- 当前固定来源：ISU；运行 ID：`{run_id}`；终态尚未产生。\n- MATR 已完成但仅支持门通过；当前支持合格来源 5 个，历史可比来源 3 个，校正后模型就绪来源 0 个，区间内部留出 0 个。\n- ISU 运行仅允许一次，尚无科学门结果；不得解释为零事件、通过或模型性能。\n- 训练、预测承诺、留出数值访问和评分仍为 No-Go。\n- Tongji 是 process-sealed internal holdout with aggregate qualification exposure，不是外部/盲法验证。\n- JCR Q1 仍未达到。\n").encode("utf-8"))
    current_files = {
        "research/early_cycle_shift/CURRENT_STATUS.md": sha(RESEARCH / "CURRENT_STATUS.md"),
        "research/early_cycle_shift/q1_protocol_v2/PROTOCOL_CURRENT_POINTER.json": sha(RESEARCH / "q1_protocol_v2/PROTOCOL_CURRENT_POINTER.json"),
        "research/early_cycle_shift/q1_v2_outputs/CURRENT_RESEARCH_STATE_POINTER.json": sha(OUTPUT / "CURRENT_RESEARCH_STATE_POINTER.json"),
        "research/early_cycle_shift/q1_v2_outputs/ENDPOINT_RECERTIFICATION_CURRENT_POINTER.json": sha(OUTPUT / "ENDPOINT_RECERTIFICATION_CURRENT_POINTER.json"),
        "research/early_cycle_shift/q1_v2_outputs/EXECUTION_STATUS_CURRENT_POINTER.json": sha(OUTPUT / "EXECUTION_STATUS_CURRENT_POINTER.json"),
        "research/early_cycle_shift/q1_v2_outputs/SOURCE_GATE_CURRENT_POINTER.json": sha(OUTPUT / "SOURCE_GATE_CURRENT_POINTER.json"),
    }
    immutable = {
        "research/early_cycle_shift/q1_v2_outputs/m35r1a1/COMPLETE.json": sha(OUTPUT / "m35r1a1/COMPLETE.json"),
        "research/early_cycle_shift/q1_v2_outputs/matr35r1a1/COMPLETE.json": sha(OUTPUT / "matr35r1a1/COMPLETE.json"),
        "research/early_cycle_shift/q1_v2_outputs/matr35r1a1/PAYLOAD_MANIFEST.json": sha(OUTPUT / "matr35r1a1/PAYLOAD_MANIFEST.json"),
    }
    transition_name = "A35R1_ISU_RUNNING_CURRENT_STATE_TRANSACTION_20260826.json"
    transaction = {"schema_version": "lifetwin.current_state_transaction.v2.a35r1.isu_running", "transition_id": "A35R1_ISU_RUNNING_20260826", "commit_status": "committed", "protocol_id": protocol_pointer["effective_protocol_id"], "effective_protocol_chain_sha256": protocol_pointer["effective_protocol_chain_sha256"], "activation_commit_token": json.loads((OUTPUT / "CURRENT_STATE_TRANSACTION_POINTER.json").read_text(encoding="utf-8"))["activation_commit_token"], "source_gate_pointer_sha256": sha(OUTPUT / "SOURCE_GATE_CURRENT_POINTER.json"), "current_pointer_candidate_sha256": current_files, "immutable_output_sha256": immutable, "commit_pointer_written_last": True, "scientific_evidence_increased_by_commit_pointer": False}
    transaction_path = OUTPUT / transition_name
    atomic(transaction_path, jb(transaction))
    commit = json.loads((OUTPUT / "CURRENT_STATE_TRANSACTION_POINTER.json").read_text(encoding="utf-8"))
    commit.update({"schema_version": "lifetwin.current_state_transaction_pointer.v2.a35r1.isu_running", "transition_id": transaction["transition_id"], "transaction_manifest": transition_name, "transaction_manifest_sha256": sha(transaction_path), "current_files_sha256": current_files, "immutable_output_sha256": immutable, "source_gate_pointer_sha256": sha(OUTPUT / "SOURCE_GATE_CURRENT_POINTER.json"), "scientific_evidence_increased_by_commit_pointer": False})
    atomic(OUTPUT / "CURRENT_STATE_TRANSACTION_POINTER.json", jb(commit))


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--status", choices=("running",), required=True)
    parser.add_argument("--run-id", default="ISU_P100_DELAYED_ENTRY_RECERTIFICATION_V2_1_A35R1_A1")
    args = parser.parse_args()
    transition_running(args.run_id)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
