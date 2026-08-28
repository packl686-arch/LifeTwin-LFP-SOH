"""Activate the Farasis A37 source-specific overlay without changing A35R1 global counts."""

from __future__ import annotations

from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path

from lifetwin.experiments.q1_protocol_v2_a37_candidate import validate_a37_file


ROOT = Path("research/early_cycle_shift")
PROTO = ROOT / "q1_protocol_v2"
OUT = ROOT / "q1_v2_outputs"
REPRO = ROOT / "reproducibility"
CANDIDATE = PROTO / "PROTOCOL_V2_1_AMENDMENT_A37_FARASIS_INTERVAL_QUALIFICATION_CANDIDATE_20260826.json"
MANIFEST = PROTO / "PROTOCOL_V2_1_A37_FARASIS_SOURCE_OVERLAY_EFFECTIVE_MANIFEST_20260826.json"
RECEIPT = PROTO / "PROTOCOL_V2_1_A37_FARASIS_SOURCE_OVERLAY_EFFECTIVE_RECEIPT_20260826.json"
STATE_POINTER = OUT / "CURRENT_RESEARCH_STATE_POINTER.json"
CURRENT_SOURCE = OUT / "SOURCE_GATE_CURRENT_POINTER.json"
CUSTODY_COMPLETE = Path(r"D:/LFPData/_lifetwin_custody/FARASIS_RAW_ACQUISITION_V2_1_A12_A1/COMPLETE.json")
A13_AUDIT = OUT / "farasis_raw_member_structure_v2_1_a13_a1/farasis_member_structure_audit.json"
SELECTION = REPRO / "D_LFPDATA_SOURCE_SELECTION_FARASIS_V0_20260826.json"


def sha(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def dump(value: object) -> bytes:
    return (json.dumps(value, ensure_ascii=False, indent=2, sort_keys=True) + "\n").encode("utf-8")


def atomic_new(path: Path, payload: bytes) -> None:
    if path.exists():
        raise RuntimeError(f"immutable overlay output already exists: {path}")
    temporary = path.with_name(path.name + ".tmp")
    temporary.write_bytes(payload)
    os.replace(temporary, path)


def main() -> int:
    root = Path.cwd()
    validate_a37_file(root)
    candidate = json.loads((root / CANDIDATE).read_text(encoding="utf-8"))
    state_pointer = json.loads((root / STATE_POINTER).read_text(encoding="utf-8"))
    state_path = (root / STATE_POINTER).parent / state_pointer["current_state_json"]
    state = json.loads(state_path.read_text(encoding="utf-8"))
    source_pointer = json.loads((root / CURRENT_SOURCE).read_text(encoding="utf-8"))
    source_path = (root / CURRENT_SOURCE).parent / source_pointer["current_status_json"]
    source = json.loads(source_path.read_text(encoding="utf-8"))
    if state.get("state") != "A35R1_d_lfpdata_inventory_complete_source_selection_pending":
        raise RuntimeError("A37 overlay requires the outcome-free D:/LFPData selection state")
    if state.get("in_flight_execution") is not None:
        raise RuntimeError("cannot activate A37 overlay with another run in flight")
    if source.get("counts", {}).get("support_qualified_development_families") != 4:
        raise RuntimeError("A37 overlay requires deduplicated unique family count")
    for path in (CUSTODY_COMPLETE, root / A13_AUDIT, root / SELECTION):
        if not path.is_file():
            raise RuntimeError(f"A37 bound evidence missing: {path}")
    now = datetime.now(timezone.utc).astimezone().isoformat()
    manifest = {
        "schema_version": "lifetwin.q1_protocol_v2_1.a37_farasis_source_overlay_effective_manifest.v0.1",
        "status": "effective_source_specific_development_overlay_no_training_no_model_ready_increment",
        "effective_overlay_id": "LIFETWIN_Q1_V2_1_A37_FARASIS_SOURCE_OVERLAY_20260826",
        "effective_at": now,
        "parent_global_protocol_id": candidate["parent_effective_protocol_id"],
        "parent_global_protocol_chain_sha256": candidate["parent_effective_protocol_chain_sha256"],
        "candidate_protocol_path": str(CANDIDATE).replace("\\", "/"),
        "candidate_protocol_sha256": sha(root / CANDIDATE),
        "source_family_id": "FARASIS_COMMERCIAL_NMC",
        "source_role": "development_only_source_specific_overlay_cannot_be_holdout",
        "bound_evidence": {
            "raw_custody_complete": {"path": str(CUSTODY_COMPLETE).replace("\\", "/"), "sha256": sha(CUSTODY_COMPLETE)},
            "a13_member_structure_audit": {"path": str(A13_AUDIT).replace("\\", "/"), "sha256": sha(root / A13_AUDIT)},
            "source_selection": {"path": str(SELECTION).replace("\\", "/"), "sha256": sha(root / SELECTION)},
            "current_global_state": {"path": str(state_path).replace("\\", "/"), "sha256": sha(state_path)},
        },
        "numeric_access_boundary": {
            "overlay_activation_read_no_numeric_rows": True,
            "raw_archive_member_payloads_read_by_activation": False,
            "training_authorized": False,
            "prediction_commitment_authorized": False,
            "holdout_scoring_authorized": False,
            "support_or_model_count_increment": 0,
        },
    }
    manifest_bytes = dump(manifest)
    receipt = {
        "schema_version": "lifetwin.q1_protocol_v2_1.a37_farasis_source_overlay_effective_receipt.v0.1",
        "status": "effective_overlay_activated_no_numeric_access",
        "effective_overlay_id": manifest["effective_overlay_id"],
        "activated_at": now,
        "manifest_path": str(MANIFEST).replace("\\", "/"),
        "manifest_sha256": hashlib.sha256(manifest_bytes).hexdigest(),
        "candidate_protocol_sha256": manifest["candidate_protocol_sha256"],
        "source_family_id": manifest["source_family_id"],
        "global_current_protocol_unchanged": True,
        "scientific_evidence_increased_by_activation": False,
        "raw_archive_member_payloads_read": False,
    }
    atomic_new(root / MANIFEST, manifest_bytes)
    atomic_new(root / RECEIPT, dump(receipt))
    print(json.dumps({"manifest": str(MANIFEST), "receipt": str(RECEIPT), "overlay_id": manifest["effective_overlay_id"]}, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
