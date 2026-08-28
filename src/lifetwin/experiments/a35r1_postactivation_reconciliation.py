"""Verify the forward A35R1 post-activation validator reconciliation receipt."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any, Mapping


RECEIPT = Path(
    "research/early_cycle_shift/q1_v2_outputs/"
    "A35R1_POSTACTIVATION_VALIDATOR_RECONCILIATION_RECEIPT_20260825.json"
)
EXPECTED_PROTOCOL_ID = "LIFETWIN_Q1_V2_1_A35R1_20260825"
EXPECTED_CHAIN = "e630317c20d3acb90dfb936791a4f652be7eb8eef25998f2fe6121c185251180"


class A35R1PostactivationReconciliationError(ValueError):
    """Raised when the forward engineering reconciliation drifts."""


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _equal(actual: object, expected: object, label: str) -> None:
    if actual != expected:
        raise A35R1PostactivationReconciliationError(f"{label} drifted")


def validate_postactivation_reconciliation(workspace_root: Path) -> dict[str, Any]:
    """Verify reconciled code/test bytes without reading source datasets."""

    root = workspace_root.resolve()
    receipt = json.loads((root / RECEIPT).read_text(encoding="utf-8"))
    _equal(
        set(receipt),
        {
            "schema_version",
            "receipt_id",
            "receipt_time",
            "classification",
            "protocol_id",
            "effective_protocol_chain_sha256",
            "activation_artifacts_unchanged",
            "trigger",
            "forward_reconciliation",
            "file_records",
            "engineering_checks",
            "evidence_boundary",
        },
        "receipt schema",
    )
    _equal(receipt.get("protocol_id"), EXPECTED_PROTOCOL_ID, "protocol ID")
    _equal(
        receipt.get("effective_protocol_chain_sha256"),
        EXPECTED_CHAIN,
        "protocol chain",
    )
    _equal(receipt.get("activation_artifacts_unchanged"), True, "activation files")

    trigger = receipt.get("trigger")
    if not isinstance(trigger, Mapping):
        raise A35R1PostactivationReconciliationError("trigger is not a mapping")
    _equal(
        trigger.get("failure_class"),
        "postactivation_validator_schema_lag_not_protocol_or_scientific_failure",
        "failure classification",
    )
    _equal(
        trigger.get("development_or_holdout_data_read_during_diagnosis"),
        False,
        "data-access boundary",
    )

    reconciliation = receipt.get("forward_reconciliation")
    if not isinstance(reconciliation, Mapping):
        raise A35R1PostactivationReconciliationError(
            "forward reconciliation is not a mapping"
        )
    for key, expected in {
        "generic_current_state_validator_supports_A35R1_compact_schema": True,
        "A35R1_commit_transaction_and_activation_lock_verified": True,
        "five_preactivation_root_state_tests_skipped_only_after_committed_activation": True,
        "synthetic_mutation_rollback_and_concurrency_tests_still_run": True,
        "postactivation_commit_hash_test_added": True,
    }.items():
        _equal(reconciliation.get(key), expected, f"reconciliation {key}")

    records = receipt.get("file_records")
    if not isinstance(records, list) or not records:
        raise A35R1PostactivationReconciliationError("file records are missing")
    seen: set[str] = set()
    for record in records:
        if not isinstance(record, Mapping):
            raise A35R1PostactivationReconciliationError("invalid file record")
        relative = record.get("path")
        expected_hash = record.get("sha256")
        if not isinstance(relative, str) or relative in seen:
            raise A35R1PostactivationReconciliationError("duplicate file record")
        if not isinstance(expected_hash, str) or len(expected_hash) != 64:
            raise A35R1PostactivationReconciliationError("invalid file hash")
        seen.add(relative)
        target = (root / relative).resolve()
        try:
            target.relative_to(root)
        except ValueError as error:
            raise A35R1PostactivationReconciliationError(
                "file record escapes workspace"
            ) from error
        _equal(_sha256(target), expected_hash, f"file {relative}")

    boundary = receipt.get("evidence_boundary")
    if not isinstance(boundary, Mapping):
        raise A35R1PostactivationReconciliationError("boundary is not a mapping")
    for key in (
        "protocol_chain_or_activation_output_changed",
        "source_endpoint_result_created",
        "model_or_strong_baseline_result_created",
        "training_authorized",
        "holdout_access_or_scoring_authorized",
        "scientific_evidence_increased",
        "JCR_Q1_readiness_reached",
    ):
        _equal(boundary.get(key), False, f"boundary {key}")

    checks = receipt.get("engineering_checks")
    if not isinstance(checks, Mapping):
        raise A35R1PostactivationReconciliationError("checks are not a mapping")
    _equal(checks.get("pytest_passed"), 57, "pytest passed count")
    _equal(checks.get("pytest_skipped"), 5, "pytest skipped count")
    _equal(checks.get("ruff_status"), "passed", "Ruff status")
    _equal(checks.get("current_state_validation_status"), "passed", "state status")
    return {
        "validation_status": "passed",
        "protocol_id": EXPECTED_PROTOCOL_ID,
        "effective_protocol_chain_sha256": EXPECTED_CHAIN,
        "file_count": len(records),
        "preactivation_tests_skipped_after_commit": 5,
        "scientific_evidence_increased": False,
    }
