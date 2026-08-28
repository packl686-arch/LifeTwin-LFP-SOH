"""Atomically advance the current A35R1 state around the MATR run."""

from __future__ import annotations

import argparse
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
from typing import Any


OUTPUT = Path("research/early_cycle_shift/q1_v2_outputs")
ROOT_STATUS = Path("research/early_cycle_shift/CURRENT_STATUS.md")
POINTER = OUTPUT / "CURRENT_RESEARCH_STATE_POINTER.json"
EXEC_POINTER = OUTPUT / "EXECUTION_STATUS_CURRENT_POINTER.json"


def _sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _json_bytes(value: object) -> bytes:
    return (json.dumps(value, ensure_ascii=False, indent=2, sort_keys=True) + "\n").encode("utf-8")


def _atomic(path: Path, data: bytes) -> None:
    temporary = path.with_name(path.name + ".tmp")
    temporary.write_bytes(data)
    os.replace(temporary, path)


def _now() -> str:
    return datetime.now(timezone.utc).astimezone().isoformat()


def _current() -> tuple[dict[str, Any], dict[str, Any], dict[str, Any]]:
    pointer = json.loads(POINTER.read_text(encoding="utf-8"))
    state_path = OUTPUT / (pointer.get("current_state_json") or pointer["target_path"])
    execution = json.loads(EXEC_POINTER.read_text(encoding="utf-8"))
    execution_path = OUTPUT / execution["current_status_json"]
    return pointer, json.loads(state_path.read_text(encoding="utf-8")), json.loads(execution_path.read_text(encoding="utf-8"))


def _write_state(state: dict[str, Any], execution: dict[str, Any], *, suffix: str, label: str) -> None:
    state_name = f"CURRENT_RESEARCH_STATE_V2_1_A35R1_MATR_{suffix}_20260826.json"
    state_md_name = state_name[:-5] + ".md"
    execution_name = f"CURRENT_EXECUTION_STATUS_V2_1_A35R1_MATR_{suffix}_20260826.json"
    execution_md_name = execution_name[:-5] + ".md"
    state_path = OUTPUT / state_name
    state_md = OUTPUT / state_md_name
    execution_path = OUTPUT / execution_name
    execution_md = OUTPUT / execution_md_name
    _atomic(state_path, _json_bytes(state))
    _atomic(state_md, (f"# A35R1 current state｜MATR {label}\n\n- Scientific evidence remains gated; this file is the unique machine-linked state.\n- Model-ready increment: 0; holdout scoring: No-Go.\n").encode("utf-8"))
    _atomic(execution_path, _json_bytes(execution))
    _atomic(execution_md, (f"# A35R1 execution status｜MATR {label}\n\n- Lifecycle state: `{label}`.\n- This is not model-performance evidence.\n").encode("utf-8"))
    pointer, _, _ = _current()
    pointer["current_state_json"] = state_name
    pointer["current_state_markdown"] = state_md_name
    pointer["sha256"] = {state_name: _sha(state_path), state_md_name: _sha(state_md)}
    pointer["scientific_evidence_increased_by_pointer_update"] = False
    _atomic(POINTER, _json_bytes(pointer))
    execution_pointer = json.loads(EXEC_POINTER.read_text(encoding="utf-8"))
    execution_pointer["current_status_json"] = execution_name
    execution_pointer["current_status_markdown"] = execution_md_name
    execution_pointer["execution_status"] = label
    execution_pointer["sha256"] = {execution_name: _sha(execution_path), execution_md_name: _sha(execution_md)}
    execution_pointer["scientific_evidence_increased_by_pointer_update"] = False
    _atomic(EXEC_POINTER, _json_bytes(execution_pointer))
    status = "\n".join([
        f"# LifeTwin A35R1 当前状态｜MATR {label}", "", f"状态时间：`{state['status_time']}`", "",
        f"- A35R1 当前固定来源为 MATR；生命周期状态：`{label}`。",
        "- Michigan 已完成但可比来源增量 0；MATR 不改变模型就绪计数，除非未来明确通过测量构念与巡检过程门。",
        "- 当前校正后模型就绪来源仍为 0；训练、预测承诺、留出访问和评分仍 No-Go。",
        "- 该状态更新是可追踪工程交接，不是模型性能或确认性证据。", "",
    ])
    _atomic(ROOT_STATUS, status.encode("utf-8"))


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--status", choices=("running", "completed"), required=True)
    parser.add_argument("--run-id", default="MATR_P100_DELAYED_ENTRY_RECERTIFICATION_V2_1_A35R1_A1")
    args = parser.parse_args()
    pointer, state, execution = _current()
    now = _now()
    if args.status == "running":
        state.update({"schema_version": "lifetwin.current_research_state.v2.1.a35r1.matr_running", "state": "A35R1_matr_running", "status_time": now, "in_flight_execution": {"run_id": args.run_id, "run_basename": "matr35r1a1", "status": "running", "started_at": now}, "latest_completed_execution": state.get("latest_completed_execution"), "next_fixed_source": "MATR_A123_FASTCHARGE"})
        execution.update({"schema_version": "lifetwin.execution_status.v2.1.a35r1.matr_running", "status_time": now, "execution_status": "matr_running", "in_flight_execution": state["in_flight_execution"]})
        _write_state(state, execution, suffix="RUNNING", label="running")
    else:
        run_dir = OUTPUT.resolve() / "matr35r1a1"
        aggregate_path = run_dir / "aggregate_recertification.json"
        aggregate = json.loads(aggregate_path.read_text(encoding="utf-8"))
        primary = aggregate["primary_support_gate"]
        passed = primary["scientific_support_gate_status"] == "passed_support_gate"
        state.update({"schema_version": "lifetwin.current_research_state.v2.1.a35r1.matr_completed", "state": "A35R1_matr_completed_isu_pending", "status_time": now, "in_flight_execution": None, "latest_completed_execution": args.run_id, "next_fixed_source": "UCONN_ISU_ILCC_AGING", "remaining_fixed_source_order": ["UCONN_ISU_ILCC_AGING"], "MATR_A35R1_terminal_evidence": {"complete_path": str((run_dir / "COMPLETE.json").relative_to(Path.cwd())).replace("\\", "/"), "complete_sha256": _sha(run_dir / "COMPLETE.json"), "aggregate_path": str(aggregate_path.relative_to(Path.cwd())).replace("\\", "/"), "aggregate_sha256": _sha(aggregate_path), "primary_at_risk": primary["observed_at_risk"], "primary_interval_events": primary["observed_interval_events"], "scientific_support_gate_status": primary["scientific_support_gate_status"], "analysis_eligible_comparable_family_increment": 0, "model_ready_family_increment": 0, "planned_schedule_provenance": aggregate["inspection_process_diagnostics"]["planned_schedule_provenance"], "common_schedule_sensitivity_executed": aggregate["inspection_process_diagnostics"]["common_schedule_sensitivity_executed"], "model_performance_evidence": False}, "support_qualified_development_families": int(state.get("support_qualified_development_families", 0)) + (1 if passed else 0)})
        execution.update({"schema_version": "lifetwin.execution_status.v2.1.a35r1.matr_completed", "execution_status": "matr_completed_isu_pending", "status_time": now, "in_flight_execution": None, "latest_completed_execution": args.run_id})
        _write_state(state, execution, suffix="COMPLETED_ISU_PENDING", label="completed; ISU pending")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
