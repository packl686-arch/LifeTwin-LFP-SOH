from __future__ import annotations

from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path


ROOT = Path("research/early_cycle_shift")
OUT = ROOT / "q1_v2_outputs"
PROTO = ROOT / "q1_protocol_v2"
RUN = OUT / "nasa_a42r1a1"
RUN_ID = "NASA_AMES_ORDINARY_AGEING_NUMERIC_QUALIFICATION_A43R1_V2_1_A1"
NEXT_RUN = RUN_ID
STATUS = "nasa_a43r1_ready_not_started"
OVERLAY_ID = "LIFETWIN_Q1_V2_1_A43R1_NASA_ORDINARY_AGEING_NUMERIC_QUALIFICATION_20260826"
PROTOCOL = PROTO / "PROTOCOL_V2_1_AMENDMENT_A43R1_NASA_ORDINARY_AGEING_NUMERIC_QUALIFICATION_20260826.json"
MANIFEST_NAME = "PROTOCOL_V2_1_A43R1_NASA_ORDINARY_AGEING_EFFECTIVE_MANIFEST_20260826.json"
RECEIPT_NAME = "PROTOCOL_V2_1_A43R1_NASA_ORDINARY_AGEING_EFFECTIVE_RECEIPT_20260826.json"
STATE_NAME = "CURRENT_RESEARCH_STATE_V2_1_A35R1_NASA_A43R1_READY_20260826.json"
EXEC_NAME = "CURRENT_EXECUTION_STATUS_V2_1_A35R1_NASA_A43R1_READY_20260826.json"
ENDPOINT_NAME = "CURRENT_ENDPOINT_RECERTIFICATION_STATUS_V2_1_A35R1_NASA_A43R1_READY_20260826.json"
SOURCE_NAME = "CURRENT_SOURCE_GATE_STATUS_V2_1_A35R1_NASA_A43R1_READY_20260826.json"


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def dump(value: object) -> bytes:
    return (json.dumps(value, ensure_ascii=False, indent=2, sort_keys=True) + "\n").encode("utf-8")


def atomic(path: Path, payload: bytes) -> None:
    temporary = path.with_name(path.name + ".tmp")
    temporary.write_bytes(payload)
    os.replace(temporary, path)


def load_current(pointer_name: str, field: str = "current_status_json") -> dict:
    pointer = json.loads((OUT / pointer_name).read_text(encoding="utf-8"))
    if field not in pointer:
        field = "current_state_json"
    return json.loads((OUT / pointer[field]).read_text(encoding="utf-8"))


