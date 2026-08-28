from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path

from lifetwin.data.farasis_rpt_header_a56r1 import inventory_header_tokens
from lifetwin.experiments.run_reservation import finalize_run, reserve_run


RUN_ID = "FARASIS_A56R1_RPT_HEADER_INVENTORY_A1_20260827"
RUN_BASENAME = "farasis_a56r1_rpt_header_inventory_a1"
PROTOCOL = Path(
    "research/early_cycle_shift/q1_protocol_v2/"
    "PROTOCOL_V2_1_AMENDMENT_A56R1_FARASIS_RPT_HEADER_INVENTORY_20260827.json"
)
LOCK = Path(
    "research/early_cycle_shift/q1_protocol_v2/"
    "FARASIS_A56R1_RPT_HEADER_INVENTORY_IMPLEMENTATION_LOCK_20260827.json"
)


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(8 * 1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def _json_bytes(value: object) -> bytes:
    return (
        json.dumps(value, indent=2, sort_keys=True, allow_nan=False) + "\n"
    ).encode("utf-8")


def _write(path: Path, payload: bytes) -> None:
    with path.open("xb") as stream:
        stream.write(payload)
        stream.flush()
        os.fsync(stream.fileno())


def _validate_lock(root: Path) -> dict[str, object]:
    lock = json.loads((root / LOCK).read_text(encoding="utf-8"))
    if lock.get("run_id") != RUN_ID or lock.get("status") != "locked_pre_header_access":
        raise RuntimeError("A56R1 lock identity/status drifted")
    for entry in lock["bound_files"]:
        path = Path(entry["path"])
        if not path.is_absolute():
            path = root / path
        if path.stat().st_size != entry["size_bytes"] or _sha256(path) != entry["sha256"]:
            raise RuntimeError(f"A56R1 binding drifted: {entry['key']}")
    return lock


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--workspace-root", type=Path, required=True)
    parser.add_argument("--output-root", type=Path, required=True)
    parser.add_argument("--stdout-path", type=Path, required=True)
    parser.add_argument("--stderr-path", type=Path, required=True)
    args = parser.parse_args()
    root = args.workspace_root.resolve()
    output_root = args.output_root.resolve()
    lock = _validate_lock(root)
    reservation = reserve_run(
        output_root,
        basename=RUN_BASENAME,
        run_id=RUN_ID,
        implementation_sha256=lock["implementation_bundle_sha256"],
        protocol_sha256=lock["protocol_sha256"],
        stdout_path=args.stdout_path,
        stderr_path=args.stderr_path,
        cwd=root,
    )
    try:
        archive = next(entry for entry in lock["bound_files"] if entry["key"] == "archive")
        aggregate = inventory_header_tokens(archive["path"])
        _write(
            reservation.inprogress_directory / "header_inventory_aggregate.json",
            _json_bytes(aggregate),
        )
        terminal = finalize_run(
            reservation,
            status="COMPLETE",
            details={
                "computation_status": "completed_header_only",
                "numeric_cell_values_read": False,
                "scientific_evidence_increment": 0,
            },
        )
        print(terminal)
        return 0
    except Exception as error:
        if not reservation.final_directory.exists():
            _write(
                reservation.inprogress_directory / "failure_report.json",
                _json_bytes(
                    {
                        "run_id": RUN_ID,
                        "computation_status": "failed_closed",
                        "exception_type": type(error).__name__,
                        "exception_message_sha256": hashlib.sha256(
                            str(error).encode("utf-8")
                        ).hexdigest(),
                        "numeric_cell_values_read": False,
                        "scientific_evidence_increment": 0,
                    }
                ),
            )
            finalize_run(
                reservation,
                status="FAILED",
                details={
                    "computation_status": "failed_closed",
                    "scientific_evidence_increment": 0,
                },
            )
        raise


if __name__ == "__main__":
    raise SystemExit(main())
