from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path


RUN_ID = "FARASIS_A56R6_GROUPED_RPT_QUALIFICATION_A1_20260827"
LOCK = Path(
    "research/early_cycle_shift/q1_protocol_v2/"
    "FARASIS_A56R6_GROUPED_RPT_QUALIFICATION_IMPLEMENTATION_LOCK_20260827.json"
)
FILES = {
    "protocol": (
        "research/early_cycle_shift/q1_protocol_v2/"
        "PROTOCOL_V2_1_AMENDMENT_A56R6_FARASIS_GROUPED_RPT_QUALIFICATION_20260827.json"
    ),
    "A56_dependency": "src/lifetwin/data/farasis_rpt_observation_a56.py",
    "data_module": "src/lifetwin/data/farasis_grouped_rpt_a56r6.py",
    "run_reservation": "src/lifetwin/experiments/run_reservation.py",
    "runner": "scripts/audit_farasis_grouped_rpt_a56r6.py",
    "freezer": "scripts/freeze_farasis_a56r6_grouped_rpt_implementation.py",
    "test": "tests/test_farasis_grouped_rpt_a56r6.py",
    "environment": "uv.lock",
    "A56_failed": (
        "research/early_cycle_shift/q1_v2_outputs/"
        "farasis_a56_rpt_observation_qualification_a1/FAILED.json"
    ),
    "A56R1_header_audit": (
        "research/early_cycle_shift/q1_v2_outputs/"
        "farasis_a56r1_rpt_header_inventory_a1/header_inventory_aggregate.json"
    ),
    "A56R2_failed": (
        "research/early_cycle_shift/q1_v2_outputs/"
        "farasis_a56r2_wide_rpt_observation_qualification_a1/FAILED.json"
    ),
    "A56R3_layout_audit": (
        "research/early_cycle_shift/q1_v2_outputs/"
        "farasis_a56r3_rpt_layout_inventory_a1/layout_inventory_aggregate.json"
    ),
    "A56R4_failed": (
        "research/early_cycle_shift/q1_v2_outputs/"
        "farasis_a56r4_long_rpt_observation_qualification_a1/FAILED.json"
    ),
    "A56R5_coordinate_audit": (
        "research/early_cycle_shift/q1_v2_outputs/"
        "farasis_a56r5_rpt_coordinate_sequence_audit_a1/coordinate_sequence_audit.json"
    ),
    "official_readme": (
        "D:/LFPData/Farasis_Discovery_Learning_Zenodo_17654407_v1/readme.txt"
    ),
    "official_supplement": (
        "D:/LFPData/Farasis_Discovery_Learning_Zenodo_17654407_v1/"
        "Nature_2026_supplementary.pdf"
    ),
    "archive": (
        "D:/LFPData/Farasis_Discovery_Learning_Zenodo_17654407_v1/rpt_data.zip"
    ),
}


def _sha(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(8 * 1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def _bytes(value: object) -> bytes:
    return (json.dumps(value, indent=2, sort_keys=True) + "\n").encode("utf-8")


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
        candidate = Path(recorded)
        path = candidate if candidate.is_absolute() else root / candidate
        entries.append(
            {
                "key": key,
                "path": recorded,
                "size_bytes": path.stat().st_size,
                "sha256": _sha(path),
            }
        )
    implementation = [row for row in entries if row["key"] != "archive"]
    lock = {
        "schema_version": "lifetwin.farasis.a56r6.grouped_rpt.lock.v1",
        "status": "locked_pre_grouped_RPT_numeric_access",
        "run_id": RUN_ID,
        "run_basename": "farasis_a56r6_grouped_rpt_qualification_a1",
        "protocol_sha256": next(
            row["sha256"] for row in entries if row["key"] == "protocol"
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
            raise FileExistsError(destination)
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
