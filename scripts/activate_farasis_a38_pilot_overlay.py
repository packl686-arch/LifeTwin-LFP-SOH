from __future__ import annotations

from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path

ROOT = Path("research/early_cycle_shift")
PROTO = ROOT / "q1_protocol_v2"
OUT = ROOT / "q1_v2_outputs"
PARENT = PROTO / "PROTOCOL_V2_1_AMENDMENT_A38_FARASIS_RAW_SEMANTICS_PILOT_20260826.json"
STRUCTURE = OUT / "farasis37r2a1/aggregate_structure_audit.json"
MANIFEST = (
    PROTO
    / "PROTOCOL_V2_1_A38_FARASIS_RAW_SEMANTICS_PILOT_EFFECTIVE_MANIFEST_20260826.json"
)
RECEIPT = (
    PROTO
    / "PROTOCOL_V2_1_A38_FARASIS_RAW_SEMANTICS_PILOT_EFFECTIVE_RECEIPT_20260826.json"
)


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def dump(value: object) -> bytes:
    return (
        json.dumps(value, ensure_ascii=False, indent=2, sort_keys=True) + "\n"
    ).encode("utf-8")


def main() -> int:
    if not PARENT.is_file() or not STRUCTURE.is_file():
        raise RuntimeError("A38 requires the completed A37R2 structure evidence")
    now = datetime.now(timezone.utc).astimezone().isoformat()
    manifest = {
        "schema_version": "lifetwin.q1_protocol_v2_1.a38_farasis_raw_semantics_pilot_effective_manifest.v0.1",
        "status": "effective_source_specific_pilot_no_endpoint_no_support_increment",
        "effective_overlay_id": "LIFETWIN_Q1_V2_1_A38_FARASIS_RAW_SEMANTICS_PILOT_20260826",
        "effective_at": now,
        "source_family_id": "FARASIS_COMMERCIAL_NMC",
        "parent_protocol_path": str(PARENT).replace("\\", "/"),
        "parent_protocol_sha256": sha(PARENT),
        "structure_evidence_path": str(STRUCTURE).replace("\\", "/"),
        "structure_evidence_sha256": sha(STRUCTURE),
        "row_access_scope": "eight lexicographically first cell-type representatives only",
        "outputs": {
            "individual_rows_persisted": False,
            "endpoint_events_created": False,
            "support_or_model_count_increment": 0,
            "training_authorized": False,
        },
        "scientific_evidence_increased_by_activation": False,
    }
    manifest_bytes = dump(manifest)
    receipt = {
        "schema_version": "lifetwin.q1_protocol_v2_1.a38_farasis_raw_semantics_pilot_effective_receipt.v0.1",
        "status": "effective_pilot_activated",
        "effective_overlay_id": manifest["effective_overlay_id"],
        "activated_at": now,
        "manifest_path": str(MANIFEST).replace("\\", "/"),
        "manifest_sha256": hashlib.sha256(manifest_bytes).hexdigest(),
        "row_values_read_before_pilot": False,
        "support_or_model_count_increment": 0,
    }
    for path, payload in ((MANIFEST, manifest_bytes), (RECEIPT, dump(receipt))):
        if path.exists():
            raise RuntimeError(f"immutable A38 output already exists: {path}")
        temporary = path.with_name(path.name + ".tmp")
        temporary.write_bytes(payload)
        os.replace(temporary, path)
    print(
        json.dumps(
            {"manifest": str(MANIFEST), "receipt": str(RECEIPT)},
            ensure_ascii=False,
            indent=2,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
