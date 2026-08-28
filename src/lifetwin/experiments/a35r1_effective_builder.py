"""Deterministic, reviewed-digest activation builder for LifeTwin A35R1.

Default operation is a read-only dry run.  Applying the plan requires the
exact digest printed by a prior review.  No development or holdout dataset is
opened by this module.
"""

from __future__ import annotations

import base64
import hashlib
import json
import os
import re
import subprocess
import sys
import tempfile
from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable, Mapping, Sequence

from lifetwin.experiments.q1_protocol_v2_a35r1 import (
    A35R1_EFFECTIVE_MANIFEST,
    A35R1_FINAL_JSON,
    A35R1_FINAL_MD,
    A35R1_IMPLEMENTATION_LOCK,
    A35R1_RECEIPT,
    CURRENT_POINTER_PRECONDITIONS,
    EXPECTED_COUNTS,
    EXPECTED_SOURCE_ORDER,
    EXPECTED_VARIANTS,
    canonical_sha256,
    sha256_file,
    validate_protocol_a35r1_final,
)


OUTPUT_DIRECTORY = Path("research/early_cycle_shift/q1_v2_outputs")
PROTOCOL_POINTER = Path(
    "research/early_cycle_shift/q1_protocol_v2/PROTOCOL_CURRENT_POINTER.json"
)
RESEARCH_POINTER = OUTPUT_DIRECTORY / "CURRENT_RESEARCH_STATE_POINTER.json"
EXECUTION_POINTER = OUTPUT_DIRECTORY / "EXECUTION_STATUS_CURRENT_POINTER.json"
ENDPOINT_POINTER = OUTPUT_DIRECTORY / "ENDPOINT_RECERTIFICATION_CURRENT_POINTER.json"
SOURCE_POINTER = OUTPUT_DIRECTORY / "SOURCE_GATE_CURRENT_POINTER.json"
TRANSACTION_POINTER = OUTPUT_DIRECTORY / "CURRENT_STATE_TRANSACTION_POINTER.json"
CURRENT_STATUS = Path("research/early_cycle_shift/CURRENT_STATUS.md")

RESEARCH_STATE_JSON = OUTPUT_DIRECTORY / (
    "CURRENT_RESEARCH_STATE_V2_1_A35R1_EFFECTIVE_PREEXECUTION_20260825.json"
)
RESEARCH_STATE_MD = OUTPUT_DIRECTORY / (
    "CURRENT_RESEARCH_STATE_V2_1_A35R1_EFFECTIVE_PREEXECUTION_20260825.md"
)
EXECUTION_STATE_JSON = OUTPUT_DIRECTORY / (
    "CURRENT_EXECUTION_STATUS_V2_1_A35R1_EFFECTIVE_PREEXECUTION_20260825.json"
)
EXECUTION_STATE_MD = OUTPUT_DIRECTORY / (
    "CURRENT_EXECUTION_STATUS_V2_1_A35R1_EFFECTIVE_PREEXECUTION_20260825.md"
)
ENDPOINT_STATE_JSON = OUTPUT_DIRECTORY / (
    "CURRENT_ENDPOINT_RECERTIFICATION_STATUS_V2_1_A35R1_EFFECTIVE_"
    "PREEXECUTION_20260825.json"
)
ENDPOINT_STATE_MD = OUTPUT_DIRECTORY / (
    "CURRENT_ENDPOINT_RECERTIFICATION_STATUS_V2_1_A35R1_EFFECTIVE_"
    "PREEXECUTION_20260825.md"
)
CURRENT_STATUS_SNAPSHOT = OUTPUT_DIRECTORY / (
    "CURRENT_STATUS_A35R1_EFFECTIVE_PREEXECUTION_20260825.md"
)
TRANSACTION_MANIFEST = OUTPUT_DIRECTORY / (
    "A35R1_EFFECTIVE_PREEXECUTION_CURRENT_STATE_TRANSACTION_20260825.json"
)
ACTIVATION_LOCK = OUTPUT_DIRECTORY / ".A35R1_EFFECTIVE_ACTIVATION_TRANSACTION.lock"
PREIMAGE_JOURNAL = OUTPUT_DIRECTORY / (
    "A35R1_EFFECTIVE_PREEXECUTION_PREIMAGE_JOURNAL_20260825.json"
)

BUILDER_SOURCE = Path("src/lifetwin/experiments/a35r1_effective_builder.py")
VALIDATOR_SOURCE = Path("src/lifetwin/experiments/q1_protocol_v2_a35r1.py")
CLI_SOURCE = Path("scripts/freeze_protocol_a35r1.py")
BUILDER_TEST = Path("tests/test_q1_protocol_v2_a35r1_effective.py")

TARGETED_TESTS = [
    "tests/test_q1_protocol_v2_a35_candidate.py",
    "tests/test_q1_protocol_v2_a35r1_candidate.py",
    BUILDER_TEST.as_posix(),
    "tests/test_multi_source_left_truncation.py",
    "tests/test_interval_time_origin.py",
    "tests/test_interval_survival_scoring.py",
    "tests/test_survival_baselines_v2_a4.py",
    "tests/test_interval_discrete_time.py",
    "tests/test_v2_measurement_construct_harmonization_gate_plan.py",
    "tests/test_run_reservation.py",
]
RUFF_TARGETS = [
    VALIDATOR_SOURCE.as_posix(),
    BUILDER_SOURCE.as_posix(),
    CLI_SOURCE.as_posix(),
    BUILDER_TEST.as_posix(),
]

