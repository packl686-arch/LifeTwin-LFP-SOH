"""Metadata-only ISU A35R1 source-specific implementation lock."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
import hashlib
import json
import os
from pathlib import Path
from typing import Any, Mapping

from lifetwin.data.isu_p100_recertification_a35r1_candidate import (
    EXPECTED_ITT_CELL_COUNT,
    RUN_BASENAME,
    RUN_ID,
    SOURCE_FAMILY_ID,
    VARIANT_IDS,
)


OUTPUT_ROOT_RELATIVE_PATH = Path("research/early_cycle_shift/q1_v2_outputs")
EFFECTIVE_MANIFEST_RELATIVE_PATH = Path("research/early_cycle_shift/q1_protocol_v2/PROTOCOL_V2_1_A35R1_EFFECTIVE_MANIFEST.json")
CURRENT_STATE_POINTER_RELATIVE_PATH = Path("research/early_cycle_shift/q1_v2_outputs/CURRENT_RESEARCH_STATE_POINTER.json")
SNAPSHOT_RELATIVE_PATH = Path("research/early_cycle_shift/ISU_ILCC_RAW_ARCHIVE_SNAPSHOT_V0.json")
INVENTORY_RELATIVE_PATH = Path("research/early_cycle_shift/ISU_ILCC_RAW_ARCHIVE_INVENTORY_V1.json")
RULE_RELATIVE_PATH = Path("research/early_cycle_shift/q1_protocol_v2/ISU_INTERVAL_RECERTIFICATION_RULE_A6_20260824.json")
STREAM_RULE_RELATIVE_PATH = Path("research/early_cycle_shift/ISU_ILCC_STREAMING_ACCESS_RULE_V0.json")
BUILDER_RELATIVE_PATH = Path("src/lifetwin/experiments/isu_a35r1_source_lock.py")
CLI_RELATIVE_PATH = Path("scripts/freeze_isu_a35r1_source_implementation.py")
ADAPTER_RELATIVE_PATH = Path("src/lifetwin/data/isu_p100_recertification_a35r1_candidate.py")
RUNNER_RELATIVE_PATH = Path("src/lifetwin/experiments/isu_p100_recertification_a35r1_candidate_run.py")
TEST_RELATIVE_PATH = Path("tests/test_isu_p100_recertification_a35r1_candidate.py")
IMPLEMENTATION_LOCK_RELATIVE_PATH = Path("research/early_cycle_shift/q1_protocol_v2/ISU_P100_RECERTIFICATION_IMPLEMENTATION_LOCK_A35R1_20260826.json")
RECEIPT_RELATIVE_PATH = Path("research/early_cycle_shift/q1_protocol_v2/ISU_P100_RECERTIFICATION_IMPLEMENTATION_LOCK_A35R1_RECEIPT_20260826.json")
SOURCE_ROOT_DECLARED = Path("D:/LFPData/ISU_ILCC_Figshare_v2_raw")


class IsuA35R1SourceLockError(RuntimeError):
    """Raised when the ISU lock cannot be built or applied."""


@dataclass(frozen=True)
class IsuA35R1SourceLockPlan:
    lock_path: Path
    receipt_path: Path
    lock_bytes: bytes
    receipt_bytes: bytes
    reviewed_digest: str


def _json_bytes(value: object) -> bytes:
    return (json.dumps(value, ensure_ascii=False, indent=2, sort_keys=True) + "\n").encode("utf-8")


def _sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _read_json(path: Path) -> Mapping[str, Any]:
    if path.is_symlink() or not path.is_file():
        raise IsuA35R1SourceLockError(f"missing regular JSON: {path}")
    value = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(value, Mapping):
        raise IsuA35R1SourceLockError(f"JSON object required: {path}")
    return value


def _hash_files(root: Path) -> list[dict[str, Any]]:
    files = (BUILDER_RELATIVE_PATH, CLI_RELATIVE_PATH, ADAPTER_RELATIVE_PATH, RUNNER_RELATIVE_PATH, TEST_RELATIVE_PATH)
    result: list[dict[str, Any]] = []
    for relative in files:
        path = root / relative
        if path.is_symlink() or not path.is_file():
            raise IsuA35R1SourceLockError(f"missing implementation file: {relative}")
        result.append({"path": relative.as_posix(), "sha256": _sha(path), "size_bytes": path.stat().st_size})
    return result


def build_plan(root: Path, *, verification_time: str, passed_count: int) -> IsuA35R1SourceLockPlan:
    try:
        datetime.fromisoformat(verification_time)
    except ValueError as error:
        raise IsuA35R1SourceLockError("verification_time must be ISO-8601") from error
    effective_path = root / EFFECTIVE_MANIFEST_RELATIVE_PATH
    effective = _read_json(effective_path)
    if effective.get("status") != "effective" or effective.get("protocol_id") != "LIFETWIN_Q1_V2_1_A35R1_20260825":
        raise IsuA35R1SourceLockError("A35R1 effective chain is not active")
    pointer = _read_json(root / CURRENT_STATE_POINTER_RELATIVE_PATH)
    target = pointer.get("current_state_json") or pointer.get("target_path")
    if not isinstance(target, str):
        raise IsuA35R1SourceLockError("current state pointer lacks target")
    state_path = (root / CURRENT_STATE_POINTER_RELATIVE_PATH).parent / target
    state = _read_json(state_path)
    if state.get("next_fixed_source") != SOURCE_FAMILY_ID or state.get("latest_completed_execution") != "MATR_P100_DELAYED_ENTRY_RECERTIFICATION_V2_1_A35R1_A1" or state.get("in_flight_execution") is not None:
        raise IsuA35R1SourceLockError("current state is not post-MATR/ISU-pending")
    snapshot = _read_json(root / SNAPSHOT_RELATIVE_PATH)
    inventory = _read_json(root / INVENTORY_RELATIVE_PATH)
    if snapshot.get("source_family_id") != SOURCE_FAMILY_ID or inventory.get("source_family_id") != SOURCE_FAMILY_ID or inventory.get("expected_identity_count_from_guarded_document_probe") != EXPECTED_ITT_CELL_COUNT:
        raise IsuA35R1SourceLockError("ISU snapshot/inventory identity contract drifted")
    if inventory.get("pair_conservation", {}).get("identity_gate_passed") is not True:
        raise IsuA35R1SourceLockError("ISU frozen identity gate is not passed")
    bundle = _hash_files(root)
    bundle_sha = hashlib.sha256(_json_bytes(bundle)).hexdigest()
    metadata = {relative.as_posix(): _sha(root / relative) for relative in (SNAPSHOT_RELATIVE_PATH, INVENTORY_RELATIVE_PATH, RULE_RELATIVE_PATH, STREAM_RULE_RELATIVE_PATH)}
    lock = {
        "schema_version": "lifetwin.isu_a35r1.source_lock.v0.1",
        "status": "locked_for_single_post_matr_isu_execution",
        "classification": "engineering_traceability_only_not_scientific_evidence",
        "source_family_id": SOURCE_FAMILY_ID,
        "run_id": RUN_ID,
        "run_basename": RUN_BASENAME,
        "execution_order": 3,
        "effective_protocol_chain_sha256": effective["effective_protocol_chain_sha256"],
        "effective_manifest_sha256": _sha(effective_path),
        "current_state_sha256": _sha(state_path),
        "next_fixed_source": SOURCE_FAMILY_ID,
        "declared_source_root": str(SOURCE_ROOT_DECLARED).replace("\\", "/"),
        "snapshot_path": SNAPSHOT_RELATIVE_PATH.as_posix(),
        "inventory_path": INVENTORY_RELATIVE_PATH.as_posix(),
        "metadata_sha256": metadata,
        "implementation_files": bundle,
        "implementation_bundle_sha256": bundle_sha,
        "source_payload_access_before_run_reservation": False,
        "same_run_id_retry_resume_or_overwrite_allowed": False,
        "exactly_251_ITT_cells_required": True,
        "exactly_four_standard_variants_required": True,
        "variant_ids": list(VARIANT_IDS),
        "prefix_may_depend_on_post_p100_data": False,
        "sparse_entry_likelihood_conditioned_on_S_E": True,
        "planned_inspection_schedule_established": False,
        "common_schedule_sensitivity_executed": False,
        "analysis_eligible_comparable_family_increment": 0,
        "model_ready_family_increment": 0,
        "holdout_scoring_authorized": False,
        "training_authorized": False,
        "engineering_verification": {"pytest_passed_count": passed_count, "synthetic_only": True, "real_ISU_bytes_read": False, "tests_are_scientific_evidence": False},
    }
    lock_bytes = _json_bytes(lock)
    lock_sha = hashlib.sha256(lock_bytes).hexdigest()
    receipt = {
        "schema_version": "lifetwin.isu_a35r1.source_lock_receipt.v0.1",
        "status": "source_specific_lock_ready_for_apply",
        "classification": "engineering_traceability_only_not_scientific_evidence",
        "content_time_basis": verification_time,
        "source_family_id": SOURCE_FAMILY_ID,
        "run_id": RUN_ID,
        "source_implementation_lock_path": IMPLEMENTATION_LOCK_RELATIVE_PATH.as_posix(),
        "source_implementation_lock_sha256": lock_sha,
        "effective_protocol_chain_sha256": effective["effective_protocol_chain_sha256"],
        "implementation_bundle_sha256": bundle_sha,
        "raw_ISU_bytes_read": False,
        "training_authorized": False,
        "holdout_scoring_authorized": False,
    }
    receipt_bytes = _json_bytes(receipt)
    return IsuA35R1SourceLockPlan(root / IMPLEMENTATION_LOCK_RELATIVE_PATH, root / RECEIPT_RELATIVE_PATH, lock_bytes, receipt_bytes, hashlib.sha256(lock_bytes + receipt_bytes).hexdigest())


def apply_plan(plan: IsuA35R1SourceLockPlan, *, reviewed_digest: str) -> None:
    if reviewed_digest != plan.reviewed_digest:
        raise IsuA35R1SourceLockError("reviewed plan digest mismatch")
    if os.path.lexists(plan.lock_path) or os.path.lexists(plan.receipt_path):
        raise IsuA35R1SourceLockError("ISU source lock/receipt already exists")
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
    lock_path = root / IMPLEMENTATION_LOCK_RELATIVE_PATH
    receipt_path = root / RECEIPT_RELATIVE_PATH
    lock = _read_json(lock_path)
    receipt = _read_json(receipt_path)
    if _sha(lock_path) != receipt.get("source_implementation_lock_sha256"):
        raise IsuA35R1SourceLockError("receipt does not bind ISU lock bytes")
    return {"status": "passed", "lock_sha256": _sha(lock_path), "receipt_sha256": _sha(receipt_path), "implementation_bundle_sha256": lock.get("implementation_bundle_sha256")}

