from __future__ import annotations

from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path

ROOT = Path("research/early_cycle_shift")
OUT = ROOT / "q1_v2_outputs"
PROTO = ROOT / "q1_protocol_v2"
RUN_ID = "FARASIS_A40_MEASUREMENT_CONSTRUCT_GATE_V2_1_A1"
STATE_NAME = "CURRENT_RESEARCH_STATE_V2_1_A35R1_FARASIS_A40_RUNNING_20260826.json"
EXEC_NAME = "CURRENT_EXECUTION_STATUS_V2_1_A35R1_FARASIS_A40_RUNNING_20260826.json"
ENDPOINT_NAME = "CURRENT_ENDPOINT_RECERTIFICATION_STATUS_V2_1_A35R1_FARASIS_A40_RUNNING_20260826.json"
SOURCE_NAME = "CURRENT_SOURCE_GATE_STATUS_V2_1_A35R1_FARASIS_A40_RUNNING_20260826.json"


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def dump(value: object) -> bytes:
    return (json.dumps(value, ensure_ascii=False, indent=2, sort_keys=True) + "\n").encode("utf-8")


def atomic(path: Path, payload: bytes) -> None:
    temporary = path.with_name(path.name + ".tmp"); temporary.write_bytes(payload); os.replace(temporary, path)


def current(pointer_name: str, field: str = "current_status_json") -> dict:
    pointer = json.loads((OUT / pointer_name).read_text(encoding="utf-8")); return json.loads((OUT / pointer[field]).read_text(encoding="utf-8"))


