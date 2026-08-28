from __future__ import annotations

from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path


ROOT = Path("research/early_cycle_shift")
OUT = ROOT / "q1_v2_outputs"
PROTO = ROOT / "q1_protocol_v2"
STATUS = "nasa_a43r1_running"
RUN_ID = "NASA_AMES_ORDINARY_AGEING_NUMERIC_QUALIFICATION_A43R1_V2_1_A1"
STATE_NAME = "CURRENT_RESEARCH_STATE_V2_1_A35R1_NASA_A43R1_RUNNING_20260826.json"
EXEC_NAME = "CURRENT_EXECUTION_STATUS_V2_1_A35R1_NASA_A43R1_RUNNING_20260826.json"
ENDPOINT_NAME = "CURRENT_ENDPOINT_RECERTIFICATION_STATUS_V2_1_A35R1_NASA_A43R1_RUNNING_20260826.json"
SOURCE_NAME = "CURRENT_SOURCE_GATE_STATUS_V2_1_A35R1_NASA_A43R1_RUNNING_20260826.json"


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def dump(value: object) -> bytes:
    return (json.dumps(value, ensure_ascii=False, indent=2, sort_keys=True) + "\n").encode("utf-8")


def atomic(path: Path, payload: bytes) -> None:
    temporary = path.with_name(path.name + ".tmp")
    temporary.write_bytes(payload)
    os.replace(temporary, path)


def current(pointer_name: str, field: str) -> tuple[dict, dict]:
    pointer_path = OUT / pointer_name
    pointer = json.loads(pointer_path.read_text(encoding="utf-8"))
    return pointer, json.loads((OUT / pointer[field]).read_text(encoding="utf-8"))


