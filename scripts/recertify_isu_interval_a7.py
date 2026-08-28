from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path

from lifetwin.data.isu_interval_recertification_a7 import (
    aggregate_isu_a7,
    load_and_transform_isu_a7,
)
from lifetwin.experiments.q1_isu_interval_a7_rule import (
    validate_isu_interval_a7_rule,
)


RUN_ID = "ISU_INTERVAL_RECERTIFICATION_A7_A1"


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
    parser.add_argument("--input", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    root = args.workspace_root.resolve()
    output = args.output.resolve()
    if output.exists():
        raise FileExistsError("ISU A7 output exists; same run retry forbidden")
    temporary = output.with_name(f"{output.name}.inprogress-{os.getpid()}")
    if temporary.exists():
        raise FileExistsError("ISU A7 in-progress output exists")
    temporary.mkdir(parents=True)
    receipt = validate_isu_interval_a7_rule(root)
    print("ISU_A7_RULE_VALIDATED", flush=True)
    try:
        records = load_and_transform_isu_a7(args.input.resolve())
        aggregate = aggregate_isu_a7(records)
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
                    "# ISU A7 p100 landmark-risk correction",
                    "",
                    f"- Conserved records: {aggregate['physical_cell_count']}",
                    "- Corrected primary at risk/events/right censored: "
                    f"{primary['p100_at_risk_count']} / "
                    f"{primary['p100_interval_event_count']} / "
                    f"{primary['p100_right_censor_count']}",
                    "- Retained crossing-landmark intervals: "
                    f"{primary['retained_crossing_landmark_interval_count']}",
                    f"- Support gate: `{aggregate['scientific_gate_status']}`",
                    "",
                    "This is a post-result forward correction of a seen development source.",
                    "It is not model performance or confirmation and does not authorize training.",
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
            "input_sha256": _sha256(args.input.resolve()),
            "files": {
                path.name: {"sha256": _sha256(path), "size_bytes": path.stat().st_size}
                for path in evidence
            },
            "raw_archives_reopened": False,
            "post_result_forward_correction": True,
            "same_run_id_retry_allowed": False,
            "model_performance_evidence": False,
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

