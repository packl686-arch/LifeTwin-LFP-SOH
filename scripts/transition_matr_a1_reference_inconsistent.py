"""Forward-close the MATR A1 reference-rule inconsistency and open MATR A2."""

from __future__ import annotations

from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path


ROOT = Path("research/early_cycle_shift")
OUT = ROOT / "q1_v2_outputs"


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def jb(value: object) -> bytes:
    return (json.dumps(value, ensure_ascii=False, indent=2, sort_keys=True) + "\n").encode("utf-8")


def atomic(path: Path, data: bytes) -> None:
    temporary = path.with_name(path.name + ".tmp")
    temporary.write_bytes(data)
    os.replace(temporary, path)


def main() -> int:
    state_pointer = json.loads((OUT / "CURRENT_RESEARCH_STATE_POINTER.json").read_text(encoding="utf-8"))
    state = json.loads((OUT / state_pointer["current_state_json"]).read_text(encoding="utf-8"))
    execution_pointer = json.loads((OUT / "EXECUTION_STATUS_CURRENT_POINTER.json").read_text(encoding="utf-8"))
    execution = json.loads((OUT / execution_pointer["current_status_json"]).read_text(encoding="utf-8"))
    endpoint_pointer = json.loads((OUT / "ENDPOINT_RECERTIFICATION_CURRENT_POINTER.json").read_text(encoding="utf-8"))
    endpoint = json.loads((OUT / endpoint_pointer["current_status_json"]).read_text(encoding="utf-8"))
    source_pointer = json.loads((OUT / "SOURCE_GATE_CURRENT_POINTER.json").read_text(encoding="utf-8"))
    source = json.loads((OUT / source_pointer["current_status_json"]).read_text(encoding="utf-8"))
    matr_aggregate = OUT / "matr35r1a1/aggregate_recertification.json"
    if not matr_aggregate.is_file():
        raise RuntimeError("MATR A1 aggregate is missing")
    old = json.loads(matr_aggregate.read_text(encoding="utf-8"))
    if old.get("reference_rule") != "frozen_nominal_1p1_Ah":
        raise RuntimeError("unexpected MATR A1 metadata")
    now = datetime.now(timezone.utc).astimezone().isoformat()
    matr_aggregate_relative = str(matr_aggregate.resolve().relative_to(Path.cwd().resolve())).replace("\\", "/")
    state.update({"schema_version": "lifetwin.current_research_state.v2.1.a35r1.matr_a1_reference_inconsistent_matr_a2_pending", "state": "A35R1_matr_a1_reference_inconsistent_matr_a2_pending", "status_time": now, "in_flight_execution": None, "next_fixed_source": "MATR_A123_FASTCHARGE", "next_fixed_run_id": "MATR_P100_DELAYED_ENTRY_RECERTIFICATION_V2_1_A35R1_A2", "MATR_A35R1_A1_reference_inconsistency": {"aggregate_path": matr_aggregate_relative, "aggregate_sha256": sha(matr_aggregate), "scientific_status": "endpoint_reference_rule_internally_inconsistent_not_usable_for_current_claims", "old_primary_at_risk": old["primary_support_gate"]["observed_at_risk"], "old_primary_interval_events": old["primary_support_gate"]["observed_interval_events"], "support_count_increment_retracted": 1}})
    state["support_qualified_development_families"] = 4
    execution.update({"schema_version": "lifetwin.execution_status.v2.1.a35r1.matr_a1_reference_inconsistent_matr_a2_pending", "execution_status": "matr_a1_reference_inconsistent_matr_a2_pending", "status_time": now, "in_flight_execution": None, "next_fixed_run_id": "MATR_P100_DELAYED_ENTRY_RECERTIFICATION_V2_1_A35R1_A2"})
    endpoint.update({"schema_version": "lifetwin.endpoint_recertification_status.v2.1.a35r1.matr_a1_reference_inconsistent_matr_a2_pending", "status_time": now, "endpoint_status": "A35R1_matr_a1_reference_inconsistent_matr_a2_pending"})
    endpoint["source_status"]["MATR_A123_FASTCHARGE"] = {"computation_status": "completed_engineering_terminal", "scientific_support_gate_status": "not_usable_reference_rule_inconsistent", "primary_at_risk": old["primary_support_gate"]["observed_at_risk"], "primary_interval_events": old["primary_support_gate"]["observed_interval_events"], "primary_right_censored": old["variant_flows"]["primary_80"]["right_censored"], "analysis_eligible_comparable_family_increment": 0, "corrected_model_ready_family_increment": 0, "measurement_comparability_status": "blocked_reference_rule_inconsistency", "a2_forward_correction_pending": True}
    source.update({"schema_version": "lifetwin.current_source_gate_status.v2.1.a35r1.matr_a1_reference_inconsistent_matr_a2_pending", "status_time": now, "counts": {**source.get("counts", {}), "support_qualified_development_families": 4}, "MATR_A35R1_A1_reference_inconsistency": {"run_id": old["run_id"], "aggregate_path": matr_aggregate_relative, "aggregate_sha256": sha(matr_aggregate), "scientific_status": "endpoint_reference_rule_internally_inconsistent_not_usable_for_current_claims", "support_count_increment_retracted": 1}, "MATR_A35R1_A2_pending": True})
    protocol = json.loads((ROOT / "q1_protocol_v2/PROTOCOL_CURRENT_POINTER.json").read_text(encoding="utf-8"))
    protocol.update({"current_state_status": "matr_a1_reference_inconsistent_matr_a2_pending", "current_state_transition_id": "A35R1_MATR_A1_REFERENCE_INCONSISTENT_A2_PENDING_20260826", "in_flight_execution": None, "next_fixed_source": "MATR_A123_FASTCHARGE", "next_fixed_run_id": "MATR_P100_DELAYED_ENTRY_RECERTIFICATION_V2_1_A35R1_A2", "latest_terminal_attempt": "ISU_P100_DELAYED_ENTRY_RECERTIFICATION_V2_1_A35R1_A1", "execution_status": "matr_a1_reference_inconsistent_matr_a2_pending", "scientific_evidence_increased_by_pointer_update": False})
    entries = [("CURRENT_RESEARCH_STATE_V2_1_A35R1_MATR_A1_REFERENCE_INCONSISTENT_MATR_A2_PENDING_20260826.json", state, "# A35R1 current state | MATR A1 reference inconsistency, A2 pending\n\n- MATR A1 is preserved but not usable for current scientific claims because code and metadata disagree on the reference rule.\n- MATR A2 will use nominal 1.1 Ah across the full chain.\n"), ("CURRENT_EXECUTION_STATUS_V2_1_A35R1_MATR_A1_REFERENCE_INCONSISTENT_MATR_A2_PENDING_20260826.json", execution, "# A35R1 execution | MATR A1 reference inconsistency, A2 pending\n\n- ISU A1 execution failure is preserved separately.\n"), ("CURRENT_ENDPOINT_RECERTIFICATION_STATUS_V2_1_A35R1_MATR_A1_REFERENCE_INCONSISTENT_MATR_A2_PENDING_20260826.json", endpoint, "# A35R1 endpoint | MATR A1 reference inconsistency, A2 pending\n\n- No current MATR scientific support claim is active.\n"), ("CURRENT_SOURCE_GATE_STATUS_V2_1_A35R1_MATR_A1_REFERENCE_INCONSISTENT_MATR_A2_PENDING_20260826.json", source, "# A35R1 source gate | MATR A1 reference inconsistency, A2 pending\n\n- Current support-qualified count is 4; MATR A1 increment is retracted pending A2.\n")]
    for name, value, md in entries:
        atomic(OUT / name, jb(value)); atomic(OUT / (name[:-5] + ".md"), md.encode("utf-8"))
    for pointer_path, field, name in ((OUT / "CURRENT_RESEARCH_STATE_POINTER.json", "current_state_json", entries[0][0]), (OUT / "EXECUTION_STATUS_CURRENT_POINTER.json", "current_status_json", entries[1][0]), (OUT / "ENDPOINT_RECERTIFICATION_CURRENT_POINTER.json", "current_status_json", entries[2][0]), (OUT / "SOURCE_GATE_CURRENT_POINTER.json", "current_status_json", entries[3][0])):
        pointer = json.loads(pointer_path.read_text(encoding="utf-8")); md_name = name[:-5] + ".md"; pointer[field] = name; pointer["current_state_markdown" if field == "current_state_json" else "current_status_markdown"] = md_name; pointer["execution_status"] = "matr_a1_reference_inconsistent_matr_a2_pending"; pointer["sha256"] = {name: sha(OUT / name), md_name: sha(OUT / md_name)}; pointer["scientific_evidence_increased_by_pointer_update"] = False; atomic(pointer_path, jb(pointer))
    atomic(ROOT / "q1_protocol_v2/PROTOCOL_CURRENT_POINTER.json", jb(protocol))
    atomic(ROOT / "CURRENT_STATUS.md", (f"# LifeTwin A35R1 当前状态｜MATR A1 参考规则不一致、A2 待执行\n\n状态时间：`{now}`\n\n- MATR A1 的代码使用前 1–10 个容量中位数，但聚合声明 nominal 1.1 Ah；A1 结果已降级为 endpoint-reference internally inconsistent，不用于当前科学主张。\n- MATR A2 是只修复参考规则的前向新 run；统一使用 nominal 1.1 Ah。\n- ISU A1 是先前的执行器失败，不是零事件或科学门失败。\n- 当前支持合格来源 4 个，历史可比来源 3 个，校正后模型就绪来源 0 个，区间内部留出 0 个。\n- 训练、预测承诺、留出数值访问和评分仍为 No-Go；JCR Q1 仍未达到。\n").encode("utf-8"))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
