"""Farasis A37 source-specific implementation lock and immutable evidence boundary."""

from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
from typing import Any, Mapping


ROOT = Path("research/early_cycle_shift")
PROTO = ROOT / "q1_protocol_v2"
OUT = ROOT / "q1_v2_outputs"
CANDIDATE = PROTO / "PROTOCOL_V2_1_AMENDMENT_A37_FARASIS_INTERVAL_QUALIFICATION_CANDIDATE_20260826.json"
OVERLAY = PROTO / "PROTOCOL_V2_1_A37_FARASIS_SOURCE_OVERLAY_EFFECTIVE_MANIFEST_20260826.json"
RECEIPT = PROTO / "PROTOCOL_V2_1_A37_FARASIS_SOURCE_OVERLAY_EFFECTIVE_RECEIPT_20260826.json"
LOCK = PROTO / "FARASIS_A37_STRUCTURE_AUDIT_IMPLEMENTATION_LOCK_20260826.json"
LOCK_RECEIPT = PROTO / "FARASIS_A37_STRUCTURE_AUDIT_IMPLEMENTATION_LOCK_RECEIPT_20260826.json"
RUN_ID = "FARASIS_A37_STRUCTURE_AUDIT_V2_1_A1"
RUN_BASENAME = "farasis37a1"
SOURCE_ARCHIVE = Path(r"D:/LFPData/_lifetwin_custody/FARASIS_RAW_ACQUISITION_V2_1_A12_A1/raw_data.zip")


class FarasisA37LockError(ValueError):
    pass


def sha(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def dump(value: object) -> bytes:
    return (json.dumps(value, ensure_ascii=False, indent=2, sort_keys=True) + "\n").encode("utf-8")


def _read_json(path: Path) -> Mapping[str, Any]:
    value = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(value, Mapping):
        raise FarasisA37LockError(f"JSON object required: {path}")
    return value


def build_lock(root: Path, *, passed_count: int, verification_time: str) -> tuple[bytes, bytes, str]:
    candidate = _read_json(root / CANDIDATE)
    overlay = _read_json(root / OVERLAY)
    receipt = _read_json(root / RECEIPT)
    if candidate.get("status") != "candidate_only_not_effective_no_numeric_access":
        raise FarasisA37LockError("candidate status drifted")
    if overlay.get("status") != "effective_source_specific_development_overlay_no_training_no_model_ready_increment":
        raise FarasisA37LockError("source overlay is not effective")
    if receipt.get("manifest_sha256") != sha(root / OVERLAY):
        raise FarasisA37LockError("overlay receipt does not bind manifest")
    if not SOURCE_ARCHIVE.is_file():
        raise FarasisA37LockError("Farasis raw archive is missing")
    files = [
        "src/lifetwin/experiments/farasis_a37_source_lock.py",
        "src/lifetwin/experiments/farasis_a37_structure_runner.py",
        "scripts/freeze_farasis_a37_structure_implementation.py",
        "scripts/audit_farasis_a37_structure.py",
        "tests/test_farasis_a37_structure_runner.py",
    ]
    bundle = [{"path": name, "sha256": sha(root / name), "size_bytes": (root / name).stat().st_size} for name in files]
    bundle_sha = hashlib.sha256(dump(bundle)).hexdigest()
    lock = {
        "schema_version": "lifetwin.farasis_a37.structure_audit_lock.v0.1",
        "status": "locked_for_single_source_specific_structure_audit",
        "classification": "engineering_and_schema_evidence_only_not_support_or_model_evidence",
        "run_id": RUN_ID,
        "run_basename": RUN_BASENAME,
        "source_family_id": "FARASIS_COMMERCIAL_NMC",
        "overlay_manifest_path": str(OVERLAY).replace("\\", "/"),
        "overlay_manifest_sha256": sha(root / OVERLAY),
        "candidate_protocol_sha256": sha(root / CANDIDATE),
        "source_archive_path": str(SOURCE_ARCHIVE).replace("\\", "/"),
        "source_archive_sha256": "12f5dbbc4c00196c23c3b5d1a3df58c9681b1918e1b04253d24f5c6c8811b2e0",
        "numeric_access_scope": {
            "archive_member_names_allowed": True,
            "parquet_footer_schema_reads_allowed": True,
            "row_values_and_endpoint_qualification": False,
            "number_relationship_xlsx_allowed": False,
            "imported_cycle_life_or_efc_labels_allowed": False,
            "training_authorized": False,
            "model_ready_increment": 0,
        },
        "implementation_files": bundle,
        "implementation_bundle_sha256": bundle_sha,
        "engineering_verification": {"targeted_tests_passed": passed_count, "synthetic_or_metadata_scope": True, "tests_are_scientific_evidence": False},
    }
    lock_bytes = dump(lock)
    receipt_bytes = dump({
        "schema_version": "lifetwin.farasis_a37.structure_audit_lock_receipt.v0.1",
        "status": "source_specific_lock_ready",
        "run_id": RUN_ID,
        "source_implementation_lock_sha256": hashlib.sha256(lock_bytes).hexdigest(),
        "implementation_bundle_sha256": bundle_sha,
        "candidate_protocol_sha256": lock["candidate_protocol_sha256"],
        "overlay_manifest_sha256": lock["overlay_manifest_sha256"],
        "raw_numeric_rows_seen_before_run": False,
        "training_authorized": False,
    })
    return lock_bytes, receipt_bytes, hashlib.sha256(lock_bytes + receipt_bytes).hexdigest()


def apply_lock(root: Path, lock_bytes: bytes, receipt_bytes: bytes) -> None:
    for path, payload in ((root / LOCK, lock_bytes), (root / LOCK_RECEIPT, receipt_bytes)):
        if os.path.lexists(path):
            raise FarasisA37LockError(f"immutable lock already exists: {path}")
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("xb") as stream:
            stream.write(payload)
            stream.flush()
            os.fsync(stream.fileno())