METHOD_AND_TEST_PATHS = [
    "src/lifetwin/data/multi_source_left_truncation.py",
    "src/lifetwin/evaluation/interval_time_origin.py",
    "src/lifetwin/evaluation/interval_survival_scoring.py",
    "src/lifetwin/models/survival_baselines_v2.py",
    "src/lifetwin/models/interval_discrete_time.py",
    "tests/test_multi_source_left_truncation.py",
    "tests/test_interval_time_origin.py",
    "tests/test_interval_survival_scoring.py",
    "tests/test_survival_baselines_v2_a4.py",
    "tests/test_interval_discrete_time.py",
]
ACTIVATION_TOOLING_PATHS = [
    VALIDATOR_SOURCE.as_posix(),
    BUILDER_SOURCE.as_posix(),
    CLI_SOURCE.as_posix(),
    BUILDER_TEST.as_posix(),
    "src/lifetwin/experiments/q1_protocol_v2_a35_candidate.py",
    "src/lifetwin/experiments/q1_protocol_v2_a35r1_candidate.py",
    "tests/test_q1_protocol_v2_a35_candidate.py",
    "tests/test_q1_protocol_v2_a35r1_candidate.py",
    "tests/test_v2_measurement_construct_harmonization_gate_plan.py",
    "src/lifetwin/experiments/run_reservation.py",
    "tests/test_run_reservation.py",
]
ENGINEERING_CHECK_SNAPSHOT_PATHS = sorted(
    {
        A35R1_FINAL_JSON.as_posix(),
        A35R1_FINAL_MD.as_posix(),
        *METHOD_AND_TEST_PATHS,
        *ACTIVATION_TOOLING_PATHS,
    }
)

FIXED_CONTENT_TIME = "2026-08-25T01:51:00+08:00"


class A35R1ActivationError(RuntimeError):
    """Raised when the deterministic activation transaction cannot proceed."""


@dataclass(frozen=True)
class EngineeringCheckResult:
    pytest_exit_code: int
    pytest_passed_count: int
    ruff_exit_code: int
    tested_file_sha256: tuple[tuple[str, str], ...]

    @property
    def passed(self) -> bool:
        return self.pytest_exit_code == 0 and self.ruff_exit_code == 0


@dataclass(frozen=True)
class FreezePlan:
    reviewed_digest: str
    effective_protocol_chain_sha256: str
    authenticated_input_sha256: Mapping[Path, str]
    immutable_outputs: Mapping[Path, bytes]
    current_outputs_before_commit: Mapping[Path, bytes]
    commit_pointer_output: tuple[Path, bytes]
    summary: Mapping[str, Any]

    @property
    def all_outputs(self) -> dict[Path, bytes]:
        return {
            **self.immutable_outputs,
            **self.current_outputs_before_commit,
            self.commit_pointer_output[0]: self.commit_pointer_output[1],
        }


@dataclass
class _ActivationLockHandle:
    safe_to_release: bool = False


def _json_bytes(payload: Mapping[str, Any]) -> bytes:
    return (json.dumps(payload, indent=2, sort_keys=True) + "\n").encode("utf-8")


def _text_bytes(text: str) -> bytes:
    return text.rstrip().encode("utf-8") + b"\n"


def _bytes_sha256(content: bytes) -> str:
    return hashlib.sha256(content).hexdigest()


def _file_records(root: Path, paths: Sequence[str | Path]) -> dict[str, dict[str, Any]]:
    records: dict[str, dict[str, Any]] = {}
    for item in paths:
        relative = Path(item).as_posix()
        path = root / relative
        records[relative] = {
            "size_bytes": path.stat().st_size,
            "sha256": sha256_file(path),
        }
    return records


def engineering_input_snapshot(root: Path) -> tuple[tuple[str, str], ...]:
    return tuple(
        (relative, sha256_file(root / relative))
        for relative in ENGINEERING_CHECK_SNAPSHOT_PATHS
    )


def _run(command: list[str], root: Path) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        command,
        cwd=root,
        text=True,
        capture_output=True,
        check=False,
    )


def run_engineering_checks(workspace_root: Path) -> EngineeringCheckResult:
    """Run the locked targeted suite; omit volatile output from deterministic bytes."""

    root = workspace_root.resolve()
    before_snapshot = engineering_input_snapshot(root)
    pytest_command = [
        sys.executable,
        "-m",
        "pytest",
        "-q",
        *TARGETED_TESTS,
        "--basetemp",
        "D:/LFPData/_lifetwin_pytest/a35r1_effective_builder",
    ]
    pytest_result = _run(pytest_command, root)
    combined = f"{pytest_result.stdout}\n{pytest_result.stderr}"
    matches = re.findall(r"(\d+) passed", combined)
    passed_count = int(matches[-1]) if matches else 0
    if pytest_result.returncode != 0:
        raise A35R1ActivationError("A35R1 targeted pytest failed:\n" + combined[-6000:])

    ruff_result = _run(
        [sys.executable, "-m", "ruff", "check", *RUFF_TARGETS],
        root,
    )
    if ruff_result.returncode != 0:
        raise A35R1ActivationError(
            "A35R1 Ruff check failed:\n"
            + f"{ruff_result.stdout}\n{ruff_result.stderr}"[-6000:]
        )
    after_snapshot = engineering_input_snapshot(root)
    if after_snapshot != before_snapshot:
        raise A35R1ActivationError(
            "A35R1 authenticated engineering inputs changed during pytest/Ruff"
        )
    return EngineeringCheckResult(
        pytest_exit_code=pytest_result.returncode,
        pytest_passed_count=passed_count,
        ruff_exit_code=ruff_result.returncode,
        tested_file_sha256=before_snapshot,
    )


def _state_markdown(title: str, body: list[str]) -> bytes:
    return _text_bytes("\n".join([f"# {title}", "", *body]))


