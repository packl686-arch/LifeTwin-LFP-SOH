"""Exactly-once MATR nominal-reference A2 forward recertification runner."""

from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
from typing import Any, Mapping, Sequence

from lifetwin.data.matr_p100_recertification_a35r1_candidate import load_matr_development_input, prefix_jsonl_bytes
from lifetwin.data.matr_p100_recertification_a35r1_nominal_a2_candidate import EXPECTED_ITT_CELL_COUNT, RUN_BASENAME, RUN_ID, SOURCE_FAMILY_ID, derive_reproducible_pseudonym_key, recertify_matr_nominal
from lifetwin.data.snapshot_manifest import verify_snapshot_manifest
from lifetwin.experiments.run_reservation import RunReservation, finalize_run, reserve_run, verify_finalized_run


ROOT = Path("research/early_cycle_shift")
OUT = ROOT / "q1_v2_outputs"
EFFECTIVE = ROOT / "q1_protocol_v2/PROTOCOL_V2_1_A35R1_EFFECTIVE_MANIFEST.json"
STATE_POINTER = OUT / "CURRENT_RESEARCH_STATE_POINTER.json"
SNAPSHOT = ROOT / "MATR_FASTCHARGE_SNAPSHOT_MANIFEST_V0.json"
ASSIGNMENT = ROOT / "MATR_CAMPAIGN_ASSIGNMENT_V0.csv"
LOCK = ROOT / "q1_protocol_v2/MATR_P100_RECERTIFICATION_IMPLEMENTATION_LOCK_A35R1_A2_20260826.json"
RECEIPT = ROOT / "q1_protocol_v2/MATR_P100_RECERTIFICATION_IMPLEMENTATION_LOCK_A35R1_A2_RECEIPT_20260826.json"
ERRATUM = ROOT / "q1_protocol_v2/PROTOCOL_V2_1_A35R1_MATR_REFERENCE_ERRATUM_A2_20260826.json"
SOURCE_ROOT = Path("D:/LFPData/FastCharge")


class MatrA2ExecutionError(RuntimeError):
    pass


