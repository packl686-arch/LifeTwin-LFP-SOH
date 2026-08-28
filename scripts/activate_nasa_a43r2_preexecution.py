from __future__ import annotations

from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path


ROOT = Path("research/early_cycle_shift")
OUT = ROOT / "q1_v2_outputs"
PROTO = ROOT / "q1_protocol_v2"
RUN_ID = "NASA_AMES_ORDINARY_AGEING_OBSERVATION_DIAGNOSTIC_A43R2_V2_1_A1"
STATUS = "nasa_a43r2_ready_not_started"
OVERLAY_ID = "LIFETWIN_Q1_V2_1_A43R2_NASA_OBSERVATION_SEQUENCE_DIAGNOSTIC_20260826"
PROTOCOL = PROTO / "PROTOCOL_V2_1_AMENDMENT_A43R2_NASA_OBSERVATION_SEQUENCE_DIAGNOSTIC_20260826.json"
MANIFEST_NAME = "PROTOCOL_V2_1_A43R2_NASA_OBSERVATION_DIAGNOSTIC_EFFECTIVE_MANIFEST_20260826.json"
RECEIPT_NAME = "PROTOCOL_V2_1_A43R2_NASA_OBSERVATION_DIAGNOSTIC_EFFECTIVE_RECEIPT_20260826.json"
STATE_NAME = "CURRENT_RESEARCH_STATE_V2_1_A35R1_NASA_A43R2_READY_20260826.json"
EXEC_NAME = "CURRENT_EXECUTION_STATUS_V2_1_A35R1_NASA_A43R2_READY_20260826.json"
ENDPOINT_NAME = "CURRENT_ENDPOINT_RECERTIFICATION_STATUS_V2_1_A35R1_NASA_A43R2_READY_20260826.json"
SOURCE_NAME = "CURRENT_SOURCE_GATE_STATUS_V2_1_A35R1_NASA_A43R2_READY_20260826.json"
PARENT_NAMES = {
    "research": "CURRENT_RESEARCH_STATE_V2_1_A35R1_NASA_A42R1_COMPLETE_20260826.json",
    "execution": "CURRENT_EXECUTION_STATUS_V2_1_A35R1_NASA_A42R1_COMPLETE_20260826.json",
    "endpoint": "CURRENT_ENDPOINT_RECERTIFICATION_STATUS_V2_1_A35R1_NASA_A42R1_COMPLETE_20260826.json",
    "source": "CURRENT_SOURCE_GATE_STATUS_V2_1_A35R1_NASA_A42R1_COMPLETE_20260826.json",
}


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def dump(value: object) -> bytes:
    return (json.dumps(value, ensure_ascii=False, indent=2, sort_keys=True) + "\n").encode("utf-8")


def atomic(path: Path, payload: bytes) -> None:
    temporary = path.with_name(path.name + ".tmp")
    temporary.write_bytes(payload)
    os.replace(temporary, path)