def _build_state_payloads(
    validation: Mapping[str, Any],
    receipt_sha256: str,
    manifest_sha256: str,
    implementation_lock_sha256: str,
) -> dict[Path, bytes]:
    chain = str(validation["effective_protocol_chain_sha256"])
    common = {
        "content_time_basis": FIXED_CONTENT_TIME,
        "effective_protocol_id": "LIFETWIN_Q1_V2_1_A35R1_20260825",
        "effective_protocol_chain_sha256": chain,
        "receipt_sha256": receipt_sha256,
        "effective_manifest_sha256": manifest_sha256,
        "implementation_lock_sha256": implementation_lock_sha256,
        "A35_original_candidate_status": "permanently_superseded_before_effective",
        "source_endpoint_recertification_execution_authorized": True,
        "training_authorized": False,
        "prediction_commitment_authorized": False,
        "holdout_numeric_access_authorized": False,
        "holdout_scoring_authorized": False,
        "support_qualified_development_families": 4,
        "historical_interval_analysis_eligible_comparable_development_families": 3,
        "corrected_endpoint_model_ready_development_families": 0,
        "interval_internal_holdout_families": 0,
    }
    research = {
        "schema_version": "lifetwin.current_research_state.v2.1.a35r1.preexecution",
        **common,
        "state": "A35R1_effective_development_recertification_ready_not_started",
        "latest_completed_execution": "STANFORD_NUMERIC_QC_INTERVAL_SUPPORT_V2_1_A30_A1_diagnostic_only",
        "latest_terminal_attempt": "STANFORD_POSITIONAL_PREFIX_SUFFIX_FIREWALL_INTERVAL_SUPPORT_V2_1_A34_A1_failed_scientific_gate_not_evaluated",
        "in_flight_execution": None,
        "next_fixed_source": EXPECTED_SOURCE_ORDER[0],
        "non_effective_future_candidate": {
            "protocol_candidate_id": "LIFETWIN_Q1_V2_1_A36_CANDIDATE_20260825",
            "status": "candidate_only_not_effective_not_implemented_not_executed",
            "scope": "Stanford_forward_candidate_outside_A35R1",
            "changes_A35R1_chain_or_counts": False,
        },
        "scientific_evidence_increased_by_protocol_activation": False,
        "JCR_Q1_readiness": "not_reached",
    }
    execution = {
        "schema_version": "lifetwin.current_execution_status.v2.1.a35r1.preexecution",
        **common,
        "execution_status": "ready_not_started",
        "in_flight_execution": None,
        "fixed_source_order": EXPECTED_SOURCE_ORDER,
        "run_ids": {
            "MICHIGAN_BATTERY_LAB_NMC": "MICHIGAN_P100_DELAYED_ENTRY_RECERTIFICATION_V2_1_A35R1_A1",
            "MATR_A123_FASTCHARGE": "MATR_P100_DELAYED_ENTRY_RECERTIFICATION_V2_1_A35R1_A1",
            "UCONN_ISU_ILCC_AGING": "ISU_P100_DELAYED_ENTRY_RECERTIFICATION_V2_1_A35R1_A1",
        },
        "same_run_id_retry_resume_or_overwrite": False,
        "development_or_holdout_data_read_by_activation": False,
        "A36_candidate_execution_status": "not_implemented_not_executed",
    }
    endpoint = {
        "schema_version": "lifetwin.endpoint_recertification_status.v2.1.a35r1.preexecution",
        **common,
        "endpoint_status": "A35R1_effective_all_three_development_sources_pending",
        "standard_variants": EXPECTED_VARIANTS,
        "required_entry_fields": [
            "entry_mode",
            "entry_absolute_coordinate",
            "entry_remaining_coordinate",
            "left_risk_confirmation_anchor_coordinate",
            "right_risk_confirmation_anchor_coordinate",
        ],
        "likelihood": {
            "interval_event": "(S(L)-S(R))/S(E)",
            "right_censor": "S(C)/S(E)",
        },
        "source_status": {
            source: "pending_not_started" for source in EXPECTED_SOURCE_ORDER
        },
        "A36_Stanford_candidate_status": "candidate_only_outside_A35R1_not_effective",
        "support_pass_equals_measurement_comparability": False,
        "measurement_comparability_equals_model_performance": False,
    }
    boundary_lines = [
        "状态：A35R1 已生效；三个开发来源的端点重认证均尚未开始。",
        "",
        "- A34：计算失败，科学门未评价，增量为 0。",
        "- A35 原候选：生效前永久被 A35R1 取代。",
        "- 当前来源数：4 个支持来源、3 个历史可比来源、0 个校正后模型就绪来源、0 个区间内部留出来源。",
        "- 下一固定来源：Michigan；随后 MATR、ISU。",
        "- 端点重认证执行已获协议授权；模型训练、预测承诺、留出数值访问和评分仍为 No-Go。",
        "- 激活事务没有读取开发数据、Tongji、RWTH、Stanford/A34 局部行或任何留出真值。",
        "- A36 仅为 Stanford 后续候选：未生效、未实现、未执行，不属于 A35R1 链，也不改变来源计数。",
        "- 工程测试与哈希不增加电池科学证据，JCR Q1 仍未达到。",
    ]
    return {
        RESEARCH_STATE_JSON: _json_bytes(research),
        RESEARCH_STATE_MD: _state_markdown(
            "LifeTwin 当前研究状态｜A35R1 生效、端点重认证待开始",
            boundary_lines,
        ),
        EXECUTION_STATE_JSON: _json_bytes(execution),
        EXECUTION_STATE_MD: _state_markdown(
            "LifeTwin 当前执行状态｜A35R1 ready-not-started",
            boundary_lines,
        ),
        ENDPOINT_STATE_JSON: _json_bytes(endpoint),
        ENDPOINT_STATE_MD: _state_markdown(
            "LifeTwin 当前端点状态｜A35R1 三来源待重认证",
            boundary_lines,
        ),
        CURRENT_STATUS_SNAPSHOT: _state_markdown(
            "LifeTwin 当前权威状态｜A35R1 生效前执行入口",
            boundary_lines,
        ),
    }