def main() -> int:
    if not RUN.is_dir():
        raise RuntimeError("A42R1 parent run must be complete before A43R1 activation")
    now = datetime.now(timezone.utc).astimezone().isoformat()
    manifest = {
        "schema_version": "lifetwin.source_overlay_manifest.v1.a43r1",
        "overlay_id": OVERLAY_ID,
        "protocol_id": "LIFETWIN_Q1_V2_1_A35R1_20260825",
        "protocol_candidate_id": "LIFETWIN_Q1_V2_1_A43R1_NASA_ORDINARY_AGEING_NUMERIC_QUALIFICATION_20260826",
        "effective_at": now,
        "source_family_id": "NASA_AMES_18650",
        "source_campaign_id": "NASA_AMES_ORDINARY_AGEING",
        "role": "numeric_qualification_candidate_no_count_increment_before_result",
        "protocol_path": str(PROTOCOL).replace("\\", "/"),
        "protocol_sha256": sha(PROTOCOL),
        "random_walk_campaign_excluded": True,
        "numeric_access_started": False,
        "scientific_evidence_increased": False,
        "support_increment_before_result": 0,
        "analysis_comparable_increment_before_result": 0,
        "model_ready_increment_before_result": 0,
        "holdout_increment_before_result": 0,
        "run_id": RUN_ID,
    }
    manifest_path = PROTO / MANIFEST_NAME
    atomic(manifest_path, dump(manifest))
    receipt = {
        "schema_version": "lifetwin.source_overlay_receipt.v1.a43r1",
        "overlay_id": OVERLAY_ID,
        "manifest_path": str(manifest_path).replace("\\", "/"),
        "manifest_sha256": sha(manifest_path),
        "receipt_time": now,
        "numeric_access_started": False,
        "scientific_evidence_increased": False,
    }
    receipt_path = PROTO / RECEIPT_NAME
    atomic(receipt_path, dump(receipt))
    source = load_current("SOURCE_GATE_CURRENT_POINTER.json")
    overlays = list(source.get("active_source_overlays", []))
    overlays.append({
        "overlay_id": OVERLAY_ID,
        "manifest_path": str(manifest_path).replace("\\", "/"),
        "manifest_sha256": sha(manifest_path),
        "receipt_path": str(receipt_path).replace("\\", "/"),
        "receipt_sha256": sha(receipt_path),
        "role": "numeric_qualification_candidate_no_count_increment_before_result",
    })
    source.update({
        "schema_version": "lifetwin.current_source_gate_status.v2.1.a35r1.nasa_a43r1_ready",
        "current_snapshot_status": STATUS,
        "execution_status": STATUS,
        "active_source_overlays": overlays,
        "active_source_selection_overlay": {
            "manifest_path": str(manifest_path).replace("\\", "/"),
            "manifest_sha256": sha(manifest_path),
            "receipt_path": str(receipt_path).replace("\\", "/"),
            "receipt_sha256": sha(receipt_path),
            "scientific_evidence_increased": False,
            "source_family_id": "NASA_AMES_18650",
        },
        "latest_completed_execution": "NASA_AMES_RANDOM_WALK_COORDINATE_ENDPOINT_A42R1_V2_1_A1",
        "latest_terminal_attempt": "NASA_AMES_RANDOM_WALK_COORDINATE_ENDPOINT_A42R1_V2_1_A1",
        "in_flight_execution": None,
        "next_fixed_source": "NASA_AMES_18650",
        "next_fixed_run_id": NEXT_RUN,
        "scientific_evidence_increased_by_state_transition_mechanics": False,
        "scientific_evidence_increased_by_pointer_update": False,
    })
    source["counts"] = dict(source["counts"])
    source["counts"].update({
        "support_qualified_development_families": 4,
        "unique_support_qualified_source_families": 4,
        "current_generation_support_qualified_source_families": 3,
        "analysis_eligible_comparable_development_families": 3,
        "corrected_endpoint_model_ready_development_families": 0,
        "interval_internal_holdout_families": 0,
    })
    state = load_current("CURRENT_RESEARCH_STATE_POINTER.json")
    execution = load_current("EXECUTION_STATUS_CURRENT_POINTER.json")
    endpoint = load_current("ENDPOINT_RECERTIFICATION_CURRENT_POINTER.json")
    evidence = {
        "run_id": RUN_ID,
        "protocol_path": str(PROTOCOL).replace("\\", "/"),
        "protocol_sha256": sha(PROTOCOL),
        "source_family_id": "NASA_AMES_18650",
        "source_campaign_id": "NASA_AMES_ORDINARY_AGEING",
        "random_walk_campaign_excluded": True,
        "numeric_values_opened": False,
        "individual_rows_opened": False,
        "endpoint_events_created": False,
        "support_or_model_count_increment": 0,
        "analysis_eligible_comparable_family_increment": 0,
        "model_ready_family_increment": 0,
        "holdout_family_increment": 0,
    }
    for value in (state, execution, endpoint):
        value["status_time"] = now
        value["in_flight_execution"] = None
        value["latest_completed_execution"] = "NASA_AMES_RANDOM_WALK_COORDINATE_ENDPOINT_A42R1_V2_1_A1"
        value["latest_terminal_attempt"] = "NASA_AMES_RANDOM_WALK_COORDINATE_ENDPOINT_A42R1_V2_1_A1"
        value["next_fixed_source"] = "NASA_AMES_18650"
        value["next_fixed_run_id"] = NEXT_RUN
        value["scientific_evidence_increased_by_pointer_update"] = False
    state.update({"schema_version": "lifetwin.current_research_state.v2.1.a35r1.nasa_a43r1_ready", "state": STATUS, "NASA_A43R1_numeric_qualification": evidence})
    execution.update({"schema_version": "lifetwin.execution_status.v2.1.a35r1.nasa_a43r1_ready", "execution_status": STATUS, "NASA_A43R1_numeric_qualification": evidence, "training_authorized": False, "prediction_commitment_authorized": False, "holdout_numeric_access_authorized": False, "holdout_scoring_authorized": False})
    endpoint.update({"schema_version": "lifetwin.endpoint_recertification_status.v2.1.a35r1.nasa_a43r1_ready", "endpoint_status": "A35R1_nasa_a43r1_numeric_qualification_ready_not_started", "NASA_A43R1_numeric_qualification": evidence, "corrected_endpoint_model_ready_development_families": 0, "interval_internal_holdout_families": 0, "training_authorized": False})
    for name, value in ((STATE_NAME, state), (EXEC_NAME, execution), (ENDPOINT_NAME, endpoint), (SOURCE_NAME, source)):
        atomic(OUT / name, dump(value))
        atomic(OUT / (name[:-5] + ".md"), f"# A35R1 current status | A43R1 ready\n\n- A43R1 is frozen and ready_not_started; no numeric access has started.\n- Scientific counts remain 4 unique support / 3 current-generation / 3 provisional comparable / 0 model-ready / 0 holdout.\n".encode("utf-8"))
    for pointer_name, json_field, md_field, name in (("CURRENT_RESEARCH_STATE_POINTER.json", "current_state_json", "current_state_markdown", STATE_NAME), ("EXECUTION_STATUS_CURRENT_POINTER.json", "current_status_json", "current_status_markdown", EXEC_NAME), ("ENDPOINT_RECERTIFICATION_CURRENT_POINTER.json", "current_status_json", "current_status_markdown", ENDPOINT_NAME), ("SOURCE_GATE_CURRENT_POINTER.json", "current_status_json", "current_status_markdown", SOURCE_NAME)):
        path = OUT / pointer_name
        pointer = json.loads(path.read_text(encoding="utf-8"))
        pointer[json_field] = name
        pointer[md_field] = name[:-5] + ".md"
        pointer["execution_status"] = STATUS
        pointer["in_flight_execution"] = None
        pointer["sha256"] = {name: sha(OUT / name), name[:-5] + ".md": sha(OUT / (name[:-5] + ".md"))}
        pointer["scientific_evidence_increased_by_pointer_update"] = False
        atomic(path, dump(pointer))
    protocol_pointer_path = PROTO / "PROTOCOL_CURRENT_POINTER.json"
    protocol_pointer = json.loads(protocol_pointer_path.read_text(encoding="utf-8"))
    protocol_pointer.update({"current_state_status": STATUS, "execution_status": STATUS, "in_flight_execution": None, "latest_completed_execution": "NASA_AMES_RANDOM_WALK_COORDINATE_ENDPOINT_A42R1_V2_1_A1", "latest_terminal_attempt": "NASA_AMES_RANDOM_WALK_COORDINATE_ENDPOINT_A42R1_V2_1_A1", "next_fixed_source": "NASA_AMES_18650", "next_fixed_run_id": NEXT_RUN, "source_selection_protocol": str(PROTOCOL).replace("\\", "/"), "source_selection_protocol_sha256": sha(PROTOCOL), "source_count_increment": 0, "scientific_evidence_increased_by_pointer_update": False})
    atomic(protocol_pointer_path, dump(protocol_pointer))
    status = f"""# LifeTwin A35R1 当前状态｜A43R1 NASA ordinary-ageing 数值资格待开始\n\n状态时间：`{now}`\n\n- A43R1 已在数值访问前冻结：只读取 D:/LFPData/5. Battery Data Set 的 34 个去重 ordinary-ageing MAT 电芯；随机负载 campaign 保持排除。\n- A43R1 允许 MAT 结构和逐周期 Capacity 读取，但只输出聚合流量，不导出个体前缀、事件行或外部 Life Labels。\n- 坐标暂称 stored discharge-observation sequence，不等同 physical cycle；chemistry 仍 unknown。\n- 当前状态为 ready_not_started，尚无 A43R1 数值结果；A42/A42R1 交叉表和 A42 路径失败均保留。\n- 当前唯一支持家族 4；A35R1 当前代支持 3；分析可比 3；校正后 model-ready 0；区间内部留出 0。训练、预测承诺、Tongji 个体真值访问和留出评分仍为 No-Go；JCR Q1 仍未达到。\n"""
    atomic(ROOT / "CURRENT_STATUS.md", status.encode("utf-8"))
    print(json.dumps({"execution_status": STATUS, "run_id": RUN_ID, "numeric_access_started": False, "overlay_id": OVERLAY_ID}, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
