from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
import shutil

import pytest

from lifetwin.data.michigan_p100_recertification_a35r1_candidate import (
    EXPECTED_ITT_CELL_COUNT,
    RUN_BASENAME,
    RUN_ID,
    MichiganCellSeries,
    MichiganDevelopmentInput,
    derive_reproducible_pseudonym_key,
    recertify_michigan_development_input,
)
from lifetwin.data.multi_source_left_truncation import CapacityObservation
from lifetwin.experiments import run_reservation
from lifetwin.experiments import (
    michigan_p100_recertification_a35r1_candidate_run as candidate_runner,
)
from lifetwin.experiments.michigan_p100_recertification_a35r1_candidate_run import (
    ACTIVATION_LOCK_RELATIVE_PATH,
    CAPACITY_INPUT_RELATIVE_PATH,
    CAPACITY_INPUT_SHA256,
    CELL_INPUT_RELATIVE_PATH,
    CELL_INPUT_SHA256,
    CURRENT_RESEARCH_STATE_POINTER_RELATIVE_PATH,
    CURRENT_STATE_TRANSACTION_POINTER_RELATIVE_PATH,
    CURRENT_STATUS_RELATIVE_PATH,
    EFFECTIVE_MANIFEST_RELATIVE_PATH,
    ENDPOINT_RECERTIFICATION_CURRENT_POINTER_RELATIVE_PATH,
    EXECUTION_STATUS_CURRENT_POINTER_RELATIVE_PATH,
    EXPECTED_PROTOCOL_ID,
    EXPECTED_SOURCE_ORDER,
    FROZEN_SYNTHETIC_TEST_BASETEMP,
    IMPLEMENTATION_LOCK_RELATIVE_PATH,
    IMPLEMENTATION_PATHS,
    PROTOCOL_CURRENT_POINTER_RELATIVE_PATH,
    PRODUCER_REASON_EVIDENCE_RELATIVE_PATH,
    PROTOCOL_WIDE_IMPLEMENTATION_LOCK_RELATIVE_PATH,
    SOURCE_GATE_CURRENT_POINTER_RELATIVE_PATH,
    TEST_PATHS,
    MichiganA35R1ExecutionGateError,
    _implementation_bundle_sha256,
    execute_michigan_a35r1,
    publish_reserved_candidate_result,
    validate_canonical_output_root,
    validate_future_a35r1_michigan_authority,
    validate_output_path_budget,
)
from lifetwin.experiments.michigan_a35r1_source_lock import (
    RECEIPT_TOOL_PATHS,
    build_michigan_a35r1_source_lock_plan,
)