def _pointer_payloads(
    validation: Mapping[str, Any],
    state_outputs: Mapping[Path, bytes],
    receipt_sha256: str,
    manifest_sha256: str,
    implementation_lock_sha256: str,
) -> dict[Path, bytes]:
    chain = str(validation["effective_protocol_chain_sha256"])
    activation_commit_token = canonical_sha256(
        {
            "purpose": "A35R1_effective_activation_commit",
            "protocol_id": validation["protocol_id"],
            "effective_protocol_chain_sha256": chain,
            "content_time_basis": FIXED_CONTENT_TIME,
        }
    )
    protocol = {
        "schema_version": "lifetwin.protocol_current_pointer.v1",
        "pointer_scope": "latest_effective_research_protocol_not_scientific_result",
        "effective_protocol_id": "LIFETWIN_Q1_V2_1_A35R1_20260825",
        "effective_protocol_chain_sha256": chain,
        "effective_manifest": A35R1_EFFECTIVE_MANIFEST.name,
        "effective_manifest_sha256": manifest_sha256,
        "receipt": A35R1_RECEIPT.name,
        "receipt_sha256": receipt_sha256,
        "implementation_lock": A35R1_IMPLEMENTATION_LOCK.name,
        "implementation_lock_sha256": implementation_lock_sha256,
        "activation_commit_token": activation_commit_token,
        "activation_requires_matching_CURRENT_STATE_TRANSACTION_POINTER": True,
        "parent_protocol_id": "LIFETWIN_Q1_V2_1_A34_20260824",
        "parent_A34_terminal_status": "failed_computation_scientific_gate_not_evaluated",
        "non_effective_future_candidate": "A36_candidate_only_not_implemented_not_executed_outside_A35R1",
        "A35_original_candidate_status": "permanently_superseded_before_effective",
        "source_endpoint_recertification_execution_authorized": True,
        "training_authorized": False,
        "prediction_commitment_authorized": False,
        "holdout_numeric_access_or_scoring_authorized": False,
        "source_count_increment": 0,
        "corrected_endpoint_model_ready_family_count": 0,
        "interval_internal_holdout_family_count": 0,
        "scientific_evidence_increased_by_pointer_update": False,
    }
    research = {
        "schema_version": "lifetwin.current_research_state_pointer.v1",
        "current_state_json": RESEARCH_STATE_JSON.name,
        "current_state_markdown": RESEARCH_STATE_MD.name,
        "sha256": {
            RESEARCH_STATE_JSON.name: _bytes_sha256(state_outputs[RESEARCH_STATE_JSON]),
            RESEARCH_STATE_MD.name: _bytes_sha256(state_outputs[RESEARCH_STATE_MD]),
        },
        "protocol_pointer": "../q1_protocol_v2/PROTOCOL_CURRENT_POINTER.json",
        "execution_pointer": EXECUTION_POINTER.name,
        "source_gate_pointer": SOURCE_POINTER.name,
        "historical_state_files_preserved": True,
        "scientific_evidence_increased_by_pointer_update": False,
    }
    execution = {
        "schema_version": "lifetwin.execution_status_current_pointer.v1",
        "current_status_json": EXECUTION_STATE_JSON.name,
        "current_status_markdown": EXECUTION_STATE_MD.name,
        "sha256": {
            EXECUTION_STATE_JSON.name: _bytes_sha256(
                state_outputs[EXECUTION_STATE_JSON]
            ),
            EXECUTION_STATE_MD.name: _bytes_sha256(state_outputs[EXECUTION_STATE_MD]),
        },
        "effective_protocol_id": "LIFETWIN_Q1_V2_1_A35R1_20260825",
        "effective_protocol_pointer": "../q1_protocol_v2/PROTOCOL_CURRENT_POINTER.json",
        "current_research_state_pointer": RESEARCH_POINTER.name,
        "source_gate_pointer_remains": SOURCE_POINTER.name,
        "execution_status": "ready_not_started",
        "historical_execution_files_preserved": True,
        "scientific_evidence_increased_by_pointer_update": False,
    }
    endpoint = {
        "schema_version": "lifetwin.endpoint_recertification_current_pointer.v1",
        "current_status_json": ENDPOINT_STATE_JSON.name,
        "current_status_markdown": ENDPOINT_STATE_MD.name,
        "sha256": {
            ENDPOINT_STATE_JSON.name: _bytes_sha256(state_outputs[ENDPOINT_STATE_JSON]),
            ENDPOINT_STATE_MD.name: _bytes_sha256(state_outputs[ENDPOINT_STATE_MD]),
        },
        "effective_protocol_pointer": "../q1_protocol_v2/PROTOCOL_CURRENT_POINTER.json",
        "source_gate_pointer": SOURCE_POINTER.name,
        "corrected_endpoint_model_ready_family_count": 0,
        "interval_internal_holdout_family_count": 0,
        "training_authorized": False,
        "historical_endpoint_outputs_preserved": True,
        "scientific_evidence_increased_by_pointer_update": False,
    }
    return {
        PROTOCOL_POINTER: _json_bytes(protocol),
        RESEARCH_POINTER: _json_bytes(research),
        EXECUTION_POINTER: _json_bytes(execution),
        ENDPOINT_POINTER: _json_bytes(endpoint),
        CURRENT_STATUS: state_outputs[CURRENT_STATUS_SNAPSHOT],
    }


