from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path

from lifetwin.data.sdu_interval_qualification_a6 import qualify_sdu_archive_a6
from lifetwin.experiments.q1_sdu_interval_a6_rule import (
    validate_sdu_interval_a6_rule,
)


RUN_ID = "SDU_INTERVAL_QUALIFICATION_V2_1_A6_A2"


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
        raise FileExistsError("SDU A6 output exists; same run ID retry forbidden")
    temporary = output.with_name(f"{output.name}.inprogress-{os.getpid()}")
    if temporary.exists():
        raise FileExistsError("SDU A6 in-progress output exists")
    temporary.mkdir(parents=True)
    receipt = validate_sdu_interval_a6_rule(root)
    print("SDU_A6_RULE_VALIDATED", flush=True)
    try:
        records, aggregate = qualify_sdu_archive_a6(
            args.archive.resolve(),
            args.crosswalk.resolve(),
            chunksize=args.chunksize,
            progress=lambda current, total: print(
                f"SDU_A6_MEMBER_DONE {current}/{total}", flush=True
            ),
        )
        record_path = temporary / "cell_interval_endpoints_development_only.jsonl"
        with record_path.open("w", encoding="utf-8") as stream:
            for record in records:
                stream.write(json.dumps(record, sort_keys=True) + "\n")
        aggregate_path = temporary / "aggregate_qualification.json"
        _write_json(aggregate_path, aggregate)
        primary = aggregate["variants"]["primary_80"]
        report_path = temporary / "qualification_report.md"
        report_path.write_text(
            "\n".join(
                [
                    "# SDU A6 identity-corrected interval qualification",
                    "",
                    "This is a post-A1 forward mechanical identity correction, not a reset first attempt.",
                    f"- Execution: `{aggregate['execution_status']}`",
                    f"- Scientific gate: `{aggregate['scientific_gate_status']}`",
                    f"- Physical cells: {aggregate['physical_cell_count']}",
                    f"- p100 at risk/events/right censored: {primary['p100_at_risk_count']} / "
                    f"{primary['p100_interval_event_count']} / {primary['p100_right_censor_count']}",
                    "- All 86 full CSVs were required to keep their crosswalk Battery_ID and Protocol_ID constant.",
                    "- Sixteen protocols remain one SDU source family and must be modeled as within-source heterogeneity.",
                    "",
                    "A1 remains failed and immutable. This development-only qualification does not",
                    "authorize training, prediction commitment, or holdout scoring.",
                    "",
                ]
            ),
            encoding="utf-8",
        )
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
            "full_member_identity_constancy_checked": True,
            "physical_Battery_ID_count": 86,
            "unique_Protocol_ID_count": 16,
            "protocols_count_as_source_families": 1,
            "historical_A1_retried_or_overwritten": False,
            "files": {
                path.name: {"sha256": _sha256(path), "size_bytes": path.stat().st_size}
                for path in evidence
            },
            "individual_endpoint_rows_public_release_allowed": False,
            "same_run_id_retry_allowed": False,
            "training_authorized": False,
            "holdout_scoring_authorized": False,
        }
        _write_json(temporary / "qualification_manifest.json", manifest)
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
                "historical_A1_retried_or_overwritten": False,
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
