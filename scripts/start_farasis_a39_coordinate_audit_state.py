"""Atomically mark A39 as the single in-flight Farasis diagnostic."""

from __future__ import annotations

from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path

ROOT = Path("research/early_cycle_shift")
OUT = ROOT / "q1_v2_outputs"
PROTO = ROOT / "q1_protocol_v2"
RUN_ID = "FARASIS_A39_COORDINATE_AUDIT_V2_1_A1"
RUN_BASENAME = "farasis39a1"
STATE_NAME = "CURRENT_RESEARCH_STATE_V2_1_A35R1_FARASIS_A39_RUNNING_20260826.json"
EXEC_NAME = "CURRENT_EXECUTION_STATUS_V2_1_A35R1_FARASIS_A39_RUNNING_20260826.json"
ENDPOINT_NAME = "CURRENT_ENDPOINT_RECERTIFICATION_STATUS_V2_1_A35R1_FARASIS_A39_RUNNING_20260826.json"
SOURCE_NAME = "CURRENT_SOURCE_GATE_STATUS_V2_1_A35R1_FARASIS_A39_RUNNING_20260826.json"


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def dump(value: object) -> bytes:
    return (json.dumps(value, ensure_ascii=False, indent=2, sort_keys=True) + "\n").encode("utf-8")


def atomic(path: Path, payload: bytes) -> None:
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_bytes(payload)
    os.replace(tmp, path)


def load_current(pointer_name: str, field: str = "current_status_json") -> dict:
    pointer = json.loads((OUT / pointer_name).read_text(encoding="utf-8"))
    return json.loads((OUT / pointer[field]).read_text(encoding="utf-8"))


