from __future__ import annotations

import argparse
import csv
import hashlib
import json
import os
from pathlib import Path

from lifetwin.data.sdu_primary_diagnostic_schedule_audit import (
    audit_sdu_primary_diagnostic_schedule,
)
from lifetwin.experiments.q1_sdu_primary_schedule_audit_rule import (
    validate_sdu_primary_schedule_audit_rule,
)


RUN_ID = "SDU_PRIMARY_DIAGNOSTIC_SCHEDULE_AUDIT_20260824"


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _write_json(path: Path, value: object) -> None:
    path.write_text(json.dumps(value, indent=2, sort_keys=True) + "\n", encoding="utf-8")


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
        raise FileExistsError("SDU primary schedule-audit output exists")
    temporary = output.with_name(f"{output.name}.inprogress-{os.getpid()}")
    if temporary.exists():
        raise FileExistsError("SDU primary schedule audit already in progress")
    temporary.mkdir(parents=True)
    receipt = validate_sdu_primary_schedule_audit_rule(root)
    print("SDU_PRIMARY_SCHEDULE_AUDIT_RULE_VALIDATED", flush=True)
    try:
        result = audit_sdu_primary_diagnostic_schedule(
            args.archive.resolve(),
            args.crosswalk.resolve(),
            chunksize=args.chunksize,
            progress=lambda current, total: print(
                f"SDU_PRIMARY_SCHEDULE_MEMBER_DONE {current}/{total}", flush=True
            ),
        )
        aggregate_path = temporary / "primary_diagnostic_schedule_audit.json"
        _write_json(aggregate_path, result)
        csv_path = temporary / "protocol_residue_schedule_flow.csv"
        fields = [
            "protocol_id",
            "member_count",
            "cycle_modulo_5",
            "raw_cycle_count",
            "a8_eligible_capacity_cycle_count",
            "a8_rpt_band_cycle_count",
            "step15_present_cycle_count",
            "step15_negative_current_cycle_count",
            "step15_terminal_capacity_cycle_count",
            "a8_rpt_step15_terminal_capacity_overlap_count",
        ]
        with csv_path.open("w", encoding="utf-8", newline="") as stream:
            writer = csv.DictWriter(stream, fieldnames=fields)
            writer.writeheader()
            for protocol in result["protocols"]:
                for residue in protocol["residues"]:
                    writer.writerow(
                        {
                            "protocol_id": protocol["scope_id"],
                            "member_count": protocol["member_count"],
                            **{key: residue[key] for key in fields[2:]},
                        }
                    )
        gate = result["frozen_schedule_gate"]
        report_path = temporary / "primary_diagnostic_schedule_audit_report.md"
        report_path.write_text(
            "\n".join(
                [
                    "# SDU primary-use diagnostic schedule audit",
                    "",
                    "This is a post-A8 aggregate structure audit. It does not change A8 or create A9.",
                    f"- Members/protocols: {result['physical_member_count']} / {result['protocol_count']} (one family).",
                    f"- Common dominant modulo-5 residue: {gate['common_dominant_residue']}.",
                    f"- Frozen structure gate passed: {gate['passed']}.",
                    "- The official Step 15/modulo-1 script is second-life-only and was not assumed for primary use.",
                    "- No individual member/cycle rows are exported; no training or holdout scoring is authorized.",
                    "",
                ]
            ),
            encoding="utf-8",
        )
        manifest = {
            "run_id": RUN_ID,
            "computation_status": "completed",
            "scientific_gate_status": result["frozen_schedule_gate"]["interpretation"],
            "rule_bundle_sha256": receipt["rule_bundle_sha256"],
            "individual_member_rows_exported": False,
            "individual_cycle_rows_exported": False,
            "A8_result_modified_or_overwritten": False,
            "A9_endpoint_created": False,
            "files": {
                path.name: {"sha256": _sha256(path), "size_bytes": path.stat().st_size}
                for path in (aggregate_path, csv_path, report_path)
            },
            "source_family_count_increment": 0,
            "training_authorized": False,
            "holdout_scoring_authorized": False,
        }
        manifest_path = temporary / "primary_diagnostic_schedule_manifest.json"
        _write_json(manifest_path, manifest)
        _write_json(
            temporary / "COMPLETE.json",
            {
                "run_id": RUN_ID,
                "computation_status": "completed",
                "aggregate_sha256": _sha256(aggregate_path),
                "manifest_sha256": _sha256(manifest_path),
                "completion_marker_written_last": True,
            },
        )
    except Exception as exc:
        _write_json(
            temporary / "failed_attempt.json",
            {
                "run_id": RUN_ID,
                "computation_status": "failed",
                "exception_type": type(exc).__name__,
                "exception_message": str(exc),
                "rule_bundle_sha256": receipt["rule_bundle_sha256"],
                "A8_result_modified_or_overwritten": False,
                "source_family_count_increment": 0,
                "training_authorized": False,
            },
        )
        temporary.replace(output)
        raise
    temporary.replace(output)
    print(json.dumps(result["frozen_schedule_gate"], sort_keys=True), flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
