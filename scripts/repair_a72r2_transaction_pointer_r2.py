"""Append immutable-output bindings to the A72R2 current transaction."""

from __future__ import annotations

import hashlib
import json
import os
import secrets
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "research" / "early_cycle_shift" / "q1_v2_outputs"


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def dump(value: object) -> str:
    return json.dumps(value, ensure_ascii=False, indent=2, sort_keys=True) + "\n"


def main() -> int:
    pointer_path = OUT / "CURRENT_STATE_TRANSACTION_POINTER.json"
    old_pointer = json.loads(pointer_path.read_text(encoding="utf-8"))
    old_manifest_path = OUT / old_pointer["transaction_manifest"]
    now = datetime.now(timezone.utc)
    stamp = now.strftime("%Y%m%dT%H%M%SZ")
    transition_id = f"A72R2_RWTH_HOLDOUT_SCORE_POINTER_REVISION_R2_{stamp}"
    token = secrets.token_hex(24)
    score_dir = OUT / "rwth_a72r2"
    research = ROOT / "research" / "early_cycle_shift"
    immutable = {
        f"research/early_cycle_shift/q1_v2_outputs/rwth_a72r2/{name}": sha(score_dir / name)
        for name in (
            "COMPLETE.json",
            "PAYLOAD_MANIFEST.json",
            "rwth_endpoint_qualification_and_holdout_score.json",
            "rwth_endpoint_ledger.jsonl",
            "rwth_accepted_pair_truth_and_scores.jsonl",
            "rwth_later_session_access_receipt.jsonl",
        )
    }
    audit = research / "reproducibility" / "A72R2_RWTH_HOLDOUT_SCORE_SEMANTIC_VALIDATION_20260828.json"
    model = OUT / "a67_final_four_source_model_a1" / "final_model_commitment.json"
    immutable.update(
        {
            "research/early_cycle_shift/reproducibility/A72R2_RWTH_HOLDOUT_SCORE_SEMANTIC_VALIDATION_20260828.json": sha(audit),
            "research/early_cycle_shift/q1_v2_outputs/a67_final_four_source_model_a1/final_model_commitment.json": sha(model),
        }
    )
    source_pointer = OUT / "SOURCE_GATE_CURRENT_POINTER.json"
    current_files = old_pointer["current_files_sha256"]
    transaction_name = f"{transition_id}_CURRENT_STATE_TRANSACTION.json"
    transaction_path = OUT / transaction_name
    transaction = {
        "schema_version": "lifetwin.current_state_transaction.v3.a72r2.revision2",
        "transition_id": transition_id,
        "commit_status": "committed",
        "protocol_id": old_pointer["protocol_id"],
        "effective_protocol_chain_sha256": old_pointer["effective_protocol_chain_sha256"],
        "activation_commit_token": old_pointer["activation_commit_token"],
        "state_transition_commit_token": token,
        "commit_pointer_written_last": True,
        "current_pointer_candidate_sha256": current_files,
        "current_files_sha256": current_files,
        "source_gate_pointer_sha256": sha(source_pointer),
        "immutable_output_sha256": immutable,
        "scientific_evidence_increased_by_commit_pointer": True,
        "prior_transaction_pointer_sha256": sha(pointer_path),
        "prior_transaction_manifest": old_pointer["transaction_manifest"],
        "prior_transaction_manifest_sha256": sha(old_manifest_path),
        "activation_lock_path": "research/early_cycle_shift/q1_v2_outputs/.A72R2_CURRENT_STATE_TRANSACTION.lock",
        "note": "pointer metadata revision only; no scientific payload changed",
    }
    transaction_path.write_text(dump(transaction), encoding="utf-8", newline="\n")
    pointer = dict(old_pointer)
    pointer.update(
        {
            "transition_id": transition_id,
            "transaction_manifest": transaction_name,
            "transaction_manifest_sha256": sha(transaction_path),
            "state_transition_commit_token": token,
            "source_gate_pointer_sha256": sha(source_pointer),
            "activation_lock_path": transaction["activation_lock_path"],
        }
    )
    tmp = pointer_path.with_name(f".{pointer_path.name}.{os.getpid()}.tmp")
    tmp.write_text(dump(pointer), encoding="utf-8", newline="\n")
    os.replace(tmp, pointer_path)
    print(dump({"status": "committed", "transition_id": transition_id, "transaction_manifest": transaction_name}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
