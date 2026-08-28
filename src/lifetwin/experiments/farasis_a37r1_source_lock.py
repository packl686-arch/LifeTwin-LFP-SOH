"""A37R1 forward lock after the preserved A37/A1 nested-path execution failure."""

from __future__ import annotations

import hashlib
import os
from pathlib import Path

from lifetwin.experiments.farasis_a37_source_lock import SOURCE_ARCHIVE, _read_json, dump, sha


ROOT = Path("research/early_cycle_shift")
PROTO = ROOT / "q1_protocol_v2"
OUT = ROOT / "q1_v2_outputs"
R1_PROTOCOL = PROTO / "PROTOCOL_V2_1_AMENDMENT_A37R1_FARASIS_PATH_CONTRACT_20260826.json"
PARENT_PROTOCOL = PROTO / "PROTOCOL_V2_1_AMENDMENT_A37_FARASIS_INTERVAL_QUALIFICATION_CANDIDATE_20260826.json"
OVERLAY = PROTO / "PROTOCOL_V2_1_A37R1_FARASIS_SOURCE_OVERLAY_EFFECTIVE_MANIFEST_20260826.json"
RECEIPT = PROTO / "PROTOCOL_V2_1_A37R1_FARASIS_SOURCE_OVERLAY_EFFECTIVE_RECEIPT_20260826.json"
LOCK = PROTO / "FARASIS_A37R1_STRUCTURE_AUDIT_IMPLEMENTATION_LOCK_20260826.json"
LOCK_RECEIPT = PROTO / "FARASIS_A37R1_STRUCTURE_AUDIT_IMPLEMENTATION_LOCK_RECEIPT_20260826.json"
RUN_ID = "FARASIS_A37R1_STRUCTURE_AUDIT_V2_1_A1"
RUN_BASENAME = "farasis37r1a1"
FAILURE = OUT / "farasis37a1/FAILED.json"


class FarasisA37R1LockError(ValueError):
    pass


def build_r1_protocol(root: Path) -> bytes:
    payload = _read_json(root / R1_PROTOCOL)
    parent_sha = sha(root / PARENT_PROTOCOL)
    if payload.get("parent_candidate_sha256") not in {"TO_BE_BOUND_BY_VALIDATOR", parent_sha}:
        raise FarasisA37R1LockError("A37R1 parent placeholder drifted")
    payload["parent_candidate_sha256"] = parent_sha
    payload["failure_evidence"]["failure_sha256"] = sha(root / FAILURE)
    return dump(payload)


def build_lock(root: Path, *, passed_count: int, verification_time: str) -> tuple[bytes, bytes, str]:
    if not FAILURE.is_file():
        raise FarasisA37R1LockError("A37/A1 immutable failure is required")
    r1_bytes = build_r1_protocol(root)
    overlay = _read_json(root / OVERLAY)
    receipt = _read_json(root / RECEIPT)
    if overlay.get("status") != "effective_source_specific_development_overlay_no_training_no_model_ready_increment" or receipt.get("manifest_sha256") != sha(root / OVERLAY):
        raise FarasisA37R1LockError("A37R1 overlay/receipt is not effective")
    files = [
        "src/lifetwin/experiments/farasis_a37r1_source_lock.py",
        "src/lifetwin/experiments/farasis_a37r1_structure_runner.py",
        "scripts/freeze_farasis_a37r1_structure_implementation.py",
        "scripts/audit_farasis_a37r1_structure.py",
        "tests/test_farasis_a37r1_structure_runner.py",
    ]
    bundle = [{"path": item, "sha256": sha(root / item), "size_bytes": (root / item).stat().st_size} for item in files]
    bundle_sha = hashlib.sha256(dump(bundle)).hexdigest()
    lock = {
        "schema_version": "lifetwin.farasis_a37r1.structure_audit_lock.v0.1",
        "status": "locked_for_single_forward_structure_audit",
        "classification": "post_result_mechanical_path_correction_not_scientific_support",
        "run_id": RUN_ID,
        "run_basename": RUN_BASENAME,
        "source_family_id": "FARASIS_COMMERCIAL_NMC",
        "parent_A37_failure_path": str(FAILURE).replace("\\", "/"),
        "parent_A37_failure_sha256": sha(root / FAILURE),
        "protocol_path": str(R1_PROTOCOL).replace("\\", "/"),
        "protocol_sha256": hashlib.sha256(r1_bytes).hexdigest(),
        "overlay_manifest_path": str(OVERLAY).replace("\\", "/"),
        "overlay_manifest_sha256": sha(root / OVERLAY),
        "source_archive_path": str(SOURCE_ARCHIVE).replace("\\", "/"),
        "source_archive_sha256": "12f5dbbc4c00196c23c3b5d1a3df58c9681b1918e1b04253d24f5c6c8811b2e0",
        "implementation_files": bundle,
        "implementation_bundle_sha256": bundle_sha,
        "row_values_allowed": False,
        "endpoint_qualification_allowed": False,
        "support_or_model_count_increment": 0,
        "engineering_verification": {"targeted_tests_passed": passed_count, "verification_time": verification_time, "tests_are_scientific_evidence": False},
    }
    lock_bytes = dump(lock)
    receipt_bytes = dump({
        "schema_version": "lifetwin.farasis_a37r1.structure_audit_lock_receipt.v0.1",
        "status": "source_specific_forward_lock_ready",
        "run_id": RUN_ID,
        "source_implementation_lock_sha256": hashlib.sha256(lock_bytes).hexdigest(),
        "implementation_bundle_sha256": bundle_sha,
        "parent_A37_failure_preserved": True,
        "row_values_read_before_r1": False,
        "support_or_model_count_increment": 0,
    })
    return lock_bytes, receipt_bytes, hashlib.sha256(lock_bytes + receipt_bytes).hexdigest()


def apply_lock(root: Path, lock_bytes: bytes, receipt_bytes: bytes) -> None:
    for path, payload in ((root / LOCK, lock_bytes), (root / LOCK_RECEIPT, receipt_bytes)):
        if os.path.lexists(path):
            raise FarasisA37R1LockError(f"immutable lock already exists: {path}")
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("xb") as stream:
            stream.write(payload)
            stream.flush()
            os.fsync(stream.fileno())
