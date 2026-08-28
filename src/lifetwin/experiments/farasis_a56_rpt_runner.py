from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
from typing import Any, Mapping, Sequence

from lifetwin.data.farasis_rpt_observation_a56 import qualify_archive
from lifetwin.experiments.farasis_a56_rpt_lock import (
    LOCK,
    LOCK_RECEIPT,
    PROTOCOL,
    RUN_BASENAME,
    RUN_ID,
    canonical_json_bytes,
    sha256_file,
)
from lifetwin.experiments.run_reservation import (
    finalize_run,
    reserve_run,
    verify_finalized_run,
)


class FarasisA56RunError(RuntimeError):
    """Raised when the immutable A56 execution contract fails closed."""


def _read_object(path: Path) -> Mapping[str, Any]:
    payload = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(payload, Mapping):
        raise FarasisA56RunError(f"JSON object required: {path}")
    return payload


def _write_exclusive(path: Path, payload: bytes) -> None:
    with path.open("xb") as stream:
        stream.write(payload)
        stream.flush()
        os.fsync(stream.fileno())


def _write_jsonl_exclusive(path: Path, rows: list[dict[str, Any]]) -> None:
    with path.open("xb") as stream:
        for row in rows:
            stream.write(
                (
                    json.dumps(
                        row,
                        ensure_ascii=False,
                        sort_keys=True,
                        separators=(",", ":"),
                        allow_nan=False,
                    )
                    + "\n"
                ).encode("utf-8")
            )
        stream.flush()
        os.fsync(stream.fileno())


def _resolve(root: Path, recorded: str) -> Path:
    path = Path(recorded)
    return path if path.is_absolute() else root / path


def validate_preaccess_lock(root: Path) -> tuple[Mapping[str, Any], Mapping[str, Any]]:
    """Validate code/protocol bytes without opening any bound scientific input."""

    lock_path = root / LOCK
    receipt_path = root / LOCK_RECEIPT
    lock = _read_object(lock_path)
    receipt = _read_object(receipt_path)
    if (
        lock.get("run_id") != RUN_ID
        or lock.get("run_basename") != RUN_BASENAME
        or lock.get("status")
        != "locked_for_one_development_only_numeric_qualification_run"
    ):
        raise FarasisA56RunError("A56 implementation lock identity/status drifted")
    if receipt.get("implementation_lock_sha256") != sha256_file(lock_path):
        raise FarasisA56RunError("A56 receipt does not bind the implementation lock")
    if lock.get("protocol_sha256") != sha256_file(root / PROTOCOL):
        raise FarasisA56RunError("A56 protocol bytes drifted")
    for entry in lock.get("implementation_files", []):
        if not isinstance(entry, Mapping):
            raise FarasisA56RunError("A56 implementation entry is malformed")
        path = _resolve(root, str(entry.get("path", "")))
        if (
            not path.is_file()
            or path.stat().st_size != entry.get("size_bytes")
            or sha256_file(path) != entry.get("sha256")
        ):
            raise FarasisA56RunError(f"A56 implementation binding drifted: {path}")
    return lock, receipt


def _validate_bound_inputs_after_reservation(
    root: Path, lock: Mapping[str, Any]
) -> dict[str, dict[str, Any]]:
    actual: dict[str, dict[str, Any]] = {}
    for entry in lock.get("external_inputs", []):
        if not isinstance(entry, Mapping):
            raise FarasisA56RunError("A56 external-input entry is malformed")
        key = str(entry.get("key", ""))
        path = _resolve(root, str(entry.get("path", "")))
        record = {
            "path": str(entry.get("path", "")),
            "size_bytes": path.stat().st_size,
            "sha256": sha256_file(path),
        }
        if (
            record["size_bytes"] != entry.get("size_bytes")
            or record["sha256"] != entry.get("sha256")
        ):
            raise FarasisA56RunError(f"A56 external input drifted: {key}")
        actual[key] = record
    if set(actual) != {"rpt_archive", "readme", "compatibility_snapshot"}:
        raise FarasisA56RunError("A56 external-input set drifted")
    return actual


def _report(aggregate: Mapping[str, Any]) -> str:
    flow = aggregate["primary_flow"]
    gate = aggregate["support_gate"]
    return "\n".join(
        [
            "# Farasis A56 RPT-observation qualification",
            "",
            "This completed run is a development-only, source-specific endpoint-support diagnostic. "
            "It is not p100, physical-cycle L80, model training, LODO, or holdout validation.",
            "",
            f"- Total workbooks: {flow['total']}",
            f"- At risk after the fifth valid RPT: {flow['at_risk']}",
            f"- Interval events: {flow['interval_event']}",
            f"- Right censored: {flow['right_censored']}",
            f"- Reference incomplete: {flow['reference_incomplete']}",
            "- Already at/below threshold at or before RPT5: "
            f"{flow['already_failed_at_or_before_RPT5']}",
            f"- No post-landmark follow-up: {flow['no_post_landmark_followup']}",
            f"- Numerical support gate passed: {str(gate['passed']).lower()}",
            "",
            "Regardless of numerical support, current comparable/model-ready/holdout increments are all zero. "
            "A separate physical-cycle/EFC mapping, observation-process audit, and cross-source measurement "
            "harmonization gate are required before any V2 model use.",
            "",
        ]
    )


