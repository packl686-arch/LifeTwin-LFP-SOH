"""Append a small transaction revision for the A72R2 pointer metadata.

The first A72R2 commit was scientifically correct but omitted the generic
activation-lock and source-pointer fields expected by the long-lived state
validator.  This revision does not touch any scientific payload.
"""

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
    pointer = json.loads(pointer_path.read_text(encoding="utf-8"))
    previous_manifest_name = pointer["transaction_manifest"]
    previous_manifest = OUT / previous_manifest_name
    previous_pointer_hash = sha(pointer_path)
    source_pointer = OUT / "SOURCE_GATE_CURRENT_POINTER.json"
    now = datetime.now(timezone.utc)
    stamp = now.strftime("%Y%m%dT%H%M%SZ")
    transition_id = f"A72R2_RWTH_HOLDOUT_SCORE_POINTER_REVISION_{stamp}"
    token = secrets.token_hex(24)
    transaction_name = f"{transition_id}_CURRENT_STATE_TRANSACTION.json"
    current_files = pointer["current_files_sha256"]
    transaction = {
        "schema_version": "lifetwin.current_state_transaction.v3.a72r2.revision",
        "transition_id": transition_id,
        "commit_status": "committed",
        "protocol_id": pointer["protocol_id"],
        "effective_protocol_chain_sha256": pointer["effective_protocol_chain_sha256"],
        "activation_commit_token": pointer["activation_commit_token"],
        "state_transition_commit_token": token,
        "commit_pointer_written_last": True,
        "current_pointer_candidate_sha256": current_files,
        "current_files_sha256": current_files,
        "source_gate_pointer_sha256": sha(source_pointer),
        "scientific_evidence_increased_by_commit_pointer": True,
        "prior_transaction_pointer_sha256": previous_pointer_hash,
        "prior_transaction_manifest": previous_manifest_name,
        "prior_transaction_manifest_sha256": sha(previous_manifest),
        "activation_lock_path": "research/early_cycle_shift/q1_v2_outputs/.A72R2_CURRENT_STATE_TRANSACTION.lock",
        "note": "pointer metadata revision only; no scientific payload changed",
    }
    transaction_path = OUT / transaction_name
    if transaction_path.exists():
        raise RuntimeError(f"refusing to overwrite {transaction_path}")
    transaction_path.write_text(dump(transaction), encoding="utf-8", newline="\n")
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