def main() -> int:
    now = datetime.now(timezone.utc).astimezone().isoformat()
    manifest = {
        "schema_version": "lifetwin.source_overlay_manifest.v1.a43r2",
        "overlay_id": OVERLAY_ID,
        "protocol_id": "LIFETWIN_Q1_V2_1_A35R1_20260825",
        "protocol_candidate_id": "LIFETWIN_Q1_V2_1_A43R2_NASA_OBSERVATION_SEQUENCE_DIAGNOSTIC_20260826",
        "effective_at": now,
        "source_family_id": "NASA_AMES_18650",
        "source_campaign_id": "NASA_AMES_ORDINARY_AGEING",
        "role": "observation_sequence_diagnostic_no_support_increment",
        "protocol_path": str(PROTOCOL).replace("\\", "/"),
        "protocol_sha256": sha(PROTOCOL),
        "supersedes_preexecution_candidate": "LIFETWIN_Q1_V2_1_A43R1_NASA_ORDINARY_AGEING_NUMERIC_QUALIFICATION_20260826",
        "numeric_access_started": False,
        "scientific_evidence_increased": False,
        "support_increment_fixed": 0,
        "comparable_increment_fixed": 0,
        "model_ready_increment_fixed": 0,
        "holdout_increment_fixed": 0,
        "run_id": RUN_ID,
    }
    manifest_path = PROTO / MANIFEST_NAME
    atomic(manifest_path, dump(manifest))
    receipt = {"schema_version": "lifetwin.source_overlay_receipt.v1.a43r2", "overlay_id": OVERLAY_ID, "manifest_path": str(manifest_path).replace("\\", "/"), "manifest_sha256": sha(manifest_path), "receipt_time": now, "numeric_access_started": False, "scientific_evidence_increased": False}
    receipt_path = PROTO / RECEIPT_NAME
    atomic(receipt_path, dump(receipt))

    source = json.loads((OUT / PARENT_NAMES["source"]).read_text(encoding="utf-8"))
    overlays = list(source.get("active_source_overlays", []))
    overlays.append({"overlay_id": OVERLAY_ID, "manifest_path": str(manifest_path).replace("\\", "/"), "manifest_sha256": sha(manifest_path), "receipt_path": str(receipt_path).replace("\\", "/"), "receipt_sha256": sha(receipt_path), "role": "observation_sequence_diagnostic_no_support_increment"})
    source.update({"schema_version": "lifetwin.current_source_gate_status.v2.1.a35r1.nasa_a43r2_ready", "current_snapshot_status": STATUS, "execution_status": STATUS, "active_source_overlays": overlays, "active_source_selection_overlay": {"manifest_path": str(manifest_path).replace("\\", "/"), "manifest_sha256": sha(manifest_path), "receipt_path": str(receipt_path).replace("\\", "/"), "receipt_sha256": sha(receipt_path), "scientific_evidence_increased": False, "source_family_id": "NASA_AMES_18650"}, "latest_completed_execution": "NASA_AMES_RANDOM_WALK_COORDINATE_ENDPOINT_A42R1_V2_1_A1", "latest_terminal_attempt": "NASA_AMES_RANDOM_WALK_COORDINATE_ENDPOINT_A42R1_V2_1_A1", "next_fixed_source": "NASA_AMES_18650", "next_fixed_run_id": RUN_ID, "in_flight_execution": None, "scientific_evidence_increased_by_pointer_update": False})
    source["counts"] = dict(source["counts"])
    source["counts"].update({"support_qualified_development_families": 4, "unique_support_qualified_source_families": 4, "current_generation_support_qualified_source_families": 3, "analysis_eligible_comparable_development_families": 3, "corrected_endpoint_model_ready_development_families": 0, "interval_internal_holdout_families": 0})

    research = json.loads((OUT / PARENT_NAMES["research"]).read_text(encoding="utf-8"))
    execution = json.loads((OUT / PARENT_NAMES["execution"]).read_text(encoding="utf-8"))
    endpoint = json.loads((OUT / PARENT_NAMES["endpoint"]).read_text(encoding="utf-8"))
    evidence = {"run_id": RUN_ID, "protocol_path": str(PROTOCOL).replace("\\", "/"), "protocol_sha256": sha(PROTOCOL), "source_family_id": "NASA_AMES_18650", "source_campaign_id": "NASA_AMES_ORDINARY_AGEING", "numeric_values_opened": False, "individual_rows_opened": False, "endpoint_events_created": False, "support_or_model_count_increment": 0, "analysis_eligible_comparable_family_increment": 0, "model_ready_family_increment": 0, "holdout_family_increment": 0, "physical_cycle_p100_claim": False, "random_walk_campaign_excluded": True}
    for value in (research, execution, endpoint, source):
        value["status_time"] = now
        value["execution_status"] = STATUS
        value["latest_completed_execution"] = "NASA_AMES_RANDOM_WALK_COORDINATE_ENDPOINT_A42R1_V2_1_A1"
        value["latest_terminal_attempt"] = "NASA_AMES_RANDOM_WALK_COORDINATE_ENDPOINT_A42R1_V2_1_A1"
        value["next_fixed_source"] = "NASA_AMES_18650"
        value["next_fixed_run_id"] = RUN_ID
        value["remaining_fixed_source_order"] = []
        value["in_flight_execution"] = None
        value["scientific_evidence_increased_by_pointer_update"] = False
    research.update({"schema_version": "lifetwin.current_research_state.v2.1.a35r1.nasa_a43r2_ready", "state": STATUS, "state_label": "A43R2 observation diagnostic ready; no scientific support increment", "NASA_A43R2_observation_diagnostic": evidence, "support_qualified_development_families": 4, "historical_interval_analysis_eligible_comparable_development_families": 3, "corrected_endpoint_model_ready_development_families": 0, "interval_internal_holdout_families": 0})
    execution.update({"schema_version": "lifetwin.execution_status.v2.1.a35r1.nasa_a43r2_ready", "execution_status": STATUS, "state_label": "A43R2 observation diagnostic ready; no scientific support increment", "NASA_A43R2_observation_diagnostic": evidence, "support_qualified_development_families": 4, "historical_interval_analysis_eligible_comparable_development_families": 3, "corrected_endpoint_model_ready_development_families": 0, "interval_internal_holdout_families": 0, "training_authorized": False, "prediction_commitment_authorized": False, "holdout_numeric_access_authorized": False, "holdout_scoring_authorized": False})
    endpoint.update({"schema_version": "lifetwin.endpoint_recertification_status.v2.1.a35r1.nasa_a43r2_ready", "endpoint_status": "A35R1_nasa_a43r2_observation_diagnostic_ready_not_started", "state_label": "A43R2 observation diagnostic; no p100 support claim", "NASA_A43R2_observation_diagnostic": evidence, "corrected_endpoint_model_ready_development_families": 0, "interval_internal_holdout_families": 0, "training_authorized": False})
    for name, value in ((STATE_NAME, research), (EXEC_NAME, execution), (ENDPOINT_NAME, endpoint), (SOURCE_NAME, source)):
        atomic(OUT / name, dump(value))
        atomic(OUT / (name[:-5] + ".md"), "# A35R1 current status | A43R2 ready\n\n- A43R2 is frozen before numeric access and is an observation-sequence diagnostic only.\n- Support/comparable/model-ready/holdout counts remain 4/3/0/0; support increment is fixed at zero.\n".encode("utf-8"))
    for pointer_name, json_field, md_field, name in (("CURRENT_RESEARCH_STATE_POINTER.json", "current_state_json", "current_state_markdown", STATE_NAME), ("EXECUTION_STATUS_CURRENT_POINTER.json", "current_status_json", "current_status_markdown", EXEC_NAME), ("ENDPOINT_RECERTIFICATION_CURRENT_POINTER.json", "current_status_json", "current_status_markdown", ENDPOINT_NAME), ("SOURCE_GATE_CURRENT_POINTER.json", "current_status_json", "current_status_markdown", SOURCE_NAME)):
        path = OUT / pointer_name
        pointer = json.loads(path.read_text(encoding="utf-8"))
        pointer[json_field] = name
        pointer[md_field] = name[:-5] + ".md"
        pointer["execution_status"] = STATUS
        pointer["latest_completed_execution"] = "NASA_AMES_RANDOM_WALK_COORDINATE_ENDPOINT_A42R1_V2_1_A1"
        pointer["in_flight_execution"] = None
        pointer["sha256"] = {name: sha(OUT / name), name[:-5] + ".md": sha(OUT / (name[:-5] + ".md"))}
        pointer["scientific_evidence_increased_by_pointer_update"] = False
        atomic(path, dump(pointer))
    protocol_pointer_path = PROTO / "PROTOCOL_CURRENT_POINTER.json"
    protocol_pointer = json.loads(protocol_pointer_path.read_text(encoding="utf-8"))
    protocol_pointer.update({"current_state_status": STATUS, "execution_status": STATUS, "current_state_transition_id": "A35R1_NASA_A43R2_READY_20260826", "latest_completed_execution": "NASA_AMES_RANDOM_WALK_COORDINATE_ENDPOINT_A42R1_V2_1_A1", "latest_terminal_attempt": "NASA_AMES_RANDOM_WALK_COORDINATE_ENDPOINT_A42R1_V2_1_A1", "next_fixed_source": "NASA_AMES_18650", "next_fixed_run_id": RUN_ID, "source_selection_protocol": str(PROTOCOL).replace("\\", "/"), "source_selection_protocol_sha256": sha(PROTOCOL), "active_source_selection_overlay": {"manifest_path": str(manifest_path).replace("\\", "/"), "manifest_sha256": sha(manifest_path), "receipt_path": str(receipt_path).replace("\\", "/"), "receipt_sha256": sha(receipt_path), "scientific_evidence_increased": False, "source_family_id": "NASA_AMES_18650"}, "source_count_increment": 0, "scientific_evidence_increased_by_pointer_update": False, "in_flight_execution": None})
    atomic(protocol_pointer_path, dump(protocol_pointer))
    atomic(ROOT / "CURRENT_STATUS.md", f"# LifeTwin A35R1 当前状态｜A43R2 observation-sequence 诊断待开始\n\n状态时间：`{now}`\n\n- A43R1 在访问前因坐标估计对象冲突被 superseded，未执行、无数值结果。\n- A43R2 只审计 D:/LFPData/5. Battery Data Set 的 34 个去重 ordinary-ageing MAT 电芯；随机负载 campaign 排除。\n- raw operation index、discharge-observation index 与官方 cycle number 分开；不能证明 physical cycle 100，因此本轮 support increment 固定为 0。\n- 预先报告单点穿越后恢复与连续两次确认敏感性；不训练、不预测、不打开 Tongji 个体真值。\n- 当前唯一支持家族 4；当前代支持 3；历史可比 3；model-ready 0；留出 0；JCR Q1 仍未达到。\n".encode("utf-8"))
    print(json.dumps({"execution_status": STATUS, "run_id": RUN_ID, "support_increment_fixed": 0, "physical_cycle_p100_claim": False}, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
