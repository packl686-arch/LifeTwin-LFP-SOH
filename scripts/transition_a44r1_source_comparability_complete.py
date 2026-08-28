from __future__ import annotations

from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path


ROOT = Path("research/early_cycle_shift")
OUT = ROOT / "q1_v2_outputs"
PROTO = ROOT / "q1_protocol_v2"
REPRO = ROOT / "reproducibility"
RUN = OUT / "a44r1a1"
RUN_ID = "SOURCE_COMPARABILITY_AUDIT_A44R1_V2_1_A1"
STATUS = "a44r1_source_comparability_audit_complete"
OVERLAY_ID = "LIFETWIN_Q1_V2_1_A44R1_SOURCE_COMPARABILITY_AUDIT_COMPLETE_20260826"
PROTOCOL = PROTO / "PROTOCOL_V2_1_AMENDMENT_A44R1_SOURCE_COMPARABILITY_AUDIT_20260826.json"
AGGREGATE = RUN / "comparability_aggregate.json"
COMPLETE = RUN / "COMPLETE.json"
PARENT = {
    "research": OUT / "CURRENT_RESEARCH_STATE_V2_1_A35R1_NASA_A43R2R2R1_COMPLETE_20260826.json",
    "execution": OUT / "CURRENT_EXECUTION_STATUS_V2_1_A35R1_NASA_A43R2R2R1_COMPLETE_20260826.json",
    "endpoint": OUT / "CURRENT_ENDPOINT_RECERTIFICATION_STATUS_V2_1_A35R1_NASA_A43R2R2R1_COMPLETE_20260826.json",
    "source": OUT / "CURRENT_SOURCE_GATE_STATUS_V2_1_A35R1_NASA_A43R2R2R1_COMPLETE_20260826.json",
}
NAMES = {
    "research": "CURRENT_RESEARCH_STATE_V2_1_A35R1_A44R1_SOURCE_COMPARABILITY_COMPLETE_20260826.json",
    "execution": "CURRENT_EXECUTION_STATUS_V2_1_A35R1_A44R1_SOURCE_COMPARABILITY_COMPLETE_20260826.json",
    "endpoint": "CURRENT_ENDPOINT_RECERTIFICATION_STATUS_V2_1_A35R1_A44R1_SOURCE_COMPARABILITY_COMPLETE_20260826.json",
    "source": "CURRENT_SOURCE_GATE_STATUS_V2_1_A35R1_A44R1_SOURCE_COMPARABILITY_COMPLETE_20260826.json",
}
MANIFEST_NAME = "PROTOCOL_V2_1_A44R1_SOURCE_COMPARABILITY_AUDIT_COMPLETE_MANIFEST_20260826.json"
RECEIPT_NAME = "PROTOCOL_V2_1_A44R1_SOURCE_COMPARABILITY_AUDIT_COMPLETE_RECEIPT_20260826.json"


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def dump(value: object) -> bytes:
    return (json.dumps(value, ensure_ascii=False, indent=2, sort_keys=True) + "\n").encode("utf-8")


def atomic(path: Path, payload: bytes) -> None:
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_bytes(payload)
    os.replace(tmp, path)