def main() -> int:
    now = datetime.now(timezone.utc).astimezone().isoformat()
    state = current("CURRENT_RESEARCH_STATE_POINTER.json", "current_state_json"); execution = current("EXECUTION_STATUS_CURRENT_POINTER.json"); endpoint = current("ENDPOINT_RECERTIFICATION_CURRENT_POINTER.json"); source = current("SOURCE_GATE_CURRENT_POINTER.json")
    if any(value.get("in_flight_execution") is not None for value in (state, execution, endpoint, source)):
        raise RuntimeError("another execution is already in flight")
    slot = {"run_id": RUN_ID, "status": "running", "started_at": now}
    evidence = {"run_id": RUN_ID, "computation_status": "running", "scientific_support_gate_status": "not_evaluated", "payload_access": False, "individual_rows_persisted": False, "endpoint_events_created": False, "support_or_model_count_increment": 0, "training_authorized": False}
    for value in (state, execution, endpoint, source):
        value.update({"in_flight_execution": slot, "latest_completed_execution": "FARASIS_A39_COORDINATE_AUDIT_V2_1_A1", "next_fixed_source": "FARASIS_COMMERCIAL_NMC", "next_fixed_run_id": RUN_ID, "status_time": now})
    state.update({"schema_version": "lifetwin.current_research_state.v2.1.a35r1.farasis_a40_running", "state": "A35R1_farasis_a40_measurement_construct_running", "Farasis_A40_measurement_construct_execution": evidence})
    execution.update({"schema_version": "lifetwin.execution_status.v2.1.a35r1.farasis_a40_running", "execution_status": "farasis_a40_measurement_construct_running", "Farasis_A40_measurement_construct_execution": evidence, "training_authorized": False, "holdout_numeric_access_authorized": False, "holdout_scoring_authorized": False})
    endpoint.update({"schema_version": "lifetwin.endpoint_recertification_status.v2.1.a35r1.farasis_a40_running", "endpoint_status": "A35R1_farasis_a40_measurement_construct_running", "Farasis_A40_measurement_construct_execution": evidence, "corrected_endpoint_model_ready_development_families": 0, "interval_internal_holdout_families": 0, "training_authorized": False})
    source.update({"schema_version": "lifetwin.current_source_gate_status.v2.1.a35r1.farasis_a40_running", "Farasis_A40_measurement_construct_execution": evidence, "Farasis_measurement_construct_pending": False, "scientific_evidence_increased_by_pointer_update": False})
    entries = [(STATE_NAME, state, "# A35R1 current state | Farasis A40 running\n\n- A40 is a metadata-only measurement-construct decision; no raw payload or workbook access.\n"), (EXEC_NAME, execution, "# A35R1 execution status | Farasis A40 running\n\n- A40 is in flight; no terminal result exists yet.\n"), (ENDPOINT_NAME, endpoint, "# A35R1 endpoint status | A40 running\n\n- A40 cannot create endpoints or support counts.\n"), (SOURCE_NAME, source, "# A35R1 source gate | Farasis A40 running\n\n- Source counts remain unchanged.\n")]
    for name, value, md in entries:
        atomic(OUT / name, dump(value)); atomic(OUT / (name[:-5] + ".md"), md.encode("utf-8"))
    for pointer_name, field, md_field, name in [("CURRENT_RESEARCH_STATE_POINTER.json", "current_state_json", "current_state_markdown", STATE_NAME), ("EXECUTION_STATUS_CURRENT_POINTER.json", "current_status_json", "current_status_markdown", EXEC_NAME), ("ENDPOINT_RECERTIFICATION_CURRENT_POINTER.json", "current_status_json", "current_status_markdown", ENDPOINT_NAME), ("SOURCE_GATE_CURRENT_POINTER.json", "current_status_json", "current_status_markdown", SOURCE_NAME)]:
        path = OUT / pointer_name; pointer = json.loads(path.read_text(encoding="utf-8")); pointer[field] = name; pointer[md_field] = name[:-5] + ".md"; pointer["execution_status"] = "farasis_a40_measurement_construct_running"; pointer["in_flight_execution"] = slot; pointer["sha256"] = {name: sha(OUT / name), name[:-5] + ".md": sha(OUT / (name[:-5] + ".md"))}; pointer["scientific_evidence_increased_by_pointer_update"] = False; atomic(path, dump(pointer))
    protocol_path = PROTO / "PROTOCOL_CURRENT_POINTER.json"; protocol = json.loads(protocol_path.read_text(encoding="utf-8")); protocol.update({"current_state_status": "farasis_a40_measurement_construct_running", "execution_status": "farasis_a40_measurement_construct_running", "current_state_transition_id": "A35R1_FARASIS_A40_RUNNING_20260826", "in_flight_execution": slot, "latest_completed_execution": "FARASIS_A39_COORDINATE_AUDIT_V2_1_A1", "latest_terminal_attempt": "FARASIS_A39_COORDINATE_AUDIT_V2_1_A1", "next_fixed_source": "FARASIS_COMMERCIAL_NMC", "next_fixed_run_id": RUN_ID, "scientific_evidence_increased_by_pointer_update": False}); atomic(protocol_path, dump(protocol))
    status = f"# LifeTwin A35R1 当前状态｜Farasis A40 测量构念门运行中\n\n状态时间：`{now}`\n\n- 唯一当前运行：`{RUN_ID}`；只读取 A39 聚合、A37R2 schema 和已固定的处理代码/说明元数据，不读取 raw payload、workbook 或个体行。\n- A40 只决定 physical-cycle/p100 路线、EFC/time 独立路线或排除，不生成端点和模型结果；support/comparable/model-ready 增量 0。\n- 当前唯一支持合格来源家族 4 个；A35R1 本代 3 个；模型就绪 0 个；区间内部留出 0 个。训练、预测承诺、留出访问和留出评分仍为 No-Go；JCR Q1 仍未达到。\n\nq1_v2_current_effective_protocol = a35r1_\nq1_v2_latest_completed_execution = FARASIS_A39_COORDINATE_AUDIT_V2_1_A1_\nq1_v2_in_flight_execution = FARASIS_A40_MEASUREMENT_CONSTRUCT_GATE_V2_1_A1_running_\ncurrent_evidence_map = research/early_cycle_shift/reproducibility/CURRENT_EVIDENCE_MAP_POINTER.json\n"
    atomic(ROOT / "CURRENT_STATUS.md", status.encode("utf-8")); print(json.dumps({"execution_status": "farasis_a40_measurement_construct_running", "run_id": RUN_ID, "started_at": now}, ensure_ascii=False, indent=2)); return 0


if __name__ == "__main__":
    raise SystemExit(main())
