"""Metadata-only lock for the post-MATR-A2 ISU A2R1 execution."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
import hashlib
import json
import os
from pathlib import Path


ROOT = Path("research/early_cycle_shift")
OUTPUT = ROOT / "q1_v2_outputs"
EFFECTIVE = ROOT / "q1_protocol_v2/PROTOCOL_V2_1_A35R1_EFFECTIVE_MANIFEST.json"
STATE_POINTER = OUTPUT / "CURRENT_RESEARCH_STATE_POINTER.json"
SNAPSHOT = ROOT / "ISU_ILCC_RAW_ARCHIVE_SNAPSHOT_V0.json"
INVENTORY = ROOT / "ISU_ILCC_RAW_ARCHIVE_INVENTORY_V1.json"
ERRATUM = ROOT / "q1_protocol_v2/PROTOCOL_V2_1_A35R1_ISU_EXECUTION_ERRATUM_A2R1_20260826.json"
LOCK_REL = Path("research/early_cycle_shift/q1_protocol_v2/ISU_P100_RECERTIFICATION_IMPLEMENTATION_LOCK_A35R1_A2R1_20260826.json")
RECEIPT_REL = Path("research/early_cycle_shift/q1_protocol_v2/ISU_P100_RECERTIFICATION_IMPLEMENTATION_LOCK_A35R1_A2R1_RECEIPT_20260826.json")
RUN_ID = "ISU_P100_DELAYED_ENTRY_RECERTIFICATION_V2_1_A35R1_A2R1"
RUN_BASENAME = "isu35r1a2r1"
SOURCE_FAMILY_ID = "UCONN_ISU_ILCC_AGING"


@dataclass(frozen=True)
class Plan:
    lock_bytes: bytes
    receipt_bytes: bytes
    reviewed_digest: str


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def jb(value: object) -> bytes:
    return (json.dumps(value, ensure_ascii=False, indent=2, sort_keys=True) + "\n").encode("utf-8")


def build_plan(root: Path, *, verification_time: str, passed_count: int) -> Plan:
    datetime.fromisoformat(verification_time)
    effective = json.loads((root / EFFECTIVE).read_text(encoding="utf-8"))
    pointer = json.loads((root / STATE_POINTER).read_text(encoding="utf-8"))
    state_path = root / OUTPUT / pointer["current_state_json"]
    state = json.loads(state_path.read_text(encoding="utf-8"))
    if state.get("state") != "A35R1_matr_a2_completed_isu_a2r1_pending" or state.get("next_fixed_run_id") != RUN_ID or state.get("in_flight_execution") is not None:
        raise RuntimeError("ISU A2R1 lock requires the immutable post-MATR-A2 pending state")
    files = [
        "src/lifetwin/data/isu_p100_recertification_a35r1_candidate.py",
        "src/lifetwin/data/isu_p100_recertification_a35r1_a2_candidate.py",
        "src/lifetwin/data/isu_p100_recertification_a35r1_a2r1_candidate.py",
        "src/lifetwin/data/isu_ilcc_archive_inventory.py",
        "src/lifetwin/experiments/isu_p100_recertification_a35r1_a2r1_candidate_run.py",
        "src/lifetwin/experiments/isu_a2r1_source_lock.py",
        "scripts/recertify_isu_p100_a35r1_a2r1_candidate.py",
        "tests/test_isu_a2r1_production_schema_contract.py",
    ]
    bundle = [{"path": item, "sha256": sha(root / item), "size_bytes": (root / item).stat().st_size} for item in files]
    bundle_sha = hashlib.sha256(jb(bundle)).hexdigest()
    lock = {
        "schema_version": "lifetwin.isu_a35r1_a2r1.source_lock.v0.1",
        "status": "locked_for_single_isu_execution_repair_a2r1",
        "classification": "engineering_traceability_only_not_scientific_evidence",
        "source_family_id": SOURCE_FAMILY_ID,
        "run_id": RUN_ID,
        "run_basename": RUN_BASENAME,
        "parent_effective_protocol_chain_sha256": effective["effective_protocol_chain_sha256"],
        "parent_effective_manifest_sha256": sha(root / EFFECTIVE),
        "current_state_sha256": sha(state_path),
        "execution_erratum_path": str(ERRATUM).replace("\\", "/"),
        "execution_erratum_sha256": sha(root / ERRATUM),
        "snapshot_sha256": sha(root / SNAPSHOT),
        "inventory_sha256": sha(root / INVENTORY),
        "implementation_files": bundle,
        "implementation_bundle_sha256": bundle_sha,
        "declared_source_root": "D:/LFPData/ISU_ILCC_Figshare_v2_raw",
        "archive_verifier": "lifetwin.data.isu_ilcc_archive_inventory.verify_archive_snapshot",
        "production_schema_contract_test": "tests/test_isu_a2r1_production_schema_contract.py",
        "source_payload_access_before_run_reservation": False,
        "same_run_id_retry_resume_or_overwrite_allowed": False,
        "endpoint_rules_changed": False,
        "analysis_eligible_comparable_family_increment": 0,
        "model_ready_family_increment": 0,
        "training_authorized": False,
        "holdout_scoring_authorized": False,
        "engineering_verification": {"pytest_passed_count": passed_count, "synthetic_only": True, "real_ISU_bytes_read": False, "tests_are_scientific_evidence": False},
    }
    lock_bytes = jb(lock)
    receipt = {
        "schema_version": "lifetwin.isu_a35r1_a2r1.source_lock_receipt.v0.1",
        "status": "source_specific_lock_ready_for_apply",
        "content_time_basis": verification_time,
        "source_family_id": SOURCE_FAMILY_ID,
        "run_id": RUN_ID,
        "source_implementation_lock_path": str(LOCK_REL).replace("\\", "/"),
        "source_implementation_lock_sha256": hashlib.sha256(lock_bytes).hexdigest(),
        "implementation_bundle_sha256": bundle_sha,
        "parent_effective_protocol_chain_sha256": effective["effective_protocol_chain_sha256"],
        "raw_ISU_bytes_read": False,
        "A1_failure_preserved": True,
        "superseded_A2_candidate_preserved": True,
        "training_authorized": False,
        "holdout_scoring_authorized": False,
    }
    receipt_bytes = jb(receipt)
    return Plan(lock_bytes, receipt_bytes, hashlib.sha256(lock_bytes + receipt_bytes).hexdigest())


def apply_plan(root: Path, plan: Plan, *, reviewed_digest: str) -> None:
    if reviewed_digest != plan.reviewed_digest:
        raise RuntimeError("reviewed digest mismatch")
    lock = root / LOCK_REL
    receipt = root / RECEIPT_REL
    if os.path.lexists(lock) or os.path.lexists(receipt):
        raise RuntimeError("ISU A2R1 lock already exists")
    lock.parent.mkdir(parents=True, exist_ok=True)
    with lock.open("xb") as stream:
        stream.write(plan.lock_bytes); stream.flush(); os.fsync(stream.fileno())
    with receipt.open("xb") as stream:
        stream.write(plan.receipt_bytes); stream.flush(); os.fsync(stream.fileno())