def main() -> int:
    now = datetime.now(timezone.utc).astimezone().isoformat()
    state = load_current("CURRENT_RESEARCH_STATE_POINTER.json", "current_state_json")
    execution = load_current("EXECUTION_STATUS_CURRENT_POINTER.json")
    endpoint = load_current("ENDPOINT_RECERTIFICATION_CURRENT_POINTER.json")
    source = load_current("SOURCE_GATE_CURRENT_POINTER.json")
    for value in (state, execution, endpoint, source):
        if value.get("in_flight_execution") is not None:
            raise RuntimeError("another A35R1 execution is already in flight")
    slot = {"run_id": RUN_ID, "basename": RUN_BASENAME, "status": "running", "started_at": now}
    evidence = {
        "run_id": RUN_ID,
        "basename": RUN_BASENAME,
        "computation_status": "running",
        "scientific_support_gate_status": "not_evaluated",
        "individual_rows_persisted": False,
        "endpoint_events_created": False,
        "support_or_model_count_increment": 0,
        "training_authorized": False,
    }
    for value in (state, execution, endpoint, source):
        value["in_flight_execution"] = slot
        value["latest_completed_execution"] = "FARASIS_A38_RAW_SEMANTICS_PILOT_V2_1_A1"
        value["next_fixed_source"] = "FARASIS_COMMERCIAL_NMC"
        value["next_fixed_run_id"] = RUN_ID
        value["status_time"] = now
    state.update({"schema_version": "lifetwin.current_research_state.v2.1.a35r1.farasis_a39_running", "state": "A35R1_farasis_a39_coordinate_audit_running", "Farasis_A39_coordinate_audit_execution": evidence, "scientific_evidence_increased_by_state_transition_mechanics": False})
    execution.update({"schema_version": "lifetwin.execution_status.v2.1.a35r1.farasis_a39_running", "execution_status": "farasis_a39_coordinate_audit_running", "Farasis_A39_coordinate_audit_execution": evidence, "training_authorized": False, "holdout_numeric_access_authorized": False, "holdout_scoring_authorized": False})
    endpoint.update({"schema_version": "lifetwin.endpoint_recertification_status.v2.1.a35r1.farasis_a39_running", "endpoint_status": "A35R1_farasis_a39_coordinate_audit_running", "Farasis_A39_coordinate_audit_execution": evidence, "corrected_endpoint_model_ready_development_families": 0, "interval_internal_holdout_families": 0, "training_authorized": False})
    source.update({"schema_version": "lifetwin.current_source_gate_status.v2.1.a35r1.farasis_a39_running", "Farasis_A39_coordinate_audit_execution": evidence, "Farasis_coordinate_audit_pending": False, "scientific_evidence_increased_by_pointer_update": False})
    source["counts"] = dict(source["counts"])
    source["counts"].update({"support_qualified_development_families": 4, "unique_support_qualified_source_families": 4, "current_generation_support_qualified_source_families": 3, "analysis_eligible_comparable_development_families": 3, "corrected_endpoint_model_ready_development_families": 0, "interval_internal_holdout_families": 0})
    entries = [
        (STATE_NAME, state, "# A35R1 current state | Farasis A39 running\n\n- A39 is the sole in-flight computation. It is an aggregate coordinate diagnostic over the eight A38 representatives; no endpoint or support count is allowed.\n"),
        (EXEC_NAME, execution, "# A35R1 execution status | Farasis A39 running\n\n- A39 has started; no COMPLETE/FAILED result exists yet.\n"),
        (ENDPOINT_NAME, endpoint, "# A35R1 endpoint status | A39 running\n\n- No Farasis endpoint events or model-ready increment can be produced by A39.\n"),
        (SOURCE_NAME, source, "# A35R1 source gate | Farasis A39 running\n\n- Four unique support families, three current-generation support computations, zero model-ready, zero holdout.\n"),
    ]
    for name, value, md in entries:
        atomic(OUT / name, dump(value))
        atomic(OUT / (name[:-5] + ".md"), md.encode("utf-8"))
    for pointer_name, field, md_field, name in [
        ("CURRENT_RESEARCH_STATE_POINTER.json", "current_state_json", "current_state_markdown", STATE_NAME),
        ("EXECUTION_STATUS_CURRENT_POINTER.json", "current_status_json", "current_status_markdown", EXEC_NAME),
        ("ENDPOINT_RECERTIFICATION_CURRENT_POINTER.json", "current_status_json", "current_status_markdown", ENDPOINT_NAME),
        ("SOURCE_GATE_CURRENT_POINTER.json", "current_status_json", "current_status_markdown", SOURCE_NAME),
    ]:
        path = OUT / pointer_name
        pointer = json.loads(path.read_text(encoding="utf-8"))
        pointer[field] = name
        pointer[md_field] = name[:-5] + ".md"
        pointer["execution_status"] = "farasis_a39_coordinate_audit_running"
        pointer["in_flight_execution"] = slot
        pointer["sha256"] = {name: sha(OUT / name), name[:-5] + ".md": sha(OUT / (name[:-5] + ".md"))}
        pointer["scientific_evidence_increased_by_pointer_update"] = False
        atomic(path, dump(pointer))
    protocol_path = PROTO / "PROTOCOL_CURRENT_POINTER.json"
    protocol = json.loads(protocol_path.read_text(encoding="utf-8"))
    protocol.update({"current_state_status": "farasis_a39_coordinate_audit_running", "execution_status": "farasis_a39_coordinate_audit_running", "current_state_transition_id": "A35R1_FARASIS_A39_RUNNING_20260826", "in_flight_execution": slot, "next_fixed_source": "FARASIS_COMMERCIAL_NMC", "next_fixed_run_id": RUN_ID, "latest_completed_execution": "FARASIS_A38_RAW_SEMANTICS_PILOT_V2_1_A1", "latest_terminal_attempt": "FARASIS_A38_RAW_SEMANTICS_PILOT_V2_1_A1", "scientific_evidence_increased_by_pointer_update": False})
    atomic(protocol_path, dump(protocol))
    status = f"# LifeTwin A35R1 当前状态｜Farasis A39 坐标审计运行中\n\n状态时间：`{now}`\n\n- 唯一当前运行：`{RUN_ID}`；仅对 A38 已选的 8 个 Farasis 代表文件做聚合坐标诊断。\n- A39 不生成 p100/L80、风险集、事件、支持门或模型结果；support/comparable/model-ready 增量均为 0。\n- 当前唯一支持合格来源家族 4 个；A35R1 本代支持计算 3 个；校正后模型就绪 0 个；区间内部留出 0 个。\n- 训练、预测承诺、留出访问和留出评分仍为 No-Go；JCR Q1 仍未达到。\n\nq1_v2_current_effective_protocol = a35r1_\nq1_v2_latest_completed_execution = FARASIS_A38_RAW_SEMANTICS_PILOT_V2_1_A1_\nq1_v2_in_flight_execution = FARASIS_A39_COORDINATE_AUDIT_V2_1_A1_running_\ncurrent_evidence_map = research/early_cycle_shift/reproducibility/CURRENT_EVIDENCE_MAP_POINTER.json\n"
    atomic(ROOT / "CURRENT_STATUS.md", status.encode("utf-8"))
    print(json.dumps({"execution_status": "farasis_a39_coordinate_audit_running", "run_id": RUN_ID, "started_at": now}, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
