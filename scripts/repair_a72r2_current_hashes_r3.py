"""Append a hash-only revision after completing the A72R2 state schema."""

from __future__ import annotations

import hashlib
import json
import os
import secrets
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RESEARCH = ROOT / "research" / "early_cycle_shift"
OUT = RESEARCH / "q1_v2_outputs"
REPRO = RESEARCH / "reproducibility"


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def dump(value: object) -> str:
    return json.dumps(value, ensure_ascii=False, indent=2, sort_keys=True) + "\n"


def write_atomic(path: Path, value: object) -> None:
    tmp = path.with_name(f".{path.name}.{os.getpid()}.tmp")
    tmp.write_text(dump(value), encoding="utf-8", newline="\n")
    os.replace(tmp, path)


def main() -> int:
    mapping = {
        "CURRENT_RESEARCH_STATE_POINTER.json": ("CURRENT_RESEARCH_STATE_V2_1_A72R2_RWTH_HOLDOUT_SCORE_COMPLETE_20260828.json", "CURRENT_RESEARCH_STATE_V2_1_A72R2_RWTH_HOLDOUT_SCORE_COMPLETE_20260828.md"),
        "EXECUTION_STATUS_CURRENT_POINTER.json": ("CURRENT_EXECUTION_STATUS_V2_1_A72R2_RWTH_HOLDOUT_SCORE_COMPLETE_20260828.json", "CURRENT_EXECUTION_STATUS_V2_1_A72R2_RWTH_HOLDOUT_SCORE_COMPLETE_20260828.md"),
        "SOURCE_GATE_CURRENT_POINTER.json": ("CURRENT_SOURCE_GATE_STATUS_V2_1_A72R2_RWTH_HOLDOUT_SCORE_COMPLETE_20260828.json", "CURRENT_SOURCE_GATE_STATUS_V2_1_A72R2_RWTH_HOLDOUT_SCORE_COMPLETE_20260828.md"),
        "ENDPOINT_RECERTIFICATION_CURRENT_POINTER.json": ("CURRENT_ENDPOINT_RECERTIFICATION_STATUS_V2_1_A72R2_RWTH_HOLDOUT_SCORE_COMPLETE_20260828.json", "CURRENT_ENDPOINT_RECERTIFICATION_STATUS_V2_1_A72R2_RWTH_HOLDOUT_SCORE_COMPLETE_20260828.md"),
    }
    for pointer_name, (json_name, md_name) in mapping.items():
        path = OUT / pointer_name
        pointer = json.loads(path.read_text(encoding="utf-8"))
        pointer.setdefault("sha256", {})[json_name] = sha(OUT / json_name)
        pointer["sha256"][md_name] = sha(OUT / md_name)
        write_atomic(path, pointer)

    current_files = {
        "research/early_cycle_shift/CURRENT_STATUS.md": sha(RESEARCH / "CURRENT_STATUS.md"),
        "research/early_cycle_shift/q1_protocol_v2/PROTOCOL_CURRENT_POINTER.json": sha(RESEARCH / "q1_protocol_v2" / "PROTOCOL_CURRENT_POINTER.json"),
        "research/early_cycle_shift/q1_v2_outputs/CURRENT_RESEARCH_STATE_POINTER.json": sha(OUT / "CURRENT_RESEARCH_STATE_POINTER.json"),
        "research/early_cycle_shift/q1_v2_outputs/EXECUTION_STATUS_CURRENT_POINTER.json": sha(OUT / "EXECUTION_STATUS_CURRENT_POINTER.json"),
        "research/early_cycle_shift/q1_v2_outputs/SOURCE_GATE_CURRENT_POINTER.json": sha(OUT / "SOURCE_GATE_CURRENT_POINTER.json"),
        "research/early_cycle_shift/q1_v2_outputs/ENDPOINT_RECERTIFICATION_CURRENT_POINTER.json": sha(OUT / "ENDPOINT_RECERTIFICATION_CURRENT_POINTER.json"),
        "research/early_cycle_shift/reproducibility/CURRENT_EVIDENCE_MAP_POINTER.json": sha(REPRO / "CURRENT_EVIDENCE_MAP_POINTER.json"),
        "research/early_cycle_shift/reproducibility/CURRENT_EVIDENCE_MAP_A72R2_RWTH_HOLDOUT_SCORE_20260828.json": sha(REPRO / "CURRENT_EVIDENCE_MAP_A72R2_RWTH_HOLDOUT_SCORE_20260828.json"),
        "research/early_cycle_shift/reproducibility/CURRENT_EVIDENCE_MAP_A72R2_RWTH_HOLDOUT_SCORE_20260828.md": sha(REPRO / "CURRENT_EVIDENCE_MAP_A72R2_RWTH_HOLDOUT_SCORE_20260828.md"),
    }
    pointer_path = OUT / "CURRENT_STATE_TRANSACTION_POINTER.json"
    old_pointer = json.loads(pointer_path.read_text(encoding="utf-8"))
    old_manifest = OUT / old_pointer["transaction_manifest"]
    now = datetime.now(timezone.utc)
    transition_id = f"A72R2_RWTH_HOLDOUT_SCORE_HASH_REVISION_R3_{now.strftime('%Y%m%dT%H%M%SZ')}"
    token = secrets.token_hex(24)
    score_dir = OUT / "rwth_a72r2"
    immutable = {
        f"research/early_cycle_shift/q1_v2_outputs/rwth_a72r2/{name}": sha(score_dir / name)
        for name in ("COMPLETE.json", "PAYLOAD_MANIFEST.json", "rwth_endpoint_qualification_and_holdout_score.json", "rwth_endpoint_ledger.jsonl", "rwth_accepted_pair_truth_and_scores.jsonl", "rwth_later_session_access_receipt.jsonl")
    }
    immutable.update({
        "research/early_cycle_shift/reproducibility/A72R2_RWTH_HOLDOUT_SCORE_SEMANTIC_VALIDATION_20260828.json": sha(REPRO / "A72R2_RWTH_HOLDOUT_SCORE_SEMANTIC_VALIDATION_20260828.json"),
        "research/early_cycle_shift/q1_v2_outputs/a67_final_four_source_model_a1/final_model_commitment.json": sha(OUT / "a67_final_four_source_model_a1" / "final_model_commitment.json"),
    })
    transaction_name = f"{transition_id}_CURRENT_STATE_TRANSACTION.json"
    transaction_path = OUT / transaction_name
    transaction = {
        "schema_version": "lifetwin.current_state_transaction.v3.a72r2.revision3",
        "transition_id": transition_id,
        "commit_status": "committed",
        "protocol_id": old_pointer["protocol_id"],
        "effective_protocol_chain_sha256": old_pointer["effective_protocol_chain_sha256"],
        "activation_commit_token": old_pointer["activation_commit_token"],
        "state_transition_commit_token": token,
        "commit_pointer_written_last": True,
        "current_pointer_candidate_sha256": current_files,
        "current_files_sha256": current_files,
        "source_gate_pointer_sha256": sha(OUT / "SOURCE_GATE_CURRENT_POINTER.json"),
        "immutable_output_sha256": immutable,
        "scientific_evidence_increased_by_commit_pointer": True,
        "prior_transaction_pointer_sha256": sha(pointer_path),
        "prior_transaction_manifest": old_pointer["transaction_manifest"],
        "prior_transaction_manifest_sha256": sha(old_manifest),
        "activation_lock_path": "research/early_cycle_shift/q1_v2_outputs/.A72R2_CURRENT_STATE_TRANSACTION.lock",
        "note": "hash revision after current-state schema completion; scientific payload unchanged",
    }
    transaction_path.write_text(dump(transaction), encoding="utf-8", newline="\n")
    new_pointer = dict(old_pointer)
    new_pointer.update({
        "transition_id": transition_id,
        "transaction_manifest": transaction_name,
        "transaction_manifest_sha256": sha(transaction_path),
        "state_transition_commit_token": token,
        "source_gate_pointer_sha256": transaction["source_gate_pointer_sha256"],
        "current_files_sha256": current_files,
        "current_pointer_candidate_sha256": current_files,
        "activation_lock_path": transaction["activation_lock_path"],
    })
    write_atomic(pointer_path, new_pointer)
    print(dump({"status": "committed", "transition_id": transition_id, "transaction_manifest": transaction_name}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
