from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path

from lifetwin.data.farasis_wide_rpt_observation_a56r2 import qualify_wide_archive
from lifetwin.experiments.run_reservation import (
    finalize_run,
    reserve_run,
    verify_finalized_run,
)


RUN_ID = "FARASIS_A56R2_WIDE_RPT_OBSERVATION_QUALIFICATION_A1_20260827"
RUN_BASENAME = "farasis_a56r2_wide_rpt_observation_qualification_a1"
LOCK = Path(
    "research/early_cycle_shift/q1_protocol_v2/"
    "FARASIS_A56R2_WIDE_RPT_QUALIFICATION_IMPLEMENTATION_LOCK_20260827.json"
)


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(8 * 1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def _bytes(value: object) -> bytes:
    return (
        json.dumps(value, indent=2, sort_keys=True, allow_nan=False) + "\n"
    ).encode("utf-8")


def _write(path: Path, payload: bytes) -> None:
    with path.open("xb") as stream:
        stream.write(payload)
        stream.flush()
        os.fsync(stream.fileno())


def _write_jsonl(path: Path, rows: list[dict[str, object]]) -> None:
    with path.open("xb") as stream:
        for row in rows:
            stream.write(
                (
                    json.dumps(
                        row,
                        sort_keys=True,
                        separators=(",", ":"),
                        allow_nan=False,
                    )
                    + "\n"
                ).encode("utf-8")
            )
        stream.flush()
        os.fsync(stream.fileno())


def _validate_lock(root: Path) -> dict[str, object]:
    lock = json.loads((root / LOCK).read_text(encoding="utf-8"))
    if (
        lock.get("run_id") != RUN_ID
        or lock.get("status") != "locked_pre_A56R2_numeric_capacity_access"
    ):
        raise RuntimeError("A56R2 lock identity/status drifted")
    for entry in lock["bound_files"]:
        recorded = Path(entry["path"])
        path = recorded if recorded.is_absolute() else root / recorded
        if path.stat().st_size != entry["size_bytes"] or _sha256(path) != entry["sha256"]:
            raise RuntimeError(f"A56R2 binding drifted: {entry['key']}")
    return lock


def _report(aggregate: dict[str, object]) -> str:
    flow = aggregate["primary_flow"]
    gate = aggregate["support_gate"]
    return "\n".join(
        [
            "# Farasis A56R2 wide-RPT qualification",
            "",
            "This is a post-result, development-only source-specific RPT-observation diagnostic. "
            "It is not p100, physical-cycle L80, model training, LODO, or validation.",
            "",
            f"- Total cells: {flow['total']}",
            f"- At risk after the fifth observed RPT: {flow['at_risk']}",
            f"- Interval events: {flow['interval_event']}",
            f"- Right censored: {flow['right_censored']}",
            f"- Support gate passed: {str(gate['passed']).lower()}",
            "",
            "All current comparable/model-ready/holdout increments remain zero. Physical-cycle/EFC "
            "mapping, planned-versus-realized RPT schedule, and cross-source construct harmonization "
            "remain required before V2 training.",
            "",
        ]
    )


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--workspace-root", type=Path, required=True)
    parser.add_argument("--output-root", type=Path, required=True)
    parser.add_argument("--stdout-path", type=Path, required=True)
    parser.add_argument("--stderr-path", type=Path, required=True)
    args = parser.parse_args()
    root = args.workspace_root.resolve()
    output_root = args.output_root.resolve()
    lock = _validate_lock(root)
    reservation = reserve_run(
        output_root,
        basename=RUN_BASENAME,
        run_id=RUN_ID,
        implementation_sha256=lock["implementation_bundle_sha256"],
        protocol_sha256=lock["protocol_sha256"],
        stdout_path=args.stdout_path,
        stderr_path=args.stderr_path,
        cwd=root,
    )
    stage = "post_reservation_archive_open"
    try:
        archive = next(entry for entry in lock["bound_files"] if entry["key"] == "archive")
        aggregate, ledger = qualify_wide_archive(archive["path"])
        stage = "payload_write"
        aggregate_path = reservation.inprogress_directory / "aggregate_qualification.json"
        ledger_path = reservation.inprogress_directory / "anonymous_endpoint_ledger.jsonl"
        report_path = reservation.inprogress_directory / "qualification_report.md"
        result_path = reservation.inprogress_directory / "result.json"
        _write(aggregate_path, _bytes(aggregate))
        _write_jsonl(ledger_path, ledger)
        _write(report_path, _report(aggregate).encode("utf-8"))
        result = {
            "schema_version": "lifetwin.farasis_a56r2.wide_rpt_qualification.result.v1",
            "run_id": RUN_ID,
            "computation_status": "completed",
            "support_gate_passed": aggregate["support_gate"]["passed"],
            "scientific_interpretation": (
                "source_specific_support_only_comparability_and_model_readiness_blocked"
            ),
            "post_result_development_diagnostic": True,
            "anonymized_individual_endpoint_rows_exported": True,
            "raw_cell_ids_member_paths_capacity_or_reference_values_exported": False,
            "training_or_model_selection_performed": False,
            "Tongji_accessed": False,
            "current_scientific_increments": aggregate["current_scientific_increments"],
            "aggregate_path": aggregate_path.name,
            "ledger_path": ledger_path.name,
            "report_path": report_path.name,
        }
        _write(result_path, _bytes(result))
        terminal = finalize_run(
            reservation,
            status="COMPLETE",
            details={
                "computation_status": "completed",
                "support_gate_passed": aggregate["support_gate"]["passed"],
                "current_comparable_increment": 0,
                "current_model_ready_increment": 0,
                "current_holdout_increment": 0,
                "training_performed": False,
                "Tongji_accessed": False,
            },
        )
        verify_finalized_run(terminal.parent)
        print(terminal)
        return 0
    except Exception as error:
        if not reservation.final_directory.exists():
            _write(
                reservation.inprogress_directory / "failure_report.json",
                _bytes(
                    {
                        "run_id": RUN_ID,
                        "computation_status": "failed_closed",
                        "failure_stage": stage,
                        "exception_type": type(error).__name__,
                        "exception_message_sha256": hashlib.sha256(
                            str(error).encode("utf-8")
                        ).hexdigest(),
                        "scientific_increment": 0,
                        "training_performed": False,
                        "Tongji_accessed": False,
                    }
                ),
            )
            finalize_run(
                reservation,
                status="FAILED",
                details={
                    "computation_status": "failed_closed",
                    "failure_stage": stage,
                    "scientific_increment": 0,
                    "training_performed": False,
                    "Tongji_accessed": False,
                },
            )
        raise


if __name__ == "__main__":
    raise SystemExit(main())
