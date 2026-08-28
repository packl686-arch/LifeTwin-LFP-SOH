"""Forward-bind the current pointer hashes after a non-scientific state update."""

from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path


ROOT = Path("research/early_cycle_shift")
OUTPUT = ROOT / "q1_v2_outputs"


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def jb(value: object) -> bytes:
    return (json.dumps(value, ensure_ascii=False, indent=2, sort_keys=True) + "\n").encode("utf-8")


def atomic(path: Path, data: bytes) -> None:
    temporary = path.with_name(path.name + ".tmp")
    temporary.write_bytes(data)
    os.replace(temporary, path)


def main() -> int:
    state_pointer_payload = json.loads((OUTPUT / "CURRENT_RESEARCH_STATE_POINTER.json").read_text(encoding="utf-8"))
    state_payload = json.loads((OUTPUT / state_pointer_payload["current_state_json"]).read_text(encoding="utf-8"))
    protocol_payload = json.loads((ROOT / "q1_protocol_v2/PROTOCOL_CURRENT_POINTER.json").read_text(encoding="utf-8"))
    current_files = {
        "research/early_cycle_shift/CURRENT_STATUS.md": sha(ROOT / "CURRENT_STATUS.md"),
        "research/early_cycle_shift/q1_protocol_v2/PROTOCOL_CURRENT_POINTER.json": sha(ROOT / "q1_protocol_v2/PROTOCOL_CURRENT_POINTER.json"),
        "research/early_cycle_shift/q1_v2_outputs/CURRENT_RESEARCH_STATE_POINTER.json": sha(OUTPUT / "CURRENT_RESEARCH_STATE_POINTER.json"),
        "research/early_cycle_shift/q1_v2_outputs/ENDPOINT_RECERTIFICATION_CURRENT_POINTER.json": sha(OUTPUT / "ENDPOINT_RECERTIFICATION_CURRENT_POINTER.json"),
        "research/early_cycle_shift/q1_v2_outputs/EXECUTION_STATUS_CURRENT_POINTER.json": sha(OUTPUT / "EXECUTION_STATUS_CURRENT_POINTER.json"),
        "research/early_cycle_shift/q1_v2_outputs/SOURCE_GATE_CURRENT_POINTER.json": sha(OUTPUT / "SOURCE_GATE_CURRENT_POINTER.json"),
        "research/early_cycle_shift/reproducibility/CURRENT_EVIDENCE_MAP_POINTER.json": sha(ROOT / "reproducibility/CURRENT_EVIDENCE_MAP_POINTER.json"),
        "research/early_cycle_shift/reproducibility/CURRENT_EVIDENCE_MAP_A35R1_THREE_SOURCE_SUPPORT_20260826.json": sha(ROOT / "reproducibility/CURRENT_EVIDENCE_MAP_A35R1_THREE_SOURCE_SUPPORT_20260826.json"),
        "research/early_cycle_shift/reproducibility/CURRENT_EVIDENCE_MAP_A35R1_THREE_SOURCE_SUPPORT_20260826.md": sha(ROOT / "reproducibility/CURRENT_EVIDENCE_MAP_A35R1_THREE_SOURCE_SUPPORT_20260826.md"),
        "research/early_cycle_shift/reproducibility/WORKTREE_RECOVERY_CHECKPOINT_INVENTORY_R3_20260826.json": sha(ROOT / "reproducibility/WORKTREE_RECOVERY_CHECKPOINT_INVENTORY_R3_20260826.json"),
        "research/early_cycle_shift/reproducibility/WORKTREE_RECOVERY_CHECKPOINT_INVENTORY_R3_20260826.md": sha(ROOT / "reproducibility/WORKTREE_RECOVERY_CHECKPOINT_INVENTORY_R3_20260826.md"),
    }
    immutable = {
        "research/early_cycle_shift/q1_v2_outputs/m35r1a1/COMPLETE.json": sha(OUTPUT / "m35r1a1/COMPLETE.json"),
        "research/early_cycle_shift/q1_v2_outputs/matr35r1a1/COMPLETE.json": sha(OUTPUT / "matr35r1a1/COMPLETE.json"),
        "research/early_cycle_shift/q1_v2_outputs/matr35r1a1/PAYLOAD_MANIFEST.json": sha(OUTPUT / "matr35r1a1/PAYLOAD_MANIFEST.json"),
    }
    matr_a2 = OUTPUT / "matr35r1a2"
    if (matr_a2 / "COMPLETE.json").is_file():
        for name in (
            "COMPLETE.json",
            "PAYLOAD_MANIFEST.json",
            "aggregate_recertification.json",
            "recertification_manifest.json",
        ):
            immutable[f"research/early_cycle_shift/q1_v2_outputs/matr35r1a2/{name}"] = sha(matr_a2 / name)
    for basename in ("farasis37a1", "farasis37r1a1", "farasis37r2a1", "farasis38a1"):
        directory = OUTPUT / basename
        if (directory / "COMPLETE.json").is_file() or (directory / "FAILED.json").is_file():
            for name in ("COMPLETE.json", "FAILED.json", "PAYLOAD_MANIFEST.json", "aggregate_structure_audit.json", "pilot_semantics_aggregate.json", "failure_report.json"):
                target = directory / name
                if target.is_file():
                    immutable[f"research/early_cycle_shift/q1_v2_outputs/{basename}/{name}"] = sha(target)
    commit = json.loads((OUTPUT / "CURRENT_STATE_TRANSACTION_POINTER.json").read_text(encoding="utf-8"))
    transition_id = protocol_payload.get("current_state_transition_id", "A35R1_FORWARD_STATE_UPDATE_20260826")
    name = f"{transition_id}_CURRENT_STATE_TRANSACTION.json"
    status_label = str(state_payload.get("state", "forward_update")).lower()
    transaction = {"schema_version": "lifetwin.current_state_transaction.v2.a35r1.forward", "transition_id": transition_id, "commit_status": "committed", "protocol_id": protocol_payload["effective_protocol_id"], "effective_protocol_chain_sha256": protocol_payload["effective_protocol_chain_sha256"], "activation_commit_token": commit["activation_commit_token"], "source_gate_pointer_sha256": sha(OUTPUT / "SOURCE_GATE_CURRENT_POINTER.json"), "current_pointer_candidate_sha256": current_files, "immutable_output_sha256": immutable, "commit_pointer_written_last": True, "scientific_evidence_increased_by_commit_pointer": False, "state_label": status_label}
    transaction_path = OUTPUT / name
    atomic(transaction_path, jb(transaction))
    commit.update({"schema_version": "lifetwin.current_state_transaction_pointer.v2.a35r1.forward", "transition_id": transition_id, "transaction_manifest": name, "transaction_manifest_sha256": sha(transaction_path), "current_files_sha256": current_files, "immutable_output_sha256": immutable, "source_gate_pointer_sha256": sha(OUTPUT / "SOURCE_GATE_CURRENT_POINTER.json"), "scientific_evidence_increased_by_commit_pointer": False})
    atomic(OUTPUT / "CURRENT_STATE_TRANSACTION_POINTER.json", jb(commit))
    print(json.dumps({"transition_id": transition_id, "transaction_sha256": sha(transaction_path), "current_files": current_files}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
