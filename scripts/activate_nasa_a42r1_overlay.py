from __future__ import annotations

from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path


ROOT = Path("research/early_cycle_shift")
PROTO = ROOT / "q1_protocol_v2"
OUT = ROOT / "q1_v2_outputs"
RUN = OUT / "nasa_a42r1a1"
SOURCE_POINTER = OUT / "SOURCE_GATE_CURRENT_POINTER.json"
SOURCE_JSON = OUT / "CURRENT_SOURCE_GATE_STATUS_V2_1_A35R1_NASA_A42R1_COMPLETE_20260826.json"
PROTOCOL_POINTER = PROTO / "PROTOCOL_CURRENT_POINTER.json"
MANIFEST_NAME = "PROTOCOL_V2_1_A42R1_NASA_CROSSWALK_EFFECTIVE_MANIFEST_20260826.json"
RECEIPT_NAME = "PROTOCOL_V2_1_A42R1_NASA_CROSSWALK_EFFECTIVE_RECEIPT_20260826.json"
OVERLAY_ID = "LIFETWIN_Q1_V2_1_A42R1_NASA_CROSSWALK_20260826"


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def dump(value: object) -> bytes:
    return (json.dumps(value, ensure_ascii=False, indent=2, sort_keys=True) + "\n").encode("utf-8")


def atomic(path: Path, payload: bytes) -> None:
    temporary = path.with_name(path.name + ".tmp")
    temporary.write_bytes(payload)
    os.replace(temporary, path)


def main() -> int:
    crosswalk = RUN / "campaign_cell_crosswalk.json"
    complete = RUN / "COMPLETE.json"
    if not crosswalk.is_file() or not complete.is_file():
        raise RuntimeError("A42R1 terminal crosswalk is required")
    now = datetime.now(timezone.utc).astimezone().isoformat()
    manifest = {
        "schema_version": "lifetwin.source_overlay_manifest.v1.a42r1",
        "overlay_id": OVERLAY_ID,
        "protocol_id": "LIFETWIN_Q1_V2_1_A35R1_20260825",
        "parent_overlay": "LIFETWIN_Q1_V2_1_A41_D_LFPDATA_SOURCE_SELECTION_20260826",
        "effective_at": now,
        "source_family_id": "NASA_AMES_18650",
        "role": "metadata_only_campaign_crosswalk_no_support_increment",
        "machine_evidence": {
            "crosswalk_path": str(crosswalk).replace("\\", "/"),
            "crosswalk_sha256": sha(crosswalk),
            "complete_path": str(complete).replace("\\", "/"),
            "complete_sha256": sha(complete),
        },
        "campaigns_kept_separate": ["NASA_AMES_RANDOM_WALK", "NASA_AMES_ORDINARY_AGEING"],
        "chemistry_status": "unknown_li_ion_not_lfp_confirmed",
        "payload_numeric_individual_access": False,
        "scientific_evidence_increased": False,
        "support_qualification_increment": 0,
        "analysis_eligible_comparable_increment": 0,
        "model_ready_increment": 0,
        "holdout_increment": 0,
        "next_step": "A43_new_protocol_required_before_any_numeric_access",
    }
    manifest_path = PROTO / MANIFEST_NAME
    atomic(manifest_path, dump(manifest))
    receipt = {
        "schema_version": "lifetwin.source_overlay_receipt.v1.a42r1",
        "overlay_id": OVERLAY_ID,
        "manifest_path": str(manifest_path).replace("\\", "/"),
        "manifest_sha256": sha(manifest_path),
        "receipt_time": now,
        "crosswalk_sha256": sha(crosswalk),
        "scientific_evidence_increased": False,
        "numeric_values_opened": False,
    }
    receipt_path = PROTO / RECEIPT_NAME
    atomic(receipt_path, dump(receipt))
    source = json.loads(SOURCE_JSON.read_text(encoding="utf-8"))
    overlays = list(source.get("active_source_overlays", []))
    overlays.append({
        "overlay_id": OVERLAY_ID,
        "manifest_path": str(manifest_path).replace("\\", "/"),
        "manifest_sha256": sha(manifest_path),
        "receipt_path": str(receipt_path).replace("\\", "/"),
        "receipt_sha256": sha(receipt_path),
        "role": "metadata_only_campaign_crosswalk_no_support_increment",
    })
    source["active_source_overlays"] = overlays
    source["active_source_selection_overlay"] = {
        "manifest_path": str(manifest_path).replace("\\", "/"),
        "manifest_sha256": sha(manifest_path),
        "receipt_path": str(receipt_path).replace("\\", "/"),
        "receipt_sha256": sha(receipt_path),
        "scientific_evidence_increased": False,
        "source_family_id": "NASA_AMES_18650",
    }
    source["active_overlay_count"] = len(overlays)
    atomic(SOURCE_JSON, dump(source))
    pointer = json.loads(PROTOCOL_POINTER.read_text(encoding="utf-8"))
    pointer["active_source_selection_overlay"] = {
        "manifest_path": str(manifest_path).replace("\\", "/"),
        "manifest_sha256": sha(manifest_path),
        "receipt_path": str(receipt_path).replace("\\", "/"),
        "receipt_sha256": sha(receipt_path),
        "scientific_evidence_increased": False,
        "source_family_id": "NASA_AMES_18650",
    }
    pointer["source_selection_protocol"] = "research/early_cycle_shift/q1_protocol_v2/PROTOCOL_V2_1_AMENDMENT_A42R1_NASA_CROSSWALK_PATH_FIX_20260826.json"
    pointer["source_selection_protocol_sha256"] = sha(PROTO / "PROTOCOL_V2_1_AMENDMENT_A42R1_NASA_CROSSWALK_PATH_FIX_20260826.json")
    atomic(PROTOCOL_POINTER, dump(pointer))
    print(json.dumps({"overlay_id": OVERLAY_ID, "active_overlay_count": len(overlays), "scientific_evidence_increased": False}, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
