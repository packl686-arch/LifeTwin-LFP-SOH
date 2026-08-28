"""Run the bounded, outcome-free A68 RWTH member/schema inventory."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
from typing import Any

from lifetwin.data.rwth_member_schema_a68 import inventory_rwth_archive
from lifetwin.experiments.run_reservation import (
    finalize_run,
    reserve_run,
    verify_finalized_run,
)


ROOT = Path(__file__).resolve().parents[1]
PROTOCOL_REL = Path(
    "research/early_cycle_shift/q1_protocol_v2/"
    "PROTOCOL_V2_1_AMENDMENT_A68_RWTH_MEMBER_SCHEMA_INVENTORY_20260828.json"
)
LOCK_REL = Path(
    "research/early_cycle_shift/q1_protocol_v2/"
    "A68_RWTH_MEMBER_SCHEMA_INVENTORY_IMPLEMENTATION_LOCK_20260828.json"
)
RUN_ID = "A68_RWTH_MEMBER_SCHEMA_INVENTORY_A1_20260828"
RUN_BASENAME = "a68_rwth_member_schema_inventory_a1"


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


def _write_text(path: Path, text: str) -> None:
    with path.open("x", encoding="utf-8", newline="\n") as stream:
        stream.write(text.rstrip() + "\n")
        stream.flush()
        os.fsync(stream.fileno())


def _validate(root: Path, protocol: dict[str, Any], lock: dict[str, Any]) -> Path:
    expected = "LIFETWIN_Q1_V2_1_A68_RWTH_MEMBER_SCHEMA_INVENTORY_20260828"
    if protocol.get("protocol_id") != expected or lock.get("protocol_id") != expected:
        raise RuntimeError("A68 protocol/lock identity drift")
    if protocol.get("status") != "post_A67_model_lock_outcome_free_RWTH_member_schema_preexecution":
        raise RuntimeError("A68 protocol status drift")
    scope = protocol.get("execution_scope", {})
    if scope.get("execution_authorized") is not True or scope.get("member_listing_authorized") is not True:
        raise RuntimeError("A68 member inventory is not authorized")
    if any(
        scope.get(key) is not False
        for key in (
            "capacity_or_current_numeric_row_access_authorized",
            "endpoint_or_lifetime_access_authorized",
            "qualification_counts_authorized",
            "prediction_generation_authorized",
            "holdout_scoring_authorized",
        )
    ):
        raise RuntimeError("A68 outcome firewall drift")
    if lock.get("protocol_sha256") != _sha256(root / PROTOCOL_REL):
        raise RuntimeError("A68 protocol hash drift")
    for role, item in lock.get("bindings", {}).items():
        path = root / item["path"]
        if not path.is_file() or _sha256(path) != item["sha256"]:
            raise RuntimeError(f"A68 implementation binding drift: {role}")
    parent = protocol["parent_model_commitment"]
    for filename, hash_key in (
        ("COMPLETE.json", "COMPLETE_sha256"),
        ("PAYLOAD_MANIFEST.json", "PAYLOAD_MANIFEST_sha256"),
        ("final_model_commitment.json", "final_model_commitment_sha256"),
    ):
        path = root / parent["directory"] / filename
        if not path.is_file() or _sha256(path) != parent[hash_key]:
            raise RuntimeError(f"A68 parent model binding drift: {filename}")
    archive = Path(protocol["archive_binding"]["path"])
    if not archive.is_file() or archive.stat().st_size != protocol["archive_binding"]["size_bytes"]:
        raise RuntimeError("A68 RWTH archive path/size drift")
    return archive


def _report(result: dict[str, Any]) -> str:
    lines = [
        "# A68 RWTH outcome-free member/schema inventory",
        "",
        "> Final A67 model bytes were sealed before this first member-name access. No numeric row, capacity, endpoint, qualification count, prediction, or score was read or generated.",
        "",
        f"- Members: {result['member_count']}",
        f"- Files: {result['file_count']}",
        f"- Directories: {result['directory_count']}",
        "",
        "| Member | Suffix | Directory | Uncompressed bytes | Compressed bytes | Probe |",
        "|---|---|---|---:|---:|---|",
    ]
    for member in result["members"]:
        probe = member["text_header"] or member["magic_hex"] or "none"
        lines.append(
            f"| `{member['member_name']}` | `{member['suffix']}` | {member['is_directory']} | {member['uncompressed_size_bytes']} | {member['compressed_size_bytes']} | `{probe}` |"
        )
    lines.extend(
        [
            "",
            "This result only determines the next prefix-extraction implementation. File count is not physical-cell count, and structure success is not RWTH qualification or validation.",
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
        default=ROOT / "research/early_cycle_shift/q1_v2_outputs/a68_stdout.log",
    )
    parser.add_argument(
        "--stderr-path",
        type=Path,
        default=ROOT / "research/early_cycle_shift/q1_v2_outputs/a68_stderr.log",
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
            raise RuntimeError("A68 RWTH archive SHA-256 drift")
        result = inventory_rwth_archive(archive)
        aggregate = {
            "schema_version": "lifetwin.a68.rwth_member_schema_inventory.result.v1",
            "protocol_id": protocol["protocol_id"],
            "run_id": RUN_ID,
            "computation_status": "completed_outcome_free_member_schema_inventory",
            "archive_size_bytes": archive.stat().st_size,
            "archive_sha256": actual_hash,
            **result,
            "A67_model_digest": protocol["parent_model_commitment"]["logistic_model_digest"],
            "A67_model_completed_before_member_access": True,
            "prediction_commitment_created": False,
            "scientific_evidence_increment": 0,
            "current_pointer_unchanged": "A44R2",
        }
        _write_json(reservation.inprogress_directory / "rwth_member_schema_inventory.json", aggregate)
        _write_text(reservation.inprogress_directory / "rwth_member_schema_inventory.md", _report(aggregate))
        terminal = finalize_run(
            reservation,
            status="COMPLETE",
            details={
                "computation_status": aggregate["computation_status"],
                "member_count": aggregate["member_count"],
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
