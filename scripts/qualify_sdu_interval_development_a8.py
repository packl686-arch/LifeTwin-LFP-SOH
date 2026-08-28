from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path

from lifetwin.data.sdu_interval_qualification_a8 import qualify_sdu_archive_a8
from lifetwin.experiments.q1_sdu_interval_a8_rule import (
    validate_sdu_interval_a8_rule,
)


RUN_ID = "SDU_INTERVAL_QUALIFICATION_V2_1_A8_A3"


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
        raise FileExistsError("SDU A8 output exists; same run ID retry forbidden")
    temporary = output.with_name(f"{output.name}.inprogress-{os.getpid()}")
    if temporary.exists():
        raise FileExistsError("SDU A8 in-progress output exists")
    temporary.mkdir(parents=True)
    receipt = validate_sdu_interval_a8_rule(root)
    print("SDU_A8_RULE_VALIDATED", flush=True)
    try:
        records, aggregate = qualify_sdu_archive_a8(
            args.archive.resolve(),
            args.crosswalk.resolve(),
            chunksize=args.chunksize,
            progress=lambda current, total: print(
                f"SDU_A8_MEMBER_DONE {current}/{total}", flush=True
            ),
        )
        record_path = temporary / "cell_interval_endpoints_development_only.jsonl"
        with record_path.open("w", encoding="utf-8") as stream:
            for record in records:
                stream.write(json.dumps(record, sort_keys=True) + "\n")
        aggregate_path = temporary / "aggregate_qualification.json"
        _write_json(aggregate_path, aggregate)
        lines = [
            "# SDU A8 raw-order Cycle_Index interval qualification",
            "",
            "This is a post-A6-failure forward coordinate correction, not a reset first attempt.",
            f"- Execution: `{aggregate['execution_status']}`",
            f"- Scientific gate: `{aggregate['scientific_gate_status']}`",
            f"- Physical cells: {aggregate['physical_cell_count']}",
            f"- Test_Time resets: {aggregate['members_with_test_time_resets']} members / "
            f"{aggregate['total_test_time_reset_boundaries']} boundaries (audit-reconciled)",
            "- Test_Time is stage-reset audit only; raw row order and nondecreasing Cycle_Index define the representation.",
            "- Sixteen protocols remain one SDU development family.",
            "",
            "| endpoint | at risk | interval events | right censored | support |",
            "|---|---:|---:|---:|---|",
        ]
        for name in ("primary_80", "persistence_80", "threshold_79", "threshold_81"):
            item = aggregate["variants"][name]
            lines.append(
                f"| {name} | {item['p100_at_risk_count']} | "
                f"{item['p100_interval_event_count']} | {item['p100_right_censor_count']} | "
                f"{item['support_status']} |"
            )
        lines.extend(
            [
                "",
                "A1 and A6 remain failed and immutable. Support is not model performance, endpoint",
                "robustness, independent confirmation, or external validation. Training and holdout",
                "scoring remain closed until the complete source gate passes.",
                "",
            ]
        )
        report_path = temporary / "qualification_report.md"
        report_path.write_text("\n".join(lines), encoding="utf-8")
        evidence = [record_path, aggregate_path, report_path]
        manifest = {
            "run_id": RUN_ID,
            "execution_status": "completed",
            "computation_status": "completed",
            "scientific_gate_status": aggregate["scientific_gate_status"],
            "support_status": aggregate["support_status"],
            "source_rule_bundle_sha256": receipt["rule_bundle_sha256"],
            "effective_protocol_chain_sha256": receipt[
                "effective_protocol_chain_sha256"
            ],
            "identity_crosswalk_sha256": _sha256(args.crosswalk.resolve()),
            "raw_record_order_preserved": True,
            "Cycle_Index_nondecreasing_checked": True,
            "Test_Time_stage_reset_audit_only": True,
            "test_time_reset_counts_reconciled": True,
            "physical_Battery_ID_count": 86,
            "unique_Protocol_ID_count": 16,
            "protocols_count_as_source_families": 1,
            "historical_A1_or_A6_retried_or_overwritten": False,
            "files": {
                path.name: {"sha256": _sha256(path), "size_bytes": path.stat().st_size}
                for path in evidence
            },
            "individual_endpoint_rows_public_release_allowed": False,
            "same_run_id_retry_allowed": False,
            "training_authorized": False,
            "holdout_scoring_authorized": False,
        }
        manifest_path = temporary / "qualification_manifest.json"
        _write_json(manifest_path, manifest)
        _write_json(
            temporary / "COMPLETE.json",
            {
                "run_id": RUN_ID,
                "computation_status": "completed",
                "scientific_gate_status": aggregate["scientific_gate_status"],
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
                "execution_status": "failed",
                "computation_status": "failed",
                "scientific_gate_status": "not_evaluable_due_execution_failure",
                "exception_type": type(exc).__name__,
                "exception_message": str(exc),
                "source_rule_bundle_sha256": receipt["rule_bundle_sha256"],
                "historical_A1_or_A6_retried_or_overwritten": False,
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