def main() -> int:
    now = datetime.now(timezone.utc).astimezone().isoformat()
    research_pointer, research = current("CURRENT_RESEARCH_STATE_POINTER.json", "current_state_json")
    execution_pointer, execution = current("EXECUTION_STATUS_CURRENT_POINTER.json", "current_status_json")
    endpoint_pointer, endpoint = current("ENDPOINT_RECERTIFICATION_CURRENT_POINTER.json", "current_status_json")
    source_pointer, source = current("SOURCE_GATE_CURRENT_POINTER.json", "current_status_json")
    evidence = dict(research.get("NASA_A43R1_numeric_qualification", {}))
    evidence.update({"run_id": RUN_ID, "numeric_access_started": True, "endpoint_events_created": False, "support_or_model_count_increment": 0})
    for value in (research, execution, endpoint, source):
        value["status_time"] = now
        value["execution_status"] = STATUS
        value["in_flight_execution"] = {"run_id": RUN_ID, "pid": None, "started_at": now, "output_dir": "research/early_cycle_shift/q1_v2_outputs/nasa_a43r1a1", "scientific_status": "not_evaluated_running"}
        value["latest_completed_execution"] = "NASA_AMES_RANDOM_WALK_COORDINATE_ENDPOINT_A42R1_V2_1_A1"
        value["latest_terminal_attempt"] = "NASA_AMES_RANDOM_WALK_COORDINATE_ENDPOINT_A42R1_V2_1_A1"
        value["next_fixed_source"] = "NASA_AMES_18650"
        value["next_fixed_run_id"] = RUN_ID
        value["scientific_evidence_increased_by_pointer_update"] = False
    research.update({"schema_version": "lifetwin.current_research_state.v2.1.a35r1.nasa_a43r1_running", "state": STATUS, "NASA_A43R1_numeric_qualification": evidence})
    execution.update({"schema_version": "lifetwin.execution_status.v2.1.a35r1.nasa_a43r1_running", "execution_status": STATUS, "NASA_A43R1_numeric_qualification": evidence, "training_authorized": False, "prediction_commitment_authorized": False, "holdout_numeric_access_authorized": False, "holdout_scoring_authorized": False})
    endpoint.update({"schema_version": "lifetwin.endpoint_recertification_status.v2.1.a35r1.nasa_a43r1_running", "endpoint_status": "A35R1_nasa_a43r1_running", "NASA_A43R1_numeric_qualification": evidence, "corrected_endpoint_model_ready_development_families": 0, "interval_internal_holdout_families": 0, "training_authorized": False})
    source.update({"schema_version": "lifetwin.current_source_gate_status.v2.1.a35r1.nasa_a43r1_running", "current_snapshot_status": STATUS, "execution_status": STATUS, "NASA_A43R1_numeric_qualification": evidence})
    for name, value in ((STATE_NAME, research), (EXEC_NAME, execution), (ENDPOINT_NAME, endpoint), (SOURCE_NAME, source)):
        atomic(OUT / name, dump(value))
        atomic(OUT / (name[:-5] + ".md"), f"# A35R1 current status | A43R1 running\n\n- A43R1 numeric qualification is running in a prior-exposed development-only route.\n- No model, LODO, holdout, or performance claim is available.\n".encode("utf-8"))
    for pointer, json_field, md_field, name in ((research_pointer, "current_state_json", "current_state_markdown", STATE_NAME), (execution_pointer, "current_status_json", "current_status_markdown", EXEC_NAME), (endpoint_pointer, "current_status_json", "current_status_markdown", ENDPOINT_NAME), (source_pointer, "current_status_json", "current_status_markdown", SOURCE_NAME)):
        pointer[json_field] = name
        pointer[md_field] = name[:-5] + ".md"
        pointer["execution_status"] = STATUS
        pointer["in_flight_execution"] = {"run_id": RUN_ID, "pid": None, "started_at": now}
        pointer["sha256"] = {name: sha(OUT / name), name[:-5] + ".md": sha(OUT / (name[:-5] + ".md"))}
        pointer["scientific_evidence_increased_by_pointer_update"] = False
    atomic(OUT / "CURRENT_RESEARCH_STATE_POINTER.json", dump(research_pointer))
    atomic(OUT / "EXECUTION_STATUS_CURRENT_POINTER.json", dump(execution_pointer))
    atomic(OUT / "ENDPOINT_RECERTIFICATION_CURRENT_POINTER.json", dump(endpoint_pointer))
    atomic(OUT / "SOURCE_GATE_CURRENT_POINTER.json", dump(source_pointer))
    protocol_pointer_path = PROTO / "PROTOCOL_CURRENT_POINTER.json"
    protocol_pointer = json.loads(protocol_pointer_path.read_text(encoding="utf-8"))
    protocol_pointer.update({"current_state_status": STATUS, "execution_status": STATUS, "in_flight_execution": {"run_id": RUN_ID, "pid": None, "started_at": now}, "latest_completed_execution": "NASA_AMES_RANDOM_WALK_COORDINATE_ENDPOINT_A42R1_V2_1_A1", "latest_terminal_attempt": "NASA_AMES_RANDOM_WALK_COORDINATE_ENDPOINT_A42R1_V2_1_A1", "next_fixed_source": "NASA_AMES_18650", "next_fixed_run_id": RUN_ID, "scientific_evidence_increased_by_pointer_update": False})
    atomic(protocol_pointer_path, dump(protocol_pointer))
    atomic(ROOT / "CURRENT_STATUS.md", f"# LifeTwin A35R1 当前状态｜A43R1 NASA ordinary-ageing 数值资格运行中\n\n状态时间：`{now}`\n\n- A43R1 正在读取 D:/LFPData/5. Battery Data Set 的 34 个去重 ordinary-ageing MAT 电芯；随机负载 campaign 排除。\n- 只输出聚合支持流量，不训练、不预测、不打开 Tongji 个体真值。\n- 运行期间不得把中间文件解释为事件、支持或模型结果。\n- 当前 corrected model-ready=0、interval holdout=0；JCR Q1 仍未达到。\n".encode("utf-8"))
    print(json.dumps({"execution_status": STATUS, "run_id": RUN_ID, "started_at": now}, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
