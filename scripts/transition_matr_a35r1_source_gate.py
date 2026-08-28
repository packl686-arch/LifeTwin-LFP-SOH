"""Publish the unique source-gate snapshot after MATR computation."""

from __future__ import annotations

from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path


ROOT = Path("research/early_cycle_shift")
OUTPUT = ROOT / "q1_v2_outputs"
POINTER = OUTPUT / "SOURCE_GATE_CURRENT_POINTER.json"
OLD = OUTPUT / "CURRENT_SOURCE_GATE_STATUS_V2_1_A35R1_MICHIGAN_COMPLETE_20260825.json"
RUN = OUTPUT / "matr35r1a1"


def _sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _bytes(value: object) -> bytes:
    return (json.dumps(value, ensure_ascii=False, indent=2, sort_keys=True) + "\n").encode("utf-8")


def _atomic(path: Path, data: bytes) -> None:
    temp = path.with_name(path.name + ".tmp")
    temp.write_bytes(data)
    os.replace(temp, path)


def main() -> int:
    now = datetime.now(timezone.utc).astimezone().isoformat()
    old = json.loads(OLD.read_text(encoding="utf-8"))
    aggregate_path = RUN / "aggregate_recertification.json"
    aggregate = json.loads(aggregate_path.read_text(encoding="utf-8"))
    complete_path = RUN / "COMPLETE.json"
    primary = aggregate["primary_support_gate"]
    state_name = "CURRENT_SOURCE_GATE_STATUS_V2_1_A35R1_MATR_COMPLETE_ISU_PENDING_20260826.json"
    md_name = state_name[:-5] + ".md"
    status = {
        "schema_version": "lifetwin.current_source_gate_status.v2.1.a35r1.matr_complete",
        "status_time": now,
        "effective_protocol_id": old["effective_protocol_id"],
        "effective_protocol_chain_sha256": old["effective_protocol_chain_sha256"],
        "MATR_A35R1_source_gate_transition": {
            "support_gate_status": primary["scientific_support_gate_status"],
            "support_count_increment": 1 if primary["scientific_support_gate_status"] == "passed_support_gate" else 0,
            "analysis_eligible_comparable_increment": 0,
            "corrected_model_ready_increment": 0,
            "holdout_increment": 0,
            "planned_schedule_provenance": aggregate["inspection_process_diagnostics"]["planned_schedule_provenance"],
            "common_schedule_sensitivity_executed": aggregate["inspection_process_diagnostics"]["common_schedule_sensitivity_executed"],
        },
        "MATR_A35R1_terminal_evidence": {
            "run_id": aggregate["run_id"],
            "aggregate_path": str(aggregate_path).replace("\\", "/"),
            "aggregate_sha256": _sha(aggregate_path),
            "complete_path": str(complete_path).replace("\\", "/"),
            "complete_sha256": _sha(complete_path),
            "primary_at_risk": primary["observed_at_risk"],
            "primary_interval_events": primary["observed_interval_events"],
            "primary_right_censored": aggregate["variant_flows"]["primary_80"]["right_censored"],
            "scientific_support_gate_status": primary["scientific_support_gate_status"],
            "evidence_role": aggregate["evidence_role"],
            "model_performance_evidence": False,
        },
        "counts": {
            "support_qualified_development_families": 5 if primary["scientific_support_gate_status"] == "passed_support_gate" else 4,
            "analysis_eligible_comparable_development_families": 3,
            "corrected_endpoint_model_ready_development_families": 0,
            "interval_internal_holdout_families": 0,
            "required_development_families": 4,
            "required_process_sealed_internal_holdout_families": 2,
        },
        "decision": "MATR_support_gate_passed_but_measurement_comparability_and_inspection_process_unestablished; comparable_0_model_ready_0_training_no_go",
        "support_pass_equal_measurement_comparability": False,
        "support_pass_equal_model_ready": False,
        "formal_training_authorized": False,
        "formal_prediction_commitment_authorized": False,
        "formal_holdout_numeric_access_authorized": False,
        "formal_holdout_scoring_authorized": False,
        "tongji_boundary": old["tongji_boundary"],
        "historical_previous_snapshot": OLD.name,
        "scientific_evidence_increased_by_pointer_update": False,
    }
    status_path = OUTPUT / state_name
    md_path = OUTPUT / md_name
    _atomic(status_path, _bytes(status))
    _atomic(md_path, ("# A35R1 source gate｜MATR complete, ISU pending\n\n- Support-qualified families: 5; comparable analysis families: 3; corrected model-ready: 0; holdout: 0.\n- MATR support gate is not measurement comparability or model evidence.\n- Planned schedule/CAR sensitivity remains unresolved; training and holdout remain No-Go.\n").encode("utf-8"))
    pointer = json.loads(POINTER.read_text(encoding="utf-8"))
    pointer.update({"current_status_json": state_name, "current_status_markdown": md_name, "scientific_evidence_increased_by_pointer_update": False, "sha256": {state_name: _sha(status_path), md_name: _sha(md_path)}})
    _atomic(POINTER, _bytes(pointer))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
