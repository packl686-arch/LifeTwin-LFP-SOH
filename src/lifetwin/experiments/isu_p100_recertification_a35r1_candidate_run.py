"""Exactly-once ISU A35R1 delayed-entry development recertification runner."""

from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
from typing import Any, Mapping, Sequence

from lifetwin.data.isu_p100_recertification_a35r1_candidate import (
    EXPECTED_ITT_CELL_COUNT,
    RUN_BASENAME,
    RUN_ID,
    SOURCE_FAMILY_ID,
    derive_reproducible_pseudonym_key,
    load_isu_development_input,
    recertify_isu_development_input,
)
from lifetwin.data.snapshot_manifest import verify_snapshot_manifest
from lifetwin.experiments.run_reservation import (
    RunReservation,
    finalize_run,
    reserve_run,
    verify_finalized_run,
)


EFFECTIVE_MANIFEST_RELATIVE_PATH = Path("research/early_cycle_shift/q1_protocol_v2/PROTOCOL_V2_1_A35R1_EFFECTIVE_MANIFEST.json")
CURRENT_STATE_POINTER_RELATIVE_PATH = Path("research/early_cycle_shift/q1_v2_outputs/CURRENT_RESEARCH_STATE_POINTER.json")
SNAPSHOT_RELATIVE_PATH = Path("research/early_cycle_shift/ISU_ILCC_RAW_ARCHIVE_SNAPSHOT_V0.json")
INVENTORY_RELATIVE_PATH = Path("research/early_cycle_shift/ISU_ILCC_RAW_ARCHIVE_INVENTORY_V1.json")
IMPLEMENTATION_LOCK_RELATIVE_PATH = Path("research/early_cycle_shift/q1_protocol_v2/ISU_P100_RECERTIFICATION_IMPLEMENTATION_LOCK_A35R1_20260826.json")
RECEIPT_RELATIVE_PATH = Path("research/early_cycle_shift/q1_protocol_v2/ISU_P100_RECERTIFICATION_IMPLEMENTATION_LOCK_A35R1_RECEIPT_20260826.json")
SOURCE_ROOT = Path("D:/LFPData/ISU_ILCC_Figshare_v2_raw")


class IsuA35R1ExecutionError(RuntimeError):
    """Raised when the locked ISU run cannot proceed."""