REPOSITORY_ROOT = Path(__file__).resolve().parents[1]
PSEUDONYM_KEY = derive_reproducible_pseudonym_key(
    effective_protocol_chain_sha256="a" * 64,
    capacity_input_sha256="e" * 64,
    cell_input_sha256="f" * 64,
)


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def _write_json(path: Path, value: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(value, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )


def _synthetic_source() -> MichiganDevelopmentInput:
    cells = []
    for index in range(EXPECTED_ITT_CELL_COUNT):
        observations = tuple(
            CapacityObservation(
                coordinate,
                0.79 if coordinate == 101 else 0.78 if coordinate == 102 else 1.0,
            )
            for coordinate in range(1, 103)
        )
        cells.append(
            MichiganCellSeries(
                physical_cell_id=f"SYNTHETIC-{index:03d}",
                observations=observations,
            )
        )
    return MichiganDevelopmentInput(cells=tuple(cells))


def _future_authority_fixture(root: Path) -> tuple[Path, Path]:
    for relative in (
        *IMPLEMENTATION_PATHS,
        *TEST_PATHS,
        *RECEIPT_TOOL_PATHS,
        PRODUCER_REASON_EVIDENCE_RELATIVE_PATH,
    ):
        target = root / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(REPOSITORY_ROOT / relative, target)
    chain = "a" * 64
    activation_token = "9" * 64
    effective = {
        "schema_version": "lifetwin.a35r1.effective_manifest.v1",
        "status": "effective",
        "protocol_id": EXPECTED_PROTOCOL_ID,
        "effective_protocol_chain_sha256": chain,
        "activation_commit_token": activation_token,
        "activation_requires_matching_CURRENT_STATE_TRANSACTION_POINTER": True,
        "activation_lock_path": ACTIVATION_LOCK_RELATIVE_PATH.as_posix(),
        "activation_lock_must_be_absent_for_effective_evidence_or_source_execution": True,
        "standalone_manifest_is_not_activation_evidence": True,
        "fixed_source_order": list(EXPECTED_SOURCE_ORDER),
        "run_ids": {SOURCE: RUN_ID for SOURCE in EXPECTED_SOURCE_ORDER},
        "source_specific_implementation_lock_required_before_execution": True,
        "source_endpoint_recertification_execution_authorized": True,
        "training_authorized": False,
        "prediction_commitment_authorized": False,
        "holdout_numeric_access_authorized": False,
        "holdout_scoring_authorized": False,
    }
    effective_path = root / EFFECTIVE_MANIFEST_RELATIVE_PATH
    _write_json(effective_path, effective)
    protocol_wide_lock_path = root / PROTOCOL_WIDE_IMPLEMENTATION_LOCK_RELATIVE_PATH
    _write_json(
        protocol_wide_lock_path,
        {
            "status": "protocol_wide_methods_locked_after_effective_chain",
            "effective_protocol_chain_sha256": chain,
            "source_specific_adapter_lock_required_before_each_source_execution": True,
            "source_adapter_runner_or_real_data_execution_locked_here": False,
            "training_authorized": False,
            "holdout_access_or_scoring_authorized": False,
        },
    )

    output = root / "research/early_cycle_shift/q1_v2_outputs"
    research_state_name = "CURRENT_RESEARCH_STATE_A35R1_TEST.json"
    execution_state_name = "CURRENT_EXECUTION_STATE_A35R1_TEST.json"
    endpoint_state_name = "CURRENT_ENDPOINT_STATE_A35R1_TEST.json"
    research_state_path = output / research_state_name
    execution_state_path = output / execution_state_name
    endpoint_state_path = output / endpoint_state_name
    _write_json(
        research_state_path,
        {
            "effective_protocol_id": EXPECTED_PROTOCOL_ID,
            "effective_protocol_chain_sha256": chain,
            "state": "A35R1_effective_development_recertification_ready_not_started",
            "in_flight_execution": None,
            "next_fixed_source": EXPECTED_SOURCE_ORDER[0],
        },
    )
    _write_json(
        execution_state_path,
        {
            "effective_protocol_id": EXPECTED_PROTOCOL_ID,
            "effective_protocol_chain_sha256": chain,
            "execution_status": "ready_not_started",
            "in_flight_execution": None,
            "fixed_source_order": list(EXPECTED_SOURCE_ORDER),
            "run_ids": {source: RUN_ID for source in EXPECTED_SOURCE_ORDER},
        },
    )
    _write_json(
        endpoint_state_path,
        {
            "effective_protocol_id": EXPECTED_PROTOCOL_ID,
            "effective_protocol_chain_sha256": chain,
            "source_status": {
                source: "pending_not_started" for source in EXPECTED_SOURCE_ORDER
            },
        },
    )
    current_status_path = root / CURRENT_STATUS_RELATIVE_PATH
    current_status_path.parent.mkdir(parents=True, exist_ok=True)
    current_status_path.write_text("A35R1 synthetic current status\n", encoding="utf-8")
    source_pointer_path = root / SOURCE_GATE_CURRENT_POINTER_RELATIVE_PATH
    _write_json(source_pointer_path, {"status": "synthetic_bound_source_gate"})

    def state_pointer(state_name: str, state_path: Path, state_key: str) -> dict:
        return {
            "schema_version": "synthetic.current.pointer.v1",
            state_key: state_name,
            "sha256": {state_name: _sha256(state_path)},
        }

    research_pointer_path = root / CURRENT_RESEARCH_STATE_POINTER_RELATIVE_PATH
    execution_pointer_path = root / EXECUTION_STATUS_CURRENT_POINTER_RELATIVE_PATH
    endpoint_pointer_path = (
        root / ENDPOINT_RECERTIFICATION_CURRENT_POINTER_RELATIVE_PATH
    )
    _write_json(
        research_pointer_path,
        state_pointer(research_state_name, research_state_path, "current_state_json"),
    )
    _write_json(
        execution_pointer_path,
        state_pointer(
            execution_state_name, execution_state_path, "current_status_json"
        ),
    )
    _write_json(
        endpoint_pointer_path,
        state_pointer(endpoint_state_name, endpoint_state_path, "current_status_json"),
    )
    protocol_pointer_path = root / PROTOCOL_CURRENT_POINTER_RELATIVE_PATH
    _write_json(
        protocol_pointer_path,
        {
            "effective_protocol_id": EXPECTED_PROTOCOL_ID,
            "effective_protocol_chain_sha256": chain,
            "effective_manifest": EFFECTIVE_MANIFEST_RELATIVE_PATH.name,
            "effective_manifest_sha256": _sha256(effective_path),
            "implementation_lock": (
                PROTOCOL_WIDE_IMPLEMENTATION_LOCK_RELATIVE_PATH.name
            ),
            "implementation_lock_sha256": _sha256(protocol_wide_lock_path),
            "activation_commit_token": activation_token,
            "activation_requires_matching_CURRENT_STATE_TRANSACTION_POINTER": True,
            "source_endpoint_recertification_execution_authorized": True,
            "training_authorized": False,
            "prediction_commitment_authorized": False,
            "holdout_numeric_access_or_scoring_authorized": False,
        },
    )
    current_files = {
        relative.as_posix(): _sha256(root / relative)
        for relative in (
            PROTOCOL_CURRENT_POINTER_RELATIVE_PATH,
            CURRENT_RESEARCH_STATE_POINTER_RELATIVE_PATH,
            EXECUTION_STATUS_CURRENT_POINTER_RELATIVE_PATH,
            ENDPOINT_RECERTIFICATION_CURRENT_POINTER_RELATIVE_PATH,
            CURRENT_STATUS_RELATIVE_PATH,
        )
    }
    immutable_paths = (
        EFFECTIVE_MANIFEST_RELATIVE_PATH,
        PROTOCOL_WIDE_IMPLEMENTATION_LOCK_RELATIVE_PATH,
        Path("research/early_cycle_shift/q1_v2_outputs") / research_state_name,
        Path("research/early_cycle_shift/q1_v2_outputs") / execution_state_name,
        Path("research/early_cycle_shift/q1_v2_outputs") / endpoint_state_name,
    )
    transaction_manifest_path = output / "A35R1_TEST_TRANSACTION.json"
    _write_json(
        transaction_manifest_path,
        {
            "transaction_status": "prepared_payload_not_commit_marker",
            "protocol_id": EXPECTED_PROTOCOL_ID,
            "effective_protocol_chain_sha256": chain,
            "activation_commit_token": activation_token,
            "activation_lock_path": ACTIVATION_LOCK_RELATIVE_PATH.as_posix(),
            "activation_lock_must_be_absent_for_effective_evidence_or_source_execution": True,
            "current_pointer_candidate_sha256": current_files,
            "immutable_output_sha256": {
                relative.as_posix(): _sha256(root / relative)
                for relative in immutable_paths
            },
            "commit_pointer_must_be_written_last": True,
        },
    )
    transaction_pointer_path = root / CURRENT_STATE_TRANSACTION_POINTER_RELATIVE_PATH
    _write_json(
        transaction_pointer_path,
        {
            "schema_version": "lifetwin.current_state_transaction_pointer.v1",
            "commit_status": "committed",
            "commit_pointer_written_last": True,
            "protocol_id": EXPECTED_PROTOCOL_ID,
            "effective_protocol_chain_sha256": chain,
            "activation_commit_token": activation_token,
            "activation_lock_path": ACTIVATION_LOCK_RELATIVE_PATH.as_posix(),
            "activation_lock_must_be_absent_for_effective_evidence_or_source_execution": True,
            "transaction_manifest": transaction_manifest_path.name,
            "transaction_manifest_sha256": _sha256(transaction_manifest_path),
            "current_files_sha256": current_files,
            "source_gate_pointer_sha256": _sha256(source_pointer_path),
        },
    )
    implementation_files = [
        {"path": relative.as_posix(), "sha256": _sha256(root / relative)}
        for relative in IMPLEMENTATION_PATHS
    ]
    test_files = [
        {"path": relative.as_posix(), "sha256": _sha256(root / relative)}
        for relative in TEST_PATHS
    ]
    lock = {
        "schema_version": (
            "lifetwin.michigan_p100_recertification.a35r1.implementation_lock.v0.1"
        ),
        "status": "locked_after_A35R1_effective_chain",
        "source_family_id": "MICHIGAN_BATTERY_LAB_NMC",
        "execution_order": 1,
        "run_id": RUN_ID,
        "run_basename": RUN_BASENAME,
        "effective_protocol": {
            "manifest_path": EFFECTIVE_MANIFEST_RELATIVE_PATH.as_posix(),
            "manifest_sha256": _sha256(effective_path),
            "effective_protocol_chain_sha256": chain,
        },
        "activation_transaction": {
            "protocol_current_pointer_path": (
                PROTOCOL_CURRENT_POINTER_RELATIVE_PATH.as_posix()
            ),
            "protocol_current_pointer_sha256": _sha256(protocol_pointer_path),
            "current_state_transaction_pointer_path": (
                CURRENT_STATE_TRANSACTION_POINTER_RELATIVE_PATH.as_posix()
            ),
            "current_state_transaction_pointer_sha256": _sha256(
                transaction_pointer_path
            ),
            "activation_commit_token": activation_token,
            "effective_protocol_chain_sha256": chain,
            "next_fixed_source": EXPECTED_SOURCE_ORDER[0],
        },
        "protocol_wide_implementation_lock": {
            "path": PROTOCOL_WIDE_IMPLEMENTATION_LOCK_RELATIVE_PATH.as_posix(),
            "sha256": _sha256(protocol_wide_lock_path),
        },
        "implementation_files": implementation_files,
        "test_files": test_files,
        "implementation_bundle_sha256": _implementation_bundle_sha256(
            [*implementation_files, *test_files]
        ),
        "engineering_verification": {
            "test_command": [
                "python",
                "-m",
                "pytest",
                "-q",
                f"--basetemp={FROZEN_SYNTHETIC_TEST_BASETEMP}",
                *[path.as_posix() for path in TEST_PATHS],
            ],
            "passed_count": 37,
            "failed_count": 0,
            "synthetic_only": True,
            "real_Michigan_CSV_read": False,
            "tests_are_scientific_evidence": False,
        },
        "capacity_reason_taxonomy": {
            "producer_evidence_path": (
                PRODUCER_REASON_EVIDENCE_RELATIVE_PATH.as_posix()
            ),
            "producer_evidence_sha256": _sha256(
                root / PRODUCER_REASON_EVIDENCE_RELATIVE_PATH
            ),
            "producer_reason_expected_eligibility": {
                "array_conversion_failed": False,
                "capacity_above_frozen_maximum": False,
                "fewer_than_minimum_samples": False,
                "negative_value": False,
                "nonfinite_value": False,
                "nonpositive_capacity": False,
                "qualified": True,
            },
            "reason_classes_are_mutually_exclusive": True,
            "eligible_requires_reason_qualified": True,
            "noneligible_requires_one_frozen_failure_reason": True,
            "unknown_reason_silently_accepted": False,
            "planned_inspection_schedule_provenance": "not_established",
            "common_schedule_sensitivity_executed": False,
            "entry_shift_sensitivity_executed": False,
        },
        "input_files": {
            "capacity": {
                "path": CAPACITY_INPUT_RELATIVE_PATH.as_posix(),
                "sha256": CAPACITY_INPUT_SHA256,
            },
            "cells": {
                "path": CELL_INPUT_RELATIVE_PATH.as_posix(),
                "sha256": CELL_INPUT_SHA256,
            },
        },
        "execution_boundary": {
            "source_payload_access_before_run_reservation": False,
            "same_run_id_retry_resume_or_overwrite_allowed": False,
            "exactly_40_ITT_cells_required": True,
            "exactly_four_standard_variants_required": True,
            "prefix_may_depend_on_post_p100_data": False,
            "plain_cell_identity_may_be_exported": False,
            "pseudonym_key_is_deterministically_domain_derived": True,
            "pseudonymous_keys_claim_privacy_anonymity": False,
            "pseudonym_key_may_be_exported": False,
            "terminal_marker_written_last": True,
            "training_authorized": False,
            "holdout_scoring_authorized": False,
            "committed_activation_transaction_required_before_source_access": True,
            "persistent_activation_lock_must_be_absent": True,
            "fixed_order_next_source_must_be_Michigan": True,
            "unknown_capacity_reason_silently_accepted": False,
            "planned_inspection_schedule_established": False,
            "common_schedule_sensitivity_executed": False,
            "entry_shift_sensitivity_executed": False,
            "measurement_comparability_increment": 0,
            "model_ready_family_increment": 0,
        },
    }
    lock_path = root / IMPLEMENTATION_LOCK_RELATIVE_PATH
    plan = build_michigan_a35r1_source_lock_plan(
        root,
        passed_count=37,
        verification_time="2026-08-25T02:30:00+08:00",
        ruff_passed=True,
    )
    assert plan.implementation_lock_payload == lock
    lock_path.parent.mkdir(parents=True, exist_ok=True)
    lock_path.write_bytes(plan.implementation_lock_bytes)
    plan.receipt_path.write_bytes(plan.receipt_bytes)
    return effective_path, lock_path


def test_future_authority_gate_accepts_only_effective_post_chain_lock(
    tmp_path: Path,
) -> None:
    effective_path, lock_path = _future_authority_fixture(tmp_path)
    authority = validate_future_a35r1_michigan_authority(tmp_path)

    assert authority.effective_manifest_path == effective_path
    assert authority.implementation_lock_path == lock_path
    assert authority.effective_protocol_chain_sha256 == "a" * 64
    assert authority.capacity_input_sha256 == CAPACITY_INPUT_SHA256
    assert authority.cell_input_sha256 == CELL_INPUT_SHA256
    assert not authority.capacity_input_path.exists()
    assert not authority.cell_input_path.exists()


def test_standalone_effective_manifest_is_not_activation_evidence(
    tmp_path: Path,
) -> None:
    _future_authority_fixture(tmp_path)
    (tmp_path / PROTOCOL_CURRENT_POINTER_RELATIVE_PATH).unlink()
    (tmp_path / CURRENT_STATE_TRANSACTION_POINTER_RELATIVE_PATH).unlink()

    with pytest.raises(MichiganA35R1ExecutionGateError):
        validate_future_a35r1_michigan_authority(tmp_path)
    assert not (tmp_path / CAPACITY_INPUT_RELATIVE_PATH).exists()


def test_persistent_activation_lock_fails_closed_before_source_access(
    tmp_path: Path,
) -> None:
    _future_authority_fixture(tmp_path)
    activation_lock = tmp_path / ACTIVATION_LOCK_RELATIVE_PATH
    activation_lock.write_text("synthetic interrupted activation\n", encoding="utf-8")

    with pytest.raises(MichiganA35R1ExecutionGateError, match="activation lock"):
        validate_future_a35r1_michigan_authority(tmp_path)
    assert not (tmp_path / CAPACITY_INPUT_RELATIVE_PATH).exists()


def test_current_file_mutation_after_atomic_activation_fails_closed(
    tmp_path: Path,
) -> None:
    _future_authority_fixture(tmp_path)
    current_status = tmp_path / CURRENT_STATUS_RELATIVE_PATH
    current_status.write_text("mutated after activation\n", encoding="utf-8")

    with pytest.raises(MichiganA35R1ExecutionGateError, match="current-files"):
        validate_future_a35r1_michigan_authority(tmp_path)


def test_mismatched_transaction_token_fails_closed(tmp_path: Path) -> None:
    _future_authority_fixture(tmp_path)
    transaction_pointer_path = (
        tmp_path / CURRENT_STATE_TRANSACTION_POINTER_RELATIVE_PATH
    )
    pointer = json.loads(transaction_pointer_path.read_text(encoding="utf-8"))
    pointer["activation_commit_token"] = "8" * 64
    _write_json(transaction_pointer_path, pointer)

    with pytest.raises(MichiganA35R1ExecutionGateError, match="matching commit"):
        validate_future_a35r1_michigan_authority(tmp_path)


def test_source_lock_cannot_change_michigan_first_fixed_order(tmp_path: Path) -> None:
    _effective, lock_path = _future_authority_fixture(tmp_path)
    lock = json.loads(lock_path.read_text(encoding="utf-8"))
    lock["activation_transaction"]["next_fixed_source"] = EXPECTED_SOURCE_ORDER[1]
    _write_json(lock_path, lock)

    with pytest.raises(MichiganA35R1ExecutionGateError, match="activation transaction"):
        validate_future_a35r1_michigan_authority(tmp_path)


def test_source_lock_cannot_expand_capacity_reason_taxonomy(tmp_path: Path) -> None:
    _effective, lock_path = _future_authority_fixture(tmp_path)
    lock = json.loads(lock_path.read_text(encoding="utf-8"))
    lock["capacity_reason_taxonomy"]["producer_reason_expected_eligibility"][
        "result_driven_new_reason"
    ] = False
    _write_json(lock_path, lock)

    with pytest.raises(MichiganA35R1ExecutionGateError, match="taxonomy"):
        validate_future_a35r1_michigan_authority(tmp_path)


def test_pre_existing_reason_producer_mutation_after_source_lock_fails_closed(
    tmp_path: Path,
) -> None:
    _future_authority_fixture(tmp_path)
    producer = tmp_path / PRODUCER_REASON_EVIDENCE_RELATIVE_PATH
    producer.write_text(
        producer.read_text(encoding="utf-8") + "\n# post-lock mutation\n",
        encoding="utf-8",
    )

    with pytest.raises(MichiganA35R1ExecutionGateError, match="producer evidence"):
        validate_future_a35r1_michigan_authority(tmp_path)


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("status", "candidate_only"),
        ("source_endpoint_recertification_execution_authorized", False),
        ("training_authorized", True),
        ("holdout_scoring_authorized", True),
    ],
)
def test_candidate_or_expansive_effective_manifest_fails_before_source_access(
    tmp_path: Path, field: str, value: object
) -> None:
    effective_path, lock_path = _future_authority_fixture(tmp_path)
    effective = json.loads(effective_path.read_text(encoding="utf-8"))
    effective[field] = value
    _write_json(effective_path, effective)
    lock = json.loads(lock_path.read_text(encoding="utf-8"))
    lock["effective_protocol"]["manifest_sha256"] = _sha256(effective_path)
    _write_json(lock_path, lock)

    with pytest.raises(MichiganA35R1ExecutionGateError):
        validate_future_a35r1_michigan_authority(tmp_path)
    assert not (tmp_path / CAPACITY_INPUT_RELATIVE_PATH).exists()


