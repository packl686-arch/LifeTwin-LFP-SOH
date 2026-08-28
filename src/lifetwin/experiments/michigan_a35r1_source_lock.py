"""Build and verify the post-effective Michigan A35R1 source lock.

This module is deliberately metadata-only.  It never opens, hashes, stats, or
parses either Michigan CSV.  Their paths and hashes are inherited as frozen
metadata; the source runner authenticates the actual bytes only *after* it has
irrevocably reserved the one allowed run ID.

The default workflow is a deterministic dry run.  Applying the two immutable
artifacts requires an exact reviewed plan digest.  The implementation lock is
written first and the receipt last, so an interrupted publication remains
fail-closed because the source runner requires both.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
import hashlib
import json
import os
from pathlib import Path
import re
from typing import Any, Mapping, Sequence

from lifetwin.data.michigan_p100_recertification_a35r1_candidate import (
    CAPACITY_REASON_EXPECTED_ELIGIBILITY,
    EXPECTED_ITT_CELL_COUNT,
    EXPECTED_VARIANT_IDS,
    RUN_BASENAME,
    RUN_ID,
    SOURCE_FAMILY_ID,
)
from lifetwin.experiments import (
    michigan_p100_recertification_a35r1_candidate_run as candidate_runner,
)


SOURCE_LOCK_RECEIPT_RELATIVE_PATH = Path(
    "research/early_cycle_shift/q1_protocol_v2/"
    "MICHIGAN_P100_RECERTIFICATION_IMPLEMENTATION_LOCK_A35R1_"
    "RECEIPT_20260825.json"
)
SOURCE_LOCK_ACTIVATION_GUARD_RELATIVE_PATH = Path(
    "research/early_cycle_shift/q1_protocol_v2/"
    ".MICHIGAN_A35R1_SOURCE_LOCK_ACTIVATION.lock"
)
OUTPUT_ROOT_RELATIVE_PATH = Path("research/early_cycle_shift/q1_v2_outputs")
SOURCE_LOCK_BUILDER_RELATIVE_PATH = Path(
    "src/lifetwin/experiments/michigan_a35r1_source_lock.py"
)
SOURCE_LOCK_FREEZE_CLI_RELATIVE_PATH = Path(
    "scripts/freeze_michigan_a35r1_source_implementation.py"
)
SOURCE_LOCK_TEST_RELATIVE_PATH = Path(
    "tests/test_michigan_a35r1_source_lock.py"
)
RECEIPT_TOOL_PATHS = (
    SOURCE_LOCK_BUILDER_RELATIVE_PATH,
    SOURCE_LOCK_FREEZE_CLI_RELATIVE_PATH,
    SOURCE_LOCK_TEST_RELATIVE_PATH,
)
FROZEN_RUFF_COMMAND = (
    "python",
    "-m",
    "ruff",
    "check",
    SOURCE_LOCK_BUILDER_RELATIVE_PATH.as_posix(),
    SOURCE_LOCK_FREEZE_CLI_RELATIVE_PATH.as_posix(),
    candidate_runner.ADAPTER_RELATIVE_PATH.as_posix(),
    candidate_runner.RUNNER_RELATIVE_PATH.as_posix(),
    candidate_runner.CLI_RELATIVE_PATH.as_posix(),
    *[path.as_posix() for path in candidate_runner.TEST_PATHS],
    SOURCE_LOCK_TEST_RELATIVE_PATH.as_posix(),
)

_SHA256 = re.compile(r"[0-9a-f]{64}")
_ALLOWED_BUILDER_ACTIONS = (
    "read_and_hash_A35R1_effective_manifest_protocol_wide_lock_and_committed_state_evidence",
    "read_and_hash_Michigan_adapter_runner_CLI_tests_and_frozen_reason_producer_source",
    "treat_the_two_Michigan_input_paths_and_SHA256_values_as_predeclared_metadata_only",
    "inspect_only_A35R1_run_reservation_and_output_path_names_for_prelock_conflicts",
    "compute_deterministic_candidate_lock_receipt_bytes_and_review_digest",
)
_FORBIDDEN_BUILDER_ACTIONS = (
    "open_read_hash_parse_or_stat_either_Michigan_CSV",
    "create_run_reservation_or_start_Michigan_recertification",
    "write_or_modify_any_CURRENT_pointer_or_current_status",
    "train_fit_select_predict_commit_or_score_any_model_or_holdout",
    "add_permissions_beyond_this_exact_allowlist",
    "interpret_engineering_tests_as_scientific_support_or_model_performance",
)


class MichiganA35R1SourceLockError(RuntimeError):
    """Raised when the source-lock plan or its pre-access state is invalid."""


@dataclass(frozen=True)
class MichiganA35R1SourceLockPlan:
    """Deterministic immutable bytes proposed by one dry run."""

    implementation_lock_path: Path
    receipt_path: Path
    implementation_lock_payload: Mapping[str, Any]
    receipt_payload: Mapping[str, Any]
    implementation_lock_bytes: bytes
    receipt_bytes: bytes
    implementation_lock_sha256: str
    receipt_sha256: str
    reviewed_plan_digest: str


def _canonical_json_bytes(value: object) -> bytes:
    return (
        json.dumps(value, ensure_ascii=False, indent=2, sort_keys=True) + "\n"
    ).encode("utf-8")


def _sha256_bytes(value: bytes) -> str:
    return hashlib.sha256(value).hexdigest()


def _sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def _require_regular_file(path: Path, *, label: str) -> None:
    if path.is_symlink() or not path.is_file():
        raise MichiganA35R1SourceLockError(
            f"{label} must be a regular non-symlink file: {path}"
        )


def _read_json(path: Path, *, label: str) -> Mapping[str, Any]:
    _require_regular_file(path, label=label)
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as error:
        raise MichiganA35R1SourceLockError(
            f"{label} must be valid UTF-8 JSON"
        ) from error
    if not isinstance(value, Mapping):
        raise MichiganA35R1SourceLockError(f"{label} must be a JSON object")
    return value


def _require_sha256(value: object, *, label: str) -> str:
    if not isinstance(value, str) or _SHA256.fullmatch(value) is None:
        raise MichiganA35R1SourceLockError(
            f"{label} must be 64 lowercase SHA-256 digits"
        )
    return value


def _require_time(value: str) -> str:
    try:
        parsed = datetime.fromisoformat(value)
    except (TypeError, ValueError) as error:
        raise MichiganA35R1SourceLockError(
            "verification_time must be an ISO-8601 timestamp"
        ) from error
    if parsed.tzinfo is None or value != value.strip():
        raise MichiganA35R1SourceLockError(
            "verification_time must include an explicit timezone"
        )
    return value


def _hash_records(root: Path, paths: Sequence[Path]) -> list[dict[str, str]]:
    records: list[dict[str, str]] = []
    for relative in paths:
        path = root / relative
        _require_regular_file(path, label=f"authenticated file {relative.as_posix()}")
        records.append(
            {"path": relative.as_posix(), "sha256": _sha256_file(path)}
        )
    return records


def _prelock_run_conflicts(root: Path) -> tuple[Path, ...]:
    """Return observable evidence that this exact A35R1 run already started."""

    output = root / OUTPUT_ROOT_RELATIVE_PATH
    if not output.is_dir():
        raise MichiganA35R1SourceLockError(
            "canonical q1_v2_outputs directory is missing"
        )
    names = {
        RUN_BASENAME,
        f"{RUN_BASENAME}.reservation",
        f"{RUN_BASENAME}.FAILED",
        f"{RUN_BASENAME}.FAILED.json",
        f"{RUN_BASENAME}.COMPLETE",
        f"{RUN_BASENAME}.COMPLETE.json",
    }
    conflicts = [path for path in output.iterdir() if path.name in names]
    conflicts.extend(
        path
        for path in output.iterdir()
        if path.name.startswith(f"{RUN_BASENAME}.inprogress-")
    )
    return tuple(sorted(set(conflicts), key=lambda path: path.name))


def _validate_prelock_context(
    workspace_root: Path,
    *,
    allow_source_lock_outputs: bool,
    source_guard_held: bool = False,
) -> dict[str, str]:
    """Validate committed A35R1 state without touching either Michigan CSV."""

    root = workspace_root.resolve()
    if root.is_symlink() or not root.is_dir():
        raise MichiganA35R1SourceLockError(
            "workspace root must be a regular directory"
        )
    guard = root / SOURCE_LOCK_ACTIVATION_GUARD_RELATIVE_PATH
    if not source_guard_held and os.path.lexists(guard):
        raise MichiganA35R1SourceLockError(
            "persistent Michigan source-lock activation guard requires manual review"
        )
    lock_path = root / candidate_runner.IMPLEMENTATION_LOCK_RELATIVE_PATH
    receipt_path = root / SOURCE_LOCK_RECEIPT_RELATIVE_PATH
    if not allow_source_lock_outputs and (
        os.path.lexists(lock_path) or os.path.lexists(receipt_path)
    ):
        raise MichiganA35R1SourceLockError(
            "Michigan source implementation lock or receipt already exists"
        )
    conflicts = _prelock_run_conflicts(root)
    if conflicts:
        rendered = ", ".join(path.name for path in conflicts)
        raise MichiganA35R1SourceLockError(
            "observable A35R1 Michigan real-access/run state predates the source "
            f"lock: {rendered}"
        )

    effective_path = root / candidate_runner.EFFECTIVE_MANIFEST_RELATIVE_PATH
    protocol_wide_path = (
        root / candidate_runner.PROTOCOL_WIDE_IMPLEMENTATION_LOCK_RELATIVE_PATH
    )
    effective = _read_json(effective_path, label="A35R1 effective manifest")
    protocol_wide = _read_json(
        protocol_wide_path, label="A35R1 protocol-wide implementation lock"
    )
    effective_sha256 = _sha256_file(effective_path)
    protocol_wide_sha256 = _sha256_file(protocol_wide_path)
    try:
        chain, token, protocol_pointer_sha, transaction_pointer_sha = (
            candidate_runner._validate_activation_transaction(
                root,
                effective=effective,
                effective_sha256=effective_sha256,
                protocol_wide_lock_sha256=protocol_wide_sha256,
            )
        )
    except candidate_runner.MichiganA35R1ExecutionGateError as error:
        raise MichiganA35R1SourceLockError(str(error)) from error

    if (
        effective.get("status") != "effective"
        or effective.get("protocol_id") != candidate_runner.EXPECTED_PROTOCOL_ID
        or effective.get("source_specific_implementation_lock_required_before_execution")
        is not True
        or effective.get("source_endpoint_recertification_execution_authorized")
        is not True
        or effective.get("training_authorized") is not False
        or effective.get("prediction_commitment_authorized") is not False
        or effective.get("holdout_numeric_access_authorized") is not False
        or effective.get("holdout_scoring_authorized") is not False
    ):
        raise MichiganA35R1SourceLockError(
            "effective manifest permissions or source-lock requirement drifted"
        )
    if (
        protocol_wide.get("source_specific_adapter_lock_required_before_each_source_execution")
        is not True
        or protocol_wide.get("source_adapter_runner_or_real_data_execution_locked_here")
        is not False
        or protocol_wide.get("training_authorized") is not False
        or protocol_wide.get("holdout_access_or_scoring_authorized") is not False
        or protocol_wide.get("effective_protocol_chain_sha256") != chain
    ):
        raise MichiganA35R1SourceLockError(
            "protocol-wide implementation lock source boundary drifted"
        )

    candidate_runner.validate_output_path_budget(root / OUTPUT_ROOT_RELATIVE_PATH)
    return {
        "effective_manifest_sha256": effective_sha256,
        "effective_protocol_chain_sha256": chain,
        "activation_commit_token": token,
        "protocol_current_pointer_sha256": protocol_pointer_sha,
        "current_state_transaction_pointer_sha256": transaction_pointer_sha,
        "protocol_wide_implementation_lock_sha256": protocol_wide_sha256,
    }


def _test_command() -> list[str]:
    return [
        "python",
        "-m",
        "pytest",
        "-q",
        f"--basetemp={candidate_runner.FROZEN_SYNTHETIC_TEST_BASETEMP}",
        *[path.as_posix() for path in candidate_runner.TEST_PATHS],
    ]


def _build_lock_payload(
    root: Path, *, context: Mapping[str, str], passed_count: int
) -> dict[str, Any]:
    if isinstance(passed_count, bool) or not isinstance(passed_count, int):
        raise MichiganA35R1SourceLockError("passed_count must be an integer")
    if passed_count < 1:
        raise MichiganA35R1SourceLockError("passed_count must be positive")
    implementation_files = _hash_records(root, candidate_runner.IMPLEMENTATION_PATHS)
    test_files = _hash_records(root, candidate_runner.TEST_PATHS)
    bundle_sha256 = candidate_runner._implementation_bundle_sha256(
        [*implementation_files, *test_files]
    )
    producer_path = root / candidate_runner.PRODUCER_REASON_EVIDENCE_RELATIVE_PATH
    _require_regular_file(producer_path, label="capacity-reason producer evidence")
    return {
        "schema_version": (
            "lifetwin.michigan_p100_recertification.a35r1."
            "implementation_lock.v0.1"
        ),
        "status": "locked_after_A35R1_effective_chain",
        "source_family_id": SOURCE_FAMILY_ID,
        "execution_order": 1,
        "run_id": RUN_ID,
        "run_basename": RUN_BASENAME,
        "effective_protocol": {
            "manifest_path": (
                candidate_runner.EFFECTIVE_MANIFEST_RELATIVE_PATH.as_posix()
            ),
            "manifest_sha256": context["effective_manifest_sha256"],
            "effective_protocol_chain_sha256": context[
                "effective_protocol_chain_sha256"
            ],
        },
        "activation_transaction": {
            "protocol_current_pointer_path": (
                candidate_runner.PROTOCOL_CURRENT_POINTER_RELATIVE_PATH.as_posix()
            ),
            "protocol_current_pointer_sha256": context[
                "protocol_current_pointer_sha256"
            ],
            "current_state_transaction_pointer_path": (
                candidate_runner.CURRENT_STATE_TRANSACTION_POINTER_RELATIVE_PATH.as_posix()
            ),
            "current_state_transaction_pointer_sha256": context[
                "current_state_transaction_pointer_sha256"
            ],
            "activation_commit_token": context["activation_commit_token"],
            "effective_protocol_chain_sha256": context[
                "effective_protocol_chain_sha256"
            ],
            "next_fixed_source": SOURCE_FAMILY_ID,
        },
        "protocol_wide_implementation_lock": {
            "path": (
                candidate_runner.PROTOCOL_WIDE_IMPLEMENTATION_LOCK_RELATIVE_PATH.as_posix()
            ),
            "sha256": context["protocol_wide_implementation_lock_sha256"],
        },
        "implementation_files": implementation_files,
        "test_files": test_files,
        "implementation_bundle_sha256": bundle_sha256,
        "engineering_verification": {
            "test_command": _test_command(),
            "passed_count": passed_count,
            "failed_count": 0,
            "synthetic_only": True,
            "real_Michigan_CSV_read": False,
            "tests_are_scientific_evidence": False,
        },
        "capacity_reason_taxonomy": {
            "producer_evidence_path": (
                candidate_runner.PRODUCER_REASON_EVIDENCE_RELATIVE_PATH.as_posix()
            ),
            "producer_evidence_sha256": _sha256_file(producer_path),
            "producer_reason_expected_eligibility": dict(
                sorted(CAPACITY_REASON_EXPECTED_ELIGIBILITY.items())
            ),
            "reason_classes_are_mutually_exclusive": True,
            "eligible_requires_reason_qualified": True,
            "noneligible_requires_one_frozen_failure_reason": True,
            "unknown_reason_silently_accepted": False,
            "planned_inspection_schedule_provenance": "not_established",
            "common_schedule_sensitivity_executed": False,
            "entry_shift_sensitivity_executed": False,
        },
        "input_files": {
            "capacity": {
                "path": candidate_runner.CAPACITY_INPUT_RELATIVE_PATH.as_posix(),
                "sha256": candidate_runner.CAPACITY_INPUT_SHA256,
            },
            "cells": {
                "path": candidate_runner.CELL_INPUT_RELATIVE_PATH.as_posix(),
                "sha256": candidate_runner.CELL_INPUT_SHA256,
            },
        },
        "execution_boundary": {
            "source_payload_access_before_run_reservation": False,
            "same_run_id_retry_resume_or_overwrite_allowed": False,
            "exactly_40_ITT_cells_required": EXPECTED_ITT_CELL_COUNT == 40,
            "exactly_four_standard_variants_required": (
                len(EXPECTED_VARIANT_IDS) == 4
            ),
            "prefix_may_depend_on_post_p100_data": False,
            "plain_cell_identity_may_be_exported": False,
            "pseudonym_key_is_deterministically_domain_derived": True,
            "pseudonymous_keys_claim_privacy_anonymity": False,
            "pseudonym_key_may_be_exported": False,
            "terminal_marker_written_last": True,
            "training_authorized": False,
            "holdout_scoring_authorized": False,
            "committed_activation_transaction_required_before_source_access": True,
            "persistent_activation_lock_must_be_absent": True,
            "fixed_order_next_source_must_be_Michigan": True,
            "unknown_capacity_reason_silently_accepted": False,
            "planned_inspection_schedule_established": False,
            "common_schedule_sensitivity_executed": False,
            "entry_shift_sensitivity_executed": False,
            "measurement_comparability_increment": 0,
            "model_ready_family_increment": 0,
        },
    }


def _build_receipt_payload(
    root: Path,
    *,
    context: Mapping[str, str],
    lock_payload: Mapping[str, Any],
    lock_sha256: str,
    verification_time: str,
    ruff_passed: bool,
) -> dict[str, Any]:
    if ruff_passed is not True:
        raise MichiganA35R1SourceLockError(
            "ruff_passed must be true before a receipt can be built"
        )
    tooling = _hash_records(root, RECEIPT_TOOL_PATHS)
    verification = lock_payload.get("engineering_verification")
    if not isinstance(verification, Mapping):
        raise MichiganA35R1SourceLockError(
            "implementation lock lacks engineering verification"
        )
    return {
        "schema_version": (
            "lifetwin.michigan_p100_recertification.a35r1."
            "source_lock_receipt.v1"
        ),
        "status": "source_specific_lock_receipt_ready_for_post_review_apply",
        "classification": "engineering_traceability_only_not_scientific_evidence",
        "content_time_basis": _require_time(verification_time),
        "source_family_id": SOURCE_FAMILY_ID,
        "execution_order": 1,
        "run_id": RUN_ID,
        "run_basename": RUN_BASENAME,
        "source_implementation_lock": {
            "path": candidate_runner.IMPLEMENTATION_LOCK_RELATIVE_PATH.as_posix(),
            "sha256": lock_sha256,
            "must_be_written_before_this_receipt": True,
            "receipt_required_by_execution_gate": True,
        },
        "effective_protocol": {
            "manifest_path": (
                candidate_runner.EFFECTIVE_MANIFEST_RELATIVE_PATH.as_posix()
            ),
            "manifest_sha256": context["effective_manifest_sha256"],
            "effective_protocol_chain_sha256": context[
                "effective_protocol_chain_sha256"
            ],
        },
        "committed_activation_transaction": {
            "protocol_current_pointer_sha256": context[
                "protocol_current_pointer_sha256"
            ],
            "current_state_transaction_pointer_sha256": context[
                "current_state_transaction_pointer_sha256"
            ],
            "activation_commit_token": context["activation_commit_token"],
        },
        "protocol_wide_implementation_lock": {
            "path": (
                candidate_runner.PROTOCOL_WIDE_IMPLEMENTATION_LOCK_RELATIVE_PATH.as_posix()
            ),
            "sha256": context["protocol_wide_implementation_lock_sha256"],
        },
        "receipt_tooling_files": tooling,
        "authenticated_source_bundle_sha256": lock_payload[
            "implementation_bundle_sha256"
        ],
        "engineering_verification": {
            "pytest_command": list(verification["test_command"]),
            "pytest_passed_count": verification["passed_count"],
            "pytest_failed_count": 0,
            "ruff_command": list(FROZEN_RUFF_COMMAND),
            "ruff_exit_code": 0,
            "synthetic_only": True,
            "tests_are_scientific_evidence": False,
        },
        "permissions": {
            "allowed_builder_actions": list(_ALLOWED_BUILDER_ACTIONS),
            "forbidden_builder_actions": list(_FORBIDDEN_BUILDER_ACTIONS),
            "allow_and_forbid_are_exact_and_disjoint": True,
            "extra_permission_is_fail_closed": True,
        },
        "input_metadata_bindings": lock_payload["input_files"],
        "pre_access_boundary": {
            "historical_Michigan_development_release_numeric_exposure_acknowledged": True,
            "A35R1_specific_run_reservation_inprogress_or_terminal_marker_seen_before_lock": False,
            "real_Michigan_CSV_bytes_opened_hashed_parsed_or_statted_by_builder": False,
            "actual_CSV_hash_verification_deferred_until_after_irrevocable_run_reservation": True,
            "observable_prelock_run_state_causes_fail_closed": True,
            "activation_lock_existing_causes_fail_closed": True,
            "source_lock_activation_guard_existing_causes_fail_closed": True,
            "source_lock_or_receipt_existing_causes_no_overwrite": True,
            "CURRENT_files_modified_by_builder": False,
        },
        "scientific_boundary": {
            "exact_ITT_cell_count": 40,
            "standard_variant_ids": list(EXPECTED_VARIANT_IDS),
            "planned_inspection_schedule_provenance": "not_established",
            "common_schedule_sensitivity_executed": False,
            "entry_shift_sensitivity_executed": False,
            "support_gate_result_generated": False,
            "measurement_comparability_increment": 0,
            "model_ready_family_increment": 0,
            "training_authorized": False,
            "prediction_commitment_authorized": False,
            "holdout_access_or_scoring_authorized": False,
            "JCR_Q1_readiness_increased": False,
        },
    }


def _plan_digest(lock_sha256: str, receipt_sha256: str) -> str:
    return _sha256_bytes(
        _canonical_json_bytes(
            {
                "implementation_lock_path": (
                    candidate_runner.IMPLEMENTATION_LOCK_RELATIVE_PATH.as_posix()
                ),
                "implementation_lock_sha256": lock_sha256,
                "receipt_path": SOURCE_LOCK_RECEIPT_RELATIVE_PATH.as_posix(),
                "receipt_sha256": receipt_sha256,
            }
        )
    )


def build_michigan_a35r1_source_lock_plan(
    workspace_root: Path,
    *,
    passed_count: int,
    verification_time: str,
    ruff_passed: bool,
    allow_existing_outputs: bool = False,
    source_guard_held: bool = False,
) -> MichiganA35R1SourceLockPlan:
    """Build deterministic candidate bytes without reading the Michigan CSVs."""

    root = workspace_root.resolve()
    context = _validate_prelock_context(
        root,
        allow_source_lock_outputs=allow_existing_outputs,
        source_guard_held=source_guard_held,
    )
    lock_payload = _build_lock_payload(
        root, context=context, passed_count=passed_count
    )
    lock_bytes = _canonical_json_bytes(lock_payload)
    lock_sha256 = _sha256_bytes(lock_bytes)
    receipt_payload = _build_receipt_payload(
        root,
        context=context,
        lock_payload=lock_payload,
        lock_sha256=lock_sha256,
        verification_time=verification_time,
        ruff_passed=ruff_passed,
    )
    receipt_bytes = _canonical_json_bytes(receipt_payload)
    receipt_sha256 = _sha256_bytes(receipt_bytes)
    return MichiganA35R1SourceLockPlan(
        implementation_lock_path=(
            root / candidate_runner.IMPLEMENTATION_LOCK_RELATIVE_PATH
        ),
        receipt_path=root / SOURCE_LOCK_RECEIPT_RELATIVE_PATH,
        implementation_lock_payload=lock_payload,
        receipt_payload=receipt_payload,
        implementation_lock_bytes=lock_bytes,
        receipt_bytes=receipt_bytes,
        implementation_lock_sha256=lock_sha256,
        receipt_sha256=receipt_sha256,
        reviewed_plan_digest=_plan_digest(lock_sha256, receipt_sha256),
    )


def validate_michigan_a35r1_source_lock_candidate(
    workspace_root: Path,
    *,
    lock_payload: Mapping[str, Any],
    receipt_payload: Mapping[str, Any],
    allow_existing_outputs: bool = False,
    source_guard_held: bool = False,
) -> MichiganA35R1SourceLockPlan:
    """Fail closed unless supplied payloads equal the fully recomputed plan."""

    verification = lock_payload.get("engineering_verification")
    if not isinstance(verification, Mapping):
        raise MichiganA35R1SourceLockError(
            "candidate lock lacks engineering_verification"
        )
    passed_count = verification.get("passed_count")
    if isinstance(passed_count, bool) or not isinstance(passed_count, int):
        raise MichiganA35R1SourceLockError("candidate passed_count is invalid")
    verification_time = receipt_payload.get("content_time_basis")
    if not isinstance(verification_time, str):
        raise MichiganA35R1SourceLockError(
            "candidate receipt lacks content_time_basis"
        )
    plan = build_michigan_a35r1_source_lock_plan(
        workspace_root,
        passed_count=passed_count,
        verification_time=verification_time,
        ruff_passed=(
            isinstance(receipt_payload.get("engineering_verification"), Mapping)
            and receipt_payload["engineering_verification"].get("ruff_exit_code") == 0
        ),
        allow_existing_outputs=allow_existing_outputs,
        source_guard_held=source_guard_held,
    )
    if _canonical_json_bytes(lock_payload) != plan.implementation_lock_bytes:
        raise MichiganA35R1SourceLockError(
            "candidate implementation lock differs from recomputed exact contract"
        )
    if _canonical_json_bytes(receipt_payload) != plan.receipt_bytes:
        raise MichiganA35R1SourceLockError(
            "candidate receipt differs from recomputed exact contract"
        )
    return plan


def validate_applied_michigan_a35r1_source_lock_receipt(
    workspace_root: Path,
    *,
    _source_guard_held: bool = False,
) -> MichiganA35R1SourceLockPlan:
    """Validate both applied immutable files before the source runner reserves."""

    root = workspace_root.resolve()
    lock = _read_json(
        root / candidate_runner.IMPLEMENTATION_LOCK_RELATIVE_PATH,
        label="Michigan source-specific implementation lock",
    )
    receipt = _read_json(
        root / SOURCE_LOCK_RECEIPT_RELATIVE_PATH,
        label="Michigan source-specific implementation-lock receipt",
    )
    plan = validate_michigan_a35r1_source_lock_candidate(
        root,
        lock_payload=lock,
        receipt_payload=receipt,
        allow_existing_outputs=True,
        source_guard_held=_source_guard_held,
    )
    if _sha256_file(plan.implementation_lock_path) != plan.implementation_lock_sha256:
        raise MichiganA35R1SourceLockError(
            "applied source implementation lock bytes drifted"
        )
    if _sha256_file(plan.receipt_path) != plan.receipt_sha256:
        raise MichiganA35R1SourceLockError("applied source-lock receipt bytes drifted")
    return plan


def _write_exclusive(path: Path, payload: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("xb") as stream:
        stream.write(payload)
        stream.flush()
        os.fsync(stream.fileno())


def apply_michigan_a35r1_source_lock_plan(
    workspace_root: Path,
    *,
    passed_count: int,
    verification_time: str,
    ruff_passed: bool,
    reviewed_plan_digest: str,
) -> MichiganA35R1SourceLockPlan:
    """Publish the reviewed lock then receipt; never touch CURRENT or source data."""

    _require_sha256(reviewed_plan_digest, label="reviewed_plan_digest")
    root = workspace_root.resolve()
    guard = root / SOURCE_LOCK_ACTIVATION_GUARD_RELATIVE_PATH
    _write_exclusive(
        guard,
        _canonical_json_bytes(
            {
                "status": "source_lock_activation_in_progress",
                "run_id": RUN_ID,
                "reviewed_plan_digest": reviewed_plan_digest,
                "source_payload_access_authorized_by_guard": False,
            }
        ),
    )
    try:
        plan = build_michigan_a35r1_source_lock_plan(
            root,
            passed_count=passed_count,
            verification_time=verification_time,
            ruff_passed=ruff_passed,
            source_guard_held=True,
        )
        if plan.reviewed_plan_digest != reviewed_plan_digest:
            raise MichiganA35R1SourceLockError(
                "reviewed plan digest does not match current authenticated bytes"
            )
        _write_exclusive(
            plan.implementation_lock_path, plan.implementation_lock_bytes
        )
        _write_exclusive(plan.receipt_path, plan.receipt_bytes)
        applied = validate_applied_michigan_a35r1_source_lock_receipt(
            root, _source_guard_held=True
        )
        if applied.reviewed_plan_digest != reviewed_plan_digest:
            raise MichiganA35R1SourceLockError(
                "post-publication source-lock digest drifted"
            )
    except Exception:
        # A retained guard plus a missing/partial receipt is intentional
        # fail-closed evidence requiring manual review.  Never auto-delete it.
        raise
    guard.unlink()
    return applied
