from __future__ import annotations

from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path


ROOT = Path("research/early_cycle_shift")
OUT = ROOT / "q1_v2_outputs"
PROTO = ROOT / "q1_protocol_v2"
RUN = OUT / "nasa_a43r2a1"
RUN_ID = "NASA_AMES_ORDINARY_AGEING_OBSERVATION_DIAGNOSTIC_A43R2_V2_1_A1"
STATUS = "nasa_a43r2_observation_diagnostic_complete"
OVERLAY_ID = "LIFETWIN_Q1_V2_1_A43R2_NASA_OBSERVATION_DIAGNOSTIC_COMPLETE_20260826"
PROTOCOL = PROTO / "PROTOCOL_V2_1_AMENDMENT_A43R2_NASA_OBSERVATION_SEQUENCE_DIAGNOSTIC_20260826.json"
MANIFEST_NAME = "PROTOCOL_V2_1_A43R2_NASA_OBSERVATION_DIAGNOSTIC_COMPLETE_MANIFEST_20260826.json"
RECEIPT_NAME = "PROTOCOL_V2_1_A43R2_NASA_OBSERVATION_DIAGNOSTIC_COMPLETE_RECEIPT_20260826.json"
STATE_NAME = "CURRENT_RESEARCH_STATE_V2_1_A35R1_NASA_A43R2_COMPLETE_20260826.json"
EXEC_NAME = "CURRENT_EXECUTION_STATUS_V2_1_A35R1_NASA_A43R2_COMPLETE_20260826.json"
ENDPOINT_NAME = "CURRENT_ENDPOINT_RECERTIFICATION_STATUS_V2_1_A35R1_NASA_A43R2_COMPLETE_20260826.json"
SOURCE_NAME = "CURRENT_SOURCE_GATE_STATUS_V2_1_A35R1_NASA_A43R2_COMPLETE_20260826.json"
PARENT = {
    "research": "CURRENT_RESEARCH_STATE_V2_1_A35R1_NASA_A43R2_READY_20260826.json",
    "execution": "CURRENT_EXECUTION_STATUS_V2_1_A35R1_NASA_A43R2_READY_20260826.json",
    "endpoint": "CURRENT_ENDPOINT_RECERTIFICATION_STATUS_V2_1_A35R1_NASA_A43R2_READY_20260826.json",
    "source": "CURRENT_SOURCE_GATE_STATUS_V2_1_A35R1_NASA_A43R2_READY_20260826.json",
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
    aggregate_path = RUN / "aggregate_observation_diagnostic.json"
    complete_path = RUN / "COMPLETE.json"
    if not aggregate_path.is_file() or not complete_path.is_file():
        raise RuntimeError("A43R2 terminal outputs are missing")
    aggregate = json.loads(aggregate_path.read_text(encoding="utf-8"))
    if aggregate.get("run_id") != RUN_ID or aggregate.get("support_qualification_increment") != 0:
        raise RuntimeError("A43R2 aggregate identity or fixed increment is invalid")
    now = datetime.now(timezone.utc).astimezone().isoformat()
    final_manifest = {
        "schema_version": "lifetwin.source_overlay_manifest.v1.a43r2.complete",
        "overlay_id": OVERLAY_ID,
        "protocol_id": "LIFETWIN_Q1_V2_1_A35R1_20260825",
        "protocol_path": str(PROTOCOL).replace("\\", "/"),
        "protocol_sha256": sha(PROTOCOL),
        "effective_at": now,
        "source_family_id": "NASA_AMES_18650",
        "source_campaign_id": "NASA_AMES_ORDINARY_AGEING",
        "role": "observation_sequence_diagnostic_complete_no_support_increment",
        "aggregate_path": str(aggregate_path).replace("\\", "/"),
        "aggregate_sha256": sha(aggregate_path),
        "complete_path": str(complete_path).replace("\\", "/"),
        "complete_sha256": sha(complete_path),
        "numeric_values_opened": True,
        "individual_rows_exported": False,
        "physical_cycle_p100_claim": False,
        "scientific_evidence_increased": False,
        "support_increment": 0,
        "comparable_increment": 0,
        "model_ready_increment": 0,
        "holdout_increment": 0,
        "supersedes_preexecution_overlay": "LIFETWIN_Q1_V2_1_A43R2_NASA_OBSERVATION_SEQUENCE_DIAGNOSTIC_20260826",
    }
    manifest_path = PROTO / MANIFEST_NAME
    atomic(manifest_path, dump(final_manifest))
    receipt = {"schema_version": "lifetwin.source_overlay_receipt.v1.a43r2.complete", "overlay_id": OVERLAY_ID, "manifest_path": str(manifest_path).replace("\\", "/"), "manifest_sha256": sha(manifest_path), "receipt_time": now, "aggregate_sha256": sha(aggregate_path), "numeric_values_opened": True, "individual_rows_exported": False, "scientific_evidence_increased": False}
    receipt_path = PROTO / RECEIPT_NAME
    atomic(receipt_path, dump(receipt))
    source = json.loads((OUT / PARENT["source"]).read_text(encoding="utf-8"))
    overlays = list(source.get("active_source_overlays", []))
    overlays.append({"overlay_id": OVERLAY_ID, "manifest_path": str(manifest_path).replace("\\", "/"), "manifest_sha256": sha(manifest_path), "receipt_path": str(receipt_path).replace("\\", "/"), "receipt_sha256": sha(receipt_path), "role": "observation_sequence_diagnostic_complete_no_support_increment"})
    source.update({"schema_version": "lifetwin.current_source_gate_status.v2.1.a35r1.nasa_a43r2_complete", "current_snapshot_status": STATUS, "execution_status": STATUS, "active_source_overlays": overlays, "active_source_selection_overlay": {"manifest_path": str(manifest_path).replace("\\", "/"), "manifest_sha256": sha(manifest_path), "receipt_path": str(receipt_path).replace("\\", "/"), "receipt_sha256": sha(receipt_path), "scientific_evidence_increased": False, "source_family_id": "NASA_AMES_18650"}, "latest_completed_execution": RUN_ID, "latest_terminal_attempt": RUN_ID, "next_fixed_source": None, "next_fixed_run_id": None, "remaining_fixed_source_order": [], "in_flight_execution": None, "scientific_evidence_increased_by_state_transition_mechanics": False, "scientific_evidence_increased_by_pointer_update": False})
    source["counts"] = dict(source["counts"])
    source["counts"].update({"support_qualified_development_families": 4, "unique_support_qualified_source_families": 4, "current_generation_support_qualified_source_families": 3, "analysis_eligible_comparable_development_families": 3, "corrected_endpoint_model_ready_development_families": 0, "interval_internal_holdout_families": 0})
    research = json.loads((OUT / PARENT["research"]).read_text(encoding="utf-8"))
    execution = json.loads((OUT / PARENT["execution"]).read_text(encoding="utf-8"))
    endpoint = json.loads((OUT / PARENT["endpoint"]).read_text(encoding="utf-8"))
    evidence = {"run_id": RUN_ID, "protocol_path": str(PROTOCOL).replace("\\", "/"), "protocol_sha256": sha(PROTOCOL), "aggregate_path": str(aggregate_path).replace("\\", "/"), "aggregate_sha256": sha(aggregate_path), "source_family_id": "NASA_AMES_18650", "source_campaign_id": "NASA_AMES_ORDINARY_AGEING", "numeric_values_opened": True, "individual_rows_opened": False, "diagnostic_event_counts_created": True, "endpoint_events_created": False, "support_or_model_count_increment": 0, "analysis_eligible_comparable_family_increment": 0, "model_ready_family_increment": 0, "holdout_family_increment": 0, "physical_cycle_p100_claim": False, "random_walk_campaign_excluded": True, "official_cycle_number_available_cell_count": aggregate["coordinate_mapping"]["official_cycle_number_available_cell_count"], "single_crossing_count": aggregate["single_crossing_count"], "persistence_confirmed_event_count": aggregate["persistence_confirmed_event_count"], "recovery_after_single_crossing_count": aggregate["recovery_after_single_crossing_count"]}
    for value in (research, execution, endpoint):
        value["status_time"] = now
        value["execution_status"] = STATUS
        value["latest_completed_execution"] = RUN_ID
        value["latest_terminal_attempt"] = RUN_ID
        value["next_fixed_source"] = None
        value["next_fixed_run_id"] = None
        value["remaining_fixed_source_order"] = []
        value["in_flight_execution"] = None
        value["scientific_evidence_increased_by_pointer_update"] = False
    research.update({"schema_version": "lifetwin.current_research_state.v2.1.a35r1.nasa_a43r2_complete", "state": STATUS, "state_label": "A43R2 observation diagnostic complete; no physical p100 support increment", "NASA_A43R2_observation_diagnostic": evidence, "support_qualified_development_families": 4, "historical_interval_analysis_eligible_comparable_development_families": 3, "corrected_endpoint_model_ready_development_families": 0, "interval_internal_holdout_families": 0})
    execution.update({"schema_version": "lifetwin.execution_status.v2.1.a35r1.nasa_a43r2_complete", "execution_status": STATUS, "state_label": "A43R2 observation diagnostic complete; no physical p100 support increment", "NASA_A43R2_observation_diagnostic": evidence, "support_qualified_development_families": 4, "historical_interval_analysis_eligible_comparable_development_families": 3, "corrected_endpoint_model_ready_development_families": 0, "interval_internal_holdout_families": 0, "training_authorized": False, "prediction_commitment_authorized": False, "holdout_numeric_access_authorized": False, "holdout_scoring_authorized": False})
    endpoint.update({"schema_version": "lifetwin.endpoint_recertification_status.v2.1.a35r1.nasa_a43r2_complete", "endpoint_status": "A35R1_nasa_a43r2_observation_diagnostic_complete_no_p100_support", "state_label": "A43R2 observation diagnostic only", "NASA_A43R2_observation_diagnostic": evidence, "corrected_endpoint_model_ready_development_families": 0, "interval_internal_holdout_families": 0, "training_authorized": False})
    for name, value in ((STATE_NAME, research), (EXEC_NAME, execution), (ENDPOINT_NAME, endpoint), (SOURCE_NAME, source)):
        atomic(OUT / name, dump(value))
        atomic(OUT / (name[:-5] + ".md"), "# A35R1 current status | A43R2 complete\n\n- A43R2 read 34 ordinary-ageing cells as an observation-sequence diagnostic only.\n- Official cycle number was unavailable; physical p100 was not claimed.\n- Support/comparable/model-ready/holdout increments remain 4/3/0/0.\n".encode("utf-8"))
    for pointer_name, json_field, md_field, name in (("CURRENT_RESEARCH_STATE_POINTER.json", "current_state_json", "current_state_markdown", STATE_NAME), ("EXECUTION_STATUS_CURRENT_POINTER.json", "current_status_json", "current_status_markdown", EXEC_NAME), ("ENDPOINT_RECERTIFICATION_CURRENT_POINTER.json", "current_status_json", "current_status_markdown", ENDPOINT_NAME), ("SOURCE_GATE_CURRENT_POINTER.json", "current_status_json", "current_status_markdown", SOURCE_NAME)):
        path = OUT / pointer_name
        pointer = json.loads(path.read_text(encoding="utf-8"))
        pointer[json_field] = name
        pointer[md_field] = name[:-5] + ".md"
        pointer["execution_status"] = STATUS
        pointer["latest_completed_execution"] = RUN_ID
        pointer["in_flight_execution"] = None
        pointer["sha256"] = {name: sha(OUT / name), name[:-5] + ".md": sha(OUT / (name[:-5] + ".md"))}
        pointer["scientific_evidence_increased_by_pointer_update"] = False
        atomic(path, dump(pointer))
    protocol_pointer_path = PROTO / "PROTOCOL_CURRENT_POINTER.json"
    protocol_pointer = json.loads(protocol_pointer_path.read_text(encoding="utf-8"))
    protocol_pointer.update({"current_state_status": STATUS, "execution_status": STATUS, "current_state_transition_id": "A35R1_NASA_A43R2_COMPLETE_20260826", "latest_completed_execution": RUN_ID, "latest_terminal_attempt": RUN_ID, "next_fixed_source": None, "next_fixed_run_id": None, "source_selection_protocol": str(PROTOCOL).replace("\\", "/"), "source_selection_protocol_sha256": sha(PROTOCOL), "active_source_selection_overlay": {"manifest_path": str(manifest_path).replace("\\", "/"), "manifest_sha256": sha(manifest_path), "receipt_path": str(receipt_path).replace("\\", "/"), "receipt_sha256": sha(receipt_path), "scientific_evidence_increased": False, "source_family_id": "NASA_AMES_18650"}, "source_count_increment": 0, "scientific_evidence_increased_by_pointer_update": False, "in_flight_execution": None})
    atomic(protocol_pointer_path, dump(protocol_pointer))
    atomic(ROOT / "CURRENT_STATUS.md", f"# LifeTwin A35R1 当前状态｜A43R2 observation-sequence 诊断完成\n\n状态时间：`{now}`\n\n- A43R2 读取了 D:/LFPData/5. Battery Data Set 的 34 个去重 ordinary-ageing MAT 电芯；随机负载 campaign、RDA 镜像和外部寿命标签未读取。\n- raw operation index、discharge-observation index 与官方 cycle number 分开；34 个电芯中没有官方 cycle number 可用，因此不声称 physical cycle 100 或 p100/L80 可比支持。\n- 单点穿越 4 个、连续两次确认 3 个、穿越后恢复 1 个；这些是 observation-sequence diagnostics，不是模型性能或支持门证据。\n- A43R1 由于坐标估计对象冲突在数值访问前 superseded，未执行、无结果。\n- 当前唯一支持家族 4；当前代支持 3；历史可比 3；model-ready 0；留出 0。训练、预测承诺和 Tongji 个体真值访问仍为 No-Go；JCR Q1 仍未达到。\n".encode("utf-8"))
    print(json.dumps({"execution_status": STATUS, "run_id": RUN_ID, "support_increment": 0, "single_crossing_count": aggregate["single_crossing_count"], "persistence_confirmed_event_count": aggregate["persistence_confirmed_event_count"], "recovery_count": aggregate["recovery_after_single_crossing_count"]}, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
