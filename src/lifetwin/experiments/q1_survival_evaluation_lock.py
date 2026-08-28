from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any


LOCK_RELATIVE_PATH = Path(
    "research/early_cycle_shift/q1_protocol_v2/"
    "SURVIVAL_EVALUATION_IMPLEMENTATION_LOCK_V2_0_20260823.json"
)
LOCK_MARKDOWN_RELATIVE_PATH = Path(
    "research/early_cycle_shift/q1_protocol_v2/"
    "SURVIVAL_EVALUATION_IMPLEMENTATION_LOCK_V2_0_20260823.md"
)
RECEIPT_RELATIVE_PATH = Path(
    "research/early_cycle_shift/q1_protocol_v2/"
    "SURVIVAL_EVALUATION_IMPLEMENTATION_LOCK_V2_0_RECEIPT.json"
)


class SurvivalEvaluationLockError(ValueError):
    """Raised when the V2 survival-evaluation lock no longer matches code."""


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def validate_survival_evaluation_lock(workspace_root: Path) -> dict[str, Any]:
    root = workspace_root.resolve()
    lock_path = root / LOCK_RELATIVE_PATH
    payload = json.loads(lock_path.read_text(encoding="utf-8"))
    if payload.get("status") != "mechanical_implementation_lock_before_v2_model_predictions":
        raise SurvivalEvaluationLockError("unexpected lock status")
    timing = payload.get("timing_disclosure", {})
    required_timing = {
        "v1_h1_h2_results_seen": True,
        "v2_model_predictions_seen": False,
        "xjtu_numeric_outcomes_seen": False,
        "sdu_numeric_outcomes_seen": False,
        "tongji_model_input_opened": False,
        "tongji_individual_truth_opened": False,
        "claim": "not_a_full_preregistration",
    }
    for key, expected in required_timing.items():
        if timing.get(key) != expected:
            raise SurvivalEvaluationLockError(f"invalid timing disclosure: {key}")
    primary = payload.get("primary_discrete_time_log_loss", {})
    if primary.get("probability_clip_epsilon") != 1e-12:
        raise SurvivalEvaluationLockError("primary probability clip changed")
    ipcw = payload.get("ipcw", {})
    if ipcw.get("censoring_reference_scope") != "development_train_and_validation_rows_only":
        raise SurvivalEvaluationLockError("IPCW reference scope changed")
    if ipcw.get("holdout_rows_in_censoring_reference") != "hard_failure":
        raise SurvivalEvaluationLockError("holdout IPCW protection changed")
    calibration = payload.get("fixed_horizon_calibration", {})
    if calibration.get("calibration_logit_clip_epsilon") != 1e-6:
        raise SurvivalEvaluationLockError("calibration logit clip changed")
    gate = payload.get("execution_gate", {})
    if gate.get("training_authorized_by_this_lock") is not False:
        raise SurvivalEvaluationLockError("lock cannot authorize training")
    if gate.get("holdout_scoring_authorized_by_this_lock") is not False:
        raise SurvivalEvaluationLockError("lock cannot authorize holdout scoring")

    declared_hashes = payload.get("implementation_sha256", {})
    if not isinstance(declared_hashes, dict) or not declared_hashes:
        raise SurvivalEvaluationLockError("implementation hashes are missing")
    actual_hashes: dict[str, str] = {}
    for relative, expected in declared_hashes.items():
        path = root / relative
        actual = _sha256(path)
        actual_hashes[relative] = actual
        if actual != expected:
            raise SurvivalEvaluationLockError(
                f"implementation hash mismatch: {relative}"
            )

    bundle_files = {
        LOCK_RELATIVE_PATH.as_posix(): _sha256(lock_path),
        LOCK_MARKDOWN_RELATIVE_PATH.as_posix(): _sha256(
            root / LOCK_MARKDOWN_RELATIVE_PATH
        ),
        **actual_hashes,
    }
    canonical = json.dumps(
        bundle_files, sort_keys=True, separators=(",", ":")
    ).encode("utf-8")
    return {
        "lock_id": payload["lock_id"],
        "decision": "locked_training_and_holdout_still_no_go",
        "bundle_sha256": hashlib.sha256(canonical).hexdigest(),
        "files": bundle_files,
        "assertions": {
            "v2_predictions_unseen_at_lock": True,
            "right_censoring_primary": True,
            "holdout_excluded_from_censoring_reference": True,
            "undefined_calibration_fails_closed": True,
            "training_authorized": False,
            "holdout_scoring_authorized": False,
        },
    }


def write_survival_evaluation_lock_receipt(workspace_root: Path) -> dict[str, Any]:
    receipt = validate_survival_evaluation_lock(workspace_root)
    output = workspace_root.resolve() / RECEIPT_RELATIVE_PATH
    output.write_text(
        json.dumps(receipt, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    return receipt