def sha(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def read_json(path: Path) -> Mapping[str, Any]:
    value = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(value, Mapping):
        raise MatrA2ExecutionError(f"JSON object required: {path}")
    return value


def jb(value: object) -> bytes:
    return (json.dumps(value, ensure_ascii=False, indent=2, sort_keys=True) + "\n").encode("utf-8")


def write_exclusive(path: Path, data: bytes) -> None:
    with path.open("xb") as stream:
        stream.write(data); stream.flush(); os.fsync(stream.fileno())


def validate_state(root: Path) -> tuple[str, str, str]:
    effective = read_json(root / EFFECTIVE)
    pointer = read_json(root / STATE_POINTER)
    state = read_json(root / OUT / pointer["current_state_json"])
    if effective.get("status") != "effective" or state.get("state") != "A35R1_matr_a2_running" or state.get("next_fixed_run_id") != RUN_ID:
        raise MatrA2ExecutionError("MATR A2 requires the current one-time A2 running state")
    slot = state.get("in_flight_execution")
    if not isinstance(slot, Mapping) or slot.get("run_id") != RUN_ID or slot.get("status") != "running":
        raise MatrA2ExecutionError("MATR A2 running reservation is missing or mismatched")
    return str(effective["effective_protocol_chain_sha256"]), sha(root / EFFECTIVE), sha(root / OUT / pointer["current_state_json"])


def validate_lock(root: Path, *, chain: str, effective_sha: str) -> tuple[str, str, str]:
    lock = read_json(root / LOCK); receipt = read_json(root / RECEIPT)
    lock_sha = sha(root / LOCK); receipt_sha = sha(root / RECEIPT)
    if lock.get("status") != "locked_for_single_matr_nominal_reference_a2_execution" or lock.get("run_id") != RUN_ID or lock.get("reference_rule") != "frozen_nominal_1p1_Ah":
        raise MatrA2ExecutionError("MATR A2 lock identity/reference rule drifted")
    if lock.get("parent_effective_protocol_chain_sha256") != chain or lock.get("parent_effective_manifest_sha256") != effective_sha or receipt.get("source_implementation_lock_sha256") != lock_sha:
        raise MatrA2ExecutionError("MATR A2 lock does not bind parent chain")
    pending_state = root / OUT / "CURRENT_RESEARCH_STATE_V2_1_A35R1_MATR_A1_REFERENCE_INCONSISTENT_MATR_A2_PENDING_20260826.json"
    if lock.get("current_state_sha256") != sha(pending_state):
        raise MatrA2ExecutionError("MATR A2 lock parent state hash drifted")
    bundle = lock.get("implementation_bundle_sha256")
    if not isinstance(bundle, str) or len(bundle) != 64:
        raise MatrA2ExecutionError("MATR A2 bundle hash missing")
    return lock_sha, receipt_sha, bundle


def report(aggregate: Mapping[str, Any]) -> str:
    gate = aggregate["primary_support_gate"]
    return "\n".join(["# MATR A35R1 A2 nominal-reference recertification", "", "A2 is a forward reference-rule correction after A1 was found internally inconsistent; this is not model performance or confirmation.", f"- ITT: {aggregate['ITT_physical_cell_count']}", f"- Nominal reference: {aggregate['reference_capacity_Ah']} Ah ({aggregate['reference_rule']})", f"- Primary at-risk/events/right-censored: {gate['observed_at_risk']} / {gate['observed_interval_events']} / {gate['observed_right_censored']}", f"- Support gate: `{gate['scientific_support_gate_status']}`", "- Comparable/model-ready increment: 0 / 0; training and holdout: No-Go.", ""])


def publish(reservation: RunReservation, result: Any, *, chain: str, effective_sha: str, state_sha: str, lock_sha: str, receipt_sha: str, bundle_sha: str, snapshot_sha: str, assignment_sha: str, erratum_sha: str) -> Path:
    directory = reservation.inprogress_directory
    write_exclusive(directory / "prefix_inputs_development_only.jsonl", prefix_jsonl_bytes(result.prefix_records))
    write_exclusive(directory / "cell_interval_endpoints_development_only.jsonl", b"".join((json.dumps(row, sort_keys=True, separators=(",", ":")) + "\n").encode("utf-8") for row in result.endpoint_records))
    write_exclusive(directory / "aggregate_recertification.json", jb(result.aggregate))
    write_exclusive(directory / "recertification_report.md", report(result.aggregate).encode("utf-8"))
    manifest = {"schema_version": "lifetwin.matr_a35r1_nominal_a2.recertification_manifest.v0.1", "run_id": RUN_ID, "source_family_id": SOURCE_FAMILY_ID, "reference_rule": "frozen_nominal_1p1_Ah", "reference_erratum_sha256": erratum_sha, "parent_effective_protocol_chain_sha256": chain, "effective_manifest_sha256": effective_sha, "current_state_sha256": state_sha, "implementation_lock_sha256": lock_sha, "implementation_lock_receipt_sha256": receipt_sha, "implementation_bundle_sha256": bundle_sha, "snapshot_sha256": snapshot_sha, "assignment_sha256": assignment_sha, "execution_A1_preserved": True, "analysis_eligible_comparable_family_increment": 0, "model_ready_family_increment": 0, "training_authorized": False, "holdout_scoring_authorized": False}
    write_exclusive(directory / "recertification_manifest.json", jb(manifest))
    terminal = finalize_run(reservation, status="COMPLETE", details={"computation_status": "completed", "scientific_support_gate_status": result.aggregate["primary_support_gate"]["scientific_support_gate_status"], "ITT_cell_count": EXPECTED_ITT_CELL_COUNT, "reference_rule": "frozen_nominal_1p1_Ah", "analysis_eligible_comparable_family_increment": 0, "model_ready_family_increment": 0, "training_authorized": False, "holdout_scoring_authorized": False, "execution_A1_preserved": True})
    verify_finalized_run(terminal.parent)
    return terminal


def execute(root: Path, *, stdout_path: Path, stderr_path: Path, argv: Sequence[str] | None = None) -> Path:
    root = root.resolve()
    chain, effective_sha, state_sha = validate_state(root)
    lock_sha, receipt_sha, bundle_sha = validate_lock(root, chain=chain, effective_sha=effective_sha)
    reservation = reserve_run(root / OUT, basename=RUN_BASENAME, run_id=RUN_ID, implementation_sha256=bundle_sha, protocol_sha256=chain, stdout_path=stdout_path, stderr_path=stderr_path, argv=argv, cwd=root)
    try:
        snapshot_sha = sha(root / SNAPSHOT); assignment_sha = sha(root / ASSIGNMENT); erratum_sha = sha(root / ERRATUM)
        lock = read_json(root / LOCK)
        if lock.get("snapshot_sha256") != snapshot_sha or lock.get("assignment_sha256") != assignment_sha or lock.get("reference_rule_erratum_sha256") != erratum_sha:
            raise MatrA2ExecutionError("MATR A2 input metadata hashes drifted")
        snapshot = read_json(root / SNAPSHOT)
        verify_snapshot_manifest(SOURCE_ROOT, snapshot)
        source = load_matr_development_input(SOURCE_ROOT, root / ASSIGNMENT)
        key = derive_reproducible_pseudonym_key(protocol_chain_sha256=chain, snapshot_manifest_sha256=snapshot_sha, assignment_sha256=assignment_sha)
        result = recertify_matr_nominal(source, pseudonym_key=key)
        return publish(reservation, result, chain=chain, effective_sha=effective_sha, state_sha=state_sha, lock_sha=lock_sha, receipt_sha=receipt_sha, bundle_sha=bundle_sha, snapshot_sha=snapshot_sha, assignment_sha=assignment_sha, erratum_sha=erratum_sha)
    except Exception as error:
        if not reservation.final_directory.exists() and not any((reservation.inprogress_directory / name).exists() for name in ("FINALIZE_STARTED.json", "PAYLOAD_MANIFEST.json")):
            write_exclusive(reservation.inprogress_directory / "failure_report.json", jb({"run_id": RUN_ID, "computation_status": "failed", "scientific_support_gate_status": "not_evaluable_execution_failure", "exception_type": type(error).__name__, "exception_message": str(error), "execution_A1_preserved": True}))
            finalize_run(reservation, status="FAILED", details={"computation_status": "failed", "scientific_support_gate_status": "not_evaluable_execution_failure", "exception_type": type(error).__name__, "execution_A1_preserved": True})
        raise
