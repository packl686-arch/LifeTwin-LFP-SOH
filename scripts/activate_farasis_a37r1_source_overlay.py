from __future__ import annotations

from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path


ROOT = Path("research/early_cycle_shift")
PROTO = ROOT / "q1_protocol_v2"
OUT = ROOT / "q1_v2_outputs"
PARENT = PROTO / "PROTOCOL_V2_1_AMENDMENT_A37R1_FARASIS_PATH_CONTRACT_20260826.json"
FAILURE = OUT / "farasis37a1/FAILED.json"
MANIFEST = PROTO / "PROTOCOL_V2_1_A37R1_FARASIS_SOURCE_OVERLAY_EFFECTIVE_MANIFEST_20260826.json"
RECEIPT = PROTO / "PROTOCOL_V2_1_A37R1_FARASIS_SOURCE_OVERLAY_EFFECTIVE_RECEIPT_20260826.json"


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def dump(value: object) -> bytes:
    return (json.dumps(value, ensure_ascii=False, indent=2, sort_keys=True) + "\n").encode("utf-8")


def main() -> int:
    if not PARENT.is_file() or not FAILURE.is_file():
        raise RuntimeError("A37R1 requires the preserved A37/A1 failure")
    parent = json.loads(PARENT.read_text(encoding="utf-8"))
    if parent.get("status") != "candidate_only_post_a37_a1_execution_correction":
        raise RuntimeError("A37R1 parent status drifted")
    now = datetime.now(timezone.utc).astimezone().isoformat()
    manifest = {
        "schema_version": "lifetwin.q1_protocol_v2_1.a37r1_farasis_source_overlay_effective_manifest.v0.1",
        "status": "effective_source_specific_development_overlay_no_training_no_model_ready_increment",
        "effective_overlay_id": "LIFETWIN_Q1_V2_1_A37R1_FARASIS_SOURCE_OVERLAY_20260826",
        "effective_at": now,
        "source_family_id": "FARASIS_COMMERCIAL_NMC",
        "parent_protocol_path": str(PARENT).replace("\\", "/"),
        "parent_protocol_sha256": sha(PARENT),
        "parent_failure_path": str(FAILURE).replace("\\", "/"),
        "parent_failure_sha256": sha(FAILURE),
        "global_current_protocol_unchanged": True,
        "numeric_access_boundary": {"row_values_allowed": False, "endpoint_qualification_allowed": False, "training_authorized": False, "support_or_model_count_increment": 0},
        "scientific_evidence_increased_by_activation": False,
    }
    manifest_bytes = dump(manifest)
    receipt = {
        "schema_version": "lifetwin.q1_protocol_v2_1.a37r1_farasis_source_overlay_effective_receipt.v0.1",
        "status": "effective_overlay_activated_after_preserved_A37_failure",
        "effective_overlay_id": manifest["effective_overlay_id"],
        "activated_at": now,
        "manifest_path": str(MANIFEST).replace("\\", "/"),
        "manifest_sha256": hashlib.sha256(manifest_bytes).hexdigest(),
        "parent_failure_preserved": True,
        "row_values_read_before_overlay": False,
        "support_or_model_count_increment": 0,
    }
    for path, payload in ((MANIFEST, manifest_bytes), (RECEIPT, dump(receipt))):
        if path.exists():
            raise RuntimeError(f"immutable A37R1 overlay already exists: {path}")
        path.parent.mkdir(parents=True, exist_ok=True)
        temporary = path.with_name(path.name + ".tmp")
        temporary.write_bytes(payload)
        os.replace(temporary, path)
    print(json.dumps({"manifest": str(MANIFEST), "receipt": str(RECEIPT)}, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
