from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path

from lifetwin.experiments.farasis_a37_source_lock import SOURCE_ARCHIVE, sha


ROOT = Path("research/early_cycle_shift")
PROTO = ROOT / "q1_protocol_v2"
OUT = ROOT / "q1_v2_outputs"
PROTOCOL = PROTO / "PROTOCOL_V2_1_AMENDMENT_A39_FARASIS_COORDINATE_AUDIT_20260826.json"
OVERLAY = PROTO / "PROTOCOL_V2_1_A39_FARASIS_COORDINATE_AUDIT_EFFECTIVE_MANIFEST_20260826.json"
RECEIPT = PROTO / "PROTOCOL_V2_1_A39_FARASIS_COORDINATE_AUDIT_EFFECTIVE_RECEIPT_20260826.json"
A38_COMPLETE = OUT / "farasis38a1/COMPLETE.json"
LOCK = PROTO / "FARASIS_A39_COORDINATE_AUDIT_IMPLEMENTATION_LOCK_20260826.json"
LOCK_RECEIPT = PROTO / "FARASIS_A39_COORDINATE_AUDIT_IMPLEMENTATION_LOCK_RECEIPT_20260826.json"
RUN_ID = "FARASIS_A39_COORDINATE_AUDIT_V2_1_A1"
RUN_BASENAME = "farasis39a1"


def _dump(value: object) -> bytes:
    return (json.dumps(value, ensure_ascii=False, indent=2, sort_keys=True) + "\n").encode("utf-8")


def build_lock(root: Path, *, passed_count: int, verification_time: str) -> tuple[bytes, bytes, str]:
    for path in (root / PROTOCOL, root / OVERLAY, root / RECEIPT, root / A38_COMPLETE):
        if not path.is_file():
            raise RuntimeError(f"A39 bound evidence missing: {path}")
    overlay = json.loads((root / OVERLAY).read_text(encoding="utf-8"))
    receipt = json.loads((root / RECEIPT).read_text(encoding="utf-8"))
    if receipt.get("manifest_sha256") != sha(root / OVERLAY) or overlay.get("status") != "effective_source_specific_coordinate_audit_no_endpoint_no_support_increment":
        raise RuntimeError("A39 overlay/receipt invalid")
    files = [
        "src/lifetwin/experiments/q1_protocol_v2_a39_candidate.py",
        "src/lifetwin/experiments/farasis_a39_coordinate_lock.py",
        "src/lifetwin/experiments/farasis_a39_coordinate_runner.py",
        "scripts/freeze_farasis_a39_coordinate_implementation.py",
        "scripts/run_farasis_a39_coordinate_audit.py",
        "tests/test_q1_protocol_v2_a39_candidate.py",
        "tests/test_farasis_a39_coordinate_runner.py",
    ]
    bundle = [{"path": item, "sha256": sha(root / item), "size_bytes": (root / item).stat().st_size} for item in files]
    bundle_sha = hashlib.sha256(_dump(bundle)).hexdigest()
    lock = {
        "schema_version": "lifetwin.farasis_a39.coordinate_audit_lock.v0.1",
        "status": "locked_for_single_aggregate_coordinate_audit",
        "classification": "post_A38_semantics_pilot_coordinate_diagnostic_not_science_evidence",
        "run_id": RUN_ID,
        "run_basename": RUN_BASENAME,
        "source_family_id": "FARASIS_COMMERCIAL_NMC",
        "protocol_path": str(PROTOCOL).replace("\\", "/"),
        "protocol_sha256": sha(root / PROTOCOL),
        "overlay_manifest_sha256": sha(root / OVERLAY),
        "A38_complete_sha256": sha(root / A38_COMPLETE),
        "source_archive_path": str(SOURCE_ARCHIVE).replace("\\", "/"),
        "source_archive_sha256": "12f5dbbc4c00196c23c3b5d1a3df58c9681b1918e1b04253d24f5c6c8811b2e0",
        "implementation_files": bundle,
        "implementation_bundle_sha256": bundle_sha,
        "representative_count": 8,
        "individual_rows_persisted": False,
        "endpoint_qualification_allowed": False,
        "support_or_model_count_increment": 0,
        "training_authorized": False,
        "engineering_verification": {
            "targeted_tests_passed": passed_count,
            "verification_time": verification_time,
            "tests_are_scientific_evidence": False,
        },
    }
    lock_bytes = _dump(lock)
    receipt_bytes = _dump({
        "schema_version": "lifetwin.farasis_a39.coordinate_audit_lock_receipt.v0.1",
        "status": "coordinate_audit_lock_ready",
        "run_id": RUN_ID,
        "source_implementation_lock_sha256": hashlib.sha256(lock_bytes).hexdigest(),
        "implementation_bundle_sha256": bundle_sha,
        "row_values_read_before_run": False,
        "support_or_model_count_increment": 0,
    })
    return lock_bytes, receipt_bytes, hashlib.sha256(lock_bytes + receipt_bytes).hexdigest()


def apply_lock(root: Path, lock_bytes: bytes, receipt_bytes: bytes) -> None:
    for path, payload in ((root / LOCK, lock_bytes), (root / LOCK_RECEIPT, receipt_bytes)):
        if os.path.lexists(path):
            raise RuntimeError(f"immutable A39 lock already exists: {path}")
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("xb") as stream:
            stream.write(payload)
            stream.flush()
            os.fsync(stream.fileno())
