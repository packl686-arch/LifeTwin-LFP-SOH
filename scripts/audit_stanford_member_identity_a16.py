from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path

from lifetwin.data.stanford_member_identity_a16 import (
    audit_stanford_member_identity_a16,
)
from lifetwin.experiments.q1_protocol_v2_a16 import validate_protocol_a16


RUN_ID = "STANFORD_181_MEMBER_IDENTITY_V2_1_A16_A1"
PRIMARY_PATH = Path(
    "D:/LFPData/_lifetwin_custody/"
    "STANFORD_181_PROCESSED_ACQUISITION_V2_1_A14_A1/Stanford_2.zip"
)
REFERENCE_PATH = Path("D:/LFPData/BatteryLife_v11_Stanford_processed/Stanford.zip")
EXPECTED_PRIMARY_SIZE = 6_534_047_028
EXPECTED_PRIMARY_SHA256 = (
    "0b79cbec6b28adebb0511df60f28cc8e9bf88eb13101cd660a744112de1e2548"
)
EXPECTED_REFERENCE_SIZE = 1_353_123_197
EXPECTED_REFERENCE_SHA256 = (
    "6e367548ea413cdc837d93b92b9d264e060ce39ba994f4aa8a0b422f810c24b5"
)
LOCK_PATH = Path(
    "research/early_cycle_shift/q1_protocol_v2/"
    "STANFORD_181_MEMBER_IDENTITY_IMPLEMENTATION_LOCK_A16_20260824.json"
)


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(8 * 1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def _write_json(path: Path, value: object) -> None:
    path.write_text(json.dumps(value, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def _validate_implementation_lock(root: Path, protocol_hash: str) -> dict[str, str]:
    path = root / LOCK_PATH
    lock = json.loads(path.read_text(encoding="utf-8"))
    if lock.get("protocol_effective_sha256") != protocol_hash:
        raise ValueError("A16 implementation-lock protocol hash drifted")
    if lock.get("run_id") != RUN_ID:
        raise ValueError("A16 implementation-lock run ID drifted")
    for relative_path, expected_hash in lock.get("implementation_sha256", {}).items():
        if _sha256(root / relative_path) != expected_hash:
            raise ValueError(f"A16 implementation drifted: {relative_path}")
    return {"path": LOCK_PATH.as_posix(), "sha256": _sha256(path)}


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--workspace-root", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    root = args.workspace_root.resolve()
    output = args.output.resolve()
    if output.exists():
        raise FileExistsError("Stanford A16 output already exists")
    temporary = output.with_name(f"{output.name}.inprogress-{os.getpid()}")
    temporary.mkdir(parents=True)
    protocol = validate_protocol_a16(root)
    implementation = _validate_implementation_lock(
        root, protocol["effective_protocol_chain_sha256"]
    )
    try:
        primary_identity = {
            "size_bytes": PRIMARY_PATH.stat().st_size,
            "sha256": _sha256(PRIMARY_PATH),
        }
        reference_identity = {
            "size_bytes": REFERENCE_PATH.stat().st_size,
            "sha256": _sha256(REFERENCE_PATH),
        }
        if primary_identity != {
            "size_bytes": EXPECTED_PRIMARY_SIZE,
            "sha256": EXPECTED_PRIMARY_SHA256,
        }:
            raise ValueError("Stanford A16 primary archive identity drifted")
        if reference_identity != {
            "size_bytes": EXPECTED_REFERENCE_SIZE,
            "sha256": EXPECTED_REFERENCE_SHA256,
        }:
            raise ValueError("Stanford A16 reference archive identity drifted")
        audit = audit_stanford_member_identity_a16(PRIMARY_PATH, REFERENCE_PATH)
        result = {
            "run_id": RUN_ID,
            "execution_status": "completed",
            "primary_archive_identity": primary_identity,
            "reference_archive_identity": reference_identity,
            "member_identity_audit": audit,
            "implementation_lock": implementation,
            "individual_member_names_or_identity_tokens_exported": False,
            "member_payloads_or_pickle_opcodes_read": False,
            "numeric_or_outcome_values_seen": False,
            "development_family_count_increment": 0,
            "training_authorized": False,
        }
        result_path = temporary / "stanford_member_identity_audit.json"
        _write_json(result_path, result)
        manifest_path = temporary / "manifest.json"
        _write_json(
            manifest_path,
            {
                "run_id": RUN_ID,
                "protocol_effective_sha256": protocol[
                    "effective_protocol_chain_sha256"
                ],
                "implementation_lock_sha256": implementation["sha256"],
                "result_sha256": _sha256(result_path),
                "individual_member_names_or_identity_tokens_exported": False,
                "member_payloads_or_pickle_opcodes_read": False,
                "numeric_values_seen": False,
                "completion_marker_written_last": True,
            },
        )
        _write_json(
            temporary / "COMPLETE.json",
            {
                "run_id": RUN_ID,
                "computation_status": "completed",
                "result_sha256": _sha256(result_path),
                "manifest_sha256": _sha256(manifest_path),
                "completion_marker_written_last": True,
            },
        )
    except Exception as exc:
        _write_json(
            temporary / "FAILED.json",
            {
                "run_id": RUN_ID,
                "computation_status": "failed",
                "exception_type": type(exc).__name__,
                "exception_message": str(exc),
                "individual_member_names_or_identity_tokens_exported": False,
                "member_payloads_or_pickle_opcodes_read": False,
                "numeric_values_seen": False,
                "development_family_count_increment": 0,
                "training_authorized": False,
            },
        )
        temporary.replace(output)
        raise
    temporary.replace(output)
    print(json.dumps(result, sort_keys=True), flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
