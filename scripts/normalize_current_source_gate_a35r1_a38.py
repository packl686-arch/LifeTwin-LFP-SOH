"""Create a forward normalized source-gate snapshot after A38."""

from __future__ import annotations

from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path

ROOT = Path("research/early_cycle_shift")
OUT = ROOT / "q1_v2_outputs"
CURRENT_POINTER = OUT / "SOURCE_GATE_CURRENT_POINTER.json"
NEW_JSON = OUT / "CURRENT_SOURCE_GATE_STATUS_V2_1_A35R1_FARASIS_A38_NORMALIZED_20260826.json"
NEW_MD = OUT / "CURRENT_SOURCE_GATE_STATUS_V2_1_A35R1_FARASIS_A38_NORMALIZED_20260826.md"


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def dump(value: object) -> bytes:
    return (json.dumps(value, ensure_ascii=False, indent=2, sort_keys=True) + "\n").encode("utf-8")


def atomic(path: Path, payload: bytes) -> None:
    temporary = path.with_name(path.name + ".tmp")
    temporary.write_bytes(payload)
    os.replace(temporary, path)


def main() -> int:
    pointer = json.loads(CURRENT_POINTER.read_text(encoding="utf-8"))
    old_name = pointer["current_status_json"]
    old_path = OUT / old_name
    old = json.loads(old_path.read_text(encoding="utf-8"))
    now = datetime.now(timezone.utc).astimezone().isoformat()

    normalized = dict(old)
    normalized["schema_version"] = "lifetwin.current_source_gate_status.v2.1.a35r1.farasis_a38_normalized"
    normalized["status_time"] = now
    normalized["current_snapshot_status"] = "normalized_current_no_stale_running_or_pending_entries"
    normalized["historical_previous_snapshot"] = {
        "path": f"research/early_cycle_shift/q1_v2_outputs/{old_name}",
        "sha256": sha(old_path),
        "status": "historical_superseded_snapshot_retained",
    }
    normalized["D_LFPDATA_SOURCE_INVENTORY_pending"] = False
    normalized["D_LFPDATA_source_selection_pending"] = False
    normalized["D_LFPDATA_inventory_status"] = "completed_metadata_only_superseded_by_farasis_overlay"
    normalized["D_LFPDATA_source_selection_status"] = "completed_farasis_development_candidate_selected"
    normalized["Farasis_coordinate_audit_pending"] = True
    normalized["Farasis_numeric_qualification_pending"] = True
    normalized["ISU_A35R1_A2R1_execution"] = dict(normalized["ISU_A35R1_A2R1_terminal_evidence"])
    normalized["ISU_A35R1_A2R1_execution"].update({"computation_status": "completed", "terminal_status": "COMPLETE", "superseded_by": None})
    normalized["ISU_A35R1_A2R1_pending"] = False
    normalized["ISU_A35R1_A2_pending"] = False
    normalized["ISU_A35R1_A2_pending_status"] = "superseded_by_ISU_A2R1"
    normalized["ISU_A35R1_execution"] = dict(normalized["ISU_A35R1_A1_terminal_failure"])
    normalized["ISU_A35R1_execution"].update({"computation_status": "failed_execution_before_payload_access", "terminal_status": "FAILED", "superseded_by": "ISU_P100_DELAYED_ENTRY_RECERTIFICATION_V2_1_A35R1_A2R1"})
    normalized["MATR_A35R1_A2_execution"] = dict(normalized["MATR_A35R1_A2_terminal_evidence"])
    normalized["MATR_A35R1_A2_execution"].update({"computation_status": "completed", "terminal_status": "COMPLETE", "superseded_by": None})
    normalized["MATR_A35R1_A2_pending"] = False
    normalized["MATR_A35R1_A2_pending_status"] = "superseded_by_MATR_A2_terminal_evidence"
    normalized["active_source_overlays"] = [
        {
            "overlay_id": "LIFETWIN_Q1_V2_1_A37R2_FARASIS_SOURCE_OVERLAY_20260826",
            "manifest_path": "research/early_cycle_shift/q1_protocol_v2/PROTOCOL_V2_1_A37R2_FARASIS_SOURCE_OVERLAY_EFFECTIVE_MANIFEST_20260826.json",
            "manifest_sha256": sha(ROOT / "q1_protocol_v2/PROTOCOL_V2_1_A37R2_FARASIS_SOURCE_OVERLAY_EFFECTIVE_MANIFEST_20260826.json"),
            "receipt_path": "research/early_cycle_shift/q1_protocol_v2/PROTOCOL_V2_1_A37R2_FARASIS_SOURCE_OVERLAY_EFFECTIVE_RECEIPT_20260826.json",
            "receipt_sha256": sha(ROOT / "q1_protocol_v2/PROTOCOL_V2_1_A37R2_FARASIS_SOURCE_OVERLAY_EFFECTIVE_RECEIPT_20260826.json"),
            "role": "structure_only_no_support_increment",
        },
        {
            "overlay_id": "LIFETWIN_Q1_V2_1_A38_FARASIS_RAW_SEMANTICS_PILOT_20260826",
            "manifest_path": "research/early_cycle_shift/q1_protocol_v2/PROTOCOL_V2_1_A38_FARASIS_RAW_SEMANTICS_PILOT_EFFECTIVE_MANIFEST_20260826.json",
            "manifest_sha256": sha(ROOT / "q1_protocol_v2/PROTOCOL_V2_1_A38_FARASIS_RAW_SEMANTICS_PILOT_EFFECTIVE_MANIFEST_20260826.json"),
            "receipt_path": "research/early_cycle_shift/q1_protocol_v2/PROTOCOL_V2_1_A38_FARASIS_RAW_SEMANTICS_PILOT_EFFECTIVE_RECEIPT_20260826.json",
            "receipt_sha256": sha(ROOT / "q1_protocol_v2/PROTOCOL_V2_1_A38_FARASIS_RAW_SEMANTICS_PILOT_EFFECTIVE_RECEIPT_20260826.json"),
            "role": "aggregate_semantics_only_no_support_increment",
        },
    ]
    normalized["scientific_evidence_increased_by_pointer_update"] = False
    normalized["counts"] = dict(normalized["counts"])
    normalized["counts"].update({
        "support_qualified_development_families": 4,
        "unique_support_qualified_source_families": 4,
        "current_generation_support_qualified_source_families": 3,
        "support_qualification_attempt_count": 3,
        "analysis_eligible_comparable_development_families": 3,
        "corrected_endpoint_model_ready_development_families": 0,
        "interval_internal_holdout_families": 0,
    })

    if NEW_JSON.exists() or NEW_MD.exists():
        raise RuntimeError("normalized current source snapshot already exists")
    atomic(NEW_JSON, dump(normalized))
    markdown = f"""# A35R1 current source gate | normalized after Farasis A38

Status time: `{now}`

- Four unique support-qualified families: MATR, ISU, Michigan, SDU.
- Three current-generation support computations: MATR, ISU, Michigan. Re-certification attempts do not create families.
- MATR A2 and ISU A2R1 are COMPLETE support computations; ISU A1, MATR A1 and prior A2/pending entries are historical terminal/superseded records, not running work.
- D:/LFPData inventory and Farasis selection are complete historical governance steps; Farasis A37R2 structure and A38 semantics are descriptive only.
- Farasis coordinate audit is the next fixed source-specific diagnostic; no p100/L80 events, support increment, model training or holdout scoring.
- Active overlays are hash-bound in the JSON snapshot.
- Corrected model-ready families: 0; interval holdout families: 0; JCR Q1: not reached.
"""
    atomic(NEW_MD, markdown.encode("utf-8"))
    pointer["current_status_json"] = NEW_JSON.name
    pointer["current_status_markdown"] = NEW_MD.name
    pointer["execution_status"] = "farasis_semantics_pilot_complete_coordinate_audit_pending"
    pointer["in_flight_execution"] = None
    pointer["sha256"] = {NEW_JSON.name: sha(NEW_JSON), NEW_MD.name: sha(NEW_MD)}
    pointer["scientific_evidence_increased_by_pointer_update"] = False
    pointer.setdefault("supersedes", []).append(old_name)
    pointer["supersedes"] = list(dict.fromkeys(pointer["supersedes"]))
    atomic(CURRENT_POINTER, dump(pointer))
    print(json.dumps({"current_status_json": NEW_JSON.name, "sha256": sha(NEW_JSON)}, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
