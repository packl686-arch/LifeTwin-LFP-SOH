from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path

from lifetwin.data.matr_interval_recertification_a6 import (
    aggregate_matr_a6,
    load_matr_a6_records,
)
from lifetwin.data.snapshot_manifest import verify_snapshot_manifest
from lifetwin.experiments.q1_matr_interval_a6_rule import (
    validate_matr_interval_a6_rule,
)


RUN_ID = "MATR_INTERVAL_RECERTIFICATION_A6_A1"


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
    parser.add_argument("--source-directory", type=Path, required=True)
    parser.add_argument("--assignment", type=Path, required=True)
    parser.add_argument("--snapshot-manifest", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    root = args.workspace_root.resolve()
    output = args.output.resolve()
    if output.exists():
        raise FileExistsError("MATR A6 output exists; same run retry forbidden")
    temporary = output.with_name(f"{output.name}.inprogress-{os.getpid()}")
    if temporary.exists():
        raise FileExistsError("MATR A6 in-progress output exists")
    temporary.mkdir(parents=True)
    receipt = validate_matr_interval_a6_rule(root)
    print("MATR_A6_RULE_VALIDATED", flush=True)
    try:
        snapshot = json.loads(
            args.snapshot_manifest.resolve().read_text(encoding="utf-8")
        )
        verify_snapshot_manifest(args.source_directory.resolve(), snapshot)
        records = load_matr_a6_records(
            args.source_directory.resolve(), args.assignment.resolve()
        )
        aggregate = aggregate_matr_a6(records)
        records_path = temporary / "cell_interval_endpoints_development_only.jsonl"
        with records_path.open("w", encoding="utf-8") as stream:
            for record in records:
                stream.write(json.dumps(record, sort_keys=True) + "\n")
        aggregate_path = temporary / "aggregate_recertification.json"
        _write_json(aggregate_path, aggregate)
        primary = aggregate["variants"]["primary_80"]
        report_path = temporary / "recertification_report.md"
        report_path.write_text(
            "\n".join(
                [
                    "# MATR A6 interval recertification",
                    "",
                    f"- Physical cells: {aggregate['physical_cell_count']}",
                    "- Primary p100 at risk/events/right censored: "
                    f"{primary['p100_at_risk_count']} / "
                    f"{primary['p100_interval_event_count']} / "
                    f"{primary['p100_right_censor_count']}",
                    f"- Scientific support gate: `{aggregate['scientific_gate_status']}`",
                    "",
                    "This is a post-result mechanical development recertification. It",
                    "does not provide model performance, confirmation, or training authority.",
                    "",
                ]
            ),
            encoding="utf-8",
        )
        evidence = (records_path, aggregate_path, report_path)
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
            "input_sha256": {
                "assignment": _sha256(args.assignment.resolve()),
                "snapshot_manifest": _sha256(args.snapshot_manifest.resolve()),
            },
            "files": {
                path.name: {"sha256": _sha256(path), "size_bytes": path.stat().st_size}
                for path in evidence
            },
            "post_result_mechanical_recertification": True,
            "same_run_id_retry_allowed": False,
            "training_authorized": False,
        }
        manifest_path = temporary / "recertification_manifest.json"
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
                "scientific_gate_status": "not_evaluable_due_execution_failure",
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

