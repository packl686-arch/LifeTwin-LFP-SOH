"""Metadata-only MATR A35R1 source lock builder.

The builder never opens, stats, hashes, or parses ``D:/LFPData/FastCharge``.
Only the post-Michigan current state, the frozen local manifests, and the
adapter/runner/tests are authenticated here.  The runner performs source-byte
authentication only after an irrevocable run reservation.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
import hashlib
import json
import os
from pathlib import Path
from typing import Any, Mapping

from lifetwin.data.matr_p100_recertification_a35r1_candidate import (
    EXPECTED_ITT_CELL_COUNT,
    EXPECTED_VARIANT_IDS,
    RUN_BASENAME,
    RUN_ID,
    SOURCE_FAMILY_ID,
)
from lifetwin.experiments.matr_p100_recertification_a35r1_candidate_run import (
    ASSIGNMENT_RELATIVE_PATH,
    CURRENT_STATE_POINTER_RELATIVE_PATH,
    EFFECTIVE_MANIFEST_RELATIVE_PATH,
    IMPLEMENTATION_LOCK_RELATIVE_PATH,
    RECEIPT_RELATIVE_PATH,
    SNAPSHOT_MANIFEST_RELATIVE_PATH,
    SOURCE_ROOT_DECLARED,
)


OUTPUT_ROOT_RELATIVE_PATH = Path("research/early_cycle_shift/q1_v2_outputs")
BUILDER_RELATIVE_PATH = Path("src/lifetwin/experiments/matr_a35r1_source_lock.py")
CLI_RELATIVE_PATH = Path("scripts/freeze_matr_a35r1_source_implementation.py")
ADAPTER_RELATIVE_PATH = Path("src/lifetwin/data/matr_p100_recertification_a35r1_candidate.py")
RUNNER_RELATIVE_PATH = Path("src/lifetwin/experiments/matr_p100_recertification_a35r1_candidate_run.py")
TEST_RELATIVE_PATH = Path("tests/test_matr_a35r1_source_lock.py")
RECEIPT_FILES = (BUILDER_RELATIVE_PATH, CLI_RELATIVE_PATH, ADAPTER_RELATIVE_PATH, RUNNER_RELATIVE_PATH, TEST_RELATIVE_PATH)


class MatrA35R1SourceLockError(RuntimeError):
    """Raised when the source lock cannot be built or applied."""


@dataclass(frozen=True)
class MatrA35R1SourceLockPlan:
    lock_path: Path
    receipt_path: Path
    lock_payload: Mapping[str, Any]
    receipt_payload: Mapping[str, Any]
    lock_bytes: bytes
    receipt_bytes: bytes
    reviewed_digest: str


def _json_bytes(value: object) -> bytes:
    return (json.dumps(value, ensure_ascii=False, indent=2, sort_keys=True) + "\n").encode("utf-8")


def _sha256_bytes(value: bytes) -> str:
    return hashlib.sha256(value).hexdigest()


def _sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def _read_json(path: Path) -> Mapping[str, Any]:
    if path.is_symlink() or not path.is_file():
        raise MatrA35R1SourceLockError(f"missing regular JSON: {path}")
    value = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(value, Mapping):
        raise MatrA35R1SourceLockError(f"JSON object required: {path}")
    return value


def _hash_records(root: Path) -> list[dict[str, Any]]:
    records: list[dict[str, Any]] = []
    for relative in RECEIPT_FILES:
        path = root / relative
        if path.is_symlink() or not path.is_file():
            raise MatrA35R1SourceLockError(f"authenticated file missing: {relative}")
        records.append({"path": relative.as_posix(), "sha256": _sha256_file(path), "size_bytes": path.stat().st_size})
    return records


def build_plan(root: Path, *, verification_time: str, passed_count: int) -> MatrA35R1SourceLockPlan:
    try:
        datetime.fromisoformat(verification_time)
    except ValueError as error:
        raise MatrA35R1SourceLockError("verification_time must be ISO-8601") from error
    effective_path = root / EFFECTIVE_MANIFEST_RELATIVE_PATH
    effective = _read_json(effective_path)
    pointer = _read_json(root / CURRENT_STATE_POINTER_RELATIVE_PATH)
    target = pointer.get("target_path") or pointer.get("current_state_json")
    state = _read_json((root / CURRENT_STATE_POINTER_RELATIVE_PATH).parent / target) if isinstance(target, str) else {}
    if effective.get("status") != "effective" or effective.get("protocol_id") != "LIFETWIN_Q1_V2_1_A35R1_20260825":
        raise MatrA35R1SourceLockError("A35R1 effective chain is not active")
    if state.get("next_fixed_source") != SOURCE_FAMILY_ID or state.get("latest_completed_execution") != "MICHIGAN_P100_DELAYED_ENTRY_RECERTIFICATION_V2_1_A35R1_A1" or state.get("in_flight_execution") is not None:
        raise MatrA35R1SourceLockError("current state is not post-Michigan/MATR-pending")
    snapshot = _read_json(root / SNAPSHOT_MANIFEST_RELATIVE_PATH)
    assignment_path = root / ASSIGNMENT_RELATIVE_PATH
    assignment_sha = _sha256_file(assignment_path)
    snapshot_sha = _sha256_file(root / SNAPSHOT_MANIFEST_RELATIVE_PATH)
    entries = snapshot.get("entries")
    if snapshot.get("file_count") != 140 or not isinstance(entries, list) or len(entries) != 140:
        raise MatrA35R1SourceLockError("MATR snapshot manifest population changed")
    bundle_records = _hash_records(root)
    bundle_sha = _sha256_bytes(_json_bytes(bundle_records))
    effective_sha = _sha256_file(effective_path)
    state_sha = _sha256_file((root / CURRENT_STATE_POINTER_RELATIVE_PATH).parent / target)
    lock_payload: dict[str, Any] = {
        "schema_version": "lifetwin.matr_a35r1.source_lock.v0.1",
        "status": "locked_for_single_post_michigan_matr_execution",
        "classification": "engineering_traceability_only_not_scientific_evidence",
        "source_family_id": SOURCE_FAMILY_ID,
        "run_id": RUN_ID,
        "run_basename": RUN_BASENAME,
        "execution_order": 2,
        "effective_protocol_chain_sha256": effective["effective_protocol_chain_sha256"],
        "effective_manifest_sha256": effective_sha,
        "current_state_sha256": state_sha,
        "next_fixed_source": SOURCE_FAMILY_ID,
        "snapshot_manifest_path": SNAPSHOT_MANIFEST_RELATIVE_PATH.as_posix(),
        "snapshot_manifest_sha256": snapshot_sha,
        "snapshot_manifest_content_sha256": snapshot.get("manifest_content_sha256"),
        "assignment_path": ASSIGNMENT_RELATIVE_PATH.as_posix(),
        "assignment_sha256": assignment_sha,
        "declared_source_root": str(SOURCE_ROOT_DECLARED).replace("\\", "/"),
        "source_payload_access_before_run_reservation": False,
        "same_run_id_retry_resume_or_overwrite_allowed": False,
        "exactly_135_ITT_cells_required": EXPECTED_ITT_CELL_COUNT == 135,
        "exactly_four_standard_variants_required": len(EXPECTED_VARIANT_IDS) == 4,
        "prefix_may_depend_on_post_p100_data": False,
        "plain_cell_identity_may_be_exported": False,
        "planned_inspection_schedule_established": False,
        "common_schedule_sensitivity_executed": False,
        "measurement_comparability_increment": 0,
        "model_ready_family_increment": 0,
        "training_authorized": False,
        "prediction_commitment_authorized": False,
        "holdout_scoring_authorized": False,
        "implementation_files": bundle_records,
        "implementation_bundle_sha256": bundle_sha,
        "engineering_verification": {
            "pytest_passed_count": passed_count,
            "synthetic_only": True,
            "real_MATR_bytes_read": False,
            "tests_are_scientific_evidence": False,
        },
        "input_contract": {
            "raw_manifest_entries_are_metadata_only_until_reservation": True,
            "summary_reader_stops_before_cycles_interpolated": True,
            "full_curve_payload_parsed": False,
            "ITT_cell_count": EXPECTED_ITT_CELL_COUNT,
            "variant_ids": list(EXPECTED_VARIANT_IDS),
        },
    }
    lock_bytes = _json_bytes(lock_payload)
    lock_sha = _sha256_bytes(lock_bytes)
    receipt_payload = {
        "schema_version": "lifetwin.matr_a35r1.source_lock_receipt.v0.1",
        "status": "source_specific_lock_ready_for_apply",
        "classification": "engineering_traceability_only_not_scientific_evidence",
        "content_time_basis": verification_time,
        "source_family_id": SOURCE_FAMILY_ID,
        "run_id": RUN_ID,
        "source_implementation_lock_path": IMPLEMENTATION_LOCK_RELATIVE_PATH.as_posix(),
        "source_implementation_lock_sha256": lock_sha,
        "effective_protocol_chain_sha256": effective["effective_protocol_chain_sha256"],
        "effective_manifest_sha256": effective_sha,
        "snapshot_manifest_sha256": snapshot_sha,
        "assignment_sha256": assignment_sha,
        "implementation_bundle_sha256": bundle_sha,
        "engineering_verification": lock_payload["engineering_verification"],
        "real_MATR_bytes_read_before_receipt": False,
        "training_authorized": False,
        "holdout_scoring_authorized": False,
    }
    receipt_bytes = _json_bytes(receipt_payload)
    return MatrA35R1SourceLockPlan(root / IMPLEMENTATION_LOCK_RELATIVE_PATH, root / RECEIPT_RELATIVE_PATH, lock_payload, receipt_payload, lock_bytes, receipt_bytes, _sha256_bytes(lock_bytes + receipt_bytes))


def apply_plan(plan: MatrA35R1SourceLockPlan, *, reviewed_digest: str) -> None:
    if reviewed_digest != plan.reviewed_digest:
        raise MatrA35R1SourceLockError("reviewed plan digest mismatch")
    if os.path.lexists(plan.lock_path) or os.path.lexists(plan.receipt_path):
        raise MatrA35R1SourceLockError("MATR source lock/receipt already exists")
    plan.lock_path.parent.mkdir(parents=True, exist_ok=True)
    with plan.lock_path.open("xb") as stream:
        stream.write(plan.lock_bytes)
        stream.flush()
        os.fsync(stream.fileno())
    with plan.receipt_path.open("xb") as stream:
        stream.write(plan.receipt_bytes)
        stream.flush()
        os.fsync(stream.fileno())


def validate_applied_lock(root: Path) -> dict[str, Any]:
    plan = build_plan(root, verification_time="2026-08-26T00:00:00+08:00", passed_count=0)
    lock = _read_json(plan.lock_path)
    receipt = _read_json(plan.receipt_path)
    if _sha256_file(plan.lock_path) != receipt.get("source_implementation_lock_sha256"):
        raise MatrA35R1SourceLockError("applied receipt does not bind lock bytes")
    if lock.get("implementation_bundle_sha256") != receipt.get("implementation_bundle_sha256"):
        raise MatrA35R1SourceLockError("lock/receipt bundle digest drifted")
    return {"status": "passed", "lock_sha256": _sha256_file(plan.lock_path), "receipt_sha256": _sha256_file(plan.receipt_path)}