def test_implementation_mutation_after_lock_fails_closed(tmp_path: Path) -> None:
    _future_authority_fixture(tmp_path)
    target = tmp_path / IMPLEMENTATION_PATHS[0]
    target.write_text(
        target.read_text(encoding="utf-8") + "\n# mutation\n", encoding="utf-8"
    )

    with pytest.raises(MichiganA35R1ExecutionGateError, match="changed after"):
        validate_future_a35r1_michigan_authority(tmp_path)


def test_synthetic_test_mutation_after_lock_fails_closed(tmp_path: Path) -> None:
    _future_authority_fixture(tmp_path)
    target = tmp_path / TEST_PATHS[0]
    target.write_text(
        target.read_text(encoding="utf-8") + "\n# mutation\n", encoding="utf-8"
    )

    with pytest.raises(MichiganA35R1ExecutionGateError, match="changed after"):
        validate_future_a35r1_michigan_authority(tmp_path)


def test_missing_or_wrong_protocol_wide_lock_binding_fails_closed(
    tmp_path: Path,
) -> None:
    _effective_path, source_lock_path = _future_authority_fixture(tmp_path)
    protocol_lock = tmp_path / PROTOCOL_WIDE_IMPLEMENTATION_LOCK_RELATIVE_PATH
    protocol_lock.unlink()
    wrong_name = protocol_lock.with_name(
        "DEVELOPMENT_P100_RECERTIFICATION_IMPLEMENTATION_LOCK_A35R1_20260825.json"
    )
    _write_json(wrong_name, {"status": "wrong_filename"})

    with pytest.raises(MichiganA35R1ExecutionGateError, match="protocol-wide"):
        validate_future_a35r1_michigan_authority(tmp_path)

    _write_json(protocol_lock, {"status": "restored_with_different_bytes"})
    source_lock = json.loads(source_lock_path.read_text(encoding="utf-8"))
    assert source_lock["protocol_wide_implementation_lock"]["sha256"] != _sha256(
        protocol_lock
    )
    with pytest.raises(
        MichiganA35R1ExecutionGateError, match="A35R1 chain|does not bind"
    ):
        validate_future_a35r1_michigan_authority(tmp_path)


