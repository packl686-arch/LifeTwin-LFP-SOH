from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path

ROOT = Path("research/early_cycle_shift")
OUT = ROOT / "q1_v2_outputs"
POINTER = OUT / "SOURCE_GATE_CURRENT_POINTER.json"
NEW_JSON = OUT / "CURRENT_SOURCE_GATE_STATUS_V2_1_A35R1_FARASIS_A40_OVERLAY_BOUND_20260826.json"
NEW_MD = OUT / "CURRENT_SOURCE_GATE_STATUS_V2_1_A35R1_FARASIS_A40_OVERLAY_BOUND_20260826.md"


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def dump(value: object) -> bytes:
    return (json.dumps(value, ensure_ascii=False, indent=2, sort_keys=True) + "\n").encode("utf-8")


def atomic(path: Path, payload: bytes) -> None:
    temporary = path.with_name(path.name + ".tmp"); temporary.write_bytes(payload); os.replace(temporary, path)


def main() -> int:
    pointer = json.loads(POINTER.read_text(encoding="utf-8")); old_name = pointer["current_status_json"]; old_path = OUT / old_name; current = json.loads(old_path.read_text(encoding="utf-8"))
    overlay_path = ROOT / "q1_protocol_v2/PROTOCOL_V2_1_A40_FARASIS_MEASUREMENT_CONSTRUCT_EFFECTIVE_MANIFEST_20260826.json"; receipt_path = ROOT / "q1_protocol_v2/PROTOCOL_V2_1_A40_FARASIS_MEASUREMENT_CONSTRUCT_EFFECTIVE_RECEIPT_20260826.json"
    overlays = list(current.get("active_source_overlays", []))
    if any(item.get("overlay_id") == "LIFETWIN_Q1_V2_1_A40_FARASIS_MEASUREMENT_CONSTRUCT_GATE_20260826" for item in overlays):
        raise RuntimeError("A40 overlay already bound")
    overlays.append({"overlay_id": "LIFETWIN_Q1_V2_1_A40_FARASIS_MEASUREMENT_CONSTRUCT_GATE_20260826", "manifest_path": str(overlay_path).replace("\\", "/"), "manifest_sha256": sha(overlay_path), "receipt_path": str(receipt_path).replace("\\", "/"), "receipt_sha256": sha(receipt_path), "role": "metadata_construct_decision_no_support_increment"})
    current["active_source_overlays"] = overlays; current["scientific_evidence_increased_by_pointer_update"] = False; current["historical_previous_snapshot"] = {"path": f"research/early_cycle_shift/q1_v2_outputs/{old_name}", "sha256": sha(old_path), "status": "historical_superseded_snapshot_retained"}
    atomic(NEW_JSON, dump(current)); atomic(NEW_MD, b"# A35R1 current source gate | A40 overlay bound\n\nA40 metadata construct decision is hash-bound; Farasis physical-cycle/p100 route is excluded and counts remain unchanged.\n")
    pointer["current_status_json"] = NEW_JSON.name; pointer["current_status_markdown"] = NEW_MD.name; pointer["sha256"] = {NEW_JSON.name: sha(NEW_JSON), NEW_MD.name: sha(NEW_MD)}; pointer.setdefault("supersedes", []).append(old_name); pointer["supersedes"] = list(dict.fromkeys(pointer["supersedes"])); atomic(POINTER, dump(pointer)); print(json.dumps({"current_status_json": NEW_JSON.name, "overlay_count": len(overlays)}, ensure_ascii=False, indent=2)); return 0


if __name__ == "__main__":
    raise SystemExit(main())