def execute_farasis_a56(
    workspace_root: Path,
    output_root: Path,
    *,
    stdout_path: Path,
    stderr_path: Path,
    argv: Sequence[str] | None = None,
) -> Path:
    root = workspace_root.resolve()
    output_root = output_root.resolve()
    lock, _receipt = validate_preaccess_lock(root)
    reservation = reserve_run(
        output_root,
        basename=RUN_BASENAME,
        run_id=RUN_ID,
        implementation_sha256=str(lock["implementation_bundle_sha256"]),
        protocol_sha256=str(lock["protocol_sha256"]),
        stdout_path=stdout_path,
        stderr_path=stderr_path,
        argv=argv,
        cwd=root,
    )
    stage = "post_reservation_input_identity_verification"
    try:
        actual_inputs = _validate_bound_inputs_after_reservation(root, lock)
        stage = "restricted_xlsx_numeric_qualification"
        archive_path = _resolve(root, actual_inputs["rpt_archive"]["path"])
        aggregate, ledger = qualify_archive(str(archive_path))
        stage = "payload_write"
        aggregate_path = reservation.inprogress_directory / "aggregate_qualification.json"
        ledger_path = reservation.inprogress_directory / "anonymous_endpoint_ledger.jsonl"
        report_path = reservation.inprogress_directory / "qualification_report.md"
        result_path = reservation.inprogress_directory / "result.json"
        _write_exclusive(aggregate_path, canonical_json_bytes(aggregate))
        _write_jsonl_exclusive(ledger_path, ledger)
        _write_exclusive(report_path, _report(aggregate).encode("utf-8"))
        result = {
            "schema_version": "lifetwin.farasis_a56.rpt_qualification.result.v1",
            "run_id": RUN_ID,
            "protocol_id": (
                "LIFETWIN_Q1_V2_1_A56_FARASIS_RPT_OBSERVATION_"
                "QUALIFICATION_20260827"
            ),
            "computation_status": "completed",
            "scientific_gate_status": (
                "source_specific_support_pass_measurement_coordinate_"
                "comparability_still_blocked"
                if aggregate["support_gate"]["passed"]
                else "source_specific_support_failed"
            ),
            "actual_bound_inputs": actual_inputs,
            "restricted_standard_library_xlsx_XML_deserialization_executed": True,
            "formulas_macros_or_external_links_executed": False,
            "anonymized_individual_endpoint_rows_exported": True,
            "raw_cell_ids_or_member_paths_exported": False,
            "raw_capacity_or_reference_values_exported": False,
            "training_or_model_selection_performed": False,
            "Tongji_accessed": False,
            "current_scientific_increments": aggregate["current_scientific_increments"],
            "aggregate_path": aggregate_path.name,
            "ledger_path": ledger_path.name,
            "report_path": report_path.name,
        }
        _write_exclusive(result_path, canonical_json_bytes(result))
        terminal = finalize_run(
            reservation,
            status="COMPLETE",
            details={
                "computation_status": "completed",
                "scientific_gate_status": result["scientific_gate_status"],
                "support_gate_passed": aggregate["support_gate"]["passed"],
                "current_comparable_increment": 0,
                "current_model_ready_increment": 0,
                "current_holdout_increment": 0,
                "training_performed": False,
                "Tongji_accessed": False,
            },
        )
        verify_finalized_run(terminal.parent)
        return terminal
    except Exception as error:
        if (
            not reservation.final_directory.exists()
            and not (
                reservation.inprogress_directory / "FINALIZE_STARTED.json"
            ).exists()
        ):
            failure = {
                "schema_version": "lifetwin.farasis_a56.rpt_qualification.failure.v1",
                "run_id": RUN_ID,
                "computation_status": "failed_closed",
                "scientific_gate_status": "not_evaluable_execution_failure",
                "failure_stage": stage,
                "exception_type": type(error).__name__,
                "exception_message_sha256": hashlib.sha256(
                    str(error).encode("utf-8")
                ).hexdigest(),
                "raw_exception_message_exported": False,
                "scientific_increment": 0,
                "training_performed": False,
                "Tongji_accessed": False,
            }
            _write_exclusive(
                reservation.inprogress_directory / "failure_report.json",
                canonical_json_bytes(failure),
            )
            finalize_run(
                reservation,
                status="FAILED",
                details={
                    "computation_status": "failed_closed",
                    "scientific_gate_status": "not_evaluable_execution_failure",
                    "failure_stage": stage,
                    "scientific_increment": 0,
                    "training_performed": False,
                    "Tongji_accessed": False,
                },
            )
        raise FarasisA56RunError(
            "A56 failed closed; inspect the immutable failure artifact"
        ) from error


__all__ = [
    "FarasisA56RunError",
    "execute_farasis_a56",
    "validate_preaccess_lock",
]
