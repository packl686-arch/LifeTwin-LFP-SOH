from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path


PROTOCOL = Path(
    "research/early_cycle_shift/q1_protocol_v2/"
    "PROTOCOL_V2_1_AMENDMENT_A56_FARASIS_RPT_OBSERVATION_QUALIFICATION_20260827.json"
)
LOCK = Path(
    "research/early_cycle_shift/q1_protocol_v2/"
    "FARASIS_A56_RPT_OBSERVATION_QUALIFICATION_IMPLEMENTATION_LOCK_20260827.json"
)
LOCK_RECEIPT = Path(
    "research/early_cycle_shift/q1_protocol_v2/"
    "FARASIS_A56_RPT_OBSERVATION_QUALIFICATION_IMPLEMENTATION_LOCK_RECEIPT_20260827.json"
)
RUN_ID = "FARASIS_A56_RPT_OBSERVATION_QUALIFICATION_A1_20260827"
RUN_BASENAME = "farasis_a56_rpt_observation_qualification_a1"

IMPLEMENTATION_FILES = (
    "src/lifetwin/data/farasis_rpt_observation_a56.py",
    "src/lifetwin/experiments/farasis_a56_rpt_lock.py",
    "src/lifetwin/experiments/farasis_a56_rpt_runner.py",
    "scripts/freeze_farasis_a56_rpt_implementation.py",
    "scripts/audit_farasis_rpt_observation_a56.py",
    "tests/test_farasis_rpt_observation_a56.py",
    "tests/test_farasis_a56_rpt_runner.py",
    "uv.lock",
)


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(8 * 1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def canonical_json_bytes(payload: object) -> bytes:
    return (
        json.dumps(payload, ensure_ascii=False, indent=2, sort_keys=True, allow_nan=False)
        + "\n"
    ).encode("utf-8")


def build_lock(
    root: Path,
    *,
    passed_count: int,
    verification_time: str,
    test_command: str,
    ruff_command: str,
) -> tuple[bytes, bytes, str]:
    root = root.resolve()
    protocol_path = root / PROTOCOL
    protocol = json.loads(protocol_path.read_text(encoding="utf-8"))
    if (
        protocol.get("protocol_id")
        != "LIFETWIN_Q1_V2_1_A56_FARASIS_RPT_OBSERVATION_QUALIFICATION_20260827"
        or protocol.get("execution_decision")
        != "authorized_for_one_development_only_qualification_run"
    ):
        raise RuntimeError("A56 protocol identity or execution decision drifted")

    implementation = []
    for relative in IMPLEMENTATION_FILES:
        path = root / relative
        if not path.is_file():
            raise FileNotFoundError(f"A56 implementation file missing: {path}")
        implementation.append(
            {
                "path": Path(relative).as_posix(),
                "size_bytes": path.stat().st_size,
                "sha256": sha256_file(path),
            }
        )
    implementation_bundle_sha256 = hashlib.sha256(
        canonical_json_bytes(implementation)
    ).hexdigest()

    bound = protocol["bound_inputs"]
    external_inputs = []
    for key in ("rpt_archive", "readme", "compatibility_snapshot"):
        record = bound[key]
        path = Path(record["path"])
        if not path.is_absolute():
            path = root / path
        if not path.is_file():
            raise FileNotFoundError(f"A56 bound input missing: {path}")
        actual = {
            "key": key,
            "path": record["path"],
            "size_bytes": path.stat().st_size,
            "sha256": sha256_file(path),
        }
        if actual["sha256"] != record["sha256"]:
            raise RuntimeError(f"A56 bound input hash drifted: {key}")
        expected_size = record.get("size_bytes")
        if expected_size is not None and actual["size_bytes"] != expected_size:
            raise RuntimeError(f"A56 bound input size drifted: {key}")
        external_inputs.append(actual)

    lock = {
        "schema_version": "lifetwin.farasis_a56.rpt_qualification.lock.v1",
        "status": "locked_for_one_development_only_numeric_qualification_run",
        "run_id": RUN_ID,
        "run_basename": RUN_BASENAME,
        "protocol_path": PROTOCOL.as_posix(),
        "protocol_sha256": sha256_file(protocol_path),
        "implementation_files": implementation,
        "implementation_bundle_sha256": implementation_bundle_sha256,
        "external_inputs": external_inputs,
        "execution_boundary": {
            "development_only": True,
            "training_authorized": False,
            "Tongji_access_authorized": False,
            "current_scientific_increment_before_run": 0,
        },
        "engineering_verification": {
            "targeted_tests_passed": passed_count,
            "test_command": test_command,
            "ruff_command": ruff_command,
            "verification_time": verification_time,
            "tests_are_scientific_evidence": False,
        },
    }
    lock_bytes = canonical_json_bytes(lock)
    receipt = {
        "schema_version": "lifetwin.farasis_a56.rpt_qualification.lock_receipt.v1",
        "status": "implementation_locked_pre_numeric_execution",
        "run_id": RUN_ID,
        "run_basename": RUN_BASENAME,
        "implementation_lock_path": LOCK.as_posix(),
        "implementation_lock_sha256": hashlib.sha256(lock_bytes).hexdigest(),
        "numeric_xlsx_value_access_by_A56_before_lock": False,
        "scientific_evidence_increment": 0,
    }
    receipt_bytes = canonical_json_bytes(receipt)
    reviewed_digest = hashlib.sha256(lock_bytes + receipt_bytes).hexdigest()
    return lock_bytes, receipt_bytes, reviewed_digest


def apply_lock(root: Path, lock_bytes: bytes, receipt_bytes: bytes) -> None:
    root = root.resolve()
    for path, payload in (
        (root / LOCK, lock_bytes),
        (root / LOCK_RECEIPT, receipt_bytes),
    ):
        if os.path.lexists(path):
            raise FileExistsError(f"immutable A56 lock already exists: {path}")
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("xb") as stream:
            stream.write(payload)
            stream.flush()
            os.fsync(stream.fileno())


__all__ = [
    "IMPLEMENTATION_FILES",
    "LOCK",
    "LOCK_RECEIPT",
    "PROTOCOL",
    "RUN_BASENAME",
    "RUN_ID",
    "apply_lock",
    "build_lock",
    "canonical_json_bytes",
    "sha256_file",
]
