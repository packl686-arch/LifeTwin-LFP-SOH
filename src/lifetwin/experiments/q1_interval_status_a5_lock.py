from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

from lifetwin.experiments.q1_interval_evaluation_lock import (
    validate_interval_evaluation_lock,
)
from lifetwin.experiments.q1_protocol_v2_a5 import validate_protocol_a5


PROTOCOL_DIR = Path("research/early_cycle_shift/q1_protocol_v2")
LOCK_JSON = PROTOCOL_DIR / "INTERVAL_STATUS_VOCABULARY_LOCK_A5_20260824.json"
LOCK_MARKDOWN = PROTOCOL_DIR / "INTERVAL_STATUS_VOCABULARY_LOCK_A5_20260824.md"
RECEIPT_JSON = PROTOCOL_DIR / "INTERVAL_STATUS_VOCABULARY_LOCK_A5_RECEIPT.json"


class IntervalStatusA5LockError(ValueError):
    """Raised when the A5 interval status wrapper drifts."""


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def validate_interval_status_a5_lock(workspace_root: Path) -> dict[str, Any]:
    root = workspace_root.resolve()
    a5 = validate_protocol_a5(root)
    historical = validate_interval_evaluation_lock(root)
    payload = json.loads((root / LOCK_JSON).read_text(encoding="utf-8"))
    if payload.get("effective_A5_protocol_chain_sha256") != a5[
        "effective_protocol_chain_sha256"
    ]:
        raise IntervalStatusA5LockError("A5 protocol chain mismatch")
    if payload.get("historical_A4_interval_likelihood_bundle_sha256") != historical[
        "bundle_sha256"
    ]:
        raise IntervalStatusA5LockError("historical interval lock mismatch")
    if payload.get("numerical_likelihood_changed") is not False:
        raise IntervalStatusA5LockError("numerical likelihood cannot change here")
    active = payload.get("active_output", {})
    if active.get("computation_status") != "completed":
        raise IntervalStatusA5LockError("A5 computation status drifted")
    if active.get("ambiguous_top_level_status_present") is not False:
        raise IntervalStatusA5LockError("ambiguous status cannot be active")
    for key in (
        "scientific_gate_status_added_by_metric_function",
        "support_status_added_by_metric_function",
    ):
        if active.get(key) is not False:
            raise IntervalStatusA5LockError(f"metric cannot assign {key}")
    declared = payload.get("implementation_sha256", {})
    actual: dict[str, str] = {}
    for relative, expected in declared.items():
        actual[relative] = _sha256(root / relative)
        if actual[relative] != expected:
            raise IntervalStatusA5LockError(f"implementation drift: {relative}")
    files = {
        LOCK_JSON.as_posix(): _sha256(root / LOCK_JSON),
        LOCK_MARKDOWN.as_posix(): _sha256(root / LOCK_MARKDOWN),
        **actual,
    }
    bundle = hashlib.sha256(
        json.dumps(files, sort_keys=True, separators=(",", ":")).encode()
    ).hexdigest()
    return {
        "decision": "A5_interval_status_vocabulary_locked_computation_only",
        "bundle_sha256": bundle,
        "files": files,
        "assertions": {
            "numerical_likelihood_unchanged": True,
            "active_ambiguous_status_absent": True,
            "metric_does_not_assign_scientific_gate": True,
            "training_authorized": False,
            "holdout_scoring_authorized": False,
        },
    }


def write_interval_status_a5_receipt(workspace_root: Path) -> dict[str, Any]:
    root = workspace_root.resolve()
    receipt = validate_interval_status_a5_lock(root)
    (root / RECEIPT_JSON).write_text(
        json.dumps(receipt, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    return receipt
