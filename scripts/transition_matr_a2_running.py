"""Atomically open the one-time MATR nominal-reference A2 execution."""

from __future__ import annotations

from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path


ROOT = Path("research/early_cycle_shift")
OUT = ROOT / "q1_v2_outputs"
RUN_ID = "MATR_P100_DELAYED_ENTRY_RECERTIFICATION_V2_1_A35R1_A2"
RUN_BASENAME = "matr35r1a2"
STATE_NAME = "CURRENT_RESEARCH_STATE_V2_1_A35R1_MATR_A2_RUNNING_20260826.json"
EXEC_NAME = "CURRENT_EXECUTION_STATUS_V2_1_A35R1_MATR_A2_RUNNING_20260826.json"
ENDPOINT_NAME = "CURRENT_ENDPOINT_RECERTIFICATION_STATUS_V2_1_A35R1_MATR_A2_RUNNING_20260826.json"
SOURCE_NAME = "CURRENT_SOURCE_GATE_STATUS_V2_1_A35R1_MATR_A2_RUNNING_20260826.json"


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def jb(value: object) -> bytes:
    return (json.dumps(value, ensure_ascii=False, indent=2, sort_keys=True) + "\n").encode("utf-8")


def atomic(path: Path, data: bytes) -> None:
    temporary = path.with_name(path.name + ".tmp")
    temporary.write_bytes(data)
    os.replace(temporary, path)


def read_current(pointer_name: str, field: str) -> dict:
    pointer = json.loads((OUT / pointer_name).read_text(encoding="utf-8"))
    return json.loads((OUT / pointer[field]).read_text(encoding="utf-8"))


