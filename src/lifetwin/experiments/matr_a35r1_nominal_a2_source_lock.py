"""Metadata-only MATR nominal-reference A2 source lock."""

from __future__ import annotations

from datetime import datetime
from dataclasses import dataclass
import hashlib
import json
import os
from pathlib import Path


ROOT = Path("research/early_cycle_shift")
OUT = ROOT / "q1_v2_outputs"
EFFECTIVE = ROOT / "q1_protocol_v2/PROTOCOL_V2_1_A35R1_EFFECTIVE_MANIFEST.json"
STATE_POINTER = OUT / "CURRENT_RESEARCH_STATE_POINTER.json"
SNAPSHOT = ROOT / "MATR_FASTCHARGE_SNAPSHOT_MANIFEST_V0.json"
ASSIGNMENT = ROOT / "MATR_CAMPAIGN_ASSIGNMENT_V0.csv"
ERRATUM = ROOT / "q1_protocol_v2/PROTOCOL_V2_1_A35R1_MATR_REFERENCE_ERRATUM_A2_20260826.json"
OLD_AGGREGATE = OUT / "matr35r1a1/aggregate_recertification.json"
RUN_ID = "MATR_P100_DELAYED_ENTRY_RECERTIFICATION_V2_1_A35R1_A2"
RUN_BASENAME = "matr35r1a2"
SOURCE_FAMILY_ID = "MATR_A123_FASTCHARGE"
LOCK_REL = Path("research/early_cycle_shift/q1_protocol_v2/MATR_P100_RECERTIFICATION_IMPLEMENTATION_LOCK_A35R1_A2_20260826.json")
RECEIPT_REL = Path("research/early_cycle_shift/q1_protocol_v2/MATR_P100_RECERTIFICATION_IMPLEMENTATION_LOCK_A35R1_A2_RECEIPT_20260826.json")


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
    state = json.loads((root / OUT / pointer["current_state_json"]).read_text(encoding="utf-8"))
    if state.get("state") != "A35R1_matr_a1_reference_inconsistent_matr_a2_pending" or state.get("next_fixed_run_id") != RUN_ID:
        raise RuntimeError("MATR A2 lock requires the immutable A1 reference inconsistency state")
    files = [
        "src/lifetwin/data/matr_p100_recertification_a35r1_candidate.py",
        "src/lifetwin/data/matr_p100_recertification_a35r1_nominal_a2_candidate.py",
        "src/lifetwin/experiments/matr_p100_recertification_a35r1_nominal_a2_candidate_run.py",
        "src/lifetwin/experiments/matr_a35r1_nominal_a2_source_lock.py",
        "scripts/freeze_matr_a35r1_nominal_a2_source_implementation.py",
        "scripts/recertify_matr_p100_a35r1_nominal_a2_candidate.py",
        "tests/test_matr_a35r1_source_lock.py",
    ]
    bundle = [{"path": item, "sha256": sha(root / item), "size_bytes": (root / item).stat().st_size} for item in files]
    bundle_sha = hashlib.sha256(jb(bundle)).hexdigest()
    lock = {"schema_version": "lifetwin.matr_a35r1_nominal_a2.source_lock.v0.1", "status": "locked_for_single_matr_nominal_reference_a2_execution", "classification": "engineering_traceability_only_not_scientific_evidence", "source_family_id": SOURCE_FAMILY_ID, "run_id": RUN_ID, "run_basename": RUN_BASENAME, "parent_effective_protocol_chain_sha256": effective["effective_protocol_chain_sha256"], "parent_effective_manifest_sha256": sha(root / EFFECTIVE), "current_state_sha256": sha(root / OUT / pointer["current_state_json"]), "reference_rule": "frozen_nominal_1p1_Ah", "reference_rule_erratum_path": str(ERRATUM).replace("\\", "/"), "reference_rule_erratum_sha256": sha(root / ERRATUM), "old_A1_aggregate_sha256": sha(root / OLD_AGGREGATE), "snapshot_sha256": sha(root / SNAPSHOT), "assignment_sha256": sha(root / ASSIGNMENT), "implementation_files": bundle, "implementation_bundle_sha256": bundle_sha, "declared_source_root": "D:/LFPData/FastCharge", "source_payload_access_before_run_reservation": False, "same_run_id_retry_resume_or_overwrite_allowed": False, "endpoint_rules_changed": False, "analysis_eligible_comparable_family_increment": 0, "model_ready_family_increment": 0, "training_authorized": False, "holdout_scoring_authorized": False, "engineering_verification": {"pytest_passed_count": passed_count, "synthetic_only": True, "real_MATR_bytes_read": False, "tests_are_scientific_evidence": False}}
    lock_bytes = jb(lock)
    receipt = {"schema_version": "lifetwin.matr_a35r1_nominal_a2.source_lock_receipt.v0.1", "status": "source_specific_lock_ready_for_apply", "content_time_basis": verification_time, "source_family_id": SOURCE_FAMILY_ID, "run_id": RUN_ID, "source_implementation_lock_path": str(LOCK_REL).replace("\\", "/"), "source_implementation_lock_sha256": hashlib.sha256(lock_bytes).hexdigest(), "implementation_bundle_sha256": bundle_sha, "parent_effective_protocol_chain_sha256": effective["effective_protocol_chain_sha256"], "reference_rule": "frozen_nominal_1p1_Ah", "A1_reference_inconsistency_preserved": True, "raw_MATR_bytes_read": False, "training_authorized": False, "holdout_scoring_authorized": False}
    receipt_bytes = jb(receipt)
    return Plan(lock_bytes, receipt_bytes, hashlib.sha256(lock_bytes + receipt_bytes).hexdigest())


def apply_plan(root: Path, plan: Plan, *, reviewed_digest: str) -> None:
    if reviewed_digest != plan.reviewed_digest:
        raise RuntimeError("reviewed digest mismatch")
    lock = root / LOCK_REL; receipt = root / RECEIPT_REL
    if os.path.lexists(lock) or os.path.lexists(receipt):
        raise RuntimeError("MATR A2 lock already exists")
    lock.parent.mkdir(parents=True, exist_ok=True)
    with lock.open("xb") as stream:
        stream.write(plan.lock_bytes); stream.flush(); os.fsync(stream.fileno())
    with receipt.open("xb") as stream:
        stream.write(plan.receipt_bytes); stream.flush(); os.fsync(stream.fileno())