@pytest.mark.parametrize(
    ("role", "field", "value"),
    [
        ("capacity", "sha256", "0" * 64),
        ("cells", "sha256", "0" * 64),
        ("capacity", "path", "D:/wrong.csv"),
    ],
)
def test_input_lock_mutation_fails_before_source_access(
    tmp_path: Path, role: str, field: str, value: str
) -> None:
    _effective_path, lock_path = _future_authority_fixture(tmp_path)
    lock = json.loads(lock_path.read_text(encoding="utf-8"))
    lock["input_files"][role][field] = value
    _write_json(lock_path, lock)

    with pytest.raises(MichiganA35R1ExecutionGateError, match="input paths or hashes"):
        validate_future_a35r1_michigan_authority(tmp_path)


def _reserved_run(output_root: Path):
    return run_reservation.reserve_run(
        output_root,
        basename=RUN_BASENAME,
        run_id=RUN_ID,
        implementation_sha256="b" * 64,
        protocol_sha256="a" * 64,
        stdout_path=output_root / "logs" / "stdout.log",
        stderr_path=output_root / "logs" / "stderr.log",
        argv=["python", "synthetic_runner.py"],
        cwd=output_root,
    )


def test_synthetic_result_is_fully_sealed_and_terminal_marker_is_last(
    tmp_path: Path,
) -> None:
    output = tmp_path / "outputs"
    output.mkdir()
    result = recertify_michigan_development_input(
        _synthetic_source(), pseudonym_key=PSEUDONYM_KEY
    )
    reservation = _reserved_run(output)
    terminal = publish_reserved_candidate_result(
        reservation,
        result,
        protocol_chain_sha256="a" * 64,
        implementation_bundle_sha256="b" * 64,
        implementation_lock_sha256="c" * 64,
        implementation_lock_receipt_sha256="2" * 64,
        protocol_wide_implementation_lock_sha256="1" * 64,
        effective_manifest_sha256="d" * 64,
        activation_commit_token="9" * 64,
        protocol_current_pointer_sha256="8" * 64,
        current_state_transaction_pointer_sha256="7" * 64,
        capacity_input_sha256="e" * 64,
        cell_input_sha256="f" * 64,
    )
    final = reservation.final_directory
    lifecycle = run_reservation.verify_finalized_run(final)
    payload = json.loads((final / "PAYLOAD_MANIFEST.json").read_text(encoding="utf-8"))
    paths = {entry["relative_path"] for entry in payload["payload_entries"]}

    assert terminal == final / "COMPLETE.json"
    assert lifecycle["event"] == "COMPLETE"
    assert {
        "prefix_inputs_development_only.jsonl",
        "cell_interval_endpoints_development_only.jsonl",
        "aggregate_recertification.json",
        "recertification_report.md",
        "recertification_manifest.json",
    }.issubset(paths)
    assert terminal.stat().st_mtime_ns >= max(
        (final / entry["relative_path"]).stat().st_mtime_ns
        for entry in payload["payload_entries"]
    )
    text = "\n".join(
        path.read_text(encoding="utf-8") for path in final.iterdir() if path.is_file()
    )
    assert all(f"SYNTHETIC-{index:03d}" not in text for index in range(40))
    details = lifecycle["details"]
    scientific_manifest = json.loads(
        (final / "recertification_manifest.json").read_text(encoding="utf-8")
    )
    assert scientific_manifest["implementation_lock_receipt_sha256"] == "2" * 64
    assert details["analysis_eligible_comparable_family_increment"] == 0
    assert details["model_ready_family_increment"] == 0
    assert details["training_authorized"] is False