def _sha(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def _read_json(path: Path) -> Mapping[str, Any]:
    if path.is_symlink() or not path.is_file():
        raise IsuA35R1ExecutionError(f"missing JSON: {path}")
    value = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(value, Mapping):
        raise IsuA35R1ExecutionError(f"JSON object required: {path}")
    return value


def _json_bytes(value: object) -> bytes:
    return (json.dumps(value, ensure_ascii=False, indent=2, sort_keys=True) + "\n").encode("utf-8")


def _write_exclusive(path: Path, payload: bytes) -> None:
    with path.open("xb") as stream:
        stream.write(payload)
        stream.flush()
        os.fsync(stream.fileno())


def _validate_state(root: Path) -> tuple[str, str, str, str]:
    effective_path = root / EFFECTIVE_MANIFEST_RELATIVE_PATH
    effective = _read_json(effective_path)
    if effective.get("status") != "effective" or effective.get("protocol_id") != "LIFETWIN_Q1_V2_1_A35R1_20260825":
        raise IsuA35R1ExecutionError("A35R1 effective protocol is not active")
    state_pointer = _read_json(root / CURRENT_STATE_POINTER_RELATIVE_PATH)
    target = state_pointer.get("current_state_json") or state_pointer.get("target_path")
    if not isinstance(target, str):
        raise IsuA35R1ExecutionError("current state pointer lacks target")
    state_path = (root / CURRENT_STATE_POINTER_RELATIVE_PATH).parent / target
    state = _read_json(state_path)
    inflight = state.get("in_flight_execution")
    if state.get("next_fixed_source") != SOURCE_FAMILY_ID or state.get("latest_completed_execution") != "MATR_P100_DELAYED_ENTRY_RECERTIFICATION_V2_1_A35R1_A1" or not isinstance(inflight, Mapping) or inflight.get("run_id") != RUN_ID or inflight.get("status") != "running":
        raise IsuA35R1ExecutionError("ISU is not the reserved next fixed source")
    return str(effective["effective_protocol_chain_sha256"]), _sha(effective_path), _sha(state_path), str(state_pointer.get("current_state_json"))


def _validate_lock(root: Path, *, chain: str, effective_sha: str) -> tuple[str, str, str]:
    lock_path = root / IMPLEMENTATION_LOCK_RELATIVE_PATH
    receipt_path = root / RECEIPT_RELATIVE_PATH
    lock = _read_json(lock_path)
    receipt = _read_json(receipt_path)
    lock_sha = _sha(lock_path)
    receipt_sha = _sha(receipt_path)
    if lock.get("status") != "locked_for_single_post_matr_isu_execution" or lock.get("source_family_id") != SOURCE_FAMILY_ID or lock.get("run_id") != RUN_ID:
        raise IsuA35R1ExecutionError("ISU lock identity/status drifted")
    if lock.get("effective_protocol_chain_sha256") != chain or lock.get("effective_manifest_sha256") != effective_sha:
        raise IsuA35R1ExecutionError("ISU lock does not bind current effective chain")
    if receipt.get("source_implementation_lock_sha256") != lock_sha or receipt.get("effective_protocol_chain_sha256") != chain:
        raise IsuA35R1ExecutionError("ISU receipt does not bind lock/current chain")
    bundle = lock.get("implementation_bundle_sha256")
    if not isinstance(bundle, str) or len(bundle) != 64:
        raise IsuA35R1ExecutionError("ISU implementation bundle digest missing")
    return lock_sha, receipt_sha, bundle


def _progress(current: int, total: int) -> None:
    if current == 1 or current % 10 == 0 or current == total:
        print(f"ISU_A35R1_MEMBER_DONE {current}/{total}", flush=True)


def _report(aggregate: Mapping[str, Any]) -> str:
    primary = aggregate["primary_support_gate"]
    return "\n".join([
        "# ISU-ILCC A35R1 sparse-RPT delayed-entry development recertification",
        "",
        "This is a development-only endpoint support recertification, not model performance or confirmation.",
        f"- ITT cells: {aggregate['ITT_physical_cell_count']}",
        f"- Primary at risk/events/right-censored: {primary['observed_at_risk']} / {primary['observed_interval_events']} / {primary['observed_right_censored']}",
        f"- Support gate: `{primary['scientific_support_gate_status']}`",
        "- Sparse two-sided p100 confirmation is delayed entry; the scoring contract conditions event/right-censor probability on S(E).",
        "- Planned schedule/CAR and measurement comparability remain unresolved; comparable/model-ready increment: 0 / 0.",
        "- Training, prediction commitment and holdout scoring: No-Go.",
        "",
    ])


def _publish(reservation: RunReservation, result: Any, *, chain: str, effective_sha: str, state_sha: str, lock_sha: str, receipt_sha: str, bundle_sha: str, snapshot_sha: str, inventory_sha: str) -> Path:
    directory = reservation.inprogress_directory
    _write_exclusive(directory / "prefix_inputs_development_only.jsonl", b"".join((json.dumps(row, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n").encode("utf-8") for row in result.prefix_records))
    _write_exclusive(directory / "cell_interval_endpoints_development_only.jsonl", b"".join((json.dumps(row, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n").encode("utf-8") for row in result.endpoint_records))
    _write_exclusive(directory / "aggregate_recertification.json", _json_bytes(result.aggregate))
    _write_exclusive(directory / "recertification_report.md", _report(result.aggregate).encode("utf-8"))
    manifest = {"schema_version": "lifetwin.isu_a35r1.recertification_manifest.v0.1", "run_id": RUN_ID, "source_family_id": SOURCE_FAMILY_ID, "evidence_role": result.aggregate["evidence_role"], "effective_protocol_chain_sha256": chain, "effective_manifest_sha256": effective_sha, "current_state_sha256": state_sha, "implementation_lock_sha256": lock_sha, "implementation_lock_receipt_sha256": receipt_sha, "implementation_bundle_sha256": bundle_sha, "snapshot_sha256": snapshot_sha, "inventory_sha256": inventory_sha, "plain_cell_identity_exported": False, "training_authorized": False, "prediction_commitment_authorized": False, "holdout_scoring_authorized": False, "scientific_support_gate_status": result.aggregate["primary_support_gate"]["scientific_support_gate_status"], "analysis_eligible_comparable_family_increment": 0, "model_ready_family_increment": 0}
    _write_exclusive(directory / "recertification_manifest.json", _json_bytes(manifest))
    terminal = finalize_run(reservation, status="COMPLETE", details={"computation_status": "completed", "scientific_support_gate_status": manifest["scientific_support_gate_status"], "ITT_cell_count": EXPECTED_ITT_CELL_COUNT, "analysis_eligible_comparable_family_increment": 0, "model_ready_family_increment": 0, "training_authorized": False, "holdout_scoring_authorized": False})
    verify_finalized_run(terminal.parent)
    return terminal


def execute_isu_a35r1(workspace_root: Path, output_root: Path, *, stdout_path: Path, stderr_path: Path, argv: Sequence[str] | None = None) -> Path:
    root = workspace_root.resolve()
    chain, effective_sha, state_sha, _state_name = _validate_state(root)
    lock_sha, receipt_sha, bundle_sha = _validate_lock(root, chain=chain, effective_sha=effective_sha)
    expected_output = (root / "research/early_cycle_shift/q1_v2_outputs").resolve()
    if output_root.resolve() != expected_output or not expected_output.is_dir():
        raise IsuA35R1ExecutionError("ISU output root is not canonical")
    reservation = reserve_run(expected_output, basename=RUN_BASENAME, run_id=RUN_ID, implementation_sha256=bundle_sha, protocol_sha256=chain, stdout_path=stdout_path, stderr_path=stderr_path, argv=argv, cwd=root)
    try:
        snapshot_path = root / SNAPSHOT_RELATIVE_PATH
        inventory_path = root / INVENTORY_RELATIVE_PATH
        snapshot = _read_json(snapshot_path)
        inventory = _read_json(inventory_path)
        snapshot_sha = _sha(snapshot_path)
        inventory_sha = _sha(inventory_path)
        lock = _read_json(root / IMPLEMENTATION_LOCK_RELATIVE_PATH)
        if lock.get("metadata_sha256", {}).get(SNAPSHOT_RELATIVE_PATH.as_posix()) != snapshot_sha or lock.get("metadata_sha256", {}).get(INVENTORY_RELATIVE_PATH.as_posix()) != inventory_sha:
            raise IsuA35R1ExecutionError("ISU metadata hashes drifted")
        verified = verify_snapshot_manifest(SOURCE_ROOT, snapshot)
        source = load_isu_development_input(verified["Cycling_json.zip"], verified["RPT_json.zip"], progress=_progress)
        pseudonym_key = derive_reproducible_pseudonym_key(protocol_chain_sha256=chain, snapshot_manifest_sha256=snapshot_sha, inventory_sha256=inventory_sha)
        result = recertify_isu_development_input(source, pseudonym_key=pseudonym_key)
        return _publish(reservation, result, chain=chain, effective_sha=effective_sha, state_sha=state_sha, lock_sha=lock_sha, receipt_sha=receipt_sha, bundle_sha=bundle_sha, snapshot_sha=snapshot_sha, inventory_sha=inventory_sha)
    except Exception as error:
        if not reservation.final_directory.exists() and not any((reservation.inprogress_directory / name).exists() for name in ("FINALIZE_STARTED.json", "PAYLOAD_MANIFEST.json")):
            _write_exclusive(reservation.inprogress_directory / "failure_report.json", _json_bytes({"schema_version": "lifetwin.isu_a35r1.failure.v0.1", "run_id": RUN_ID, "source_family_id": SOURCE_FAMILY_ID, "computation_status": "failed", "scientific_support_gate_status": "not_evaluable_execution_failure", "failure_stage": type(error).__name__, "exception_message": str(error), "training_authorized": False, "holdout_scoring_authorized": False}))
            finalize_run(reservation, status="FAILED", details={"computation_status": "failed", "scientific_support_gate_status": "not_evaluable_execution_failure", "exception_type": type(error).__name__})
        raise

