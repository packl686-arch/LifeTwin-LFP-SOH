from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path


ROOT = Path("research/early_cycle_shift")
OUT = ROOT / "q1_v2_outputs"
PROTO = ROOT / "q1_protocol_v2"
PROTOCOL = PROTO / "PROTOCOL_V2_1_AMENDMENT_A41_D_LFPDATA_NASA_SOURCE_SELECTION_20260826.json"
AGGREGATE = OUT / "d_lfpdata_selection_a41a1/d_lfpdata_selection_a41a1/source_selection_aggregate.json"
COMPLETE = OUT / "d_lfpdata_selection_a41a1/d_lfpdata_selection_a41a1/COMPLETE.json"
MANIFEST = PROTO / "PROTOCOL_V2_1_A41_D_LFPDATA_SOURCE_SELECTION_EFFECTIVE_MANIFEST_20260826.json"
RECEIPT = PROTO / "PROTOCOL_V2_1_A41_D_LFPDATA_SOURCE_SELECTION_EFFECTIVE_RECEIPT_20260826.json"
SOURCE_POINTER = OUT / "SOURCE_GATE_CURRENT_POINTER.json"


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def dump(value: object) -> bytes:
    return (json.dumps(value, ensure_ascii=False, indent=2, sort_keys=True) + "\n").encode("utf-8")


def atomic(path: Path, payload: bytes) -> None:
    temporary = path.with_name(path.name + ".tmp")
    temporary.write_bytes(payload)
    os.replace(temporary, path)


def main() -> int:
    protocol_sha = sha(PROTOCOL)
    aggregate_sha = sha(AGGREGATE)
    complete_sha = sha(COMPLETE)
    manifest = {
        "schema_version": "lifetwin.protocol.v2.1.a41.effective_manifest.v0.1",
        "overlay_id": "LIFETWIN_Q1_V2_1_A41_D_LFPDATA_SOURCE_SELECTION_20260826",
        "protocol_id": "LIFETWIN_Q1_V2_1_A41_D_LFPDATA_SOURCE_SELECTION_20260826",
        "status": "effective_source_selection_overlay_only",
        "protocol_path": str(PROTOCOL).replace("\\", "/"),
        "protocol_sha256": protocol_sha,
        "run_id": "D_LFPDATA_SOURCE_SELECTION_V2_1_A1",
        "aggregate_path": str(AGGREGATE).replace("\\", "/"),
        "aggregate_sha256": aggregate_sha,
        "complete_path": str(COMPLETE).replace("\\", "/"),
        "complete_sha256": complete_sha,
        "role": "metadata_only_family_crosswalk; no support/model/holdout increment",
        "scientific_evidence_increased": False,
        "training_authorized": False,
        "holdout_access_authorized": False,
    }
    atomic(MANIFEST, dump(manifest))
    receipt = {
        "schema_version": "lifetwin.protocol.v2.1.a41.effective_receipt.v0.1",
        "overlay_id": manifest["overlay_id"],
        "manifest_path": str(MANIFEST).replace("\\", "/"),
        "manifest_sha256": sha(MANIFEST),
        "protocol_sha256": protocol_sha,
        "aggregate_sha256": aggregate_sha,
        "complete_sha256": complete_sha,
        "scientific_evidence_increased": False,
        "source_count_increment": 0,
    }
    atomic(RECEIPT, dump(receipt))
    source_pointer = json.loads(SOURCE_POINTER.read_text(encoding="utf-8"))
    source_path = OUT / source_pointer["current_status_json"]
    source = json.loads(source_path.read_text(encoding="utf-8"))
    overlays = list(source.get("active_source_overlays", []))
    overlays = [item for item in overlays if item.get("overlay_id") != manifest["overlay_id"]]
    overlays.append({
        "overlay_id": manifest["overlay_id"],
        "manifest_path": str(MANIFEST).replace("\\", "/"),
        "manifest_sha256": sha(MANIFEST),
        "receipt_path": str(RECEIPT).replace("\\", "/"),
        "receipt_sha256": sha(RECEIPT),
        "role": "metadata_only_source_selection_no_support_increment",
    })
    source["active_source_overlays"] = overlays
    source["active_source_selection_overlay"] = {
        "manifest_path": str(MANIFEST).replace("\\", "/"),
        "manifest_sha256": sha(MANIFEST),
        "receipt_path": str(RECEIPT).replace("\\", "/"),
        "receipt_sha256": sha(RECEIPT),
        "source_family_id": "NASA_AMES_18650",
        "scientific_evidence_increased": False,
    }
    atomic(source_path, dump(source))
    source_pointer["sha256"][source_pointer["current_status_json"]] = sha(source_path)
    source_pointer["scientific_evidence_increased_by_pointer_update"] = False
    atomic(SOURCE_POINTER, dump(source_pointer))
    protocol_pointer_path = PROTO / "PROTOCOL_CURRENT_POINTER.json"
    protocol_pointer = json.loads(protocol_pointer_path.read_text(encoding="utf-8"))
    protocol_pointer["active_source_selection_overlay"] = {
        "manifest_path": str(MANIFEST).replace("\\", "/"),
        "manifest_sha256": sha(MANIFEST),
        "receipt_path": str(RECEIPT).replace("\\", "/"),
        "receipt_sha256": sha(RECEIPT),
        "source_family_id": "NASA_AMES_18650",
        "scientific_evidence_increased": False,
    }
    atomic(protocol_pointer_path, dump(protocol_pointer))
    print(json.dumps({"manifest": str(MANIFEST).replace("\\", "/"), "receipt": str(RECEIPT).replace("\\", "/"), "source_current": str(source_path).replace("\\", "/")}, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
