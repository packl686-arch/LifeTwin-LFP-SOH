from __future__ import annotations

from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path


ROOT = Path("research/early_cycle_shift")
OUT = ROOT / "q1_v2_outputs"
PROTO = ROOT / "q1_protocol_v2"
RUN = OUT / "nasa_a43r2r2r1a1"
RUN_ID = "NASA_AMES_ORDINARY_AGEING_PERSISTENCE_STATUS_CORRECTION_A43R2R2R1_V2_1_A1"
STATUS = "nasa_a43r2r2r1_persistence_status_erratum_complete"
OVERLAY_ID = "LIFETWIN_Q1_V2_1_A43R2R2R1_PERSISTENCE_STATUS_ERRATUM_COMPLETE_20260826"
PROTOCOL = PROTO / "PROTOCOL_V2_1_AMENDMENT_A43R2R2R1_PERSISTENCE_STATUS_CORRECTION_ERRATUM_20260826.json"
MANIFEST_NAME = "PROTOCOL_V2_1_A43R2R2R1_PERSISTENCE_STATUS_ERRATUM_COMPLETE_MANIFEST_20260826.json"
RECEIPT_NAME = "PROTOCOL_V2_1_A43R2R2R1_PERSISTENCE_STATUS_ERRATUM_COMPLETE_RECEIPT_20260826.json"
PARENT = {
    "research": "CURRENT_RESEARCH_STATE_V2_1_A35R1_NASA_A43R2R1_COMPLETE_20260826.json",
    "execution": "CURRENT_EXECUTION_STATUS_V2_1_A35R1_NASA_A43R2R1_COMPLETE_20260826.json",
    "endpoint": "CURRENT_ENDPOINT_RECERTIFICATION_STATUS_V2_1_A35R1_NASA_A43R2R1_COMPLETE_20260826.json",
    "source": "CURRENT_SOURCE_GATE_STATUS_V2_1_A35R1_NASA_A43R2R1_COMPLETE_20260826.json",
}


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def dump(value: object) -> bytes:
    return (json.dumps(value, ensure_ascii=False, indent=2, sort_keys=True) + "\n").encode("utf-8")


def atomic(path: Path, payload: bytes) -> None:
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_bytes(payload)
    os.replace(tmp, path)


