from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path


ROOT = Path("research/early_cycle_shift")
OUT = ROOT / "q1_v2_outputs"
REPRO = ROOT / "reproducibility"
OLD_MANIFEST = OUT / "A35R1_NASA_A43R2_COMPLETE_20260826_CURRENT_STATE_TRANSACTION.json"
OLD_POINTER = OUT / "CURRENT_STATE_TRANSACTION_POINTER.json"
NEW_MANIFEST_NAME = "A35R1_NASA_A43R2R1_COMPLETE_20260826_CURRENT_STATE_TRANSACTION.json"
TRANSITION_ID = "A35R1_NASA_A43R2R1_COMPLETE_20260826"


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def dump(value: object) -> bytes:
    return (json.dumps(value, ensure_ascii=False, indent=2, sort_keys=True) + "\n").encode("utf-8")


def atomic(path: Path, payload: bytes) -> None:
    temporary = path.with_name(path.name + ".tmp")
    temporary.write_bytes(payload)
    os.replace(temporary, path)


def main() -> int:
    old_pointer_sha = sha(OLD_POINTER)
    old_manifest = json.loads(OLD_MANIFEST.read_text(encoding="utf-8"))
    current_files = {
        "research/early_cycle_shift/CURRENT_STATUS.md": sha(ROOT / "CURRENT_STATUS.md"),
        "research/early_cycle_shift/q1_protocol_v2/PROTOCOL_CURRENT_POINTER.json": sha(ROOT / "q1_protocol_v2/PROTOCOL_CURRENT_POINTER.json"),
        "research/early_cycle_shift/q1_v2_outputs/CURRENT_RESEARCH_STATE_POINTER.json": sha(OUT / "CURRENT_RESEARCH_STATE_POINTER.json"),
        "research/early_cycle_shift/q1_v2_outputs/ENDPOINT_RECERTIFICATION_CURRENT_POINTER.json": sha(OUT / "ENDPOINT_RECERTIFICATION_CURRENT_POINTER.json"),
        "research/early_cycle_shift/q1_v2_outputs/EXECUTION_STATUS_CURRENT_POINTER.json": sha(OUT / "EXECUTION_STATUS_CURRENT_POINTER.json"),
        "research/early_cycle_shift/q1_v2_outputs/SOURCE_GATE_CURRENT_POINTER.json": sha(OUT / "SOURCE_GATE_CURRENT_POINTER.json"),
        "research/early_cycle_shift/reproducibility/CURRENT_EVIDENCE_MAP_A35R1_THREE_SOURCE_SUPPORT_20260826.json": sha(REPRO / "CURRENT_EVIDENCE_MAP_A35R1_THREE_SOURCE_SUPPORT_20260826.json"),
        "research/early_cycle_shift/reproducibility/CURRENT_EVIDENCE_MAP_A35R1_THREE_SOURCE_SUPPORT_20260826.md": sha(REPRO / "CURRENT_EVIDENCE_MAP_A35R1_THREE_SOURCE_SUPPORT_20260826.md"),
        "research/early_cycle_shift/reproducibility/CURRENT_EVIDENCE_MAP_POINTER.json": sha(REPRO / "CURRENT_EVIDENCE_MAP_POINTER.json"),
        "research/early_cycle_shift/reproducibility/WORKTREE_RECOVERY_CHECKPOINT_INVENTORY_R3_20260826.json": sha(REPRO / "WORKTREE_RECOVERY_CHECKPOINT_INVENTORY_R3_20260826.json"),
        "research/early_cycle_shift/reproducibility/WORKTREE_RECOVERY_CHECKPOINT_INVENTORY_R3_20260826.md": sha(REPRO / "WORKTREE_RECOVERY_CHECKPOINT_INVENTORY_R3_20260826.md"),
    }
    manifest = dict(old_manifest)
    manifest.update({
        "transition_id": TRANSITION_ID,
        "transaction_manifest": NEW_MANIFEST_NAME,
        "prior_transaction_pointer_sha256": old_pointer_sha,
        "current_pointer_candidate_sha256": current_files,
        "current_files_sha256": current_files,
        "source_gate_pointer_sha256": current_files["research/early_cycle_shift/q1_v2_outputs/SOURCE_GATE_CURRENT_POINTER.json"],
        "state_transition_lock_path": "research/early_cycle_shift/q1_v2_outputs/.A35R1_CURRENT_STATE_TRANSACTION.lock",
        "commit_pointer_written_last": True,
        "commit_status": "committed",
        "scientific_evidence_increased_by_commit_pointer": False,
        "execution_status": "nasa_a43r2r1_coordinate_qc_complete",
        "latest_completed_execution": "NASA_AMES_ORDINARY_AGEING_COORDINATE_QC_A43R2R1_V2_1_A1",
        "in_flight_execution": None,
    })
    new_manifest = OUT / NEW_MANIFEST_NAME
    atomic(new_manifest, dump(manifest))
    pointer = json.loads(OLD_POINTER.read_text(encoding="utf-8"))
    pointer.update({
        "transaction_manifest": NEW_MANIFEST_NAME,
        "transaction_manifest_sha256": sha(new_manifest),
        "transition_id": TRANSITION_ID,
        "state_transition_lock_path": "research/early_cycle_shift/q1_v2_outputs/.A35R1_CURRENT_STATE_TRANSACTION.lock",
        "commit_status": "committed",
        "commit_pointer_written_last": True,
        "current_files_sha256": current_files,
        "source_gate_pointer_sha256": current_files["research/early_cycle_shift/q1_v2_outputs/SOURCE_GATE_CURRENT_POINTER.json"],
        "scientific_evidence_increased_by_commit_pointer": False,
    })
    atomic(OLD_POINTER, dump(pointer))
    print(json.dumps({"transition_id": TRANSITION_ID, "transaction_manifest": NEW_MANIFEST_NAME, "transaction_manifest_sha256": pointer["transaction_manifest_sha256"]}, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
