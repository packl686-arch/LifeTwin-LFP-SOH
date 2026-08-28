"""Run A70 outcome-free RWTH session/leaf schema inventory."""

from __future__ import annotations

import argparse
from collections import Counter
import hashlib
import json
import os
from pathlib import Path
from typing import Any

from lifetwin.data.rwth_leaf_schema_a70 import inventory_rwth_session_archives
from lifetwin.experiments.run_reservation import (
    finalize_run,
    reserve_run,
    verify_finalized_run,
)


ROOT = Path(__file__).resolve().parents[1]
PROTOCOL_REL = Path(
    "research/early_cycle_shift/q1_protocol_v2/"
    "PROTOCOL_V2_1_AMENDMENT_A70_RWTH_SESSION_LEAF_SCHEMA_20260828.json"
)
LOCK_REL = Path(
    "research/early_cycle_shift/q1_protocol_v2/"
    "A70_RWTH_SESSION_LEAF_SCHEMA_IMPLEMENTATION_LOCK_20260828.json"
)
RUN_ID = "A70_RWTH_SESSION_LEAF_SCHEMA_A1_20260828"
RUN_BASENAME = "a70_rwth_session_leaf_schema_a1"


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(8 * 1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def _write_json(path: Path, value: object) -> None:
    payload = (
        json.dumps(value, ensure_ascii=False, indent=2, sort_keys=True, allow_nan=False)
        + "\n"
    ).encode("utf-8")
    with path.open("xb") as stream:
        stream.write(payload)
        stream.flush()
        os.fsync(stream.fileno())


def _write_text(path: Path, value: str) -> None:
    with path.open("x", encoding="utf-8", newline="\n") as stream:
        stream.write(value.rstrip() + "\n")
        stream.flush()
        os.fsync(stream.fileno())


def _validate(root: Path, protocol: dict[str, Any], lock: dict[str, Any]) -> Path:
    expected = "LIFETWIN_Q1_V2_1_A70_RWTH_SESSION_LEAF_SCHEMA_20260828"
    if protocol.get("protocol_id") != expected or lock.get("protocol_id") != expected:
        raise RuntimeError("A70 protocol/lock identity drift")
    if protocol.get("status") != "post_A69_2217_session_ZIP_discovery_outcome_free_preexecution":
        raise RuntimeError("A70 protocol status drift")
    scope = protocol.get("execution_scope", {})
    if scope.get("execution_authorized") is not True:
        raise RuntimeError("A70 execution is not authorized")
    for forbidden in (
        "numeric_row_or_array_access_authorized",
        "capacity_or_current_value_access_authorized",
        "endpoint_or_lifetime_access_authorized",
        "qualification_counts_authorized",
        "prediction_generation_authorized",
        "holdout_scoring_authorized",
    ):
        if scope.get(forbidden) is not False:
            raise RuntimeError(f"A70 outcome firewall drift: {forbidden}")
    if lock.get("protocol_sha256") != _sha256(root / PROTOCOL_REL):
        raise RuntimeError("A70 protocol hash drift")
    for role, item in lock.get("bindings", {}).items():
        path = root / item["path"]
        if not path.is_file() or _sha256(path) != item["sha256"]:
            raise RuntimeError(f"A70 implementation binding drift: {role}")
    archive = Path(protocol["archive_binding"]["path"])
    if (
        not archive.is_file()
        or archive.stat().st_size != protocol["archive_binding"]["size_bytes"]
    ):
        raise RuntimeError("A70 archive path/size drift")
    return archive


def _report(result: dict[str, Any]) -> str:
    suffixes = Counter(
        row["leaf_suffix"] or "<none>"
        for row in result["leaf_records"]
        if not row["is_directory"]
    )
    headers = Counter(
        row["text_header"] for row in result["leaf_records"] if row["text_header"]
    )
    lines = [
        "# A70 RWTH outcome-free session/leaf schema inventory",
        "",
        "> No numeric row, capacity, endpoint, qualification count, prediction, or score was accessed. This result identifies the exact leaf representation required for a later pre-truth prefix commitment.",
        "",
        f"- Session ZIPs: {result['session_archive_count']}",
        f"- Parsed nonempty session ZIPs: {result['completed_session_archive_count']}",
        f"- Known empty session ZIPs: {result['empty_session_archive_count']}",
        f"- Leaf members: {result['leaf_member_count']}",
        "",
        "## Leaf suffixes",
        "",
        "| Suffix | Files |",
        "|---|---:|",
    ]
    for suffix, count in sorted(suffixes.items()):
        lines.append(f"| `{suffix}` | {count} |")
    lines.extend(["", "## Unique text headers", "", "| Count | Header preview |", "|---:|---|"])
    for header, count in sorted(headers.items(), key=lambda item: (-item[1], item[0])):
        preview = header[:300].replace("|", "\\|")
        lines.append(f"| {count} | `{preview}` |")
    if not headers:
        lines.append("| 0 | No text headers exposed |")
    lines.extend(
        [
            "",
            "Counts above describe files and sessions, not physical cells or events. A70 has zero scientific evidence increment.",
        ]
    )
    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--workspace-root", type=Path, default=ROOT)
    parser.add_argument(
        "--output-root",
        type=Path,
        default=ROOT / "research/early_cycle_shift/q1_v2_outputs",
    )
    parser.add_argument(
        "--stdout-path",
        type=Path,
        default=ROOT / "research/early_cycle_shift/q1_v2_outputs/a70_stdout.log",
    )
    parser.add_argument(
        "--stderr-path",
        type=Path,
        default=ROOT / "research/early_cycle_shift/q1_v2_outputs/a70_stderr.log",
    )
    args = parser.parse_args()
    root = args.workspace_root.resolve()
    protocol = json.loads((root / PROTOCOL_REL).read_text(encoding="utf-8"))
    lock = json.loads((root / LOCK_REL).read_text(encoding="utf-8"))
    archive = _validate(root, protocol, lock)
    reservation = reserve_run(
        args.output_root.resolve(),
        basename=RUN_BASENAME,
        run_id=RUN_ID,
        implementation_sha256=lock["implementation_bundle_sha256"],
        protocol_sha256=lock["protocol_sha256"],
        stdout_path=args.stdout_path,
        stderr_path=args.stderr_path,
        cwd=root,
    )
    try:
        actual_hash = _sha256(archive)
        if actual_hash != protocol["archive_binding"]["sha256"]:
            raise RuntimeError("A70 archive SHA-256 drift")
        result = inventory_rwth_session_archives(
            archive,
            nested_member_name=protocol["A69_parent"]["nested_member_name"],
        )
        if result["session_archive_count"] != protocol["A69_parent"]["session_archive_count"]:
            raise RuntimeError("A70 session count drift from A69")
        aggregate = {
            "schema_version": "lifetwin.a70.rwth_session_leaf_schema.result.v1",
            "protocol_id": protocol["protocol_id"],
            "run_id": RUN_ID,
            "computation_status": "completed_outcome_free_session_leaf_schema_inventory",
            "archive_size_bytes": archive.stat().st_size,
            "archive_sha256": actual_hash,
            **result,
            "A67_model_digest": protocol["sealed_model"]["A67_model_digest"],
            "scientific_evidence_increment": 0,
            "current_pointer_unchanged": "A44R2",
        }
        _write_json(
            reservation.inprogress_directory / "rwth_session_leaf_schema_inventory.json",
            aggregate,
        )
        _write_text(
            reservation.inprogress_directory / "rwth_session_leaf_schema_inventory.md",
            _report(aggregate),
        )
        terminal = finalize_run(
            reservation,
            status="COMPLETE",
            details={
                "computation_status": aggregate["computation_status"],
                "session_archive_count": aggregate["session_archive_count"],
                "leaf_member_count": aggregate["leaf_member_count"],
                "numeric_rows_read": False,
                "qualification_counts_computed": False,
                "prediction_commitment_created": False,
                "scientific_evidence_increment": 0,
                "current_state_unchanged": True,
            },
        )
        verify_finalized_run(terminal.parent)
        print(terminal)
        return 0
    except Exception as error:
        if not reservation.final_directory.exists():
            _write_json(
                reservation.inprogress_directory / "failure_report.json",
                {
                    "schema_version": 1,
                    "run_id": RUN_ID,
                    "computation_status": "failed_closed",
                    "exception_type": type(error).__name__,
                    "exception_message": str(error),
                    "numeric_rows_read": False,
                    "qualification_counts_computed": False,
                    "prediction_commitment_created": False,
                    "scientific_evidence_increment": 0,
                },
            )
            finalize_run(
                reservation,
                status="FAILED",
                details={
                    "computation_status": "failed_closed",
                    "numeric_rows_read": False,
                    "qualification_counts_computed": False,
                    "prediction_commitment_created": False,
                    "scientific_evidence_increment": 0,
                    "current_state_unchanged": True,
                },
            )
        raise


if __name__ == "__main__":
    raise SystemExit(main())
