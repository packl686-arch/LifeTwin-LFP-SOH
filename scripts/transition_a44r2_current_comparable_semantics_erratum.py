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
PARENT = {
    "research": OUT / "CURRENT_RESEARCH_STATE_V2_1_A35R1_A44R1_SOURCE_COMPARABILITY_COMPLETE_20260826.json",
    "execution": OUT / "CURRENT_EXECUTION_STATUS_V2_1_A35R1_A44R1_SOURCE_COMPARABILITY_COMPLETE_20260826.json",
    "endpoint": OUT / "CURRENT_ENDPOINT_RECERTIFICATION_STATUS_V2_1_A35R1_A44R1_SOURCE_COMPARABILITY_COMPLETE_20260826.json",
    "source": OUT / "CURRENT_SOURCE_GATE_STATUS_V2_1_A35R1_A44R1_SOURCE_COMPARABILITY_COMPLETE_20260826.json",
}
STATUS = "a44r2_current_comparable_semantics_erratum_complete"
RUN_ID = "SOURCE_COMPARABILITY_AUDIT_A44R1_V2_1_A1"
OVERLAY_ID = "LIFETWIN_Q1_V2_1_A44R2_CURRENT_COMPARABLE_SEMANTICS_ERRATUM_COMPLETE_20260826"
PROTOCOL = PROTO / "PROTOCOL_V2_1_AMENDMENT_A44R2_CURRENT_COMPARABLE_SEMANTICS_ERRATUM_20260826.json"
AGGREGATE = OUT / "a44r1a1/comparability_aggregate.json"
REPORT = REPRO / "A44R1_CURRENT_SOURCE_COMPARABILITY_REPORT_20260826.md"
NAMES = {
    "research": "CURRENT_RESEARCH_STATE_V2_1_A35R1_A44R2_CURRENT_COMPARABLE_SEMANTICS_COMPLETE_20260826.json",
    "execution": "CURRENT_EXECUTION_STATUS_V2_1_A35R1_A44R2_CURRENT_COMPARABLE_SEMANTICS_COMPLETE_20260826.json",
    "endpoint": "CURRENT_ENDPOINT_RECERTIFICATION_STATUS_V2_1_A35R1_A44R2_CURRENT_COMPARABLE_SEMANTICS_COMPLETE_20260826.json",
    "source": "CURRENT_SOURCE_GATE_STATUS_V2_1_A35R1_A44R2_CURRENT_COMPARABLE_SEMANTICS_COMPLETE_20260826.json",
}
MANIFEST_NAME = "PROTOCOL_V2_1_A44R2_CURRENT_COMPARABLE_SEMANTICS_ERRATUM_COMPLETE_MANIFEST_20260826.json"
RECEIPT_NAME = "PROTOCOL_V2_1_A44R2_CURRENT_COMPARABLE_SEMANTICS_ERRATUM_COMPLETE_RECEIPT_20260826.json"


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def dump(value: object) -> bytes:
    return (json.dumps(value, ensure_ascii=False, indent=2, sort_keys=True) + "\n").encode("utf-8")


def atomic(path: Path, payload: bytes) -> None:
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_bytes(payload)
    os.replace(tmp, path)


