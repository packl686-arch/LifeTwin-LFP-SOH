from __future__ import annotations

import argparse
import csv
import hashlib
import json
import os
from pathlib import Path

from lifetwin.data.sdu_a8_measurement_construct_audit import (
    VARIANTS,
    audit_sdu_a8_archive_by_protocol,
)
from lifetwin.experiments.q1_sdu_a8_construct_audit_rule import (
    validate_sdu_a8_construct_audit_rule,
)


RUN_ID = "SDU_A8_POSTCLOSE_MEASUREMENT_CONSTRUCT_AUDIT_20260824"


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _write_json(path: Path, value: object) -> None:
    path.write_text(json.dumps(value, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--workspace-root", type=Path, required=True)
    parser.add_argument("--archive", type=Path, required=True)
    parser.add_argument("--crosswalk", type=Path, required=True)
    parser.add_argument("--endpoint-rows", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--chunksize", type=int, default=250_000)
    args = parser.parse_args()
    root = args.workspace_root.resolve()
    output = args.output.resolve()
    if output.exists():
        raise FileExistsError("SDU A8 construct-audit output exists")
    temporary = output.with_name(f"{output.name}.inprogress-{os.getpid()}")
    if temporary.exists():
        raise FileExistsError("SDU A8 construct audit already in progress")
    temporary.mkdir(parents=True)
    receipt = validate_sdu_a8_construct_audit_rule(root)
    print("SDU_A8_CONSTRUCT_AUDIT_RULE_VALIDATED", flush=True)
    try:
        result = audit_sdu_a8_archive_by_protocol(
            args.archive.resolve(),
            args.crosswalk.resolve(),
            args.endpoint_rows.resolve(),
            chunksize=args.chunksize,
            progress=lambda current, total: print(
                f"SDU_A8_CONSTRUCT_MEMBER_DONE {current}/{total}", flush=True
            ),
        )
        aggregate_path = temporary / "measurement_construct_audit.json"
        _write_json(aggregate_path, result)
        csv_path = temporary / "protocol_measurement_construct_flow.csv"
        fields = [
            "protocol_id",
            "member_count",
            "eligible_capacity_cycle_count",
            "a8_routine_cycle_count",
            "a8_rpt_cycle_count",
            "capacity_step_routine_cycle_count",
            "capacity_step_rpt_cycle_count",
            "capacity_step_unresolved_cycle_count",
            "mixed_negative_current_cycle_count",
            "mixed_negative_current_cycle_fraction",
        ]
        for name in VARIANTS:
            fields.extend(
                [
                    f"{name}_at_risk",
                    f"{name}_interval_events",
                    f"{name}_right_censored",
                    f"{name}_first_crossing_recovery",
                ]
            )
        with csv_path.open("w", encoding="utf-8", newline="") as stream:
            writer = csv.DictWriter(stream, fieldnames=fields)
            writer.writeheader()
            for protocol in result["protocols"]:
                row = {key: protocol[key] for key in fields if key in protocol}
                for name in VARIANTS:
                    for metric in (
                        "at_risk",
                        "interval_events",
                        "right_censored",
                        "first_crossing_recovery",
                    ):
                        row[f"{name}_{metric}"] = protocol["variants"][name][metric]
                writer.writerow(row)
        report_path = temporary / "measurement_construct_audit_report.md"
        primary = result["endpoint_totals"]["primary_80"]
        report_path.write_text(
            "\n".join(
                [
                    "# SDU A8 post-close measurement-construct audit",
                    "",
                    "This audit preserves A8 and does not recompute its endpoint.",
                    f"- Members/protocols: {result['physical_member_count']} / {result['protocol_count']} (one family).",
                    f"- Frozen A8 primary flow: {primary['at_risk']} at risk / "
                    f"{primary['interval_events']} events / {primary['right_censored']} right-censored.",
                    "- Protocol rows are descriptive; no 16-fold independent hypothesis testing is performed.",
                    "- A8 mean-current classification is compared with the negative-current mean in the Step of the last maximum-capacity row.",
                    "- Individual rows are not exported. Measurement comparability remains a separate gate from support countability.",
                    "",
                ]
            ),
            encoding="utf-8",
        )
        manifest = {
            "run_id": RUN_ID,
            "computation_status": "completed",
            "scientific_gate_status": result["scientific_gate_status"],
            "rule_bundle_sha256": receipt["rule_bundle_sha256"],
            "A8_endpoint_rows_sha256": _sha256(args.endpoint_rows.resolve()),
            "individual_rows_exported": False,
            "A8_result_modified_or_overwritten": False,
            "files": {
                path.name: {"sha256": _sha256(path), "size_bytes": path.stat().st_size}
                for path in (aggregate_path, csv_path, report_path)
            },
            "source_family_count_increment": 0,
            "training_authorized": False,
            "holdout_scoring_authorized": False,
        }
        manifest_path = temporary / "measurement_construct_manifest.json"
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
    print(json.dumps(result["event_concentration"], sort_keys=True), flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
