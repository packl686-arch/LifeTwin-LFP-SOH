"""Forward-close the A35R1 current pointers after MATR completion.

The original activation transaction remains immutable.  This writes a dated
forward state transaction whose manifest binds the new current views and both
Michigan/MATR terminal artifacts.
"""

from __future__ import annotations

from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path


ROOT = Path.cwd()
RESEARCH = ROOT / "research/early_cycle_shift"
OUTPUT = RESEARCH / "q1_v2_outputs"


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def jb(value: object) -> bytes:
    return (json.dumps(value, ensure_ascii=False, indent=2, sort_keys=True) + "\n").encode("utf-8")


def atomic(path: Path, data: bytes) -> None:
    temp = path.with_name(path.name + ".tmp")
    temp.write_bytes(data)
    os.replace(temp, path)


def main() -> int:
    now = datetime.now(timezone.utc).astimezone().isoformat()
    state_pointer_path = OUTPUT / "CURRENT_RESEARCH_STATE_POINTER.json"
    execution_pointer_path = OUTPUT / "EXECUTION_STATUS_CURRENT_POINTER.json"
    endpoint_pointer_path = OUTPUT / "ENDPOINT_RECERTIFICATION_CURRENT_POINTER.json"
    source_pointer_path = OUTPUT / "SOURCE_GATE_CURRENT_POINTER.json"
    protocol_pointer_path = RESEARCH / "q1_protocol_v2/PROTOCOL_CURRENT_POINTER.json"
    state_pointer = json.loads(state_pointer_path.read_text(encoding="utf-8"))
    state_path = OUTPUT / state_pointer["current_state_json"]
    state = json.loads(state_path.read_text(encoding="utf-8"))
    matr_aggregate_path = OUTPUT / "matr35r1a1/aggregate_recertification.json"
    matr_aggregate = json.loads(matr_aggregate_path.read_text(encoding="utf-8"))
    primary = matr_aggregate["primary_support_gate"]
    endpoint_name = "CURRENT_ENDPOINT_RECERTIFICATION_STATUS_V2_1_A35R1_MATR_COMPLETE_ISU_PENDING_20260826.json"
    endpoint_md_name = endpoint_name[:-5] + ".md"
    endpoint = {
        "schema_version": "lifetwin.endpoint_recertification_status.v2.1.a35r1.matr_complete",
        "status_time": now,
        "effective_protocol_id": state["effective_protocol_id"],
        "effective_protocol_chain_sha256": state["effective_protocol_chain_sha256"],
        "endpoint_status": "A35R1_matr_completed_ISU_pending",
        "source_status": {
            "MICHIGAN_BATTERY_LAB_NMC": {
                "computation_status": "completed",
                "scientific_support_gate_status": "passed_support_gate",
                "primary_at_risk": 40,
                "primary_interval_events": 40,
                "primary_right_censored": 0,
                "analysis_eligible_comparable_family_increment": 0,
                "corrected_model_ready_family_increment": 0,
                "planned_schedule_provenance": "not_established_by_candidate_adapter",
                "common_schedule_sensitivity_executed": False,
                "measurement_comparability_status": "blocked_pending_schedule_and_construct_sensitivity",
            },
            "MATR_A123_FASTCHARGE": {
                "computation_status": "completed",
                "scientific_support_gate_status": primary["scientific_support_gate_status"],
                "primary_at_risk": primary["observed_at_risk"],
                "primary_interval_events": primary["observed_interval_events"],
                "primary_right_censored": matr_aggregate["variant_flows"]["primary_80"]["right_censored"],
                "analysis_eligible_comparable_family_increment": 0,
                "corrected_model_ready_family_increment": 0,
                "planned_schedule_provenance": matr_aggregate["inspection_process_diagnostics"]["planned_schedule_provenance"],
                "common_schedule_sensitivity_executed": matr_aggregate["inspection_process_diagnostics"]["common_schedule_sensitivity_executed"],
                "measurement_comparability_status": "blocked_pending_schedule_and_construct_sensitivity",
            },
            "UCONN_ISU_ILCC_AGING": "pending_not_started",
        },
        "support_qualified_development_families": 5,
        "historical_interval_analysis_eligible_comparable_development_families": 3,
        "corrected_endpoint_model_ready_development_families": 0,
        "interval_internal_holdout_families": 0,
        "measurement_comparability_equals_model_performance": False,
        "support_pass_equals_measurement_comparability": False,
        "training_authorized": False,
        "prediction_commitment_authorized": False,
        "holdout_numeric_access_authorized": False,
        "holdout_scoring_authorized": False,
        "source_gate_pointer": "SOURCE_GATE_CURRENT_POINTER.json",
        "source_endpoint_recertification_execution_authorized": True,
        "scientific_evidence_increased_by_pointer_update": False,
    }
    endpoint_path = OUTPUT / endpoint_name
    endpoint_md = OUTPUT / endpoint_md_name
    atomic(endpoint_path, jb(endpoint))
    atomic(endpoint_md, "# A35R1 endpoint state｜MATR complete, ISU pending\n\n- MATR support gate passed; comparable/model-ready increments remain 0.\n- Inspection process and measurement comparability remain blocked.\n".encode("utf-8"))
    endpoint_pointer = json.loads(endpoint_pointer_path.read_text(encoding="utf-8"))
    endpoint_pointer.update({"current_status_json": endpoint_name, "current_status_markdown": endpoint_md_name, "corrected_endpoint_model_ready_family_count": 0, "interval_internal_holdout_family_count": 0, "training_authorized": False, "scientific_evidence_increased_by_pointer_update": False, "sha256": {endpoint_name: sha(endpoint_path), endpoint_md_name: sha(endpoint_md)}})
    atomic(endpoint_pointer_path, jb(endpoint_pointer))
    current_status = "\n".join([
        "# LifeTwin A35R1 当前状态｜MATR 完成、ISU 待开始", "", f"状态时间：`{now}`", "",
        "- A35R1 当前固定来源已完成 MATR 一次性重认证；下一固定来源为 ISU。",
        f"- MATR primary p100：135 个 ITT 中 {primary['observed_at_risk']} 个进入风险集、{primary['observed_interval_events']} 个区间事件、{matr_aggregate['variant_flows']['primary_80']['right_censored']} 个右删失；这是观察定义的端点支持结果，不是模型性能或确认性证据。",
        "- MATR 支持数量门通过，但 planned inspection schedule provenance 未建立、CAR/非信息性巡检假设未证明、共同日程敏感性未执行。",
        "- 当前支持合格来源为 5 个；历史可比来源为 3 个；校正后模型就绪来源仍为 0；区间内部留出为 0。",
        "- MATR 的可比来源增量、模型就绪增量和留出增量均为 0；训练、预测承诺、留出数值访问和评分仍为 No-Go。",
        "- Michigan 与 MATR 均不得因支持数量门通过而被解释为跨来源测量可比或模型成功。",
        "- Tongji 仍是同任务保管的 process-sealed internal holdout with aggregate qualification exposure；个体真值未打开、未评分，不称外部/盲法验证。",
        "- JCR Q1 质量门仍未达到；当前科学缺口是测量构念/巡检过程可比性、来源级模型结果和真正未见留出。", "",
    ])
    atomic(RESEARCH / "CURRENT_STATUS.md", current_status.encode("utf-8"))
    current_files = {
        "research/early_cycle_shift/CURRENT_STATUS.md": sha(RESEARCH / "CURRENT_STATUS.md"),
        "research/early_cycle_shift/q1_protocol_v2/PROTOCOL_CURRENT_POINTER.json": sha(protocol_pointer_path),
        "research/early_cycle_shift/q1_v2_outputs/CURRENT_RESEARCH_STATE_POINTER.json": sha(state_pointer_path),
        "research/early_cycle_shift/q1_v2_outputs/ENDPOINT_RECERTIFICATION_CURRENT_POINTER.json": sha(endpoint_pointer_path),
        "research/early_cycle_shift/q1_v2_outputs/EXECUTION_STATUS_CURRENT_POINTER.json": sha(execution_pointer_path),
        "research/early_cycle_shift/q1_v2_outputs/SOURCE_GATE_CURRENT_POINTER.json": sha(source_pointer_path),
    }
    immutable = {
        "research/early_cycle_shift/q1_v2_outputs/m35r1a1/COMPLETE.json": sha(OUTPUT / "m35r1a1/COMPLETE.json"),
        "research/early_cycle_shift/q1_v2_outputs/m35r1a1/PAYLOAD_MANIFEST.json": sha(OUTPUT / "m35r1a1/PAYLOAD_MANIFEST.json"),
        "research/early_cycle_shift/q1_v2_outputs/m35r1a1/aggregate_recertification.json": sha(OUTPUT / "m35r1a1/aggregate_recertification.json"),
        "research/early_cycle_shift/q1_v2_outputs/matr35r1a1/COMPLETE.json": sha(OUTPUT / "matr35r1a1/COMPLETE.json"),
        "research/early_cycle_shift/q1_v2_outputs/matr35r1a1/PAYLOAD_MANIFEST.json": sha(OUTPUT / "matr35r1a1/PAYLOAD_MANIFEST.json"),
        "research/early_cycle_shift/q1_v2_outputs/matr35r1a1/aggregate_recertification.json": sha(OUTPUT / "matr35r1a1/aggregate_recertification.json"),
    }
    transaction_name = "A35R1_MATR_COMPLETE_CURRENT_STATE_TRANSACTION_20260826.json"
    transaction = {
        "schema_version": "lifetwin.current_state_transaction.v2.a35r1.matr_complete",
        "transition_id": "A35R1_MATR_COMPLETE_ISU_PENDING_20260826",
        "commit_status": "committed",
        "protocol_id": state["effective_protocol_id"],
        "effective_protocol_chain_sha256": state["effective_protocol_chain_sha256"],
        "activation_commit_token": "5d00751b5028688b5ca49e691d43e5699a1fd8895a981bfc44e7a54f831f4b37",
        "source_gate_pointer_sha256": sha(source_pointer_path),
        "current_pointer_candidate_sha256": current_files,
        "immutable_output_sha256": immutable,
        "commit_pointer_written_last": True,
        "scientific_evidence_increased_by_commit_pointer": False,
    }
    transaction_path = OUTPUT / transaction_name
    atomic(transaction_path, jb(transaction))
    commit = json.loads((OUTPUT / "CURRENT_STATE_TRANSACTION_POINTER.json").read_text(encoding="utf-8"))
    commit.update({"schema_version": "lifetwin.current_state_transaction_pointer.v2.a35r1.matr_complete", "transition_id": transaction["transition_id"], "transaction_manifest": transaction_name, "transaction_manifest_sha256": sha(transaction_path), "current_files_sha256": current_files, "immutable_output_sha256": immutable, "source_gate_pointer_sha256": sha(source_pointer_path), "scientific_evidence_increased_by_commit_pointer": False})
    atomic(OUTPUT / "CURRENT_STATE_TRANSACTION_POINTER.json", jb(commit))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
