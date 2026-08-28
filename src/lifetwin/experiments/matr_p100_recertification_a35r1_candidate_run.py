"""Exactly-once MATR A35R1 development recertification runner."""

from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
from typing import Any, Mapping, Sequence

from lifetwin.data.matr_p100_recertification_a35r1_candidate import (
    EXPECTED_ITT_CELL_COUNT,
    RUN_BASENAME,
    RUN_ID,
    SOURCE_FAMILY_ID,
    derive_reproducible_pseudonym_key,
    load_matr_development_input,
    prefix_jsonl_bytes,
    recertify_matr_development_input,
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
SNAPSHOT_MANIFEST_RELATIVE_PATH = Path("research/early_cycle_shift/MATR_FASTCHARGE_SNAPSHOT_MANIFEST_V0.json")
ASSIGNMENT_RELATIVE_PATH = Path("research/early_cycle_shift/MATR_CAMPAIGN_ASSIGNMENT_V0.csv")
SOURCE_ROOT_DECLARED = Path("D:/LFPData/FastCharge")
IMPLEMENTATION_LOCK_RELATIVE_PATH = Path("research/early_cycle_shift/q1_protocol_v2/MATR_P100_RECERTIFICATION_IMPLEMENTATION_LOCK_A35R1_20260826.json")
RECEIPT_RELATIVE_PATH = Path("research/early_cycle_shift/q1_protocol_v2/MATR_P100_RECERTIFICATION_IMPLEMENTATION_LOCK_A35R1_RECEIPT_20260826.json")
CLI_ERRATUM_RELATIVE_PATH = Path("research/early_cycle_shift/q1_protocol_v2/MATR_P100_RECERTIFICATION_SOURCE_LOCK_CLI_ERRATUM_A35R1_20260826.json")
EXECUTION_CLI_RELATIVE_PATH = Path("scripts/recertify_matr_p100_a35r1_candidate.py")
SOURCE_ROOT = SOURCE_ROOT_DECLARED


class MatrA35R1ExecutionError(RuntimeError):
    """Raised when the locked MATR run cannot proceed."""


def _sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def _read_json(path: Path) -> Mapping[str, Any]:
    if path.is_symlink() or not path.is_file():
        raise MatrA35R1ExecutionError(f"missing JSON: {path}")
    value = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(value, Mapping):
        raise MatrA35R1ExecutionError(f"JSON object required: {path}")
    return value


def _validate_state(root: Path) -> tuple[Mapping[str, Any], str, str, str]:
    effective_path = root / EFFECTIVE_MANIFEST_RELATIVE_PATH
    effective = _read_json(effective_path)
    if effective.get("status") != "effective" or effective.get("protocol_id") != "LIFETWIN_Q1_V2_1_A35R1_20260825":
        raise MatrA35R1ExecutionError("A35R1 effective manifest is not active")
    if effective.get("fixed_source_order") != ["MICHIGAN_BATTERY_LAB_NMC", SOURCE_FAMILY_ID, "UCONN_ISU_ILCC_AGING"]:
        raise MatrA35R1ExecutionError("A35R1 fixed source order drifted")
    if effective.get("training_authorized") is not False or effective.get("holdout_numeric_access_authorized") is not False or effective.get("holdout_scoring_authorized") is not False:
        raise MatrA35R1ExecutionError("A35R1 permissions drifted")
    state_pointer = _read_json(root / CURRENT_STATE_POINTER_RELATIVE_PATH)
    target = state_pointer.get("target_path") or state_pointer.get("current_state_json")
    if not isinstance(target, str):
        raise MatrA35R1ExecutionError("current research-state pointer lacks target")
    state = _read_json((root / CURRENT_STATE_POINTER_RELATIVE_PATH).parent / target)
    latest = state.get("latest_completed_execution")
    latest_id = latest.get("run_id") if isinstance(latest, Mapping) else latest
    inflight = state.get("in_flight_execution")
    if state.get("next_fixed_source") != SOURCE_FAMILY_ID or latest_id != "MICHIGAN_P100_DELAYED_ENTRY_RECERTIFICATION_V2_1_A35R1_A1" or not isinstance(inflight, Mapping) or inflight.get("run_id") != RUN_ID or inflight.get("status") != "running":
        raise MatrA35R1ExecutionError("MATR is not the next fixed source in a clean state")
    chain = str(effective["effective_protocol_chain_sha256"])
    if len(chain) != 64:
        raise MatrA35R1ExecutionError("effective protocol chain is invalid")
    return effective, chain, _sha256_file(effective_path), _sha256_file((root / CURRENT_STATE_POINTER_RELATIVE_PATH).parent / Path(target))


def _validate_lock(root: Path, *, effective_sha256: str, chain_sha256: str) -> tuple[str, str, str]:
    lock_path = root / IMPLEMENTATION_LOCK_RELATIVE_PATH
    receipt_path = root / RECEIPT_RELATIVE_PATH
    lock = _read_json(lock_path)
    receipt = _read_json(receipt_path)
    lock_sha = _sha256_file(lock_path)
    receipt_sha = _sha256_file(receipt_path)
    if lock.get("status") != "locked_for_single_post_michigan_matr_execution" or lock.get("source_family_id") != SOURCE_FAMILY_ID or lock.get("run_id") != RUN_ID:
        raise MatrA35R1ExecutionError("MATR source lock identity/status drifted")
    if lock.get("effective_protocol_chain_sha256") != chain_sha256 or lock.get("effective_manifest_sha256") != effective_sha256:
        raise MatrA35R1ExecutionError("MATR source lock does not bind current effective chain")
    if receipt.get("source_implementation_lock_sha256") != lock_sha or receipt.get("effective_protocol_chain_sha256") != chain_sha256:
        raise MatrA35R1ExecutionError("MATR receipt does not bind lock/current chain")
    erratum = _read_json(root / CLI_ERRATUM_RELATIVE_PATH)
    cli_path = root / EXECUTION_CLI_RELATIVE_PATH
    runner_path = Path(__file__).resolve()
    if erratum.get("superseded_lock_sha256") != lock_sha or erratum.get("execution_cli_path") != EXECUTION_CLI_RELATIVE_PATH.as_posix() or erratum.get("execution_cli_sha256") != _sha256_file(cli_path) or erratum.get("runner_path") != "src/lifetwin/experiments/matr_p100_recertification_a35r1_candidate_run.py" or erratum.get("runner_sha256") != _sha256_file(runner_path):
        raise MatrA35R1ExecutionError("MATR execution CLI erratum does not bind current bytes")
    bundle = lock.get("implementation_bundle_sha256")
    if not isinstance(bundle, str) or len(bundle) != 64:
        raise MatrA35R1ExecutionError("MATR implementation bundle digest missing")
    return lock_sha, receipt_sha, bundle


def _write_exclusive(path: Path, data: bytes) -> None:
    with path.open("xb") as stream:
        stream.write(data)
        stream.flush()
        os.fsync(stream.fileno())


def _json_bytes(value: object) -> bytes:
    return (json.dumps(value, ensure_ascii=False, indent=2, sort_keys=True) + "\n").encode("utf-8")


def _report(aggregate: Mapping[str, Any]) -> str:
    primary = aggregate["primary_support_gate"]
    return "\n".join([
        "# MATR A35R1 p100 delayed-entry development recertification",
        "",
        "This is a post-result mechanical development recertification, not model performance or confirmation.",
        f"- ITT cells: {aggregate['ITT_physical_cell_count']}",
        f"- Primary at risk/events: {primary['observed_at_risk']} / {primary['observed_interval_events']}",
        f"- Support gate: `{primary['scientific_support_gate_status']}`",
        "- Planned inspection schedule/CAR: not established by this adapter",
        "- Comparable/model-ready increment: 0 / 0",
        "- Training, prediction commitment and holdout scoring: No-Go",
        "",
    ])


def _publish(reservation: RunReservation, result: Any, *, chain: str, effective_sha: str, state_sha: str, lock_sha: str, receipt_sha: str, bundle_sha: str, snapshot_sha: str, assignment_sha: str) -> Path:
    directory = reservation.inprogress_directory
    _write_exclusive(directory / "prefix_inputs_development_only.jsonl", prefix_jsonl_bytes(result.prefix_records))
    _write_exclusive(directory / "cell_interval_endpoints_development_only.jsonl", b"".join((json.dumps(row, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n").encode("utf-8") for row in result.endpoint_records))
    _write_exclusive(directory / "aggregate_recertification.json", _json_bytes(result.aggregate))
    _write_exclusive(directory / "recertification_report.md", _report(result.aggregate).encode("utf-8"))
    manifest = {
        "schema_version": "lifetwin.matr_a35r1.recertification_manifest.v0.1",
        "run_id": RUN_ID,
        "source_family_id": SOURCE_FAMILY_ID,
        "evidence_role": "post_result_mechanical_development_recertification_not_confirmation",
        "effective_protocol_chain_sha256": chain,
        "effective_manifest_sha256": effective_sha,
        "current_state_sha256": state_sha,
        "implementation_lock_sha256": lock_sha,
        "implementation_lock_receipt_sha256": receipt_sha,
        "implementation_bundle_sha256": bundle_sha,
        "snapshot_manifest_sha256": snapshot_sha,
        "assignment_sha256": assignment_sha,
        "plain_cell_identity_exported": False,
        "training_authorized": False,
        "prediction_commitment_authorized": False,
        "holdout_scoring_authorized": False,
        "scientific_support_gate_status": result.aggregate["primary_support_gate"]["scientific_support_gate_status"],
        "analysis_eligible_comparable_family_increment": 0,
        "model_ready_family_increment": 0,
    }
    _write_exclusive(directory / "recertification_manifest.json", _json_bytes(manifest))
    terminal = finalize_run(reservation, status="COMPLETE", details={
        "computation_status": "completed",
        "scientific_support_gate_status": manifest["scientific_support_gate_status"],
        "ITT_cell_count": EXPECTED_ITT_CELL_COUNT,
        "analysis_eligible_comparable_family_increment": 0,
        "model_ready_family_increment": 0,
        "training_authorized": False,
        "holdout_scoring_authorized": False,
    })
    verify_finalized_run(terminal.parent)
    return terminal


def execute_matr_a35r1(workspace_root: Path, output_root: Path, *, stdout_path: Path, stderr_path: Path, argv: Sequence[str] | None = None) -> Path:
    root = workspace_root.resolve()
    effective, chain, effective_sha, state_sha = _validate_state(root)
    lock_sha, receipt_sha, bundle_sha = _validate_lock(root, effective_sha256=effective_sha, chain_sha256=chain)
    output = output_root.resolve()
    expected_output = (root / "research/early_cycle_shift/q1_v2_outputs").resolve()
    if output != expected_output or not output.is_dir():
        raise MatrA35R1ExecutionError("MATR output root is not canonical")
    reservation = reserve_run(output, basename=RUN_BASENAME, run_id=RUN_ID, implementation_sha256=bundle_sha, protocol_sha256=chain, stdout_path=stdout_path, stderr_path=stderr_path, argv=argv, cwd=root)
    try:
        snapshot_path = root / SNAPSHOT_MANIFEST_RELATIVE_PATH
        assignment_path = root / ASSIGNMENT_RELATIVE_PATH
        snapshot = _read_json(snapshot_path)
        snapshot_sha = _sha256_file(snapshot_path)
        assignment_sha = _sha256_file(assignment_path)
        lock = _read_json(root / IMPLEMENTATION_LOCK_RELATIVE_PATH)
        if lock.get("snapshot_manifest_sha256") != snapshot_sha or lock.get("assignment_sha256") != assignment_sha:
            raise MatrA35R1ExecutionError("MATR input metadata hashes drifted")
        # This is the first operation that authenticates/opens the external source.
        verify_snapshot_manifest(SOURCE_ROOT, snapshot)
        pseudonym_key = derive_reproducible_pseudonym_key(protocol_chain_sha256=chain, snapshot_manifest_sha256=snapshot_sha, assignment_sha256=assignment_sha)
        source = load_matr_development_input(SOURCE_ROOT, assignment_path)
        result = recertify_matr_development_input(source, pseudonym_key=pseudonym_key)
        return _publish(reservation, result, chain=chain, effective_sha=effective_sha, state_sha=state_sha, lock_sha=lock_sha, receipt_sha=receipt_sha, bundle_sha=bundle_sha, snapshot_sha=snapshot_sha, assignment_sha=assignment_sha)
    except Exception as error:
        if not reservation.final_directory.exists() and not any((reservation.inprogress_directory / name).exists() for name in ("FINALIZE_STARTED.json", "PAYLOAD_MANIFEST.json")):
            failure = {"schema_version": "lifetwin.matr_a35r1.failure.v0.1", "run_id": RUN_ID, "source_family_id": SOURCE_FAMILY_ID, "computation_status": "failed", "scientific_support_gate_status": "not_evaluable_execution_failure", "failure_stage": type(error).__name__, "training_authorized": False, "holdout_scoring_authorized": False}
            _write_exclusive(reservation.inprogress_directory / "failure_report.json", _json_bytes(failure))
            finalize_run(reservation, status="FAILED", details={"computation_status": "failed", "scientific_support_gate_status": "not_evaluable_execution_failure", "exception_type": type(error).__name__})
        raise