def test_payload_add_delete_or_mutation_is_detected(tmp_path: Path) -> None:
    output = tmp_path / "outputs"
    output.mkdir()
    result = recertify_michigan_development_input(
        _synthetic_source(), pseudonym_key=PSEUDONYM_KEY
    )
    reservation = _reserved_run(output)
    publish_reserved_candidate_result(
        reservation,
        result,
        protocol_chain_sha256="a" * 64,
        implementation_bundle_sha256="b" * 64,
        implementation_lock_sha256="c" * 64,
        implementation_lock_receipt_sha256="2" * 64,
        protocol_wide_implementation_lock_sha256="1" * 64,
        effective_manifest_sha256="d" * 64,
        activation_commit_token="9" * 64,
        protocol_current_pointer_sha256="8" * 64,
        current_state_transaction_pointer_sha256="7" * 64,
        capacity_input_sha256="e" * 64,
        cell_input_sha256="f" * 64,
    )
    aggregate = reservation.final_directory / "aggregate_recertification.json"
    aggregate.write_text("{}\n", encoding="utf-8")

    with pytest.raises(run_reservation.ReservationIntegrityError, match="differs"):
        run_reservation.verify_finalized_run(reservation.final_directory)


def test_missing_locked_inputs_finalize_failed_and_same_run_cannot_retry(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    workspace = tmp_path
    output = workspace / "research/early_cycle_shift/q1_v2_outputs"
    output.mkdir(parents=True)
    _future_authority_fixture(workspace)
    # This test targets lifecycle failure and retry exclusion.  The production
    # 240-character guard has its own attack test below; do not couple this
    # assertion to a caller-selected pytest base-directory length.
    monkeypatch.setattr(candidate_runner, "validate_output_path_budget", lambda _: None)

    with pytest.raises(MichiganA35R1ExecutionGateError, match="regular"):
        execute_michigan_a35r1(
            workspace,
            output,
            stdout_path=output / "stdout.log",
            stderr_path=output / "stderr.log",
            argv=["python", "candidate_runner.py"],
        )
    final = output / RUN_BASENAME
    terminal = run_reservation.verify_finalized_run(final)
    assert terminal["event"] == "FAILED"
    assert terminal["details"]["scientific_support_gate_status"] == (
        "not_evaluable_execution_failure"
    )
    # The receipt gate now notices the immutable reservation/terminal state
    # even before reserve_run is reached.  This is a stricter fail-closed form
    # of the same no-retry contract.
    with pytest.raises(MichiganA35R1ExecutionGateError, match="predates"):
        execute_michigan_a35r1(
            workspace,
            output,
            stdout_path=output / "stdout-2.log",
            stderr_path=output / "stderr-2.log",
            argv=["python", "candidate_runner.py"],
        )


def test_alternate_output_root_is_rejected_before_reservation(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    workspace = tmp_path
    canonical = workspace / "research/early_cycle_shift/q1_v2_outputs"
    alternate = tmp_path / "alt"
    canonical.mkdir(parents=True)
    alternate.mkdir()
    _future_authority_fixture(workspace)
    monkeypatch.setattr(candidate_runner, "validate_output_path_budget", lambda _: None)

    with pytest.raises(MichiganA35R1ExecutionGateError, match="canonical"):
        execute_michigan_a35r1(
            workspace,
            alternate,
            stdout_path=alternate / "stdout.log",
            stderr_path=alternate / "stderr.log",
            argv=["python", "candidate_runner.py"],
        )
    assert not any(alternate.iterdir())
    assert validate_canonical_output_root(workspace, canonical) == canonical.resolve()


@pytest.mark.skipif(os.name != "nt", reason="Windows MAX_PATH guard")
def test_all_lifecycle_and_payload_paths_must_fit_conservative_budget(
    tmp_path: Path,
) -> None:
    long_root = tmp_path
    while len(str(long_root)) < 205:
        long_root = long_root / "long_segment_1234567890"
    long_root.mkdir(parents=True)

    with pytest.raises(MichiganA35R1ExecutionGateError, match="path budget"):
        validate_output_path_budget(long_root)


def test_without_future_effective_chain_no_reservation_is_created(
    tmp_path: Path,
) -> None:
    workspace = tmp_path / "workspace"
    output = workspace / "research/early_cycle_shift/q1_v2_outputs"
    workspace.mkdir()
    output.mkdir(parents=True)

    with pytest.raises(MichiganA35R1ExecutionGateError):
        execute_michigan_a35r1(
            workspace,
            output,
            stdout_path=output / "stdout.log",
            stderr_path=output / "stderr.log",
            argv=["python", "candidate_runner.py"],
        )
    assert list(output.iterdir()) == []
