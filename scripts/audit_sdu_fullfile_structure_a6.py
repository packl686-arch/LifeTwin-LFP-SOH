from __future__ import annotations

import argparse
import csv
import hashlib
import json
import os
from pathlib import Path

from lifetwin.data.sdu_fullfile_structure_a6 import (
    audit_sdu_archive_identity_clock,
)
from lifetwin.experiments.q1_sdu_fullfile_structure_a6_rule import (
    validate_sdu_fullfile_structure_rule,
)


RUN_ID = "SDU_FULLFILE_IDENTITY_CLOCK_A6_POSTCLOSE_A1"


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def _write_json(path: Path, value: object) -> None:
    path.write_text(
        json.dumps(value, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--workspace-root", type=Path, required=True)
    parser.add_argument("--archive", type=Path, required=True)
    parser.add_argument("--crosswalk", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--chunksize", type=int, default=250_000)
    args = parser.parse_args()
    root = args.workspace_root.resolve()
    output = args.output.resolve()
    if output.exists():
        raise FileExistsError("SDU structural audit output exists; rerun forbidden")
    temporary = output.with_name(f"{output.name}.inprogress-{os.getpid()}")
    if temporary.exists():
        raise FileExistsError("SDU structural audit in-progress output exists")
    temporary.mkdir(parents=True)
    receipt = validate_sdu_fullfile_structure_rule(root)
    print("SDU_FULLFILE_STRUCTURE_RULE_VALIDATED", flush=True)
    try:
        rows, aggregate = audit_sdu_archive_identity_clock(
            args.archive.resolve(),
            args.crosswalk.resolve(),
            chunksize=args.chunksize,
            progress=lambda current, total: print(
                f"SDU_STRUCTURE_MEMBER_DONE {current}/{total}", flush=True
            ),
        )
        rows_path = temporary / "member_identity_clock_structure.csv"
        with rows_path.open("w", encoding="utf-8", newline="") as stream:
            values = [row.to_dict() for row in rows]
            writer = csv.DictWriter(stream, fieldnames=list(values[0]))
            writer.writeheader()
            writer.writerows(values)
        aggregate_path = temporary / "identity_clock_aggregate.json"
        _write_json(aggregate_path, aggregate)
        report_path = temporary / "identity_clock_report.md"
        report_path.write_text(
            "\n".join(
                [
                    "# SDU A6 post-close identity and clock-structure audit",
                    "",
                    f"- Complete members: {aggregate['member_count']}/86",
                    "- Full-file Battery_ID/Protocol_ID constancy: "
                    f"{aggregate['full_file_identity_constancy_passed_count']}/86",
                    "- Members with Test_Time resets: "
                    f"{aggregate['members_with_test_time_resets']}",
                    "- Members with Cycle_Index resets: "
                    f"{aggregate['members_with_cycle_index_resets']}",
                    "- Members with joint resets: "
                    f"{aggregate['members_with_joint_resets']}",
                    "",
                    "Only four structural columns were selected. This explains the closed",
                    "A6 representation failure; it does not retry A6, evaluate L80 support,",
                    "increment a source-family count, or authorize training.",
                    "",
                ]
            ),
            encoding="utf-8",
        )
        evidence = (rows_path, aggregate_path, report_path)
        manifest = {
            "run_id": RUN_ID,
            "execution_status": "completed",
            "computation_status": "completed",
            "scientific_gate_status": "not_evaluated_structure_only",
            "source_rule_bundle_sha256": receipt["rule_bundle_sha256"],
            "effective_protocol_chain_sha256": receipt[
                "effective_protocol_chain_sha256"
            ],
            "selected_columns": [
                "Test_Time(s)",
                "Cycle_Index",
                "Battery_ID",
                "Protocol_ID",
            ],
            "files": {
                path.name: {"sha256": _sha256(path), "size_bytes": path.stat().st_size}
                for path in evidence
            },
            "historical_A6_retried_or_overwritten": False,
            "capacity_or_endpoint_output": False,
            "source_family_count_increment": 0,
            "training_authorized": False,
        }
        manifest_path = temporary / "identity_clock_manifest.json"
        _write_json(manifest_path, manifest)
        _write_json(
            temporary / "COMPLETE.json",
            {
                "run_id": RUN_ID,
                "completion_status": "completed_atomically_after_evidence",
                "manifest_sha256": _sha256(manifest_path),
                "training_authorized": False,
            },
        )
    except Exception as exc:
        _write_json(
            temporary / "failed_attempt.json",
            {
                "run_id": RUN_ID,
                "execution_status": "failed",
                "scientific_gate_status": "not_evaluated_structure_only",
                "exception_type": type(exc).__name__,
                "exception_message": str(exc),
                "source_rule_bundle_sha256": receipt["rule_bundle_sha256"],
                "same_run_id_retry_allowed": False,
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

