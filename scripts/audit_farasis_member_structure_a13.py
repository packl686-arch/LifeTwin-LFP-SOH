from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path

from lifetwin.data.zip_member_structure_a13 import audit_zip_member_structure_a13
from lifetwin.experiments.q1_protocol_v2_a13 import validate_protocol_a13


RUN_ID = "FARASIS_RAW_MEMBER_STRUCTURE_V2_1_A13_A1"
EXPECTED_SIZE = 8_988_222_015
EXPECTED_MD5 = "f52a422126fd80c6722eb6e05508f4e1"
EXPECTED_SHA256 = "12f5dbbc4c00196c23c3b5d1a3df58c9681b1918e1b04253d24f5c6c8811b2e0"
LOCK_PATH = Path(
    "research/early_cycle_shift/q1_protocol_v2/"
    "FARASIS_MEMBER_STRUCTURE_IMPLEMENTATION_LOCK_A13_20260824.json"
)


def _hashes(path: Path) -> dict[str, object]:
    md5 = hashlib.md5(usedforsecurity=False)
    sha256 = hashlib.sha256()
    size = 0
    leading = bytearray()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(8 * 1024 * 1024), b""):
            size += len(block)
            md5.update(block)
            sha256.update(block)
            if len(leading) < 4:
                leading.extend(block[: 4 - len(leading)])
    return {
        "size_bytes": size,
        "md5": md5.hexdigest(),
        "sha256": sha256.hexdigest(),
        "leading_magic_hex": bytes(leading).hex(),
    }


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _write_json(path: Path, value: object) -> None:
    path.write_text(json.dumps(value, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def _validate_implementation_lock(root: Path, protocol_hash: str) -> dict[str, str]:
    path = root / LOCK_PATH
    lock = json.loads(path.read_text(encoding="utf-8"))
    if lock.get("protocol_effective_sha256") != protocol_hash:
        raise ValueError("A13 implementation-lock protocol hash drifted")
    if lock.get("run_id") != RUN_ID:
        raise ValueError("A13 implementation-lock run ID drifted")
    for relative_path, expected_hash in lock.get("implementation_sha256", {}).items():
        if _sha256(root / relative_path) != expected_hash:
            raise ValueError(f"A13 implementation drifted: {relative_path}")
    return {"path": LOCK_PATH.as_posix(), "sha256": _sha256(path)}


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--workspace-root", type=Path, required=True)
    parser.add_argument("--archive", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    root = args.workspace_root.resolve()
    archive = args.archive.resolve()
    output = args.output.resolve()
    if output.exists():
        raise FileExistsError("Farasis A13 output already exists")
    temporary = output.with_name(f"{output.name}.inprogress-{os.getpid()}")
    temporary.mkdir(parents=True)
    protocol = validate_protocol_a13(root)
    implementation = _validate_implementation_lock(
        root, protocol["effective_protocol_chain_sha256"]
    )
    try:
        identity = _hashes(archive)
        if identity != {
            "size_bytes": EXPECTED_SIZE,
            "md5": EXPECTED_MD5,
            "sha256": EXPECTED_SHA256,
            "leading_magic_hex": "504b0304",
        }:
            raise ValueError("Farasis A13 archive identity drifted")
        structure = audit_zip_member_structure_a13(archive)
        result = {
            "run_id": RUN_ID,
            "execution_status": "completed",
            "byte_identity_reverified": True,
            "archive_identity": identity,
            "structure": structure,
            "implementation_lock": implementation,
            "interpretation": (
                "aggregate member metadata and compressed bounds audited; member "
                "payloads CRC schemas rows and scientific support remain unevaluated"
            ),
            "Farasis_development_family_count_increment": 0,
            "training_authorized": False,
        }
        result_path = temporary / "farasis_member_structure_audit.json"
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
                "individual_member_names_exported": False,
                "member_payloads_read": False,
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
                "individual_member_names_exported": False,
                "member_payloads_read": False,
                "Farasis_development_family_count_increment": 0,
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
