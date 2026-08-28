from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path

from lifetwin.data.farasis_rpt_coordinate_a56r5 import audit_coordinate_sequences
from lifetwin.experiments.run_reservation import finalize_run, reserve_run


RUN_ID = "FARASIS_A56R5_RPT_COORDINATE_SEQUENCE_AUDIT_A1_20260827"
RUN_BASENAME = "farasis_a56r5_rpt_coordinate_sequence_audit_a1"
LOCK = Path("research/early_cycle_shift/q1_protocol_v2/FARASIS_A56R5_RPT_COORDINATE_AUDIT_IMPLEMENTATION_LOCK_20260827.json")


def _sha(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(8 * 1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def _bytes(value: object) -> bytes:
    return (json.dumps(value, indent=2, sort_keys=True) + "\n").encode("utf-8")


def _write(path: Path, value: object) -> None:
    with path.open("xb") as stream:
        stream.write(_bytes(value))
        stream.flush()
        os.fsync(stream.fileno())


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--workspace-root", type=Path, required=True)
    parser.add_argument("--output-root", type=Path, required=True)
    parser.add_argument("--stdout-path", type=Path, required=True)
    parser.add_argument("--stderr-path", type=Path, required=True)
    args = parser.parse_args()
    root = args.workspace_root.resolve()
    lock = json.loads((root / LOCK).read_text(encoding="utf-8"))
    if lock.get("run_id") != RUN_ID or lock.get("status") != "locked_pre_coordinate_access":
        raise RuntimeError("A56R5 lock identity/status drifted")
    for entry in lock["bound_files"]:
        candidate = Path(entry["path"])
        path = candidate if candidate.is_absolute() else root / candidate
        if path.stat().st_size != entry["size_bytes"] or _sha(path) != entry["sha256"]:
            raise RuntimeError(f"A56R5 binding drifted: {entry['key']}")
    reservation = reserve_run(args.output_root.resolve(), basename=RUN_BASENAME, run_id=RUN_ID, implementation_sha256=lock["implementation_bundle_sha256"], protocol_sha256=lock["protocol_sha256"], stdout_path=args.stdout_path, stderr_path=args.stderr_path, cwd=root)
    try:
        archive = next(row for row in lock["bound_files"] if row["key"] == "archive")
        aggregate = audit_coordinate_sequences(archive["path"])
        _write(reservation.inprogress_directory / "coordinate_sequence_audit.json", aggregate)
        terminal = finalize_run(reservation, status="COMPLETE", details={"computation_status": "completed_coordinate_strings_only", "numeric_capacity_values_read": False, "scientific_evidence_increment": 0})
        print(terminal)
        return 0
    except Exception as error:
        if not reservation.final_directory.exists():
            _write(reservation.inprogress_directory / "failure_report.json", {"run_id": RUN_ID, "computation_status": "failed_closed", "exception_type": type(error).__name__, "exception_message_sha256": hashlib.sha256(str(error).encode()).hexdigest(), "scientific_evidence_increment": 0})
            finalize_run(reservation, status="FAILED", details={"computation_status": "failed_closed", "scientific_evidence_increment": 0})
        raise


if __name__ == "__main__":
    raise SystemExit(main())
