from __future__ import annotations

import copy
from pathlib import Path

import pytest

from lifetwin.experiments.michigan_a35r1_source_lock import (
    SOURCE_LOCK_ACTIVATION_GUARD_RELATIVE_PATH,
    SOURCE_LOCK_RECEIPT_RELATIVE_PATH,
    MichiganA35R1SourceLockError,
    apply_michigan_a35r1_source_lock_plan,
    build_michigan_a35r1_source_lock_plan,
    validate_applied_michigan_a35r1_source_lock_receipt,
    validate_michigan_a35r1_source_lock_candidate,
)
from lifetwin.experiments.michigan_p100_recertification_a35r1_candidate_run import (
    ACTIVATION_LOCK_RELATIVE_PATH,
    CAPACITY_INPUT_RELATIVE_PATH,
    CELL_INPUT_RELATIVE_PATH,
    IMPLEMENTATION_LOCK_RELATIVE_PATH,
    RUN_BASENAME,
    MichiganA35R1ExecutionGateError,
    validate_future_a35r1_michigan_authority,
)
from test_michigan_p100_recertification_a35r1_candidate_run import (
    _future_authority_fixture,
)


def test_applied_lock_and_receipt_validate_without_source_inputs(tmp_path: Path) -> None:
    _future_authority_fixture(tmp_path)

    plan = validate_applied_michigan_a35r1_source_lock_receipt(tmp_path)
    authority = validate_future_a35r1_michigan_authority(tmp_path)

    assert plan.implementation_lock_path == authority.implementation_lock_path
    assert plan.receipt_path == authority.implementation_lock_receipt_path
    assert not (tmp_path / CAPACITY_INPUT_RELATIVE_PATH).exists()
    assert not (tmp_path / CELL_INPUT_RELATIVE_PATH).exists()


def test_dry_run_writes_neither_lock_nor_receipt(tmp_path: Path) -> None:
    _future_authority_fixture(tmp_path)
    lock_path = tmp_path / IMPLEMENTATION_LOCK_RELATIVE_PATH
    receipt_path = tmp_path / SOURCE_LOCK_RECEIPT_RELATIVE_PATH
    lock_path.unlink()
    receipt_path.unlink()

    first = build_michigan_a35r1_source_lock_plan(
        tmp_path,
        passed_count=41,
        verification_time="2026-08-25T02:31:00+08:00",
        ruff_passed=True,
    )
    second = build_michigan_a35r1_source_lock_plan(
        tmp_path,
        passed_count=41,
        verification_time="2026-08-25T02:31:00+08:00",
        ruff_passed=True,
    )

    assert first.reviewed_plan_digest == second.reviewed_plan_digest
    assert first.implementation_lock_bytes == second.implementation_lock_bytes
    assert first.receipt_bytes == second.receipt_bytes
    assert not lock_path.exists()
    assert not receipt_path.exists()
    assert not (tmp_path / CAPACITY_INPUT_RELATIVE_PATH).exists()
    assert not (tmp_path / CELL_INPUT_RELATIVE_PATH).exists()


def test_predeclared_input_metadata_drift_fails_closed(tmp_path: Path) -> None:
    _future_authority_fixture(tmp_path)
    plan = validate_applied_michigan_a35r1_source_lock_receipt(tmp_path)
    lock = copy.deepcopy(plan.implementation_lock_payload)
    lock["input_files"]["capacity"]["sha256"] = "0" * 64

    with pytest.raises(MichiganA35R1SourceLockError, match="exact contract"):
        validate_michigan_a35r1_source_lock_candidate(
            tmp_path,
            lock_payload=lock,
            receipt_payload=plan.receipt_payload,
            allow_existing_outputs=True,
        )


def test_extra_builder_permission_fails_closed(tmp_path: Path) -> None:
    _future_authority_fixture(tmp_path)
    plan = validate_applied_michigan_a35r1_source_lock_receipt(tmp_path)
    receipt = copy.deepcopy(plan.receipt_payload)
    receipt["permissions"]["allowed_builder_actions"].append(
        "open_real_Michigan_CSV_before_lock"
    )

    with pytest.raises(MichiganA35R1SourceLockError, match="exact contract"):
        validate_michigan_a35r1_source_lock_candidate(
            tmp_path,
            lock_payload=plan.implementation_lock_payload,
            receipt_payload=receipt,
            allow_existing_outputs=True,
        )


