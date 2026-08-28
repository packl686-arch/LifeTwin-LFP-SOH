from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path

ROOT = Path("research/early_cycle_shift")
OUT = ROOT / "q1_v2_outputs"
POINTER = OUT / "SOURCE_GATE_CURRENT_POINTER.json"
NEW_JSON = OUT / "CURRENT_SOURCE_GATE_STATUS_V2_1_A35R1_FARASIS_A40_NORMALIZED_20260826.json"
NEW_MD = OUT / "CURRENT_SOURCE_GATE_STATUS_V2_1_A35R1_FARASIS_A40_NORMALIZED_20260826.md"


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def dump(value: object) -> bytes:
    return (json.dumps(value, ensure_ascii=False, indent=2, sort_keys=True) + "\n").encode("utf-8")


def atomic(path: Path, payload: bytes) -> None:
    temporary = path.with_name(path.name + ".tmp"); temporary.write_bytes(payload); os.replace(temporary, path)


def main() -> int:
    pointer = json.loads(POINTER.read_text(encoding="utf-8")); old_name = pointer["current_status_json"]; old_path = OUT / old_name; current = json.loads(old_path.read_text(encoding="utf-8"))
    a39 = dict(current.get("Farasis_A39_coordinate_audit_evidence", {})); a39.update({"computation_status": "completed", "terminal_status": "COMPLETE", "scientific_support_gate_status": "not_evaluated_coordinate_diagnostic_only", "superseded_by": None}); current["Farasis_A39_coordinate_audit_execution"] = a39
    a40 = dict(current.get("Farasis_A40_measurement_construct_evidence", {})); a40.update({"computation_status": "completed", "terminal_status": "COMPLETE", "scientific_support_gate_status": "not_evaluated_construct_decision", "superseded_by": None}); current["Farasis_A40_measurement_construct_execution"] = a40
    current["current_snapshot_status"] = "normalized_current_no_stale_running_or_pending_entries"; current["historical_previous_snapshot"] = {"path": f"research/early_cycle_shift/q1_v2_outputs/{old_name}", "sha256": sha(old_path), "status": "historical_superseded_snapshot_retained"}; current["scientific_evidence_increased_by_pointer_update"] = False
    atomic(NEW_JSON, dump(current)); atomic(NEW_MD, b"# A35R1 current source gate | A40 normalized terminal snapshot\n\nA39 and A40 are terminal diagnostic computations; no running/pending execution remains in the current view.\n")
    pointer["current_status_json"] = NEW_JSON.name; pointer["current_status_markdown"] = NEW_MD.name; pointer["sha256"] = {NEW_JSON.name: sha(NEW_JSON), NEW_MD.name: sha(NEW_MD)}; pointer.setdefault("supersedes", []).append(old_name); pointer["supersedes"] = list(dict.fromkeys(pointer["supersedes"])); atomic(POINTER, dump(pointer)); print(json.dumps({"current_status_json": NEW_JSON.name, "a39_status": a39.get("computation_status"), "a40_status": a40.get("computation_status")}, ensure_ascii=False, indent=2)); return 0


if __name__ == "__main__":
    raise SystemExit(main())
