from __future__ import annotations

from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path


ROOT = Path("research/early_cycle_shift")
OUT = ROOT / "q1_v2_outputs"
PROTO = ROOT / "q1_protocol_v2"
RUN = OUT / "d_lfpdata_selection_a41a1" / "d_lfpdata_selection_a41a1"
AGGREGATE = RUN / "source_selection_aggregate.json"
COMPLETE = RUN / "COMPLETE.json"
RUN_ID = "D_LFPDATA_SOURCE_SELECTION_V2_1_A1"
NEXT_RUN = "NASA_AMES_RANDOM_WALK_COORDINATE_ENDPOINT_A42_V2_1_A1"
STATE_NAME = "CURRENT_RESEARCH_STATE_V2_1_A35R1_D_LFPDATA_A41_COMPLETE_20260826.json"
EXEC_NAME = "CURRENT_EXECUTION_STATUS_V2_1_A35R1_D_LFPDATA_A41_COMPLETE_20260826.json"
ENDPOINT_NAME = "CURRENT_ENDPOINT_RECERTIFICATION_STATUS_V2_1_A35R1_D_LFPDATA_A41_COMPLETE_20260826.json"
SOURCE_NAME = "CURRENT_SOURCE_GATE_STATUS_V2_1_A35R1_D_LFPDATA_A41_COMPLETE_20260826.json"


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
    if not AGGREGATE.is_file() or not COMPLETE.is_file():
        raise RuntimeError("A41 terminal evidence missing")
    aggregate = json.loads(AGGREGATE.read_text(encoding="utf-8"))
    if aggregate.get("run_id") != RUN_ID or aggregate.get("source_family_id") != "NASA_AMES_18650":
        raise RuntimeError("A41 selection identity invalid")
    if aggregate.get("support_or_model_count_increment") != 0 or aggregate.get("payload_bytes_opened") is not False:
        raise RuntimeError("A41 boundary invalid")
    now = datetime.now(timezone.utc).astimezone().isoformat()
    state = current("CURRENT_RESEARCH_STATE_POINTER.json", "current_state_json")
    execution = current("EXECUTION_STATUS_CURRENT_POINTER.json")
    endpoint = current("ENDPOINT_RECERTIFICATION_CURRENT_POINTER.json")
    source = current("SOURCE_GATE_CURRENT_POINTER.json")
    evidence = {
        "run_id": RUN_ID,
        "aggregate_path": str(AGGREGATE).replace("\\", "/"),
        "aggregate_sha256": sha(AGGREGATE),
        "complete_path": str(COMPLETE).replace("\\", "/"),
        "complete_sha256": sha(COMPLETE),
        "source_family_id": "NASA_AMES_18650",
        "selection_status": aggregate["selection_status"],
        "candidate_role": aggregate["candidate_role"],
        "payload_bytes_opened": False,
        "individual_rows_opened": False,
        "numeric_or_endpoint_values_opened": False,
        "support_gate_evaluated": False,
        "measurement_comparability_evaluated": False,
        "endpoint_events_created": False,
        "support_or_model_count_increment": 0,
        "analysis_eligible_comparable_family_increment": 0,
        "model_ready_family_increment": 0,
        "holdout_family_increment": 0,
        "next_run_id": NEXT_RUN,
    }
    for value in (state, execution, endpoint, source):
        value["status_time"] = now
        value["in_flight_execution"] = None
        value["latest_completed_execution"] = RUN_ID
        value["latest_terminal_attempt"] = RUN_ID
        value["next_fixed_source"] = "NASA_AMES_18650"
        value["next_fixed_run_id"] = NEXT_RUN
        value["scientific_evidence_increased_by_state_transition_mechanics"] = False
        value["scientific_evidence_increased_by_pointer_update"] = False
    # Remove stale running labels from the prior Farasis transition while retaining history.
    for value in (state, execution, endpoint, source):
        for key in ("Farasis_A39_coordinate_audit_execution", "Farasis_A40_measurement_construct_execution"):
            old = value.get(key)
            if isinstance(old, dict):
                old["computation_status"] = "completed"
                old["terminal_status"] = "COMPLETE"
                old["superseded_by"] = None
    state.update({
        "schema_version": "lifetwin.current_research_state.v2.1.a35r1.d_lfpdata_a41_complete",
        "state": "A35R1_d_lfpdata_source_selection_complete_nasa_candidate",
        "D_LFPDATA_A41_source_selection_evidence": evidence,
        "D_LFPDATA_source_selection_pending": False,
        "D_LFPDATA_source_selection_status": "completed_nasa_development_candidate_selected",
    })
    execution.update({
        "schema_version": "lifetwin.execution_status.v2.1.a35r1.d_lfpdata_a41_complete",
        "execution_status": "d_lfpdata_source_selection_complete_nasa_candidate",
        "D_LFPDATA_A41_source_selection_evidence": evidence,
        "training_authorized": False,
        "prediction_commitment_authorized": False,
        "holdout_numeric_access_authorized": False,
        "holdout_scoring_authorized": False,
    })
    endpoint.update({
        "schema_version": "lifetwin.endpoint_recertification_status.v2.1.a35r1.d_lfpdata_a41_complete",
        "endpoint_status": "A35R1_d_lfpdata_source_selection_complete_nasa_candidate",
        "D_LFPDATA_A41_source_selection_evidence": evidence,
        "corrected_endpoint_model_ready_development_families": 0,
        "interval_internal_holdout_families": 0,
        "training_authorized": False,
    })
    source.update({
        "schema_version": "lifetwin.current_source_gate_status.v2.1.a35r1.d_lfpdata_a41_complete",
        "current_snapshot_status": "d_lfpdata_selection_complete_no_scientific_increment",
        "execution_status": "d_lfpdata_source_selection_complete_nasa_candidate",
        "D_LFPDATA_A41_source_selection_evidence": evidence,
        "D_LFPDATA_inventory_status": "completed_metadata_only",
        "D_LFPDATA_source_selection_pending": False,
        "D_LFPDATA_source_selection_status": "completed_nasa_development_candidate_selected",
        "latest_completed_execution": RUN_ID,
        "latest_terminal_attempt": RUN_ID,
    })
    source["counts"] = dict(source["counts"])
    source["counts"].update({
        "support_qualified_development_families": 4,
        "unique_support_qualified_source_families": 4,
        "current_generation_support_qualified_source_families": 3,
        "analysis_eligible_comparable_development_families": 3,
        "corrected_endpoint_model_ready_development_families": 0,
        "interval_internal_holdout_families": 0,
        "support_qualification_attempt_count": 3,
    })
    state["support_qualified_development_families"] = 4
    state["unique_support_qualified_source_families"] = 4
    state["current_generation_support_qualified_development_families"] = 3
    state["historical_interval_analysis_eligible_comparable_development_families"] = 3
    state["corrected_endpoint_model_ready_development_families"] = 0
    state["interval_internal_holdout_families"] = 0
    endpoint["support_qualified_development_families"] = 4
    endpoint["historical_interval_analysis_eligible_comparable_development_families"] = 3
    endpoint["corrected_endpoint_model_ready_development_families"] = 0
    endpoint["interval_internal_holdout_families"] = 0
    entries = [
        (STATE_NAME, state, "# A35R1 current state | D:/LFPData A41 source selection complete\n\n- NASA Ames is selected as one prior-exposed development family.\n- No payload, numeric outcome, endpoint, or model evidence was opened.\n"),
        (EXEC_NAME, execution, "# A35R1 execution status | D:/LFPData A41 source selection complete\n\n- A41 is metadata-only source selection; it adds no source or model count.\n"),
        (ENDPOINT_NAME, endpoint, "# A35R1 endpoint status | D:/LFPData A41 selection\n\n- No endpoint or risk set was created.\n"),
        (SOURCE_NAME, source, "# A35R1 source gate | D:/LFPData A41 selection\n\n- NASA Ames is selected for a new development-only coordinate/endpoint protocol; counts remain unchanged.\n"),
    ]
    for name, value, markdown in entries:
        atomic(OUT / name, dump(value))
        atomic(OUT / (name[:-5] + ".md"), markdown.encode("utf-8"))
    pointer_specs = [
        ("CURRENT_RESEARCH_STATE_POINTER.json", "current_state_json", "current_state_markdown", STATE_NAME),
        ("EXECUTION_STATUS_CURRENT_POINTER.json", "current_status_json", "current_status_markdown", EXEC_NAME),
        ("ENDPOINT_RECERTIFICATION_CURRENT_POINTER.json", "current_status_json", "current_status_markdown", ENDPOINT_NAME),
        ("SOURCE_GATE_CURRENT_POINTER.json", "current_status_json", "current_status_markdown", SOURCE_NAME),
    ]
    for pointer_name, json_field, md_field, name in pointer_specs:
        path = OUT / pointer_name
        pointer = json.loads(path.read_text(encoding="utf-8"))
        pointer[json_field] = name
        pointer[md_field] = name[:-5] + ".md"
        pointer["execution_status"] = "d_lfpdata_source_selection_complete_nasa_candidate"
        pointer["in_flight_execution"] = None
        pointer["sha256"] = {name: sha(OUT / name), name[:-5] + ".md": sha(OUT / (name[:-5] + ".md"))}
        pointer["scientific_evidence_increased_by_pointer_update"] = False
        atomic(path, dump(pointer))
    protocol_path = PROTO / "PROTOCOL_CURRENT_POINTER.json"
    protocol = json.loads(protocol_path.read_text(encoding="utf-8"))
    protocol.update({
        "current_state_status": "d_lfpdata_source_selection_complete_nasa_candidate",
        "execution_status": "d_lfpdata_source_selection_complete_nasa_candidate",
        "current_state_transition_id": "A35R1_D_LFPDATA_A41_COMPLETE_20260826",
        "in_flight_execution": None,
        "latest_completed_execution": RUN_ID,
        "latest_terminal_attempt": RUN_ID,
        "next_fixed_source": "NASA_AMES_18650",
        "next_fixed_run_id": NEXT_RUN,
        "source_selection_protocol": str(PROTO / "PROTOCOL_V2_1_AMENDMENT_A41_D_LFPDATA_NASA_SOURCE_SELECTION_20260826.json").replace("\\", "/"),
        "source_selection_protocol_sha256": sha(PROTO / "PROTOCOL_V2_1_AMENDMENT_A41_D_LFPDATA_NASA_SOURCE_SELECTION_20260826.json"),
        "source_count_increment": 0,
        "scientific_evidence_increased_by_pointer_update": False,
    })
    atomic(protocol_path, dump(protocol))
    status = f"""# LifeTwin A35R1 当前状态｜D:/LFPData A41 来源选择完成

状态时间：`{now}`

- D:/LFPData A41 只做元数据来源选择：`11. Randomized Battery Usage Data Set` 与 `5. Battery Data Set` 统一归入一个已知的 `NASA_AMES_18650` family；28 个随机步行 MAT 与 R 对象镜像不重复计数，B0025–B0028 重复路径不重复计数。
- A41 未打开原始文件 payload、MATLAB/R 对象、表格单元格、容量值、端点、寿命标签或个体行；support/comparable/model-ready/holdout 增量均为 0。
- CALCE_A123 保持既有 task-incompatible 角色；Oxford 保持八电芯 diagnostic 角色；Farasis physical-cycle/p100 主路线仍由 A40 排除。
- 下一步是新 run ID 的 NASA 坐标与端点协议；先冻结坐标、参考容量、p100/删失构造和泄漏防火墙，再决定是否读取数值。
- 当前唯一支持合格来源家族 4 个；A35R1 本代支持家族 3 个；分析可比 3 个（仍受测量/巡检敏感性约束）；校正后 model-ready 0 个；区间内部留出 0 个。
- 训练、预测承诺、Tongji 个体真值访问和留出评分仍为 No-Go；JCR Q1 仍未达到。

q1_v2_current_effective_protocol = a35r1
q1_v2_latest_completed_execution = {RUN_ID}
q1_v2_in_flight_execution = none
current_evidence_map = research/early_cycle_shift/reproducibility/CURRENT_EVIDENCE_MAP_POINTER.json
"""
    atomic(ROOT / "CURRENT_STATUS.md", status.encode("utf-8"))
    print(json.dumps({"execution_status": "d_lfpdata_source_selection_complete_nasa_candidate", "latest_completed_execution": RUN_ID, "source_family_selected": "NASA_AMES_18650", "support_or_model_count_increment": 0}, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
