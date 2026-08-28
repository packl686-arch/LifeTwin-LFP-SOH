from __future__ import annotations

from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path


ROOT = Path("research/early_cycle_shift")
OUT = ROOT / "q1_v2_outputs"
PROTO = ROOT / "q1_protocol_v2"
RUN = OUT / "nasa_a43r2r1a1"
RUN_ID = "NASA_AMES_ORDINARY_AGEING_COORDINATE_QC_A43R2R1_V2_1_A1"
STATUS = "nasa_a43r2r1_coordinate_qc_complete"
OVERLAY_ID = "LIFETWIN_Q1_V2_1_A43R2R1_COORDINATE_QC_COMPLETE_20260826"
PROTOCOL = PROTO / "PROTOCOL_V2_1_AMENDMENT_A43R2R1_COORDINATE_QC_AUDIT_20260826.json"
MANIFEST_NAME = "PROTOCOL_V2_1_A43R2R1_COORDINATE_QC_COMPLETE_MANIFEST_20260826.json"
RECEIPT_NAME = "PROTOCOL_V2_1_A43R2R1_COORDINATE_QC_COMPLETE_RECEIPT_20260826.json"
STATE_NAME = "CURRENT_RESEARCH_STATE_V2_1_A35R1_NASA_A43R2R1_COMPLETE_20260826.json"
EXEC_NAME = "CURRENT_EXECUTION_STATUS_V2_1_A35R1_NASA_A43R2R1_COMPLETE_20260826.json"
ENDPOINT_NAME = "CURRENT_ENDPOINT_RECERTIFICATION_STATUS_V2_1_A35R1_NASA_A43R2R1_COMPLETE_20260826.json"
SOURCE_NAME = "CURRENT_SOURCE_GATE_STATUS_V2_1_A35R1_NASA_A43R2R1_COMPLETE_20260826.json"
PARENT = {
    "research": "CURRENT_RESEARCH_STATE_V2_1_A35R1_NASA_A43R2_COMPLETE_20260826.json",
    "execution": "CURRENT_EXECUTION_STATUS_V2_1_A35R1_NASA_A43R2_COMPLETE_20260826.json",
    "endpoint": "CURRENT_ENDPOINT_RECERTIFICATION_STATUS_V2_1_A35R1_NASA_A43R2_COMPLETE_20260826.json",
    "source": "CURRENT_SOURCE_GATE_STATUS_V2_1_A35R1_NASA_A43R2_COMPLETE_20260826.json",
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
    aggregate_path = RUN / "coordinate_qc_aggregate.json"
    complete_path = RUN / "COMPLETE.json"
    if not aggregate_path.is_file() or not complete_path.is_file():
        raise RuntimeError("A43R2R1 terminal outputs are missing")
    aggregate = json.loads(aggregate_path.read_text(encoding="utf-8"))
    if aggregate.get("run_id") != RUN_ID or aggregate.get("risk_entry_count") != 8:
        raise RuntimeError("A43R2R1 aggregate identity or risk flow is invalid")
    now = datetime.now(timezone.utc).astimezone().isoformat()
    manifest = {"schema_version": "lifetwin.source_overlay_manifest.v1.a43r2r1.complete", "overlay_id": OVERLAY_ID, "protocol_id": "LIFETWIN_Q1_V2_1_A35R1_20260825", "protocol_path": str(PROTOCOL).replace("\\", "/"), "protocol_sha256": sha(PROTOCOL), "effective_at": now, "source_family_id": "NASA_AMES_18650", "source_campaign_id": "NASA_AMES_ORDINARY_AGEING", "role": "post_result_coordinate_qc_complete_no_scientific_increment", "aggregate_path": str(aggregate_path).replace("\\", "/"), "aggregate_sha256": sha(aggregate_path), "complete_path": str(complete_path).replace("\\", "/"), "complete_sha256": sha(complete_path), "individual_capacity_or_endpoint_rows_exported": False, "scientific_evidence_increased": False, "support_increment": 0, "comparable_increment": 0, "model_ready_increment": 0, "holdout_increment": 0}
    manifest_path = PROTO / MANIFEST_NAME
    atomic(manifest_path, dump(manifest))
    receipt = {"schema_version": "lifetwin.source_overlay_receipt.v1.a43r2r1.complete", "overlay_id": OVERLAY_ID, "manifest_path": str(manifest_path).replace("\\", "/"), "manifest_sha256": sha(manifest_path), "receipt_time": now, "aggregate_sha256": sha(aggregate_path), "individual_capacity_or_endpoint_rows_exported": False, "scientific_evidence_increased": False}
    receipt_path = PROTO / RECEIPT_NAME
    atomic(receipt_path, dump(receipt))
    source = json.loads((OUT / PARENT["source"]).read_text(encoding="utf-8"))
    overlays = list(source.get("active_source_overlays", []))
    overlays.append({"overlay_id": OVERLAY_ID, "manifest_path": str(manifest_path).replace("\\", "/"), "manifest_sha256": sha(manifest_path), "receipt_path": str(receipt_path).replace("\\", "/"), "receipt_sha256": sha(receipt_path), "role": "post_result_coordinate_qc_complete_no_scientific_increment"})
    source.update({"schema_version": "lifetwin.current_source_gate_status.v2.1.a35r1.nasa_a43r2r1_complete", "current_snapshot_status": STATUS, "execution_status": STATUS, "active_source_overlays": overlays, "active_source_selection_overlay": {"manifest_path": str(manifest_path).replace("\\", "/"), "manifest_sha256": sha(manifest_path), "receipt_path": str(receipt_path).replace("\\", "/"), "receipt_sha256": sha(receipt_path), "scientific_evidence_increased": False, "source_family_id": "NASA_AMES_18650"}, "latest_completed_execution": RUN_ID, "latest_terminal_attempt": RUN_ID, "next_fixed_source": None, "next_fixed_run_id": None, "remaining_fixed_source_order": [], "in_flight_execution": None, "scientific_evidence_increased_by_state_transition_mechanics": False, "scientific_evidence_increased_by_pointer_update": False})
    source["counts"] = dict(source["counts"])
    source["counts"].update({"support_qualified_development_families": 4, "unique_support_qualified_source_families": 4, "current_generation_support_qualified_source_families": 3, "analysis_eligible_comparable_development_families": 3, "corrected_endpoint_model_ready_development_families": 0, "interval_internal_holdout_families": 0})
    research = json.loads((OUT / PARENT["research"]).read_text(encoding="utf-8"))
    execution = json.loads((OUT / PARENT["execution"]).read_text(encoding="utf-8"))
    endpoint = json.loads((OUT / PARENT["endpoint"]).read_text(encoding="utf-8"))
    evidence = {"run_id": RUN_ID, "protocol_path": str(PROTOCOL).replace("\\", "/"), "protocol_sha256": sha(PROTOCOL), "aggregate_path": str(aggregate_path).replace("\\", "/"), "aggregate_sha256": sha(aggregate_path), "source_family_id": "NASA_AMES_18650", "source_campaign_id": "NASA_AMES_ORDINARY_AGEING", "numeric_values_opened": True, "coordinate_qc_rows_exported": True, "raw_to_discharge_mapping_exported": True, "individual_capacity_or_endpoint_rows_exported": False, "diagnostic_event_counts_created": True, "endpoint_events_created": False, "support_or_model_count_increment": 0, "analysis_eligible_comparable_family_increment": 0, "model_ready_family_increment": 0, "holdout_family_increment": 0, "physical_cycle_p100_claim": False, "risk_entry_count": 8, "any_first_crossing_count": 4, "persistence_confirmed_count": 3, "nonpersistent_single_crossing_count": 1, "right_censored_count": 4, "reference_incomplete_count": 4, "landmark_unavailable_count": 20, "already_failed_before_diagnostic_index_count": 2}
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
    research.update({"schema_version": "lifetwin.current_research_state.v2.1.a35r1.nasa_a43r2r1_complete", "state": STATUS, "state_label": "A43R2R1 coordinate QC complete; no scientific increment", "NASA_A43R2R1_coordinate_qc": evidence, "support_qualified_development_families": 4, "historical_interval_analysis_eligible_comparable_development_families": 3, "corrected_endpoint_model_ready_development_families": 0, "interval_internal_holdout_families": 0})
    execution.update({"schema_version": "lifetwin.execution_status.v2.1.a35r1.nasa_a43r2r1_complete", "execution_status": STATUS, "state_label": "A43R2R1 coordinate QC complete; no scientific increment", "NASA_A43R2R1_coordinate_qc": evidence, "support_qualified_development_families": 4, "historical_interval_analysis_eligible_comparable_development_families": 3, "corrected_endpoint_model_ready_development_families": 0, "interval_internal_holdout_families": 0, "training_authorized": False, "prediction_commitment_authorized": False, "holdout_numeric_access_authorized": False, "holdout_scoring_authorized": False})
    endpoint.update({"schema_version": "lifetwin.endpoint_recertification_status.v2.1.a35r1.nasa_a43r2r1_complete", "endpoint_status": "A35R1_nasa_a43r2r1_coordinate_qc_complete_no_scientific_increment", "state_label": "A43R2R1 coordinate QC only", "NASA_A43R2R1_coordinate_qc": evidence, "corrected_endpoint_model_ready_development_families": 0, "interval_internal_holdout_families": 0, "training_authorized": False})
    for name, value in ((STATE_NAME, research), (EXEC_NAME, execution), (ENDPOINT_NAME, endpoint), (SOURCE_NAME, source)):
        atomic(OUT / name, dump(value))
        atomic(OUT / (name[:-5] + ".md"), "# A35R1 current status | A43R2R1 complete\n\n- Per-cell coordinate QC and raw→discharge mapping are available without capacity/endpoint rows.\n- Flow is 34 total → 8 risk-entry; support/comparable/model-ready/holdout increments remain 4/3/0/0.\n".encode("utf-8"))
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
    protocol_pointer.update({"current_state_status": STATUS, "execution_status": STATUS, "current_state_transition_id": "A35R1_NASA_A43R2R1_COMPLETE_20260826", "latest_completed_execution": RUN_ID, "latest_terminal_attempt": RUN_ID, "next_fixed_source": None, "next_fixed_run_id": None, "source_selection_protocol": str(PROTOCOL).replace("\\", "/"), "source_selection_protocol_sha256": sha(PROTOCOL), "active_source_selection_overlay": {"manifest_path": str(manifest_path).replace("\\", "/"), "manifest_sha256": sha(manifest_path), "receipt_path": str(receipt_path).replace("\\", "/"), "receipt_sha256": sha(receipt_path), "scientific_evidence_increased": False, "source_family_id": "NASA_AMES_18650"}, "source_count_increment": 0, "scientific_evidence_increased_by_pointer_update": False, "in_flight_execution": None})
    atomic(protocol_pointer_path, dump(protocol_pointer))
    atomic(ROOT / "CURRENT_STATUS.md", f"# LifeTwin A35R1 当前状态｜A43R2R1 坐标质量与流量审计完成\n\n状态时间：`{now}`\n\n- A43R2R1 保留 A43R2 原结果并补齐 34 个电芯的 raw-operation→discharge-index 映射、哈希和坐标 QC。\n- 34 total → 8 risk-entry；4 first-crossing（3 persistent、1 nonpersistent 且恢复）+4 right-censored；其余为 reference_incomplete=4、landmark_unavailable=20、already_failed_before_diagnostic_index=2。\n- reference_incomplete 原因：B0042/B0043/B0044 各有 1 个前10位置 nonpositive；B0052 前10位置有 6 个 non_scalar_or_non_numeric。\n- A43R2/R1 均不声称 physical cycle 100/p100；当前唯一支持家族 4、当前代 3、model-ready 0、留出 0；训练、预测承诺和 Tongji 个体真值访问仍为 No-Go；JCR Q1 仍未达到。\n".encode("utf-8"))
    print(json.dumps({"execution_status": STATUS, "run_id": RUN_ID, "risk_entry_count": 8, "support_increment": 0}, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
