from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path

from lifetwin.data.michigan_interval_recertification_a5 import (
    aggregate_michigan_a5,
    load_michigan_a5_records,
)
from lifetwin.experiments.q1_michigan_a5_rule import validate_michigan_a5_rule


RUN_ID = "MICHIGAN_INTERVAL_RECERTIFICATION_A5_A1"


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
    parser.add_argument("--capacity-input", type=Path, required=True)
    parser.add_argument("--cell-input", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    root = args.workspace_root.resolve()
    output = args.output.resolve()
    if output.exists():
        raise FileExistsError("Michigan A5 recertification output exists")
    temporary = output.with_name(f"{output.name}.inprogress-{os.getpid()}")
    if temporary.exists():
        raise FileExistsError("Michigan A5 recertification in-progress output exists")
    temporary.mkdir(parents=True)
    receipt = validate_michigan_a5_rule(root)
    print("MICHIGAN_A5_RULE_VALIDATED", flush=True)
    try:
        records = load_michigan_a5_records(
            args.capacity_input.resolve(),
            args.cell_input.resolve(),
        )
        aggregate = aggregate_michigan_a5(records)
        cell_path = temporary / "cell_interval_endpoints_development_only.jsonl"
        with cell_path.open("w", encoding="utf-8") as stream:
            for record in records:
                stream.write(json.dumps(record, sort_keys=True) + "\n")
        aggregate_path = temporary / "aggregate_recertification.json"
        _write_json(aggregate_path, aggregate)
        primary = aggregate["variants"]["primary_80"]
        report_path = temporary / "recertification_report.md"
        report_path.write_text(
            "\n".join(
                [
                    "# Michigan A5 interval recertification",
                    "",
                    f"- Cells: {aggregate['cell_count']}",
                    f"- Primary p100 at risk/events: {primary['p100_at_risk_count']} / "
                    f"{primary['p100_interval_event_count']}",
                    f"- Scientific gate: `{aggregate['scientific_gate_status']}`",
                    "",
                    "This is a post-result mechanical recertification of a development",
                    "source, not a new model result. All A5 endpoint variants are retained.",
                    "Training remains closed until the full 4+2 source gate passes.",
                    "",
                ]
            ),
            encoding="utf-8",
        )
        manifest = {
            "run_id": RUN_ID,
            "execution_status": "completed",
            "computation_status": "completed",
            "scientific_gate_status": aggregate["scientific_gate_status"],
            "support_status": aggregate["support_status"],
            "source_rule_bundle_sha256": receipt["rule_bundle_sha256"],
            "input_sha256": {
                "capacity": _sha256(args.capacity_input.resolve()),
                "cells": _sha256(args.cell_input.resolve()),
            },
            "files": {
                path.name: {"sha256": _sha256(path), "size_bytes": path.stat().st_size}
                for path in (cell_path, aggregate_path, report_path)
            },
            "post_result_mechanical_recertification": True,
            "training_authorized": False,
        }
        _write_json(temporary / "recertification_manifest.json", manifest)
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
