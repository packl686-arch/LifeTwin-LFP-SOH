from __future__ import annotations

import argparse
import csv
import hashlib
import json
import os
from pathlib import Path

from lifetwin.data.sdu_identity_crosswalk_a5 import audit_sdu_identity_crosswalk
from lifetwin.experiments.q1_sdu_identity_a5_rule import validate_sdu_identity_a5_rule


RUN_ID = "SDU_IDENTITY_CROSSWALK_A5_A1"


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def _write_json(path: Path, value: object) -> None:
    path.write_text(
        json.dumps(value, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--workspace-root", type=Path, required=True)
    parser.add_argument("--archive", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    root = args.workspace_root.resolve()
    output = args.output.resolve()
    if output.exists():
        raise FileExistsError("SDU identity crosswalk run already exists")
    temporary = output.with_name(f"{output.name}.inprogress-{os.getpid()}")
    if temporary.exists():
        raise FileExistsError("SDU identity crosswalk in-progress output exists")
    temporary.mkdir(parents=True)
    receipt = validate_sdu_identity_a5_rule(root)
    print("SDU_IDENTITY_RULE_VALIDATED", flush=True)
    try:
        rows, aggregate = audit_sdu_identity_crosswalk(args.archive.resolve())
        crosswalk_path = temporary / "member_identity_crosswalk.csv"
        with crosswalk_path.open("w", encoding="utf-8", newline="") as stream:
            values = [row.to_dict() for row in rows]
            writer = csv.DictWriter(stream, fieldnames=list(values[0]))
            writer.writeheader()
            writer.writerows(values)
        aggregate_path = temporary / "identity_audit_aggregate.json"
        _write_json(aggregate_path, aggregate)
        report_path = temporary / "identity_audit_report.md"
        report_path.write_text(
            "\n".join(
                [
                    "# SDU A5 outcome-free identity crosswalk",
                    "",
                    f"- Members: {aggregate['member_count']}",
                    f"- Unique Battery_ID values: {aggregate['unique_battery_id_count']}",
                    f"- One-to-one member/Battery_ID mapping: "
                    f"`{aggregate['member_to_battery_id_one_to_one']}`",
                    f"- Filename/Battery_ID mismatches: {aggregate['filename_mismatch_count']}",
                    f"- Unique Protocol_ID values: {aggregate['unique_protocol_id_count']}",
                    "",
                    "Only the first record's identity fields were selected. Other tokens in",
                    "that record were transiently parsed as CSV strings but were not converted,",
                    "reported, or used. This is not an endpoint qualification and does not",
                    "retry or overwrite SDU A1.",
                    "",
                ]
            ),
            encoding="utf-8",
        )
        manifest = {
            "run_id": RUN_ID,
            "execution_status": "completed",
            "computation_status": "completed",
            "scientific_gate_status": "not_evaluated_identity_only",
            "source_rule_bundle_sha256": receipt["rule_bundle_sha256"],
            "files": {
                path.name: {"sha256": _sha256(path), "size_bytes": path.stat().st_size}
                for path in (crosswalk_path, aggregate_path, report_path)
            },
            "capacity_or_L80_output": False,
            "SDU_A1_retried_or_overwritten": False,
            "numeric_qualification_authorized": False,
            "training_authorized": False,
        }
        _write_json(temporary / "identity_audit_manifest.json", manifest)
    except Exception as exc:
        _write_json(
            temporary / "failed_attempt.json",
            {
                "run_id": RUN_ID,
                "execution_status": "failed",
                "computation_status": "failed",
                "scientific_gate_status": "not_evaluated_identity_only",
                "exception_type": type(exc).__name__,
                "exception_message": str(exc),
                "source_rule_bundle_sha256": receipt["rule_bundle_sha256"],
                "same_run_id_retry_allowed": False,
                "numeric_qualification_authorized": False,
                "training_authorized": False,
            },
        )
        temporary.replace(output)
        raise
    temporary.replace(output)
    print(json.dumps(aggregate, sort_keys=True), flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