def test_A35R1_activation_lock_existing_fails_closed(tmp_path: Path) -> None:
    _future_authority_fixture(tmp_path)
    activation_lock = tmp_path / ACTIVATION_LOCK_RELATIVE_PATH
    activation_lock.write_text("synthetic interrupted activation\n", encoding="utf-8")

    with pytest.raises(MichiganA35R1SourceLockError, match="activation lock"):
        validate_applied_michigan_a35r1_source_lock_receipt(tmp_path)


@pytest.mark.parametrize(
    "conflict_name",
    [
        f"{RUN_BASENAME}.reservation",
        f"{RUN_BASENAME}.inprogress-synthetic",
        RUN_BASENAME,
    ],
)
def test_observable_real_access_before_lock_fails_closed(
    tmp_path: Path, conflict_name: str
) -> None:
    _future_authority_fixture(tmp_path)
    conflict = (
        tmp_path / "research/early_cycle_shift/q1_v2_outputs" / conflict_name
    )
    conflict.mkdir()

    with pytest.raises(MichiganA35R1SourceLockError, match="predates"):
        validate_applied_michigan_a35r1_source_lock_receipt(tmp_path)


def test_lock_without_last_written_receipt_cannot_authorize_source(
    tmp_path: Path,
) -> None:
    _future_authority_fixture(tmp_path)
    (tmp_path / SOURCE_LOCK_RECEIPT_RELATIVE_PATH).unlink()

    with pytest.raises(
        MichiganA35R1ExecutionGateError, match="receipt is invalid"
    ):
        validate_future_a35r1_michigan_authority(tmp_path)


def test_reviewed_digest_applies_lock_then_receipt_without_CURRENT_write(
    tmp_path: Path,
) -> None:
    _future_authority_fixture(tmp_path)
    lock_path = tmp_path / IMPLEMENTATION_LOCK_RELATIVE_PATH
    receipt_path = tmp_path / SOURCE_LOCK_RECEIPT_RELATIVE_PATH
    lock_path.unlink()
    receipt_path.unlink()
    current_status = tmp_path / "research/early_cycle_shift/CURRENT_STATUS.md"
    current_status_before = current_status.read_bytes()
    plan = build_michigan_a35r1_source_lock_plan(
        tmp_path,
        passed_count=41,
        verification_time="2026-08-25T02:32:00+08:00",
        ruff_passed=True,
    )

    applied = apply_michigan_a35r1_source_lock_plan(
        tmp_path,
        passed_count=41,
        verification_time="2026-08-25T02:32:00+08:00",
        ruff_passed=True,
        reviewed_plan_digest=plan.reviewed_plan_digest,
    )

    assert applied.reviewed_plan_digest == plan.reviewed_plan_digest
    assert lock_path.read_bytes() == plan.implementation_lock_bytes
    assert receipt_path.read_bytes() == plan.receipt_bytes
    assert current_status.read_bytes() == current_status_before
    assert not (
        tmp_path / SOURCE_LOCK_ACTIVATION_GUARD_RELATIVE_PATH
    ).exists()


def test_wrong_reviewed_digest_writes_no_lock_and_retains_guard(
    tmp_path: Path,
) -> None:
    _future_authority_fixture(tmp_path)
    lock_path = tmp_path / IMPLEMENTATION_LOCK_RELATIVE_PATH
    receipt_path = tmp_path / SOURCE_LOCK_RECEIPT_RELATIVE_PATH
    lock_path.unlink()
    receipt_path.unlink()

    with pytest.raises(MichiganA35R1SourceLockError, match="reviewed plan digest"):
        apply_michigan_a35r1_source_lock_plan(
            tmp_path,
            passed_count=41,
            verification_time="2026-08-25T02:33:00+08:00",
            ruff_passed=True,
            reviewed_plan_digest="0" * 64,
        )

    assert not lock_path.exists()
    assert not receipt_path.exists()
    assert (tmp_path / SOURCE_LOCK_ACTIVATION_GUARD_RELATIVE_PATH).is_file()