def main() -> int:
    now = datetime.now(timezone.utc).astimezone().isoformat()
    manifest_path = PROTO / MANIFEST_NAME
    manifest = {
        "schema_version": "lifetwin.source_overlay_manifest.v1.a44r2.complete",
        "overlay_id": OVERLAY_ID,
        "protocol_id": "LIFETWIN_Q1_V2_1_A35R1_20260825",
        "erratum_protocol_id": "LIFETWIN_Q1_V2_1_A44R2_20260826",
        "protocol_path": str(PROTOCOL).replace("\\", "/"),
        "protocol_sha256": sha(PROTOCOL),
        "effective_at": now,
        "parent_overlay_id": "LIFETWIN_Q1_V2_1_A44R1_SOURCE_COMPARABILITY_AUDIT_COMPLETE_20260826",
        "aggregate_path": str(AGGREGATE).replace("\\", "/"),
        "aggregate_sha256": sha(AGGREGATE),
        "current_wrapper_path": str(REPORT).replace("\\", "/"),
        "current_wrapper_sha256": sha(REPORT),
        "historical_analysis_eligible_comparable_development_families": 3,
        "current_analysis_eligible_comparable_development_families": 0,
        "model_ready_family_increment": 0,
        "holdout_family_increment": 0,
        "scientific_evidence_increased": False,
    }
    atomic(manifest_path, dump(manifest))
    receipt_path = PROTO / RECEIPT_NAME
    receipt = {
        "schema_version": "lifetwin.source_overlay_receipt.v1.a44r2.complete",
        "overlay_id": OVERLAY_ID,
        "manifest_path": str(manifest_path).replace("\\", "/"),
        "manifest_sha256": sha(manifest_path),
        "receipt_time": now,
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
        "role": "current_comparable_semantics_erratum_no_scientific_increment",
    })
    source["schema_version"] = "lifetwin.current_source_gate_status.v2.1.a35r1.a44r2_complete"
    source.update({
        "current_snapshot_status": STATUS,
        "execution_status": STATUS,
        "active_source_overlays": overlays,
        "active_current_comparable_semantics_overlay": {
            "manifest_path": str(manifest_path).replace("\\", "/"),
            "manifest_sha256": sha(manifest_path),
            "receipt_path": str(receipt_path).replace("\\", "/"),
            "receipt_sha256": sha(receipt_path),
            "historical_analysis_eligible_comparable_development_families": 3,
            "current_analysis_eligible_comparable_development_families": 0,
            "scientific_evidence_increased": False,
        },
        "latest_completed_execution": RUN_ID,
        "latest_terminal_attempt": RUN_ID,
        "next_fixed_source": None,
        "next_fixed_run_id": None,
        "remaining_fixed_source_order": [],
        "in_flight_execution": None,
    })
    source["counts"] = dict(source["counts"])
    source["counts"].update({
        "historical_analysis_eligible_comparable_development_families": 3,
        "analysis_eligible_comparable_development_families": 0,
        "corrected_endpoint_model_ready_development_families": 0,
    })

    research = json.loads(PARENT["research"].read_text(encoding="utf-8"))
    execution = json.loads(PARENT["execution"].read_text(encoding="utf-8"))
    endpoint = json.loads(PARENT["endpoint"].read_text(encoding="utf-8"))
    evidence = {
        "parent_run_id": RUN_ID,
        "protocol_path": str(PROTOCOL).replace("\\", "/"),
        "protocol_sha256": sha(PROTOCOL),
        "aggregate_path": str(AGGREGATE).replace("\\", "/"),
        "aggregate_sha256": sha(AGGREGATE),
        "current_wrapper_path": str(REPORT).replace("\\", "/"),
        "current_wrapper_sha256": sha(REPORT),
        "historical_analysis_eligible_comparable_development_families": 3,
        "current_analysis_eligible_comparable_development_families": 0,
        "corrected_endpoint_model_ready_development_families": 0,
        "source_comparability_status": "blocked",
        "a44r1_comparable_increment": 0,
        "scientific_evidence_increased": False,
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
        })
    research.update({
        "schema_version": "lifetwin.current_research_state.v2.1.a35r1.a44r2_complete",
        "state": STATUS,
        "state_label": "A44R2 current comparable semantics erratum complete; historical=3 current=0; no scientific increment",
        "A44R2_current_comparable_semantics_erratum": evidence,
        "historical_interval_analysis_eligible_comparable_development_families": 3,
        "analysis_eligible_comparable_development_families": 0,
        "corrected_endpoint_model_ready_development_families": 0,
        "interval_internal_holdout_families": 0,
    })
    execution.update({
        "schema_version": "lifetwin.execution_status.v2.1.a35r1.a44r2_complete",
        "state_label": "A44R2 current comparable semantics erratum complete; historical=3 current=0; no scientific increment",
        "A44R2_current_comparable_semantics_erratum": evidence,
        "historical_interval_analysis_eligible_comparable_development_families": 3,
        "analysis_eligible_comparable_development_families": 0,
        "corrected_endpoint_model_ready_development_families": 0,
        "training_authorized": False,
        "prediction_commitment_authorized": False,
        "holdout_numeric_access_authorized": False,
        "holdout_scoring_authorized": False,
    })
    endpoint.update({
        "schema_version": "lifetwin.endpoint_recertification_status.v2.1.a35r1.a44r2_complete",
        "endpoint_status": "A35R1_a44r2_current_comparable_semantics_erratum_complete_no_scientific_increment",
        "state_label": "A44R2 current comparable semantics erratum only",
        "A44R2_current_comparable_semantics_erratum": evidence,
        "historical_interval_analysis_eligible_comparable_development_families": 3,
        "analysis_eligible_comparable_development_families": 0,
        "corrected_endpoint_model_ready_development_families": 0,
        "interval_internal_holdout_families": 0,
        "training_authorized": False,
    })
    values = {"research": research, "execution": execution, "endpoint": endpoint, "source": source}
    for key, name in NAMES.items():
        atomic(OUT / name, dump(values[key]))
        md = (
            "# LifeTwin A35R1 current status | A44R2 semantics erratum complete\n\n"
            f"状态时间：`{now}`\n\n"
            "- 历史 analysis-eligible comparable 候选为 3；A44R1 阻断后当前 analysis-eligible comparable 为 0。\n"
            "- corrected model-ready=0、interval holdout=0；A44R2 只是状态语义勘误，不是模型结果。\n"
            "- A44R1 的三来源流量仍为 MATR 134/83/51、ISU 189/174/15、Michigan 40/40/0；planned schedule/CAR/common schedule 仍未建立。\n"
            "- 训练、预测承诺和 Tongji 个体真值访问仍为 No-Go；JCR Q1 仍未达到。\n"
        )
        atomic(OUT / (name[:-5] + ".md"), md.encode("utf-8"))

    for pointer_name, json_field, md_field, name in (
        ("CURRENT_RESEARCH_STATE_POINTER.json", "current_state_json", "current_state_markdown", NAMES["research"]),
        ("EXECUTION_STATUS_CURRENT_POINTER.json", "current_status_json", "current_status_markdown", NAMES["execution"]),
        ("ENDPOINT_RECERTIFICATION_CURRENT_POINTER.json", "current_status_json", "current_status_markdown", NAMES["endpoint"]),
        ("SOURCE_GATE_CURRENT_POINTER.json", "current_status_json", "current_status_markdown", NAMES["source"]),
    ):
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
        })
        atomic(path, dump(pointer))

    protocol_pointer_path = PROTO / "PROTOCOL_CURRENT_POINTER.json"
    protocol_pointer = json.loads(protocol_pointer_path.read_text(encoding="utf-8"))
    protocol_pointer.update({
        "current_state_status": STATUS,
        "execution_status": STATUS,
        "current_state_transition_id": "A35R1_A44R2_CURRENT_COMPARABLE_SEMANTICS_ERRATUM_COMPLETE_20260826",
        "latest_completed_execution": RUN_ID,
        "latest_terminal_attempt": RUN_ID,
        "in_flight_execution": None,
        "active_current_comparable_semantics_overlay": {
            "manifest_path": str(manifest_path).replace("\\", "/"),
            "manifest_sha256": sha(manifest_path),
            "receipt_path": str(receipt_path).replace("\\", "/"),
            "receipt_sha256": sha(receipt_path),
            "historical_analysis_eligible_comparable_development_families": 3,
            "current_analysis_eligible_comparable_development_families": 0,
            "scientific_evidence_increased": False,
        },
        "source_count_increment": 0,
        "training_authorized": False,
    })
    atomic(protocol_pointer_path, dump(protocol_pointer))
    status = (
        f"# LifeTwin A35R1 当前状态｜A44R2 当前可比语义勘误完成\n\n状态时间：`{now}`\n\n"
        "- A44R2 前向拆分证据等级：历史 analysis-eligible comparable 候选 3；当前 analysis-eligible comparable 0。\n"
        "- A44R1 已证明三来源 measurement/coordinate 与巡检过程不可直接交换；因此当前 pooled/LODO/model-ready 均为 No-Go。\n"
        "- corrected model-ready 0、interval holdout 0；训练、预测承诺和 Tongji 个体真值访问仍为 No-Go；JCR Q1 仍未达到。\n"
    )
    atomic(ROOT / "CURRENT_STATUS.md", status.encode("utf-8"))
    print(json.dumps({"execution_status": STATUS, "historical_comparable": 3, "current_comparable": 0, "scientific_increment": 0}, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