def main() -> int:
    aggregate_path = RUN / "persistence_status_aggregate.json"
    complete_path = RUN / "COMPLETE.json"
    aggregate = json.loads(aggregate_path.read_text(encoding="utf-8"))
    if not complete_path.is_file() or aggregate.get("run_id") != RUN_ID:
        raise RuntimeError("A43R2R2R1 terminal output is missing or misidentified")
    if aggregate.get("persistence_confirmation_status_counts") != {"confirmed_low": 3, "confirmed_recovery": 0, "no_next_valid_observation": 1, "not_applicable": 30}:
        raise RuntimeError("persistence cross-tab is not the frozen correction")
    now = datetime.now(timezone.utc).astimezone().isoformat()
    manifest_path = PROTO / MANIFEST_NAME
    manifest = {"schema_version": "lifetwin.source_overlay_manifest.v1.a43r2r2r1.complete", "overlay_id": OVERLAY_ID, "protocol_id": "LIFETWIN_Q1_V2_1_A35R1_20260825", "protocol_path": str(PROTOCOL).replace("\\", "/"), "protocol_sha256": sha(PROTOCOL), "effective_at": now, "source_family_id": "NASA_AMES_18650", "source_campaign_id": "NASA_AMES_ORDINARY_AGEING", "role": "post_result_persistence_status_erratum_no_scientific_increment", "aggregate_path": str(aggregate_path).replace("\\", "/"), "aggregate_sha256": sha(aggregate_path), "complete_path": str(complete_path).replace("\\", "/"), "complete_sha256": sha(complete_path), "scientific_evidence_increased": False, "support_increment": 0, "comparable_increment": 0, "model_ready_increment": 0, "holdout_increment": 0}
    atomic(manifest_path, dump(manifest))
    receipt_path = PROTO / RECEIPT_NAME
    receipt = {"schema_version": "lifetwin.source_overlay_receipt.v1.a43r2r2r1.complete", "overlay_id": OVERLAY_ID, "manifest_path": str(manifest_path).replace("\\", "/"), "manifest_sha256": sha(manifest_path), "receipt_time": now, "aggregate_sha256": sha(aggregate_path), "scientific_evidence_increased": False}
    atomic(receipt_path, dump(receipt))
    source = json.loads((OUT / PARENT["source"]).read_text(encoding="utf-8"))
    overlays = list(source.get("active_source_overlays", []))
    overlays.append({"overlay_id": OVERLAY_ID, "manifest_path": str(manifest_path).replace("\\", "/"), "manifest_sha256": sha(manifest_path), "receipt_path": str(receipt_path).replace("\\", "/"), "receipt_sha256": sha(receipt_path), "role": "post_result_persistence_status_erratum_no_scientific_increment"})
    source.update({"schema_version": "lifetwin.current_source_gate_status.v2.1.a35r1.nasa_a43r2r2r1_complete", "current_snapshot_status": STATUS, "execution_status": STATUS, "active_source_overlays": overlays, "active_source_selection_overlay": {"manifest_path": str(manifest_path).replace("\\", "/"), "manifest_sha256": sha(manifest_path), "receipt_path": str(receipt_path).replace("\\", "/"), "receipt_sha256": sha(receipt_path), "scientific_evidence_increased": False, "source_family_id": "NASA_AMES_18650"}, "latest_completed_execution": RUN_ID, "latest_terminal_attempt": RUN_ID, "next_fixed_source": None, "next_fixed_run_id": None, "remaining_fixed_source_order": [], "in_flight_execution": None, "scientific_evidence_increased_by_state_transition_mechanics": False, "scientific_evidence_increased_by_pointer_update": False})
    source["counts"] = dict(source["counts"])
    source["counts"].update({"support_qualified_development_families": 4, "unique_support_qualified_source_families": 4, "current_generation_support_qualified_source_families": 3, "analysis_eligible_comparable_development_families": 3, "corrected_endpoint_model_ready_development_families": 0, "interval_internal_holdout_families": 0})
    research = json.loads((OUT / PARENT["research"]).read_text(encoding="utf-8"))
    execution = json.loads((OUT / PARENT["execution"]).read_text(encoding="utf-8"))
    endpoint = json.loads((OUT / PARENT["endpoint"]).read_text(encoding="utf-8"))
    evidence = {"run_id": RUN_ID, "protocol_path": str(PROTOCOL).replace("\\", "/"), "protocol_sha256": sha(PROTOCOL), "aggregate_path": str(aggregate_path).replace("\\", "/"), "aggregate_sha256": sha(aggregate_path), "source_family_id": "NASA_AMES_18650", "source_campaign_id": "NASA_AMES_ORDINARY_AGEING", "persistence_confirmation_status_counts": aggregate["persistence_confirmation_status_counts"], "recovery_after_confirmed_crossing_count": 1, "individual_capacity_or_endpoint_rows_exported": False, "endpoint_events_created": False, "support_or_model_count_increment": 0, "analysis_eligible_comparable_family_increment": 0, "model_ready_family_increment": 0, "holdout_family_increment": 0, "physical_cycle_p100_claim": False}
    for value in (research, execution, endpoint):
        value.update({"status_time": now, "execution_status": STATUS, "latest_completed_execution": RUN_ID, "latest_terminal_attempt": RUN_ID, "next_fixed_source": None, "next_fixed_run_id": None, "remaining_fixed_source_order": [], "in_flight_execution": None, "scientific_evidence_increased_by_pointer_update": False})
    research.update({"schema_version": "lifetwin.current_research_state.v2.1.a35r1.nasa_a43r2r2r1_complete", "state": STATUS, "state_label": "A43R2R2R1 persistence status erratum complete; no scientific increment", "NASA_A43R2R2R1_persistence_status_erratum": evidence, "support_qualified_development_families": 4, "historical_interval_analysis_eligible_comparable_development_families": 3, "corrected_endpoint_model_ready_development_families": 0, "interval_internal_holdout_families": 0})
    execution.update({"schema_version": "lifetwin.execution_status.v2.1.a35r1.nasa_a43r2r2r1_complete", "execution_status": STATUS, "state_label": "A43R2R2R1 persistence status erratum complete; no scientific increment", "NASA_A43R2R2R1_persistence_status_erratum": evidence, "support_qualified_development_families": 4, "historical_interval_analysis_eligible_comparable_development_families": 3, "corrected_endpoint_model_ready_development_families": 0, "interval_internal_holdout_families": 0, "training_authorized": False, "prediction_commitment_authorized": False, "holdout_numeric_access_authorized": False, "holdout_scoring_authorized": False})
    endpoint.update({"schema_version": "lifetwin.endpoint_recertification_status.v2.1.a35r1.nasa_a43r2r2r1_complete", "endpoint_status": "A35R1_nasa_a43r2r2r1_persistence_status_erratum_complete_no_scientific_increment", "state_label": "A43R2R2R1 persistence status erratum only", "NASA_A43R2R2R1_persistence_status_erratum": evidence, "corrected_endpoint_model_ready_development_families": 0, "interval_internal_holdout_families": 0, "training_authorized": False})
    names = {"research": "CURRENT_RESEARCH_STATE_V2_1_A35R1_NASA_A43R2R2R1_COMPLETE_20260826.json", "execution": "CURRENT_EXECUTION_STATUS_V2_1_A35R1_NASA_A43R2R2R1_COMPLETE_20260826.json", "endpoint": "CURRENT_ENDPOINT_RECERTIFICATION_STATUS_V2_1_A35R1_NASA_A43R2R2R1_COMPLETE_20260826.json", "source": "CURRENT_SOURCE_GATE_STATUS_V2_1_A35R1_NASA_A43R2R2R1_COMPLETE_20260826.json"}
    values = {"research": research, "execution": execution, "endpoint": endpoint, "source": source}
    for key, name in names.items():
        atomic(OUT / name, dump(values[key]))
        atomic(OUT / (name[:-5] + ".md"), b"# A35R1 current status | A43R2R2R1 complete\n\n- Corrected persistence cross-tab: 3 persistence-confirmed (one later recovered) and 1 persistence-unconfirmed with no next valid observation.\n- Scientific increments remain 0; current counts remain 4/3/0/0.\n")
    pointer_specs = (("CURRENT_RESEARCH_STATE_POINTER.json", "current_state_json", "current_state_markdown", names["research"]), ("EXECUTION_STATUS_CURRENT_POINTER.json", "current_status_json", "current_status_markdown", names["execution"]), ("ENDPOINT_RECERTIFICATION_CURRENT_POINTER.json", "current_status_json", "current_status_markdown", names["endpoint"]), ("SOURCE_GATE_CURRENT_POINTER.json", "current_status_json", "current_status_markdown", names["source"]))
    for pointer_name, json_field, md_field, name in pointer_specs:
        path = OUT / pointer_name
        pointer = json.loads(path.read_text(encoding="utf-8"))
        pointer.update({json_field: name, md_field: name[:-5] + ".md", "execution_status": STATUS, "latest_completed_execution": RUN_ID, "in_flight_execution": None, "sha256": {name: sha(OUT / name), name[:-5] + ".md": sha(OUT / (name[:-5] + ".md"))}, "scientific_evidence_increased_by_pointer_update": False})
        atomic(path, dump(pointer))
    protocol_pointer_path = PROTO / "PROTOCOL_CURRENT_POINTER.json"
    protocol_pointer = json.loads(protocol_pointer_path.read_text(encoding="utf-8"))
    protocol_pointer.update({"current_state_status": STATUS, "execution_status": STATUS, "current_state_transition_id": "A35R1_NASA_A43R2R2R1_COMPLETE_20260826", "latest_completed_execution": RUN_ID, "latest_terminal_attempt": RUN_ID, "next_fixed_source": None, "next_fixed_run_id": None, "source_selection_protocol": str(PROTOCOL).replace("\\", "/"), "source_selection_protocol_sha256": sha(PROTOCOL), "active_source_selection_overlay": {"manifest_path": str(manifest_path).replace("\\", "/"), "manifest_sha256": sha(manifest_path), "receipt_path": str(receipt_path).replace("\\", "/"), "receipt_sha256": sha(receipt_path), "scientific_evidence_increased": False, "source_family_id": "NASA_AMES_18650"}, "source_count_increment": 0, "in_flight_execution": None})
    atomic(protocol_pointer_path, dump(protocol_pointer))
    status = f"# LifeTwin A35R1 当前状态｜A43R2R2R1 persistence status erratum 完成\n\n状态时间：`{now}`\n\n- A43R2R2R1 前向更正 A43R2R1 的交叉表：4 first-crossing 中，3 persistence-confirmed（均有下一条低于/等于阈值的有效观察，其中 B0033 后续恢复），1 persistence-unconfirmed（B0054 无下一条有效观察）。不再使用 nonpersistent 表述。\n- 34 total → 8 risk-entry；4 first-crossing + 4 right-censored；其余 26 为 reference_incomplete=4、landmark_unavailable=20、already_failed_before_diagnostic_index=2。\n- 当前唯一支持家族 4、当前代 3、model-ready 0、留出 0；A43R2R2R1 不声称 physical cycle 100/p100；训练、预测承诺和 Tongji 个体真值访问仍为 No-Go；JCR Q1 仍未达到。\n"
    atomic(ROOT / "CURRENT_STATUS.md", status.encode("utf-8"))
    print(json.dumps({"execution_status": STATUS, "run_id": RUN_ID, "support_increment": 0}, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
