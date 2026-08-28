"""Record the Farasis A37R2 structure-only completion without changing science counts."""

from __future__ import annotations

from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path


ROOT = Path("research/early_cycle_shift")
OUT = ROOT / "q1_v2_outputs"
PROTO = ROOT / "q1_protocol_v2"
STATE_NAME = "CURRENT_RESEARCH_STATE_V2_1_A35R1_FARASIS_STRUCTURE_COMPLETE_20260826.json"
EXEC_NAME = "CURRENT_EXECUTION_STATUS_V2_1_A35R1_FARASIS_STRUCTURE_COMPLETE_20260826.json"
ENDPOINT_NAME = "CURRENT_ENDPOINT_RECERTIFICATION_STATUS_V2_1_A35R1_FARASIS_STRUCTURE_COMPLETE_20260826.json"
SOURCE_NAME = "CURRENT_SOURCE_GATE_STATUS_V2_1_A35R1_FARASIS_STRUCTURE_COMPLETE_20260826.json"
RUN_ID = "FARASIS_A37R2_STRUCTURE_AUDIT_V2_1_A1"
NEXT_RUN = "FARASIS_A38_INTERVAL_QUALIFICATION_V2_1_A1"
AGGREGATE = OUT / "farasis37r2a1/aggregate_structure_audit.json"
COMPLETE = OUT / "farasis37r2a1/COMPLETE.json"
A37_FAIL = OUT / "farasis37a1/FAILED.json"
A37R1_FAIL = OUT / "farasis37r1a1/FAILED.json"


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def dump(value: object) -> bytes:
    return (json.dumps(value, ensure_ascii=False, indent=2, sort_keys=True) + "\n").encode("utf-8")


def atomic(path: Path, payload: bytes) -> None:
    temporary = path.with_name(path.name + ".tmp")
    temporary.write_bytes(payload)
    os.replace(temporary, path)


def load_current(pointer_name: str, field: str) -> dict:
    pointer = json.loads((OUT / pointer_name).read_text(encoding="utf-8"))
    return json.loads((OUT / pointer[field]).read_text(encoding="utf-8"))


