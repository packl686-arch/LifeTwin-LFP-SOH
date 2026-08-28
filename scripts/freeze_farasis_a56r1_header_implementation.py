from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path


RUN_ID = "FARASIS_A56R1_RPT_HEADER_INVENTORY_A1_20260827"
LOCK = Path(
    "research/early_cycle_shift/q1_protocol_v2/"
    "FARASIS_A56R1_RPT_HEADER_INVENTORY_IMPLEMENTATION_LOCK_20260827.json"
)
FILES = {
    "protocol": "research/early_cycle_shift/q1_protocol_v2/PROTOCOL_V2_1_AMENDMENT_A56R1_FARASIS_RPT_HEADER_INVENTORY_20260827.json",
    "data_module": "src/lifetwin/data/farasis_rpt_header_a56r1.py",
    "runner": "scripts/audit_farasis_rpt_header_a56r1.py",
    "freezer": "scripts/freeze_farasis_a56r1_header_implementation.py",
    "test": "tests/test_farasis_rpt_header_a56r1.py",
    "environment": "uv.lock",
    "archive": "D:/LFPData/Farasis_Discovery_Learning_Zenodo_17654407_v1/rpt_data.zip",
}


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(8 * 1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def _bytes(value: object) -> bytes:
    return (
        json.dumps(value, indent=2, sort_keys=True, allow_nan=False) + "\n"
    ).encode("utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--workspace-root", type=Path, required=True)
    parser.add_argument("--verification-time", required=True)
    parser.add_argument("--passed-count", type=int, required=True)
    parser.add_argument("--apply", action="store_true")
    parser.add_argument("--reviewed-digest")
    args = parser.parse_args()
    root = args.workspace_root.resolve()
    entries = []
    for key, recorded in FILES.items():
        path = Path(recorded)
        actual = path if path.is_absolute() else root / path
        entries.append(
            {
                "key": key,
                "path": recorded,
                "size_bytes": actual.stat().st_size,
                "sha256": _sha256(actual),
            }
        )
    implementation = [entry for entry in entries if entry["key"] != "archive"]
    lock = {
        "schema_version": "lifetwin.farasis_a56r1.header_inventory.lock.v1",
        "status": "locked_pre_header_access",
        "run_id": RUN_ID,
        "run_basename": "farasis_a56r1_rpt_header_inventory_a1",
        "protocol_sha256": next(
            entry["sha256"] for entry in entries if entry["key"] == "protocol"
        ),
        "bound_files": entries,
        "implementation_bundle_sha256": hashlib.sha256(
            _bytes(implementation)
        ).hexdigest(),
        "engineering_verification": {
            "targeted_tests_passed": args.passed_count,
            "verification_time": args.verification_time,
            "tests_are_scientific_evidence": False,
        },
    }
    payload = _bytes(lock)
    digest = hashlib.sha256(payload).hexdigest()
    print(f"reviewed_digest={digest}")
    if args.apply:
        if args.reviewed_digest != digest:
            parser.error("--reviewed-digest must match reviewed_digest")
        destination = root / LOCK
        if os.path.lexists(destination):
            raise FileExistsError(f"immutable A56R1 lock exists: {destination}")
        with destination.open("xb") as stream:
            stream.write(payload)
            stream.flush()
            os.fsync(stream.fileno())
        print("APPLIED")
    else:
        print("DRY_RUN_ONLY")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