def build_freeze_plan(
    workspace_root: Path,
    checks: EngineeringCheckResult,
) -> FreezePlan:
    """Build byte-identical dry-run/apply payloads from authenticated inputs."""

    if not checks.passed:
        raise A35R1ActivationError("engineering checks are not successful")
    root = workspace_root.resolve()
    checked_snapshot = tuple(checks.tested_file_sha256)
    if checked_snapshot != engineering_input_snapshot(root):
        raise A35R1ActivationError(
            "A35R1 engineering inputs drifted after the authenticated checks"
        )
    validation = validate_protocol_a35r1_final(root)
    preimage_entries: dict[str, dict[str, Any]] = {}
    for relative, expected_sha in sorted(CURRENT_POINTER_PRECONDITIONS.items()):
        content = (root / relative).read_bytes()
        actual_sha = _bytes_sha256(content)
        if actual_sha != expected_sha:
            raise A35R1ActivationError(
                f"preimage drifted while building plan: {relative}"
            )
        preimage_entries[relative] = {
            "size_bytes": len(content),
            "sha256": actual_sha,
            "content_base64": base64.b64encode(content).decode("ascii"),
        }
    preimage_journal = {
        "schema_version": "lifetwin.a35r1.preimage_journal.v1",
        "content_time_basis": FIXED_CONTENT_TIME,
        "classification": "journaled_rollback_preimage_not_scientific_evidence",
        "protocol_id": validation["protocol_id"],
        "preimage_entries": preimage_entries,
        "windows_true_multi_file_atomic_transaction_available": False,
        "rollback_and_old_A34_commit_reverification_required_on_error": True,
        "journal_must_be_persisted_before_any_current_pointer_write": True,
    }
    preimage_journal_bytes = _json_bytes(preimage_journal)
    preimage_journal_sha = _bytes_sha256(preimage_journal_bytes)
    protocol_files = dict(validation["protocol_files"])
    method_files = dict(validation["method_files"])
    protocol_records = _file_records(root, sorted(protocol_files))
    method_records = _file_records(root, sorted(method_files))
    tooling_records = _file_records(root, ACTIVATION_TOOLING_PATHS)
    for relative, expected in protocol_files.items():
        if protocol_records[relative]["sha256"] != expected:
            raise A35R1ActivationError(
                f"A35R1 protocol input drifted during plan construction: {relative}"
            )
    for relative, expected in method_files.items():
        if method_records[relative]["sha256"] != expected:
            raise A35R1ActivationError(
                f"A35R1 method input drifted during plan construction: {relative}"
            )
    if {relative: record["sha256"] for relative, record in tooling_records.items()} != {
        relative: digest
        for relative, digest in checked_snapshot
        if relative in ACTIVATION_TOOLING_PATHS
    }:
        raise A35R1ActivationError(
            "A35R1 activation tooling drifted after the authenticated checks"
        )
    authenticated_input_sha256: dict[Path, str] = {}
    for records in (protocol_records, method_records, tooling_records):
        for relative, record in records.items():
            path = Path(relative)
            digest = str(record["sha256"])
            prior = authenticated_input_sha256.get(path)
            if prior is not None and prior != digest:
                raise A35R1ActivationError(
                    f"conflicting A35R1 authenticated input hash: {relative}"
                )
            if relative not in CURRENT_POINTER_PRECONDITIONS:
                authenticated_input_sha256[path] = digest
    implementation_lock = {
        "schema_version": "lifetwin.a35r1.implementation_lock.v1",
        "content_time_basis": FIXED_CONTENT_TIME,
        "classification": "engineering_implementation_lock_not_scientific_evidence",
        "protocol_id": validation["protocol_id"],
        "effective_protocol_chain_sha256": validation[
            "effective_protocol_chain_sha256"
        ],
        "method_implementation_bundle_sha256": validation[
            "a35r1_method_implementation_bundle_sha256"
        ],
        "authenticated_protocol_ancestry_planning_and_receipt_files": protocol_records,
        "authenticated_method_and_test_files": method_records,
        "authenticated_activation_tooling_files": tooling_records,
        "engineering_check_input_sha256": dict(checked_snapshot),
        "engineering_inputs_unchanged_from_pretest_snapshot_through_lock_build": True,
        "targeted_checks": {
            "pytest_command": ["python", "-m", "pytest", "-q", *TARGETED_TESTS],
            "pytest_exit_code": checks.pytest_exit_code,
            "pytest_passed_count": checks.pytest_passed_count,
            "ruff_command": ["python", "-m", "ruff", "check", *RUFF_TARGETS],
            "ruff_exit_code": checks.ruff_exit_code,
        },
        "source_adapter_runner_or_real_data_execution_locked_here": False,
        "source_specific_adapter_lock_required_before_each_source_execution": True,
        "training_authorized": False,
        "holdout_access_or_scoring_authorized": False,
        "scientific_evidence_increased": False,
    }
    lock_bytes = _json_bytes(implementation_lock)
    lock_sha = _bytes_sha256(lock_bytes)
    receipt = {
        "schema_version": "lifetwin.a35r1.protocol_receipt.v1",
        "content_time_basis": FIXED_CONTENT_TIME,
        "status": "validated_for_effective_activation",
        "classification": "protocol_and_engineering_traceability_not_scientific_evidence",
        "protocol_id": validation["protocol_id"],
        "parent_effective_protocol_chain_sha256": validation[
            "parent_effective_protocol_chain_sha256"
        ],
        "A34_terminal_marker_sha256": validation["A34_terminal_marker_sha256"],
        "A34_closeout_transaction_sha256": validation[
            "A34_closeout_transaction_sha256"
        ],
        "A35_original_candidate_status": "permanently_superseded_before_effective",
        "A35R1_protocol_bundle_sha256": validation["a35r1_protocol_bundle_sha256"],
        "A35R1_method_implementation_bundle_sha256": validation[
            "a35r1_method_implementation_bundle_sha256"
        ],
        "effective_protocol_chain_sha256": validation[
            "effective_protocol_chain_sha256"
        ],
        "implementation_lock_sha256": lock_sha,
        "preimage_journal_path": PREIMAGE_JOURNAL.as_posix(),
        "preimage_journal_sha256": preimage_journal_sha,
        "current_pointer_preconditions": validation["current_pointer_preconditions"],
        "engineering_checks": implementation_lock["targeted_checks"],
        "source_or_holdout_data_read_by_receipt_builder": False,
        "source_count_increment": 0,
        "training_authorized": False,
        "holdout_access_or_scoring_authorized": False,
        "scientific_evidence_increased": False,
    }
    receipt_bytes = _json_bytes(receipt)
    receipt_sha = _bytes_sha256(receipt_bytes)
    activation_commit_token = canonical_sha256(
        {
            "purpose": "A35R1_effective_activation_commit",
            "protocol_id": validation["protocol_id"],
            "effective_protocol_chain_sha256": validation[
                "effective_protocol_chain_sha256"
            ],
            "content_time_basis": FIXED_CONTENT_TIME,
        }
    )
    manifest = {
        "schema_version": "lifetwin.a35r1.effective_manifest.v1",
        "content_time_basis": FIXED_CONTENT_TIME,
        "status": "effective",
        "protocol_id": validation["protocol_id"],
        "effective_protocol_chain_sha256": validation[
            "effective_protocol_chain_sha256"
        ],
        "receipt_path": A35R1_RECEIPT.as_posix(),
        "receipt_sha256": receipt_sha,
        "implementation_lock_path": A35R1_IMPLEMENTATION_LOCK.as_posix(),
        "implementation_lock_sha256": lock_sha,
        "preimage_journal_path": PREIMAGE_JOURNAL.as_posix(),
        "preimage_journal_sha256": preimage_journal_sha,
        "activation_commit_token": activation_commit_token,
        "activation_requires_matching_CURRENT_STATE_TRANSACTION_POINTER": True,
        "activation_lock_path": ACTIVATION_LOCK.as_posix(),
        "activation_lock_must_be_absent_for_effective_evidence_or_source_execution": True,
        "standalone_manifest_is_not_activation_evidence": True,
        "A35_original_candidate_status": "permanently_superseded_before_effective",
        "fixed_source_order": EXPECTED_SOURCE_ORDER,
        "run_ids": {
            "MICHIGAN_BATTERY_LAB_NMC": "MICHIGAN_P100_DELAYED_ENTRY_RECERTIFICATION_V2_1_A35R1_A1",
            "MATR_A123_FASTCHARGE": "MATR_P100_DELAYED_ENTRY_RECERTIFICATION_V2_1_A35R1_A1",
            "UCONN_ISU_ILCC_AGING": "ISU_P100_DELAYED_ENTRY_RECERTIFICATION_V2_1_A35R1_A1",
        },
        "source_endpoint_recertification_execution_authorized": True,
        "source_specific_implementation_lock_required_before_execution": True,
        "training_authorized": False,
        "prediction_commitment_authorized": False,
        "holdout_numeric_access_authorized": False,
        "holdout_scoring_authorized": False,
        "source_count_increment_on_activation": 0,
        "current_counts": dict(EXPECTED_COUNTS),
        "scientific_evidence_increased_by_activation": False,
    }
    manifest_bytes = _json_bytes(manifest)
    manifest_sha = _bytes_sha256(manifest_bytes)

    state_outputs = _build_state_payloads(
        validation,
        receipt_sha,
        manifest_sha,
        lock_sha,
    )
    immutable: dict[Path, bytes] = {
        PREIMAGE_JOURNAL: preimage_journal_bytes,
        A35R1_RECEIPT: receipt_bytes,
        A35R1_EFFECTIVE_MANIFEST: manifest_bytes,
        A35R1_IMPLEMENTATION_LOCK: lock_bytes,
        **state_outputs,
    }
    pointer_outputs = _pointer_payloads(
        validation,
        state_outputs,
        receipt_sha,
        manifest_sha,
        lock_sha,
    )
    transaction = {
        "schema_version": "lifetwin.a35r1.current_state_transaction.v1",
        "content_time_basis": FIXED_CONTENT_TIME,
        "transaction_status": "prepared_payload_not_commit_marker",
        "protocol_id": validation["protocol_id"],
        "effective_protocol_chain_sha256": validation[
            "effective_protocol_chain_sha256"
        ],
        "activation_commit_token": activation_commit_token,
        "activation_lock_path": ACTIVATION_LOCK.as_posix(),
        "activation_lock_must_be_absent_for_effective_evidence_or_source_execution": True,
        "pre_update_sha256": dict(sorted(CURRENT_POINTER_PRECONDITIONS.items())),
        "immutable_output_sha256": {
            path.as_posix(): _bytes_sha256(content)
            for path, content in sorted(
                immutable.items(), key=lambda item: item[0].as_posix()
            )
        },
        "current_pointer_candidate_sha256": {
            path.as_posix(): _bytes_sha256(content)
            for path, content in sorted(
                pointer_outputs.items(), key=lambda item: item[0].as_posix()
            )
        },
        "source_gate_pointer_content_changes": False,
        "source_gate_pointer_sha256": CURRENT_POINTER_PRECONDITIONS[
            SOURCE_POINTER.as_posix()
        ],
        "current_counts": dict(EXPECTED_COUNTS),
        "scientific_evidence_increased_by_transaction": False,
        "commit_pointer_must_be_written_last": True,
    }
    transaction_bytes = _json_bytes(transaction)
    immutable[TRANSACTION_MANIFEST] = transaction_bytes
    transaction_sha = _bytes_sha256(transaction_bytes)
    commit_pointer = {
        "schema_version": "lifetwin.current_state_transaction_pointer.v1",
        "commit_status": "committed",
        "commit_pointer_written_last": True,
        "protocol_id": validation["protocol_id"],
        "effective_protocol_chain_sha256": validation[
            "effective_protocol_chain_sha256"
        ],
        "activation_commit_token": activation_commit_token,
        "activation_lock_path": ACTIVATION_LOCK.as_posix(),
        "activation_lock_must_be_absent_for_effective_evidence_or_source_execution": True,
        "transaction_manifest": TRANSACTION_MANIFEST.name,
        "transaction_manifest_sha256": transaction_sha,
        "current_files_sha256": {
            path.as_posix(): _bytes_sha256(content)
            for path, content in sorted(
                pointer_outputs.items(), key=lambda item: item[0].as_posix()
            )
        },
        "source_gate_pointer_sha256": CURRENT_POINTER_PRECONDITIONS[
            SOURCE_POINTER.as_posix()
        ],
        "scientific_evidence_increased_by_commit_pointer": False,
    }
    commit_bytes = _json_bytes(commit_pointer)
    digest_map = {
        path.as_posix(): _bytes_sha256(content)
        for path, content in sorted(
            {
                **immutable,
                **pointer_outputs,
                TRANSACTION_POINTER: commit_bytes,
            }.items(),
            key=lambda item: item[0].as_posix(),
        )
    }
    authenticated_input_digest_map = {
        path.as_posix(): digest
        for path, digest in sorted(
            authenticated_input_sha256.items(),
            key=lambda item: item[0].as_posix(),
        )
    }
    reviewed_digest = canonical_sha256(
        {
            "authenticated_input_sha256": authenticated_input_digest_map,
            "output_sha256": digest_map,
        }
    )
    summary = {
        "mode": "dry_run_no_files_written",
        "protocol_id": validation["protocol_id"],
        "effective_protocol_chain_sha256": validation[
            "effective_protocol_chain_sha256"
        ],
        "reviewed_digest": reviewed_digest,
        "output_count": len(digest_map),
        "output_sha256": digest_map,
        "authenticated_input_sha256": authenticated_input_digest_map,
        "current_pointer_preconditions": dict(
            sorted(CURRENT_POINTER_PRECONDITIONS.items())
        ),
        "source_endpoint_recertification_execution_authorized_after_apply": True,
        "training_authorized_after_apply": False,
        "holdout_scoring_authorized_after_apply": False,
        "source_or_holdout_data_read": False,
        "current_counts_after_apply": dict(EXPECTED_COUNTS),
        "commit_pointer_written_last_on_apply": True,
    }
    return FreezePlan(
        reviewed_digest=reviewed_digest,
        effective_protocol_chain_sha256=str(
            validation["effective_protocol_chain_sha256"]
        ),
        authenticated_input_sha256=authenticated_input_sha256,
        immutable_outputs=immutable,
        current_outputs_before_commit=pointer_outputs,
        commit_pointer_output=(TRANSACTION_POINTER, commit_bytes),
        summary=summary,
    )