def main() -> int:
    state = read_current("CURRENT_RESEARCH_STATE_POINTER.json", "current_state_json")
    if state.get("state") != "A35R1_matr_a1_reference_inconsistent_matr_a2_pending":
        raise RuntimeError("MATR A2 can only open from the immutable A1 inconsistency state")
    if state.get("in_flight_execution") is not None:
        raise RuntimeError("an execution is already in flight")
    now = datetime.now(timezone.utc).astimezone().isoformat()
    inflight = {"run_id": RUN_ID, "run_basename": RUN_BASENAME, "started_at": now, "status": "running"}

    research = dict(state)
    research.update({
        "schema_version": "lifetwin.current_research_state.v2.1.a35r1.matr_a2_running",
        "state": "A35R1_matr_a2_running",
        "status_time": now,
        "in_flight_execution": inflight,
        "latest_completed_execution": "MATR_P100_DELAYED_ENTRY_RECERTIFICATION_V2_1_A35R1_A1",
        "latest_terminal_attempt": "ISU_P100_DELAYED_ENTRY_RECERTIFICATION_V2_1_A35R1_A1",
        "next_fixed_source": "MATR_A123_FASTCHARGE",
        "next_fixed_run_id": RUN_ID,
        "support_qualified_development_families": 4,
        "scientific_evidence_increased_by_state_transition_mechanics": False,
    })

    execution = read_current("EXECUTION_STATUS_CURRENT_POINTER.json", "current_status_json")
    execution.update({
        "schema_version": "lifetwin.execution_status.v2.1.a35r1.matr_a2_running",
        "execution_status": "matr_a2_running",
        "status_time": now,
        "in_flight_execution": inflight,
        "latest_completed_execution": "MATR_P100_DELAYED_ENTRY_RECERTIFICATION_V2_1_A35R1_A1",
        "latest_terminal_attempt": "ISU_P100_DELAYED_ENTRY_RECERTIFICATION_V2_1_A35R1_A1",
        "next_fixed_source": "MATR_A123_FASTCHARGE",
        "next_fixed_run_id": RUN_ID,
        "remaining_fixed_source_order": ["MATR_A123_FASTCHARGE", "UCONN_ISU_ILCC_AGING"],
        "support_qualified_development_families": 4,
        "same_run_id_retry_resume_or_overwrite": False,
    })

    endpoint = read_current("ENDPOINT_RECERTIFICATION_CURRENT_POINTER.json", "current_status_json")
    endpoint["schema_version"] = "lifetwin.endpoint_recertification_status.v2.1.a35r1.matr_a2_running"
    endpoint.update({"status_time": now, "endpoint_status": "A35R1_matr_a2_running", "source_endpoint_recertification_execution_authorized": True})
    endpoint["source_status"] = {
        "MATR_A123_FASTCHARGE": {
            "computation_status": "running",
            "scientific_support_gate_status": "not_evaluated",
            "analysis_eligible_comparable_family_increment": 0,
            "corrected_model_ready_family_increment": 0,
            "measurement_comparability_status": "pending_nominal_reference_a2",
            "common_schedule_sensitivity_executed": False,
            "planned_schedule_provenance": "not_established_by_candidate_adapter",
        },
        "MICHIGAN_BATTERY_LAB_NMC": {
            "computation_status": "completed",
            "scientific_support_gate_status": "passed_support_gate",
            "primary_at_risk": 40, "primary_interval_events": 40, "primary_right_censored": 0,
            "analysis_eligible_comparable_family_increment": 0,
            "corrected_model_ready_family_increment": 0,
            "measurement_comparability_status": "blocked_pending_schedule_and_construct_sensitivity",
            "common_schedule_sensitivity_executed": False,
        },
        "UCONN_ISU_ILCC_AGING": {
            "computation_status": "failed_execution_before_payload_access",
            "scientific_support_gate_status": "not_evaluable_execution_failure",
            "analysis_eligible_comparable_family_increment": 0,
            "corrected_model_ready_family_increment": 0,
            "measurement_comparability_status": "not_evaluated",
        },
    }

    source = read_current("SOURCE_GATE_CURRENT_POINTER.json", "current_status_json")
    source.update({
        "schema_version": "lifetwin.current_source_gate_status.v2.1.a35r1.matr_a2_running",
        "status_time": now,
        "counts": {**source.get("counts", {}), "support_qualified_development_families": 4},
        "MATR_A35R1_A2_execution": {"run_id": RUN_ID, "computation_status": "running", "scientific_gate_status": "not_evaluated", "support_count_increment": 0, "analysis_eligible_comparable_increment": 0, "model_ready_increment": 0},
        "MATR_A35R1_A2_pending": False,
        "scientific_evidence_increased_by_pointer_update": False,
    })

    protocol_path = ROOT / "q1_protocol_v2/PROTOCOL_CURRENT_POINTER.json"
    protocol = json.loads(protocol_path.read_text(encoding="utf-8"))
    transition_id = "A35R1_MATR_A2_RUNNING_20260826"
    protocol.update({
        "current_state_status": "matr_a2_running",
        "current_state_transition_id": transition_id,
        "execution_status": "matr_a2_running",
        "in_flight_execution": inflight,
        "next_fixed_source": "MATR_A123_FASTCHARGE",
        "next_fixed_run_id": RUN_ID,
        "latest_completed_execution": "MATR_P100_DELAYED_ENTRY_RECERTIFICATION_V2_1_A35R1_A1",
        "latest_terminal_attempt": "ISU_P100_DELAYED_ENTRY_RECERTIFICATION_V2_1_A35R1_A1",
        "scientific_evidence_increased_by_pointer_update": False,
    })

    entries = [
        (STATE_NAME, research, "# A35R1 current state | MATR A2 running\n\n- MATR A2 is the one-time nominal-1.1-Ah forward correction.\n- Computation is running; no endpoint result or support claim is available yet.\n- A1 reference inconsistency and ISU A1 execution failure remain immutable.\n"),
        (EXEC_NAME, execution, "# A35R1 execution status | MATR A2 running\n\n- A2 is running under a single-use reservation.\n- This status is computation-only and is not a scientific result.\n"),
        (ENDPOINT_NAME, endpoint, "# A35R1 endpoint status | MATR A2 running\n\n- MATR endpoint recertification is in flight; no count is published yet.\n"),
        (SOURCE_NAME, source, "# A35R1 source gate | MATR A2 running\n\n- Support-qualified count remains 4 until A2 closes. Comparable/model-ready increments remain 0.\n"),
    ]
    for name, value, md in entries:
        atomic(OUT / name, jb(value)); atomic(OUT / (name[:-5] + ".md"), md.encode("utf-8"))
    pointer_specs = [
        ("CURRENT_RESEARCH_STATE_POINTER.json", "current_state_json", "current_state_markdown", STATE_NAME),
        ("EXECUTION_STATUS_CURRENT_POINTER.json", "current_status_json", "current_status_markdown", EXEC_NAME),
        ("ENDPOINT_RECERTIFICATION_CURRENT_POINTER.json", "current_status_json", "current_status_markdown", ENDPOINT_NAME),
        ("SOURCE_GATE_CURRENT_POINTER.json", "current_status_json", "current_status_markdown", SOURCE_NAME),
    ]
    for pointer_file, json_field, md_field, name in pointer_specs:
        path = OUT / pointer_file; pointer = json.loads(path.read_text(encoding="utf-8"))
        md_name = name[:-5] + ".md"
        pointer[json_field] = name; pointer[md_field] = md_name; pointer["execution_status"] = "matr_a2_running"; pointer["in_flight_execution"] = inflight; pointer["sha256"] = {name: sha(OUT / name), md_name: sha(OUT / md_name)}; pointer["scientific_evidence_increased_by_pointer_update"] = False
        atomic(path, jb(pointer))
    atomic(protocol_path, jb(protocol))
    atomic(ROOT / "CURRENT_STATUS.md", (f"# LifeTwin A35R1 当前状态｜MATR A2 正在运行\n\n状态时间：`{now}`\n\n- MATR A1 已因代码/元数据 reference rule 不一致永久隔离，不用于当前科学主张。\n- MATR A2 正在以 nominal 1.1 Ah 全链路重认证；当前仅有计算进程，无终态结果。\n- ISU A1 是执行器失败，不是零事件或科学门失败。\n- 当前支持合格来源 4 个，历史可比来源 3 个，校正后模型就绪来源 0 个，区间内部留出 0 个。\n- 训练、预测承诺、留出数值访问和评分仍为 No-Go；JCR Q1 仍未达到。\n\nq1_v2_current_effective_protocol = a35r1_\nq1_v2_latest_completed_execution = matr_a1_reference_inconsistent_historical_\nq1_v2_latest_terminal_attempt = isu_a1_execution_failure_\nq1_v2_in_flight_execution = matr_a2_running_\n").encode("utf-8"))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
