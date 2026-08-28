from __future__ import annotations

from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path

ROOT = Path("research/early_cycle_shift")
PROTO = ROOT / "q1_protocol_v2"
OUT = ROOT / "q1_v2_outputs"
PARENT = PROTO / "PROTOCOL_V2_1_AMENDMENT_A39_FARASIS_COORDINATE_AUDIT_20260826.json"
A38 = OUT / "farasis38a1/COMPLETE.json"
MANIFEST = PROTO / "PROTOCOL_V2_1_A39_FARASIS_COORDINATE_AUDIT_EFFECTIVE_MANIFEST_20260826.json"
RECEIPT = PROTO / "PROTOCOL_V2_1_A39_FARASIS_COORDINATE_AUDIT_EFFECTIVE_RECEIPT_20260826.json"


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def dump(value: object) -> bytes:
    return (json.dumps(value, ensure_ascii=False, indent=2, sort_keys=True) + "\n").encode("utf-8")


def main() -> int:
    if not PARENT.is_file() or not A38.is_file():
        raise RuntimeError("A39 requires the immutable A38 terminal evidence")
    now = datetime.now(timezone.utc).astimezone().isoformat()
    manifest = {
        "schema_version": "lifetwin.q1_protocol_v2_1.a39_farasis_coordinate_audit_effective_manifest.v0.1",
        "status": "effective_source_specific_coordinate_audit_no_endpoint_no_support_increment",
        "effective_overlay_id": "LIFETWIN_Q1_V2_1_A39_FARASIS_COORDINATE_AUDIT_20260826",
        "effective_at": now,
        "source_family_id": "FARASIS_COMMERCIAL_NMC",
        "parent_protocol_path": str(PARENT).replace("\\", "/"),
        "parent_protocol_sha256": sha(PARENT),
        "parent_A38_complete_path": str(A38).replace("\\", "/"),
        "parent_A38_complete_sha256": sha(A38),
        "row_access_scope": "the same eight lexicographically first A38 representatives only",
        "outputs": {
            "aggregate_coordinate_diagnostics_only": True,
            "individual_rows_persisted": False,
            "endpoint_events_created": False,
            "support_or_model_count_increment": 0,
            "training_authorized": False,
        },
        "scientific_evidence_increased_by_activation": False,
    }
    manifest_bytes = dump(manifest)
    receipt = {
        "schema_version": "lifetwin.q1_protocol_v2_1.a39_farasis_coordinate_audit_effective_receipt.v0.1",
        "status": "effective_coordinate_audit_activated",
        "effective_overlay_id": manifest["effective_overlay_id"],
        "activated_at": now,
        "manifest_path": str(MANIFEST).replace("\\", "/"),
        "manifest_sha256": hashlib.sha256(manifest_bytes).hexdigest(),
        "A38_result_seen_before_activation": True,
        "individual_rows_persisted_before_activation": False,
        "support_or_model_count_increment": 0,
    }
    for path, payload in ((MANIFEST, manifest_bytes), (RECEIPT, dump(receipt))):
        if path.exists():
            raise RuntimeError(f"immutable A39 output already exists: {path}")
        temporary = path.with_name(path.name + ".tmp")
        temporary.write_bytes(payload)
        os.replace(temporary, path)
    print(json.dumps({"manifest": str(MANIFEST), "receipt": str(RECEIPT)}, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