def main() -> int:
    aggregate = json.loads(AGGREGATE.read_text(encoding="utf-8"))
    complete = json.loads(COMPLETE.read_text(encoding="utf-8"))
    if aggregate.get("run_id") != RUN_ID or complete.get("run_id") != RUN_ID:
        raise RuntimeError("A44R1 output identity mismatch")
    rows = {row["source_family_id"]: row for row in aggregate["source_rows"]}
    required = {
        "MATR_A123_FASTCHARGE": (134, 83, 51),
        "UCONN_ISU_ILCC_AGING": (189, 174, 15),
        "MICHIGAN_BATTERY_LAB_NMC": (40, 40, 0),
    }
    for family, (risk, events, censored) in required.items():
        row = rows[family]
        if (row["at_risk"], row["interval_events"], row["right_censored"]) != (risk, events, censored):
            raise RuntimeError(f"A44R1 flow mismatch for {family}")
    if any(row["measurement_comparability_increment"] or row["model_ready_increment"] for row in rows.values()):
        raise RuntimeError("A44R1 has an unexpected scientific increment")
    now = datetime.now(timezone.utc).astimezone().isoformat()
    manifest_path = PROTO / MANIFEST_NAME
    manifest = {
        "schema_version": "lifetwin.source_overlay_manifest.v1.a44r1.complete",
        "overlay_id": OVERLAY_ID,
        "protocol_id": "LIFETWIN_Q1_V2_1_A35R1_20260825",
        "protocol_path": str(PROTOCOL).replace("\\", "/"),
        "protocol_sha256": sha(PROTOCOL),
        "effective_at": now,
        "audit_protocol_id": "LIFETWIN_Q1_V2_1_A44R1_20260826",
        "source_family_ids": sorted(rows),
        "aggregate_path": str(AGGREGATE).replace("\\", "/"),
        "aggregate_sha256": sha(AGGREGATE),
        "complete_path": str(COMPLETE).replace("\\", "/"),
        "complete_sha256": sha(COMPLETE),
        "scientific_evidence_increased": False,
        "support_increment": 0,
        "comparable_increment": 0,
        "model_ready_increment": 0,
        "holdout_increment": 0,
        "schedule_car_common_sensitivity_all_false": True,
    }
    atomic(manifest_path, dump(manifest))
    receipt_path = PROTO / RECEIPT_NAME
    receipt = {
        "schema_version": "lifetwin.source_overlay_receipt.v1.a44r1.complete",
        "overlay_id": OVERLAY_ID,
        "manifest_path": str(manifest_path).replace("\\", "/"),
        "manifest_sha256": sha(manifest_path),
        "receipt_time": now,
        "aggregate_sha256": sha(AGGREGATE),
        "scientific_evidence_increased": False,
    }
    atomic(receipt_path, dump(receipt))

    source = json.loads(PARENT["source"].read_text(encoding="utf-8"))
    overlays = list(source.get("active_source_overlays", []))
    overlays.append({
        "overlay_id": OVERLAY_ID,
        "manifest_path": str(manifest_path).replace("\\", "/"),
        "manifest_sha256": sha(manifest_path),
        "receipt_path": str(receipt_path).replace("\\", "/"),
        "receipt_sha256": sha(receipt_path),
        "role": "post_result_source_comparability_audit_no_scientific_increment",
    })
    source.update({
        "schema_version": "lifetwin.current_source_gate_status.v2.1.a35r1.a44r1_complete",
        "current_snapshot_status": STATUS,
        "execution_status": STATUS,
        "active_source_overlays": overlays,
        "active_source_comparability_overlay": {
            "manifest_path": str(manifest_path).replace("\\", "/"),
            "manifest_sha256": sha(manifest_path),
            "receipt_path": str(receipt_path).replace("\\", "/"),
            "receipt_sha256": sha(receipt_path),
            "scientific_evidence_increased": False,
            "source_family_ids": sorted(rows),
        },
        "latest_completed_execution": RUN_ID,
        "latest_terminal_attempt": RUN_ID,
        "next_fixed_source": None,
        "next_fixed_run_id": None,
        "remaining_fixed_source_order": [],
        "in_flight_execution": None,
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

    research = json.loads(PARENT["research"].read_text(encoding="utf-8"))
    execution = json.loads(PARENT["execution"].read_text(encoding="utf-8"))
    endpoint = json.loads(PARENT["endpoint"].read_text(encoding="utf-8"))
    evidence = {
        "run_id": RUN_ID,
        "protocol_path": str(PROTOCOL).replace("\\", "/"),
        "protocol_sha256": sha(PROTOCOL),
        "aggregate_path": str(AGGREGATE).replace("\\", "/"),
        "aggregate_sha256": sha(AGGREGATE),
        "source_family_ids": sorted(rows),
        "flows": {family: {"at_risk": row["at_risk"], "interval_events": row["interval_events"], "right_censored": row["right_censored"]} for family, row in rows.items()},
        "schedule_and_construct_comparability": "blocked",
        "planned_schedule_established_all": False,
        "car_established_all": False,
        "common_schedule_sensitivity_executed_all": False,
        "measurement_and_coordinate_classes_interchangeable": False,
        "individual_capacity_or_endpoint_rows_exported": False,
        "endpoint_events_created": False,
        "support_or_model_count_increment": 0,
        "analysis_eligible_comparable_family_increment": 0,
        "model_ready_family_increment": 0,
        "holdout_family_increment": 0,
    }
    for value in (research, execution, endpoint):
        value.update({
            "status_time": now,
            "execution_status": STATUS,
            "latest_completed_execution": RUN_ID,
            "latest_terminal_attempt": RUN_ID,
            "next_fixed_source": None,
            "next_fixed_run_id": None,
            "remaining_fixed_source_order": [],
            "in_flight_execution": None,
            "scientific_evidence_increased_by_pointer_update": False,
        })
    research.update({
        "schema_version": "lifetwin.current_research_state.v2.1.a35r1.a44r1_complete",
        "state": STATUS,
        "state_label": "A44R1 source comparability audit complete; no scientific increment",
        "A44R1_source_comparability_audit": evidence,
        "support_qualified_development_families": 4,
        "historical_interval_analysis_eligible_comparable_development_families": 3,
        "corrected_endpoint_model_ready_development_families": 0,
        "interval_internal_holdout_families": 0,
    })
    execution.update({
        "schema_version": "lifetwin.execution_status.v2.1.a35r1.a44r1_complete",
        "execution_status": STATUS,
        "state_label": "A44R1 source comparability audit complete; no scientific increment",
        "A44R1_source_comparability_audit": evidence,
        "support_qualified_development_families": 4,
        "historical_interval_analysis_eligible_comparable_development_families": 3,
        "corrected_endpoint_model_ready_development_families": 0,
        "interval_internal_holdout_families": 0,
        "training_authorized": False,
        "prediction_commitment_authorized": False,
        "holdout_numeric_access_authorized": False,
        "holdout_scoring_authorized": False,
    })
    endpoint.update({
        "schema_version": "lifetwin.endpoint_recertification_status.v2.1.a35r1.a44r1_complete",
        "endpoint_status": "A35R1_a44r1_source_comparability_audit_complete_no_scientific_increment",
        "state_label": "A44R1 source comparability audit only",
        "A44R1_source_comparability_audit": evidence,
        "corrected_endpoint_model_ready_development_families": 0,
        "interval_internal_holdout_families": 0,
        "training_authorized": False,
    })
    values = {"research": research, "execution": execution, "endpoint": endpoint, "source": source}
    for key, name in NAMES.items():
        atomic(OUT / name, dump(values[key]))
        md = (
            "# LifeTwin A35R1 current status | A44R1 source comparability audit complete\n\n"
            f"状态时间：`{now}`\n\n"
            "- A44R1 完成 MATR/ISU/Michigan 来源级可比性审计；这是 post-result audit，不是模型性能证据。\n"
            "- 流量为 MATR 134/83/51、ISU 189/174/15、Michigan 40/40/0（at-risk/events/right-censored）。\n"
            "- 三者 measurement/coordinate classes 不可直接互换；planned schedule 未建立、CAR/非信息性巡检未证明、共同日程敏感性均未执行。\n"
            "- 支持唯一家族 4、当前代 3、历史可比 3、校正后 model-ready 0、区间留出 0；训练、预测承诺、Tongji 个体真值访问仍为 No-Go；JCR Q1 仍未达到。\n"
        )
        atomic(OUT / (name[:-5] + ".md"), md.encode("utf-8"))

    pointer_specs = (
        ("CURRENT_RESEARCH_STATE_POINTER.json", "current_state_json", "current_state_markdown", NAMES["research"]),
        ("EXECUTION_STATUS_CURRENT_POINTER.json", "current_status_json", "current_status_markdown", NAMES["execution"]),
        ("ENDPOINT_RECERTIFICATION_CURRENT_POINTER.json", "current_status_json", "current_status_markdown", NAMES["endpoint"]),
        ("SOURCE_GATE_CURRENT_POINTER.json", "current_status_json", "current_status_markdown", NAMES["source"]),
    )
    for pointer_name, json_field, md_field, name in pointer_specs:
        path = OUT / pointer_name
        pointer = json.loads(path.read_text(encoding="utf-8"))
        pointer.update({
            json_field: name,
            md_field: name[:-5] + ".md",
            "execution_status": STATUS,
            "latest_completed_execution": RUN_ID,
            "latest_terminal_attempt": RUN_ID,
            "in_flight_execution": None,
            "sha256": {name: sha(OUT / name), name[:-5] + ".md": sha(OUT / (name[:-5] + ".md"))},
            "scientific_evidence_increased_by_pointer_update": False,
        })
        atomic(path, dump(pointer))

    protocol_pointer_path = PROTO / "PROTOCOL_CURRENT_POINTER.json"
    protocol_pointer = json.loads(protocol_pointer_path.read_text(encoding="utf-8"))
    protocol_pointer.update({
        "current_state_status": STATUS,
        "execution_status": STATUS,
        "current_state_transition_id": "A35R1_A44R1_SOURCE_COMPARABILITY_COMPLETE_20260826",
        "latest_completed_execution": RUN_ID,
        "latest_terminal_attempt": RUN_ID,
        "in_flight_execution": None,
        "active_source_comparability_overlay": {
            "manifest_path": str(manifest_path).replace("\\", "/"),
            "manifest_sha256": sha(manifest_path),
            "receipt_path": str(receipt_path).replace("\\", "/"),
            "receipt_sha256": sha(receipt_path),
            "scientific_evidence_increased": False,
            "source_family_ids": sorted(rows),
        },
        "source_count_increment": 0,
        "training_authorized": False,
    })
    atomic(protocol_pointer_path, dump(protocol_pointer))
    status = (
        f"# LifeTwin A35R1 当前状态｜A44R1 来源可比性审计完成\n\n状态时间：`{now}`\n\n"
        "- A44R1 完成 MATR/ISU/Michigan 来源级可比性审计：MATR 134/83/51、ISU 189/174/15、Michigan 40/40/0。\n"
        "- 三者 measurement/coordinate classes 不可直接互换；planned schedule 未建立、CAR/非信息性巡检未证明、共同日程敏感性均未执行。该审计不产生 pooled model、LODO 或留出评分。\n"
        "- 当前支持唯一家族 4、A35R1 当前代支持 3、历史可比 3、校正后 model-ready 0、区间内部留出 0；训练、预测承诺和 Tongji 个体真值访问仍为 No-Go；JCR Q1 仍未达到。\n"
    )
    atomic(ROOT / "CURRENT_STATUS.md", status.encode("utf-8"))
    print(json.dumps({"execution_status": STATUS, "run_id": RUN_ID, "scientific_increment": 0}, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