def _atomic_write(path: Path, content: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    descriptor, temporary_name = tempfile.mkstemp(
        prefix=f".{path.name}.", suffix=".tmp", dir=path.parent
    )
    temporary = Path(temporary_name)
    try:
        with os.fdopen(descriptor, "wb") as stream:
            stream.write(content)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temporary, path)
    finally:
        if temporary.exists():
            temporary.unlink()


def _verify_preactivation_current(root: Path) -> None:
    for relative, expected in CURRENT_POINTER_PRECONDITIONS.items():
        path = root / relative
        actual = sha256_file(path)
        if actual != expected:
            raise A35R1ActivationError(
                f"current precondition changed before apply: {relative}"
            )


@contextmanager
def _activation_lock(root: Path, reviewed_digest: str):
    """Serialize activation; a crash leaves a fail-closed manual-review lock."""

    lock_path = root / ACTIVATION_LOCK
    lock_path.parent.mkdir(parents=True, exist_ok=True)
    try:
        descriptor = os.open(lock_path, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
    except FileExistsError as exc:
        raise A35R1ActivationError(
            f"A35R1 activation lock already exists: {ACTIVATION_LOCK}"
        ) from exc
    handle = _ActivationLockHandle()
    try:
        with os.fdopen(descriptor, "wb") as stream:
            stream.write((reviewed_digest + "\n").encode("ascii"))
            stream.flush()
            os.fsync(stream.fileno())
        yield handle
    finally:
        if handle.safe_to_release and lock_path.exists():
            lock_path.unlink()


def _verify_candidate_current_bytes(
    root: Path, candidates: Mapping[Path, bytes]
) -> None:
    expected = {
        path.as_posix(): _bytes_sha256(content)
        for path, content in sorted(
            candidates.items(), key=lambda item: item[0].as_posix()
        )
    }
    actual = {
        path.as_posix(): sha256_file(root / path)
        for path in sorted(candidates, key=lambda item: item.as_posix())
    }
    if actual != expected:
        raise A35R1ActivationError("aggregate current candidate verification failed")


def _verify_exact_outputs(
    root: Path, outputs: Mapping[Path, bytes], label: str
) -> None:
    for relative, expected in outputs.items():
        path = root / relative
        if not path.exists() or path.read_bytes() != expected:
            raise A35R1ActivationError(f"{label} verification failed: {relative}")


def _verify_authenticated_inputs(
    root: Path, expected_sha256: Mapping[Path, str], label: str
) -> None:
    for relative, expected in expected_sha256.items():
        path = root / relative
        if not path.exists() or sha256_file(path) != expected:
            raise A35R1ActivationError(
                f"{label} authenticated input verification failed: {relative}"
            )


def _verify_source_pointer(root: Path, label: str) -> None:
    expected = CURRENT_POINTER_PRECONDITIONS[SOURCE_POINTER.as_posix()]
    if sha256_file(root / SOURCE_POINTER) != expected:
        raise A35R1ActivationError(f"source gate pointer changed {label}")


def _rollback_bytes(
    root: Path,
    originals: Mapping[Path, bytes],
    *,
    _failure_injection_after_write: int | None = None,
) -> None:
    ordered = sorted(
        (path for path in originals if path != TRANSACTION_POINTER),
        key=lambda path: path.as_posix(),
    )
    if TRANSACTION_POINTER in originals:
        ordered.append(TRANSACTION_POINTER)
    for write_count, relative in enumerate(ordered, start=1):
        content = originals[relative]
        _atomic_write(root / relative, content)
        if _failure_injection_after_write == write_count:
            raise A35R1ActivationError(
                f"injected rollback failure after write {write_count}"
            )
    for relative, content in originals.items():
        if (root / relative).read_bytes() != content:
            raise A35R1ActivationError(f"rollback verification failed: {relative}")


def _decode_preimage_journal(content: bytes) -> dict[Path, bytes]:
    payload = json.loads(content)
    if payload.get("schema_version") != "lifetwin.a35r1.preimage_journal.v1":
        raise A35R1ActivationError("preimage journal schema drifted")
    entries = payload.get("preimage_entries")
    if not isinstance(entries, Mapping):
        raise A35R1ActivationError("preimage journal entries are invalid")
    decoded: dict[Path, bytes] = {}
    for relative, record_value in entries.items():
        if not isinstance(record_value, Mapping):
            raise A35R1ActivationError("preimage journal record is invalid")
        raw = base64.b64decode(str(record_value["content_base64"]), validate=True)
        if len(raw) != record_value.get("size_bytes"):
            raise A35R1ActivationError("preimage journal size mismatch")
        if _bytes_sha256(raw) != record_value.get("sha256"):
            raise A35R1ActivationError("preimage journal hash mismatch")
        decoded[Path(str(relative))] = raw
    if {path.as_posix() for path in decoded} != set(CURRENT_POINTER_PRECONDITIONS):
        raise A35R1ActivationError("preimage journal path set drifted")
    return decoded


def recompute_plan_digest(
    plan: FreezePlan,
) -> tuple[str, dict[str, str], dict[str, str]]:
    """Authenticate the actual bytes carried by a plan immediately before apply."""

    immutable_paths = set(plan.immutable_outputs)
    current_paths = set(plan.current_outputs_before_commit)
    commit_path = plan.commit_pointer_output[0]
    if immutable_paths & current_paths:
        raise A35R1ActivationError("immutable and current output paths overlap")
    if commit_path in immutable_paths or commit_path in current_paths:
        raise A35R1ActivationError("commit pointer path overlaps another output")
    output_sha256 = {
        path.as_posix(): _bytes_sha256(content)
        for path, content in sorted(
            plan.all_outputs.items(), key=lambda item: item[0].as_posix()
        )
    }
    authenticated_input_sha256 = {
        path.as_posix(): digest
        for path, digest in sorted(
            plan.authenticated_input_sha256.items(),
            key=lambda item: item[0].as_posix(),
        )
    }
    reviewed_material = {
        "authenticated_input_sha256": authenticated_input_sha256,
        "output_sha256": output_sha256,
    }
    return (
        canonical_sha256(reviewed_material),
        output_sha256,
        authenticated_input_sha256,
    )


def apply_freeze_plan(
    workspace_root: Path,
    plan: FreezePlan,
    *,
    reviewed_digest: str,
    _failure_injection_after_current_write: int | None = None,
    _test_after_lock_before_input_check_hook: Callable[[], None] | None = None,
    _test_before_precommit_hook: Callable[[], None] | None = None,
    _test_after_commit_before_postcommit_hook: Callable[[], None] | None = None,
    _test_rollback_failure_after_write: int | None = None,
) -> dict[str, Any]:
    """Apply exactly one reviewed transaction; commit pointer is written last."""

    (
        recomputed_digest,
        recomputed_output_sha,
        recomputed_input_sha,
    ) = recompute_plan_digest(plan)
    if not (
        reviewed_digest == plan.reviewed_digest == recomputed_digest
        and plan.summary.get("reviewed_digest") == recomputed_digest
        and plan.summary.get("output_sha256") == recomputed_output_sha
        and plan.summary.get("authenticated_input_sha256") == recomputed_input_sha
    ):
        raise A35R1ActivationError(
            "reviewed digest, plan digest, summary, or actual plan bytes do not match"
        )
    root = workspace_root.resolve()
    with _activation_lock(root, reviewed_digest) as lock_handle:
        originals: dict[Path, bytes] = {}
        newly_created_immutable: list[Path] = []
        journal_was_persisted = False
        try:
            if _test_after_lock_before_input_check_hook is not None:
                _test_after_lock_before_input_check_hook()
            _verify_authenticated_inputs(
                root, plan.authenticated_input_sha256, "prewrite"
            )
            _verify_preactivation_current(root)
            journal_content = plan.immutable_outputs.get(PREIMAGE_JOURNAL)
            if journal_content is None:
                raise A35R1ActivationError(
                    "reviewed plan is missing the preimage journal"
                )
            originals = _decode_preimage_journal(journal_content)
            for relative, content in originals.items():
                if (root / relative).read_bytes() != content:
                    raise A35R1ActivationError(
                        f"preimage no longer matches current bytes: {relative}"
                    )
            journal_destination = root / PREIMAGE_JOURNAL
            if journal_destination.exists():
                if journal_destination.read_bytes() != journal_content:
                    raise A35R1ActivationError(
                        "persistent A35R1 preimage journal exists with different bytes"
                    )
            else:
                _atomic_write(journal_destination, journal_content)
                newly_created_immutable.append(PREIMAGE_JOURNAL)
            journal_was_persisted = True
            for relative, content in plan.immutable_outputs.items():
                if relative == PREIMAGE_JOURNAL:
                    continue
                destination = root / relative
                if destination.exists():
                    if destination.read_bytes() != content:
                        raise A35R1ActivationError(
                            "immutable A35R1 output already exists with different "
                            f"bytes: {relative}"
                        )
                    continue
                _atomic_write(destination, content)
                newly_created_immutable.append(relative)

            _verify_preactivation_current(root)
            writes_completed = 0
            for relative, content in plan.current_outputs_before_commit.items():
                _atomic_write(root / relative, content)
                writes_completed += 1
                if _failure_injection_after_current_write == writes_completed:
                    raise A35R1ActivationError(
                        f"injected failure after current write {writes_completed}"
                    )
            if _test_before_precommit_hook is not None:
                _test_before_precommit_hook()
            _verify_authenticated_inputs(
                root, plan.authenticated_input_sha256, "precommit"
            )
            _verify_exact_outputs(
                root, plan.immutable_outputs, "precommit immutable output"
            )
            _verify_candidate_current_bytes(root, plan.current_outputs_before_commit)
            _verify_source_pointer(root, "before the final commit")
            old_commit_expected = CURRENT_POINTER_PRECONDITIONS[
                TRANSACTION_POINTER.as_posix()
            ]
            if sha256_file(root / TRANSACTION_POINTER) != old_commit_expected:
                raise A35R1ActivationError(
                    "old commit pointer changed before the final commit"
                )

            commit_relative, commit_content = plan.commit_pointer_output
            _atomic_write(root / commit_relative, commit_content)
            if _test_after_commit_before_postcommit_hook is not None:
                _test_after_commit_before_postcommit_hook()
            _verify_authenticated_inputs(
                root, plan.authenticated_input_sha256, "postcommit"
            )
            _verify_exact_outputs(
                root, plan.immutable_outputs, "postcommit immutable output"
            )
            _verify_candidate_current_bytes(root, plan.current_outputs_before_commit)
            _verify_source_pointer(root, "after the final commit")
            if (root / commit_relative).read_bytes() != commit_content:
                raise A35R1ActivationError("commit pointer verification failed")
        except BaseException:
            try:
                if originals:
                    _rollback_bytes(
                        root,
                        originals,
                        _failure_injection_after_write=(
                            _test_rollback_failure_after_write
                        ),
                    )
                    _verify_preactivation_current(root)
                for relative in reversed(newly_created_immutable):
                    if relative == PREIMAGE_JOURNAL:
                        continue
                    destination = root / relative
                    if destination.exists():
                        destination.unlink()
                journal_expected = plan.immutable_outputs.get(PREIMAGE_JOURNAL)
                if journal_was_persisted and journal_expected is not None:
                    _atomic_write(root / PREIMAGE_JOURNAL, journal_expected)
                    _verify_exact_outputs(
                        root,
                        {PREIMAGE_JOURNAL: journal_expected},
                        "rollback preimage journal",
                    )
            except BaseException as rollback_error:
                raise A35R1ActivationError(
                    "A35R1 activation rollback failed; persistent lock and preimage "
                    "journal retained for manual recovery"
                ) from rollback_error
            lock_handle.safe_to_release = True
            raise
        lock_handle.safe_to_release = True
    return {
        **plan.summary,
        "mode": "applied_reviewed_digest",
        "applied": True,
        "commit_pointer": commit_relative.as_posix(),
        "commit_pointer_sha256": _bytes_sha256(commit_content),
    }
