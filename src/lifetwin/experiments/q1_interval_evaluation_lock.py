from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

from lifetwin.experiments.q1_protocol_v2_a4 import validate_protocol_a4


PROTOCOL_DIR = Path("research/early_cycle_shift/q1_protocol_v2")
LOCK_JSON = PROTOCOL_DIR / "INTERVAL_SURVIVAL_IMPLEMENTATION_LOCK_V2_1_A4_20260824.json"
LOCK_MARKDOWN = PROTOCOL_DIR / "INTERVAL_SURVIVAL_IMPLEMENTATION_LOCK_V2_1_A4_20260824.md"
LOCK_RECEIPT = PROTOCOL_DIR / "INTERVAL_SURVIVAL_IMPLEMENTATION_LOCK_V2_1_A4_RECEIPT.json"


class IntervalEvaluationLockError(ValueError):
    """Raised when the A4 interval-score lock or implementation drifts."""


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def validate_interval_evaluation_lock(workspace_root: Path) -> dict[str, Any]:
    root = workspace_root.resolve()
    a4 = validate_protocol_a4(root)
    payload = json.loads((root / LOCK_JSON).read_text(encoding="utf-8"))
    if payload.get("effective_protocol_chain_sha256") != a4[
        "effective_protocol_chain_sha256"
    ]:
        raise IntervalEvaluationLockError("effective A4 chain mismatch")
    timing = payload.get("timing_disclosure", {})
    for key in (
        "xjtu_archive_member_or_numeric_content_opened",
        "sdu_archive_member_or_numeric_content_opened",
        "v2_model_predictions_seen",
        "tongji_individual_truth_accessible_to_modeling_path",
    ):
        if timing.get(key) is not False:
            raise IntervalEvaluationLockError(f"invalid timing disclosure: {key}")
    score = payload.get("score", {})
    if score.get("interval_event_probability") != "S(left_bound)-S(right_bound)":
        raise IntervalEvaluationLockError("interval likelihood drifted")
    if score.get("right_censor_probability") != "S(left_bound)":
        raise IntervalEvaluationLockError("right-censor likelihood drifted")
    if score.get("probability_clip_epsilon") != 1e-12:
        raise IntervalEvaluationLockError("probability clip drifted")
    gate = payload.get("execution_gate", {})
    if gate.get("training_authorized") is not False:
        raise IntervalEvaluationLockError("interval lock cannot authorize training")
    if gate.get("holdout_prediction_or_scoring_authorized") is not False:
        raise IntervalEvaluationLockError("interval lock cannot authorize holdout")
    declared = payload.get("implementation_sha256", {})
    if not declared:
        raise IntervalEvaluationLockError("implementation hashes missing")
    actual: dict[str, str] = {}
    for relative, expected in declared.items():
        actual[relative] = _sha256(root / relative)
        if actual[relative] != expected:
            raise IntervalEvaluationLockError(
                f"implementation hash mismatch: {relative}"
            )
    files = {
        LOCK_JSON.as_posix(): _sha256(root / LOCK_JSON),
        LOCK_MARKDOWN.as_posix(): _sha256(root / LOCK_MARKDOWN),
        **actual,
    }
    canonical = json.dumps(files, sort_keys=True, separators=(",", ":")).encode(
        "utf-8"
    )
    return {
        "lock_id": payload["lock_id"],
        "decision": "interval_recertification_may_begin_training_and_holdout_no_go",
        "effective_protocol_chain_sha256": a4[
            "effective_protocol_chain_sha256"
        ],
        "bundle_sha256": hashlib.sha256(canonical).hexdigest(),
        "files": files,
        "assertions": {
            "interval_likelihood_primary": True,
            "exact_first_recorded_secondary_only": True,
            "source_interval_recertification_may_begin": True,
            "training_authorized": False,
            "holdout_authorized": False,
        },
    }


def write_interval_evaluation_lock_receipt(workspace_root: Path) -> dict[str, Any]:
    receipt = validate_interval_evaluation_lock(workspace_root)
    (workspace_root.resolve() / LOCK_RECEIPT).write_text(
        json.dumps(receipt, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    return receipt