def main() -> int:
    for path in (AGGREGATE, COMPLETE, A37_FAIL, A37R1_FAIL):
        if not path.is_file():
            raise RuntimeError(f"Farasis A37R2 evidence missing: {path}")
    aggregate = json.loads(AGGREGATE.read_text(encoding="utf-8"))
    if aggregate.get("run_id") != RUN_ID or aggregate.get("parquet_row_values_read") is not False or aggregate.get("support_or_model_count_increment") != 0:
        raise RuntimeError("Farasis A37R2 aggregate boundary invalid")
    now = datetime.now(timezone.utc).astimezone().isoformat()
    state = load_current("CURRENT_RESEARCH_STATE_POINTER.json", "current_state_json")
    execution = load_current("EXECUTION_STATUS_CURRENT_POINTER.json", "current_status_json")
    endpoint = load_current("ENDPOINT_RECERTIFICATION_CURRENT_POINTER.json", "current_status_json")
    source = load_current("SOURCE_GATE_CURRENT_POINTER.json", "current_status_json")
    farasis = {
        "source_family_id": "FARASIS_COMMERCIAL_NMC",
        "structure_run_id": RUN_ID,
        "structure_complete_path": str(COMPLETE).replace("\\", "/"),
        "structure_complete_sha256": sha(COMPLETE),
        "structure_aggregate_path": str(AGGREGATE).replace("\\", "/"),
        "structure_aggregate_sha256": sha(AGGREGATE),
        "a37_failure_path": str(A37_FAIL).replace("\\", "/"),
        "a37_failure_sha256": sha(A37_FAIL),
        "a37r1_failure_path": str(A37R1_FAIL).replace("\\", "/"),
        "a37r1_failure_sha256": sha(A37R1_FAIL),
        "member_count": aggregate["member_file_count"],
        "cell_type_count": aggregate["cell_type_count"],
        "parquet_footer_schema_read": True,
        "parquet_row_values_read": False,
        "numeric_or_endpoint_values_read": False,
        "scientific_support_gate_status": "not_evaluated_structure_only",
        "measurement_comparability_status": "not_evaluated",
        "support_or_model_count_increment": 0,
        "next_numeric_run_id": NEXT_RUN,
    }
    state.update({"schema_version": "lifetwin.current_research_state.v2.1.a35r1.farasis_structure_complete", "state": "A35R1_farasis_structure_audit_complete_numeric_qualification_pending", "status_time": now, "in_flight_execution": None, "latest_completed_execution": RUN_ID, "latest_terminal_attempt": RUN_ID, "next_fixed_source": "FARASIS_COMMERCIAL_NMC", "next_fixed_run_id": NEXT_RUN, "remaining_fixed_source_order": ["FARASIS_COMMERCIAL_NMC"], "Farasis_A37R2_structure_evidence": farasis, "support_qualified_development_families": 4, "current_generation_support_qualified_development_families": 3, "corrected_endpoint_model_ready_development_families": 0, "interval_internal_holdout_families": 0, "scientific_evidence_increased_by_state_transition_mechanics": False})
    execution.update({"schema_version": "lifetwin.execution_status.v2.1.a35r1.farasis_structure_complete", "execution_status": "farasis_structure_complete_numeric_qualification_pending", "status_time": now, "in_flight_execution": None, "latest_completed_execution": RUN_ID, "next_fixed_source": "FARASIS_COMMERCIAL_NMC", "next_fixed_run_id": NEXT_RUN, "Farasis_A37R2_structure_evidence": farasis, "training_authorized": False, "holdout_numeric_access_authorized": False, "holdout_scoring_authorized": False})
    endpoint.update({"schema_version": "lifetwin.endpoint_recertification_status.v2.1.a35r1.farasis_structure_complete", "status_time": now, "endpoint_status": "A35R1_farasis_structure_complete_numeric_qualification_pending", "latest_completed_execution": RUN_ID, "next_fixed_run_id": NEXT_RUN, "Farasis_A37R2_structure_evidence": farasis, "corrected_endpoint_model_ready_development_families": 0, "interval_internal_holdout_families": 0, "training_authorized": False})
    source.update({"schema_version": "lifetwin.current_source_gate_status.v2.1.a35r1.farasis_structure_complete", "status_time": now, "Farasis_A37R2_structure_evidence": farasis, "Farasis_numeric_qualification_pending": True, "scientific_evidence_increased_by_pointer_update": False})
    source["counts"].update({"support_qualified_development_families": 4, "unique_support_qualified_source_families": 4, "current_generation_support_qualified_source_families": 3, "analysis_eligible_comparable_development_families": 3, "corrected_endpoint_model_ready_development_families": 0, "interval_internal_holdout_families": 0})
    protocol_path = PROTO / "PROTOCOL_CURRENT_POINTER.json"
    protocol = json.loads(protocol_path.read_text(encoding="utf-8"))
    protocol.update({"current_state_status": "farasis_structure_complete_numeric_qualification_pending", "current_state_transition_id": "A35R1_FARASIS_A37R2_STRUCTURE_COMPLETE_20260826", "execution_status": "farasis_structure_complete_numeric_qualification_pending", "in_flight_execution": None, "next_fixed_source": "FARASIS_COMMERCIAL_NMC", "next_fixed_run_id": NEXT_RUN, "scientific_evidence_increased_by_pointer_update": False})
    entries = [(STATE_NAME, state, "# A35R1 current state | Farasis structure audit complete\n\n- A37/A1 and A37R1/A1 path-contract failures are immutable execution failures.\n- A37R2 read 123 Parquet member identities and one footer schema per cell type; no row values or endpoint qualification.\n- Farasis remains support/comparability/model-not-ready 0; next numeric qualification requires a new locked protocol.\n"), (EXEC_NAME, execution, "# A35R1 execution status | Farasis structure audit complete\n\n- Latest completed execution is structure-only; no science counts increased.\n"), (ENDPOINT_NAME, endpoint, "# A35R1 endpoint status | Farasis numeric qualification pending\n\n- No Farasis endpoint or support result exists yet.\n"), (SOURCE_NAME, source, "# A35R1 source gate | Farasis structure only\n\n- Unique support families 4; current-generation support families 3; model-ready 0; holdout 0.\n")]
    for name, value, md in entries:
        atomic(OUT / name, dump(value)); atomic(OUT / (name[:-5] + ".md"), md.encode("utf-8"))
    for pointer_name, field, md_field, name in [("CURRENT_RESEARCH_STATE_POINTER.json", "current_state_json", "current_state_markdown", STATE_NAME), ("EXECUTION_STATUS_CURRENT_POINTER.json", "current_status_json", "current_status_markdown", EXEC_NAME), ("ENDPOINT_RECERTIFICATION_CURRENT_POINTER.json", "current_status_json", "current_status_markdown", ENDPOINT_NAME), ("SOURCE_GATE_CURRENT_POINTER.json", "current_status_json", "current_status_markdown", SOURCE_NAME)]:
        path = OUT / pointer_name; pointer = json.loads(path.read_text(encoding="utf-8")); pointer[field] = name; pointer[md_field] = name[:-5] + ".md"; pointer["execution_status"] = "farasis_structure_complete_numeric_qualification_pending"; pointer["in_flight_execution"] = None; pointer["sha256"] = {name: sha(OUT / name), name[:-5] + ".md": sha(OUT / (name[:-5] + ".md"))}; pointer["scientific_evidence_increased_by_pointer_update"] = False; atomic(path, dump(pointer))
    atomic(protocol_path, dump(protocol))
    status = "\n".join([f"# LifeTwin A35R1 当前状态｜Farasis 结构审计完成、数值资格待开始", "", f"状态时间：`{now}`", "", "- 当前唯一支持合格来源家族 4 个（MATR、ISU、Michigan、SDU）；A35R1 本代支持计算 3 个唯一家族。重认证次数不增加 family count。", "- Farasis A37R2：123 个成员、8 个 cell type；读取了每类一个 Parquet footer schema，但没有读取行值、端点或寿命标签；support/comparable/model-ready 增量 0。", "- A37/A1、A37R1/A1 的路径合同执行失败保留为 immutable failure，不解释为科学失败。", "- 下一固定任务是新 run ID 的 Farasis 数值资格协议；在新协议锁定前不做 endpoint、训练或模型评价。", "- 训练、预测承诺、留出访问和评分仍为 No-Go；Tongji 仍是 process-sealed internal holdout with aggregate qualification exposure；JCR Q1 仍未达到。", "", "q1_v2_current_effective_protocol = a35r1_", "q1_v2_latest_completed_execution = FARASIS_A37R2_STRUCTURE_AUDIT_V2_1_A1_", "q1_v2_in_flight_execution = none_", "current_evidence_map = research/early_cycle_shift/reproducibility/CURRENT_EVIDENCE_MAP_POINTER.json", ""])
    atomic(ROOT / "CURRENT_STATUS.md", (status + "\n").encode("utf-8"))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
