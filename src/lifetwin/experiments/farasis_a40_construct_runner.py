from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any, Mapping, Sequence

from lifetwin.experiments.farasis_a37_source_lock import sha
from lifetwin.experiments.farasis_a40_construct_lock import LOCK, LOCK_RECEIPT, RUN_BASENAME, RUN_ID
from lifetwin.experiments.run_reservation import finalize_run, reserve_run, verify_finalized_run


class FarasisA40ConstructError(RuntimeError):
    pass


def _json_bytes(value: object) -> bytes:
    return (json.dumps(value, ensure_ascii=False, indent=2, sort_keys=True) + "\n").encode("utf-8")


def _write_exclusive(path: Path, payload: bytes) -> None:
    with path.open("xb") as stream:
        stream.write(payload); stream.flush(); os.fsync(stream.fileno())


def _read_json(path: Path) -> Mapping[str, Any]:
    value = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(value, Mapping):
        raise FarasisA40ConstructError(f"JSON object required: {path}")
    return value


def execute_farasis_a40_construct_audit(workspace_root: Path, output_root: Path, *, stdout_path: Path, stderr_path: Path, argv: Sequence[str] | None = None) -> Path:
    root = workspace_root.resolve(); output_root = output_root.resolve()
    lock = _read_json(root / LOCK); receipt = _read_json(root / LOCK_RECEIPT)
    if lock.get("run_id") != RUN_ID or lock.get("status") != "locked_for_single_metadata_construct_audit":
        raise FarasisA40ConstructError("A40 lock identity/status drifted")
    if receipt.get("source_implementation_lock_sha256") != sha(root / LOCK):
        raise FarasisA40ConstructError("A40 receipt does not bind lock")
    a39_path = root / "research/early_cycle_shift/q1_v2_outputs/farasis39a1/coordinate_audit_aggregate.json"
    a39 = _read_json(a39_path)
    reservation = reserve_run(output_root, basename=RUN_BASENAME, run_id=RUN_ID, implementation_sha256=str(lock["implementation_bundle_sha256"]), protocol_sha256=str(lock["overlay_manifest_sha256"]), stdout_path=stdout_path, stderr_path=stderr_path, argv=argv, cwd=root)
    try:
        aggregate = a39.get("cell_type_aggregate", {})
        blocked = sum(1 for value in aggregate.values() if isinstance(value, Mapping) and value.get("coordinate_candidate_status") == "blocked_nonmonotonic_or_missing")
        decision = {
            "physical_cycle_route": "excluded_from_current_p100_main_analysis",
            "efc_time_route": "separate_future_route_not_activated",
            "basis": "A39 selected representatives expose no explicit cycle-index field in the frozen footer schema and all eight candidate coordinate diagnostics are blocked; net_thrgh_ah is signed/nonmonotonic and step_no/time_stamp are not proven physical cycle indices.",
            "blocked_representative_count": blocked,
            "raw_archive_payload_opened_by_A40": False,
            "workbook_opened_by_A40": False,
            "individual_rows_persisted": False,
            "endpoint_events_created": False,
            "support_or_model_count_increment": 0,
            "training_authorized": False,
        }
        payload = {"schema_version": "lifetwin.farasis_a40.measurement_construct.aggregate.v0.1", "run_id": RUN_ID, "source_family_id": "FARASIS_COMMERCIAL_NMC", "computation_status": "completed", "decision": decision, "A39_aggregate_sha256": sha(a39_path), "interpretation": "metadata construct decision only; Farasis is excluded from current physical-cycle/p100 main analysis and no EFC/time route is activated"}
        _write_exclusive(reservation.inprogress_directory / "measurement_construct_decision.json", _json_bytes(payload))
        _write_exclusive(reservation.inprogress_directory / "measurement_construct_report.md", b"# Farasis A40 measurement construct gate\n\nPhysical-cycle/p100 route excluded; EFC/time is a separate unactivated route. No payload or workbook was opened.\n")
        terminal = finalize_run(reservation, status="COMPLETE", details={"computation_status": "completed", "scientific_support_gate_status": "not_evaluated_construct_decision", "support_or_model_count_increment": 0, "individual_rows_persisted": False, "training_authorized": False})
        verify_finalized_run(terminal.parent)
        return terminal
    except Exception as error:
        if not reservation.final_directory.exists() and not any((reservation.inprogress_directory / name).exists() for name in ("FINALIZE_STARTED.json", "PAYLOAD_MANIFEST.json")):
            _write_exclusive(reservation.inprogress_directory / "failure_report.json", _json_bytes({"schema_version": "lifetwin.farasis_a40.construct.failure.v0.1", "run_id": RUN_ID, "computation_status": "failed", "scientific_support_gate_status": "not_evaluable_execution_failure", "failure_stage": type(error).__name__, "exception_message": str(error), "support_or_model_count_increment": 0}))
            finalize_run(reservation, status="FAILED", details={"computation_status": "failed", "scientific_support_gate_status": "not_evaluable_execution_failure", "support_or_model_count_increment": 0})
        raise
