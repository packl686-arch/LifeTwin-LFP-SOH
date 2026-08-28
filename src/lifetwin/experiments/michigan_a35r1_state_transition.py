"""Build and validate the post-Michigan A35R1 current-state transaction.

The builder authenticates only the Michigan aggregate, ``COMPLETE.json``,
``PAYLOAD_MANIFEST.json``, and the already-current pointer surfaces.  It never
opens either individual-level JSONL payload.  Dry run is the default; applying
requires an exact reviewed digest and writes ``CURRENT_STATE_TRANSACTION_POINTER``
last.

This transition records a completed computation and a passed 25/25 support
gate.  It deliberately leaves measurement comparability, corrected model-ready
status, training, prediction commitment, and holdout access/scoring closed.
"""

from __future__ import annotations

import base64
import copy
import hashlib
import json
import os
import tempfile
from contextlib import contextmanager
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Any, Callable, Mapping
from zoneinfo import ZoneInfo


RESEARCH = Path("research/early_cycle_shift")
OUTPUTS = RESEARCH / "q1_v2_outputs"
PROTOCOLS = RESEARCH / "q1_protocol_v2"
CURRENT_STATUS = RESEARCH / "CURRENT_STATUS.md"

PROTOCOL_POINTER = PROTOCOLS / "PROTOCOL_CURRENT_POINTER.json"
RESEARCH_POINTER = OUTPUTS / "CURRENT_RESEARCH_STATE_POINTER.json"
EXECUTION_POINTER = OUTPUTS / "EXECUTION_STATUS_CURRENT_POINTER.json"
ENDPOINT_POINTER = OUTPUTS / "ENDPOINT_RECERTIFICATION_CURRENT_POINTER.json"
SOURCE_POINTER = OUTPUTS / "SOURCE_GATE_CURRENT_POINTER.json"
TRANSACTION_POINTER = OUTPUTS / "CURRENT_STATE_TRANSACTION_POINTER.json"

MICHIGAN_DIRECTORY = OUTPUTS / "m35r1a1"
MICHIGAN_AGGREGATE = MICHIGAN_DIRECTORY / "aggregate_recertification.json"
MICHIGAN_COMPLETE = MICHIGAN_DIRECTORY / "COMPLETE.json"
MICHIGAN_PAYLOAD_MANIFEST = MICHIGAN_DIRECTORY / "PAYLOAD_MANIFEST.json"
MICHIGAN_SOURCE_LOCK = PROTOCOLS / (
    "MICHIGAN_P100_RECERTIFICATION_IMPLEMENTATION_LOCK_A35R1_20260825.json"
)
MICHIGAN_SOURCE_LOCK_RECEIPT = PROTOCOLS / (
    "MICHIGAN_P100_RECERTIFICATION_IMPLEMENTATION_LOCK_A35R1_RECEIPT_20260825.json"
)

PROTOCOL_ID = "LIFETWIN_Q1_V2_1_A35R1_20260825"
RUN_ID = "MICHIGAN_P100_DELAYED_ENTRY_RECERTIFICATION_V2_1_A35R1_A1"
SOURCE_FAMILY_ID = "MICHIGAN_BATTERY_LAB_NMC"
NEXT_SOURCE = "MATR_A123_FASTCHARGE"
FINAL_SOURCE = "UCONN_ISU_ILCC_AGING"
TRANSITION_ID = "A35R1_MICHIGAN_COMPLETE_MATR_PENDING_20260825"

RESEARCH_STATE_JSON = OUTPUTS / (
    "CURRENT_RESEARCH_STATE_V2_1_A35R1_MICHIGAN_COMPLETE_MATR_PENDING_20260825.json"
)
RESEARCH_STATE_MD = RESEARCH_STATE_JSON.with_suffix(".md")
EXECUTION_STATE_JSON = OUTPUTS / (
    "CURRENT_EXECUTION_STATUS_V2_1_A35R1_MICHIGAN_COMPLETE_MATR_PENDING_20260825.json"
)
EXECUTION_STATE_MD = EXECUTION_STATE_JSON.with_suffix(".md")
ENDPOINT_STATE_JSON = OUTPUTS / (
    "CURRENT_ENDPOINT_RECERTIFICATION_STATUS_V2_1_A35R1_"
    "MICHIGAN_COMPLETE_MATR_PENDING_20260825.json"
)
ENDPOINT_STATE_MD = ENDPOINT_STATE_JSON.with_suffix(".md")
SOURCE_STATE_JSON = OUTPUTS / (
    "CURRENT_SOURCE_GATE_STATUS_V2_1_A35R1_MICHIGAN_COMPLETE_20260825.json"
)
SOURCE_STATE_MD = SOURCE_STATE_JSON.with_suffix(".md")
CURRENT_STATUS_SNAPSHOT = OUTPUTS / (
    "CURRENT_STATUS_A35R1_MICHIGAN_COMPLETE_MATR_PENDING_20260825.md"
)
TRANSACTION_MANIFEST = OUTPUTS / (
    "A35R1_MICHIGAN_COMPLETE_CURRENT_STATE_TRANSACTION_20260825.json"
)
PREIMAGE_JOURNAL = OUTPUTS / (
    "A35R1_MICHIGAN_COMPLETE_CURRENT_STATE_PREIMAGE_JOURNAL_20260825.json"
)
TIME_METADATA_ERRATUM_JSON = OUTPUTS / (
    "MICHIGAN_P100_RECERTIFICATION_SOURCE_LOCK_TIME_METADATA_ERRATUM_"
    "A35R1_20260825.json"
)
TIME_METADATA_ERRATUM_MD = TIME_METADATA_ERRATUM_JSON.with_suffix(".md")
APPLY_LOCK = OUTPUTS / ".A35R1_MICHIGAN_COMPLETE_STATE_TRANSACTION.lock"

EXPECTED_PAYLOAD_NAMES = {
    "aggregate_recertification.json",
    "cell_interval_endpoints_development_only.jsonl",
    "prefix_inputs_development_only.jsonl",
    "recertification_manifest.json",
    "recertification_report.md",
}
CURRENT_MUTABLE_PATHS = (
    PROTOCOL_POINTER,
    RESEARCH_POINTER,
    EXECUTION_POINTER,
    ENDPOINT_POINTER,
    SOURCE_POINTER,
    CURRENT_STATUS,
    TRANSACTION_POINTER,
)


class MichiganStateTransitionError(RuntimeError):
    """Raised when evidence or a coordinated transition is inconsistent."""


@dataclass(frozen=True)
class MichiganTerminalEvidence:
    aggregate_sha256: str
    complete_sha256: str
    payload_manifest_sha256: str
    finalized_at_local: str
    at_risk: int
    interval_events: int
    right_censored: int
    support_status: str
    planned_schedule_provenance: str
    common_schedule_sensitivity_executed: bool
    car_identified: bool
    comparable_increment: int
    model_ready_increment: int
    holdout_increment: int

    def to_dict(self) -> dict[str, Any]:
        return {
            "aggregate_path": MICHIGAN_AGGREGATE.as_posix(),
            "aggregate_sha256": self.aggregate_sha256,
            "complete_path": MICHIGAN_COMPLETE.as_posix(),
            "complete_sha256": self.complete_sha256,
            "payload_manifest_path": MICHIGAN_PAYLOAD_MANIFEST.as_posix(),
            "payload_manifest_sha256": self.payload_manifest_sha256,
            "individual_JSONL_opened_by_state_transition": False,
            "finalized_at_local": self.finalized_at_local,
            "computation_status": "completed",
            "scientific_support_gate_status": self.support_status,
            "primary_at_risk": self.at_risk,
            "primary_interval_events": self.interval_events,
            "primary_right_censored": self.right_censored,
            "analysis_eligible_comparable_family_increment": (
                self.comparable_increment
            ),
            "corrected_model_ready_family_increment": self.model_ready_increment,
            "holdout_family_increment": self.holdout_increment,
            "planned_schedule_provenance": self.planned_schedule_provenance,
            "CAR_or_noninformative_inspection_established": self.car_identified,
            "common_schedule_sensitivity_executed": (
                self.common_schedule_sensitivity_executed
            ),
            "model_performance_evidence": False,
        }


@dataclass(frozen=True)
class MichiganStateTransitionPlan:
    reviewed_digest: str
    evidence: MichiganTerminalEvidence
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
class _LockHandle:
    safe_to_release: bool = False


def _sha256_bytes(payload: bytes) -> str:
    return hashlib.sha256(payload).hexdigest()


def _sha256(path: Path) -> str:
    return _sha256_bytes(path.read_bytes())


def _json_bytes(payload: Mapping[str, Any]) -> bytes:
    return (json.dumps(payload, indent=2, sort_keys=True) + "\n").encode("utf-8")


def _text_bytes(value: str) -> bytes:
    return value.rstrip().encode("utf-8") + b"\n"


def _load_json(path: Path, label: str) -> dict[str, Any]:
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        raise MichiganStateTransitionError(f"invalid {label} JSON: {path}") from exc
    if not isinstance(payload, dict):
        raise MichiganStateTransitionError(f"{label} root is not an object")
    return payload


def _equal(actual: Any, expected: Any, label: str) -> None:
    if actual != expected:
        raise MichiganStateTransitionError(
            f"{label} drifted: {actual!r} != {expected!r}"
        )


def _validate_status_time(status_time: str) -> str:
    try:
        parsed = datetime.fromisoformat(status_time)
    except ValueError as exc:
        raise MichiganStateTransitionError("status_time is not ISO-8601") from exc
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        raise MichiganStateTransitionError("status_time must include an offset")
    if parsed.utcoffset().total_seconds() != 8 * 3600:
        raise MichiganStateTransitionError("status_time must use Asia/Shanghai +08:00")
    return parsed.isoformat(timespec="seconds")


def _filesystem_time_iso(timestamp: float) -> str:
    return datetime.fromtimestamp(timestamp, tz=ZoneInfo("Asia/Shanghai")).isoformat(
        timespec="microseconds"
    )


def _build_time_metadata_erratum(
    root: Path,
    *,
    status_time: str,
    complete: Mapping[str, Any],
) -> tuple[bytes, bytes, dict[Path, str]]:
    """Forward-correct the source-lock receipt's non-authoritative time label."""

    lock_path = root / MICHIGAN_SOURCE_LOCK
    receipt_path = root / MICHIGAN_SOURCE_LOCK_RECEIPT
    lock = _load_json(lock_path, "Michigan source implementation lock")
    receipt = _load_json(receipt_path, "Michigan source-lock receipt")
    lock_hash = _sha256(lock_path)
    receipt_hash = _sha256(receipt_path)
    _equal(lock.get("run_id"), RUN_ID, "source-lock run ID")
    _equal(receipt.get("run_id"), RUN_ID, "source-lock receipt run ID")
    _equal(
        receipt.get("source_implementation_lock", {}).get("sha256"),
        lock_hash,
        "receipt-to-source-lock hash",
    )
    _equal(
        receipt.get("content_time_basis"),
        "2026-08-25T02:42:00+08:00",
        "receipt planned time label",
    )
    run_started = complete.get("reservation", {}).get("run_started", {})
    started_at = run_started.get("started_at_local")
    finalized_at = complete.get("finalized_at_local")
    if not isinstance(started_at, str) or not isinstance(finalized_at, str):
        raise MichiganStateTransitionError("run chronology is missing from COMPLETE")
    lock_stat = lock_path.stat()
    receipt_stat = receipt_path.stat()
    lock_created = _filesystem_time_iso(lock_stat.st_ctime)
    lock_written = _filesystem_time_iso(lock_stat.st_mtime)
    receipt_created = _filesystem_time_iso(receipt_stat.st_ctime)
    receipt_written = _filesystem_time_iso(receipt_stat.st_mtime)
    planned = datetime.fromisoformat(str(receipt["content_time_basis"]))
    observed_receipt_write = datetime.fromtimestamp(
        receipt_stat.st_mtime, tz=ZoneInfo("Asia/Shanghai")
    )
    offset_seconds = (planned - observed_receipt_write).total_seconds()
    if offset_seconds <= 0:
        raise MichiganStateTransitionError(
            "expected source-lock receipt future-label discrepancy is absent"
        )
    payload = {
        "schema_version": "lifetwin.michigan_a35r1.source_lock_time_metadata_erratum.v1",
        "erratum_status_time": status_time,
        "classification": "forward_time_metadata_erratum_not_rewrite",
        "affected_files_preserved_without_modification": True,
        "source_lock": {
            "path": MICHIGAN_SOURCE_LOCK.as_posix(),
            "sha256": lock_hash,
            "filesystem_creation_time_local": lock_created,
            "filesystem_last_write_time_local": lock_written,
        },
        "source_lock_receipt": {
            "path": MICHIGAN_SOURCE_LOCK_RECEIPT.as_posix(),
            "sha256": receipt_hash,
            "content_time_basis_as_written": receipt["content_time_basis"],
            "filesystem_creation_time_local": receipt_created,
            "filesystem_last_write_time_local": receipt_written,
            "planned_label_ahead_of_observed_write_seconds": offset_seconds,
        },
        "terminal_completion": {
            "path": MICHIGAN_COMPLETE.as_posix(),
            "sha256": _sha256(root / MICHIGAN_COMPLETE),
            "RUN_STARTED_started_at_local": started_at,
            "COMPLETE_finalized_at_local": finalized_at,
        },
        "authoritative_chronology": [
            "source-lock and receipt filesystem creation/last-write metadata",
            "RUN_STARTED.started_at_local embedded in COMPLETE",
            "COMPLETE.finalized_at_local",
        ],
        "interpretation": (
            "receipt content_time_basis 2026-08-25T02:42:00+08:00 was an "
            "incorrect planned verification label and is not an actual file-write "
            "timestamp; the immutable original is retained"
        ),
        "scientific_counts_or_support_decision_changed_by_erratum": False,
        "engineering_or_scientific_evidence_increased_by_erratum": False,
    }
    markdown = _text_bytes(
        "\n".join(
            [
                "# Michigan A35R1 source-lock 时间元数据前向勘误",
                "",
                f"勘误生成时间：`{status_time}`",
                "",
                f"- Source lock SHA-256：`{lock_hash}`。",
                f"- Source-lock receipt SHA-256：`{receipt_hash}`。",
                f"- COMPLETE SHA-256：`{payload['terminal_completion']['sha256']}`。",
                "- receipt 中的 `2026-08-25T02:42:00+08:00` 是错误的计划验证标签，不是实际文件写入时间。",
                f"- 文件系统显示 receipt 最后写入为 `{receipt_written}`；RUN_STARTED 为 `{started_at}`；COMPLETE 为 `{finalized_at}`。",
                "- 原 lock/receipt/COMPLETE 均不改写；本勘误不改变 40/40 支持结果，也不改变可比、模型就绪或留出计数。",
            ]
        )
    )
    return (
        _json_bytes(payload),
        markdown,
        {MICHIGAN_SOURCE_LOCK: lock_hash, MICHIGAN_SOURCE_LOCK_RECEIPT: receipt_hash},
    )


def verify_michigan_terminal(workspace_root: Path) -> MichiganTerminalEvidence:
    """Authenticate aggregate-only terminal evidence without opening JSONL rows."""

    root = workspace_root.resolve()
    directory = (root / MICHIGAN_DIRECTORY).resolve()
    try:
        directory.relative_to(root)
    except ValueError as exc:
        raise MichiganStateTransitionError("Michigan directory escapes workspace") from exc
    if not directory.is_dir() or directory.is_symlink():
        raise MichiganStateTransitionError("Michigan final directory is unavailable")

    aggregate_path = root / MICHIGAN_AGGREGATE
    complete_path = root / MICHIGAN_COMPLETE
    payload_path = root / MICHIGAN_PAYLOAD_MANIFEST
    for path in (aggregate_path, complete_path, payload_path):
        if not path.is_file() or path.is_symlink():
            raise MichiganStateTransitionError(
                f"required aggregate terminal file is unavailable: {path.name}"
            )

    # These are the only three Michigan result files opened by this function.
    aggregate = _load_json(aggregate_path, "Michigan aggregate")
    complete = _load_json(complete_path, "Michigan COMPLETE")
    payload = _load_json(payload_path, "Michigan payload manifest")
    aggregate_hash = _sha256(aggregate_path)
    complete_hash = _sha256(complete_path)
    payload_hash = _sha256(payload_path)

    _equal(aggregate.get("run_id"), RUN_ID, "aggregate run ID")
    _equal(aggregate.get("source_family_id"), SOURCE_FAMILY_ID, "source family")
    _equal(complete.get("run_id"), RUN_ID, "COMPLETE run ID")
    _equal(payload.get("run_id"), RUN_ID, "payload manifest run ID")
    _equal(complete.get("event"), "COMPLETE", "terminal event")
    _equal(
        complete.get("details", {}).get("computation_status"),
        "completed",
        "computation status",
    )
    _equal(complete.get("reservation_integrity_verified"), True, "reservation")
    _equal(complete.get("payload_manifest"), payload_path.name, "manifest name")
    _equal(
        complete.get("payload_manifest_sha256"), payload_hash, "COMPLETE manifest hash"
    )
    entries = payload.get("payload_entries")
    if not isinstance(entries, list):
        raise MichiganStateTransitionError("payload entries are invalid")
    names = {
        entry.get("relative_path")
        for entry in entries
        if isinstance(entry, Mapping)
    }
    _equal(names, EXPECTED_PAYLOAD_NAMES, "sealed payload name set")
    _equal(payload.get("payload_file_count"), len(entries), "manifest file count")
    _equal(complete.get("payload_file_count"), len(entries), "COMPLETE file count")
    aggregate_entries = [
        entry
        for entry in entries
        if isinstance(entry, Mapping)
        and entry.get("relative_path") == aggregate_path.name
    ]
    _equal(len(aggregate_entries), 1, "aggregate manifest entry count")
    aggregate_entry = aggregate_entries[0]
    _equal(aggregate_entry.get("sha256"), aggregate_hash, "aggregate payload hash")
    _equal(
        aggregate_entry.get("size_bytes"),
        aggregate_path.stat().st_size,
        "aggregate payload size",
    )

    gate = aggregate.get("primary_support_gate")
    if not isinstance(gate, Mapping):
        raise MichiganStateTransitionError("primary support gate is absent")
    _equal(gate.get("variant"), "primary_80", "primary variant")
    _equal(gate.get("minimum_at_risk"), 25, "minimum at-risk support")
    _equal(gate.get("minimum_interval_events"), 25, "minimum event support")
    _equal(gate.get("observed_at_risk"), 40, "observed at-risk")
    _equal(gate.get("observed_interval_events"), 40, "observed events")
    _equal(
        gate.get("scientific_support_gate_status"),
        "passed_support_gate",
        "support status",
    )
    primary = aggregate.get("variant_flows", {}).get("primary_80")
    if not isinstance(primary, Mapping):
        raise MichiganStateTransitionError("primary endpoint flow is absent")
    _equal(primary.get("total"), 40, "primary ITT total")
    _equal(primary.get("interval_event"), 40, "primary interval events")
    _equal(primary.get("right_censored"), 0, "primary right-censored")
    _equal(
        primary.get("terminal_reason_counts", {}).get("at_risk"),
        40,
        "primary at-risk terminal flow",
    )
    _equal(
        primary.get("at_risk_event_censor_equation_passed"),
        True,
        "primary risk-flow equation",
    )
    _equal(primary.get("total_terminal_reason_equation_passed"), True, "ITT flow")

    details = complete.get("details")
    if not isinstance(details, Mapping):
        raise MichiganStateTransitionError("COMPLETE details are absent")
    for current, key, expected, label in (
        (aggregate, "analysis_eligible_comparable_family_increment", 0, "aggregate comparable increment"),
        (aggregate, "model_ready_family_increment", 0, "aggregate model-ready increment"),
        (aggregate, "training_authorized", False, "aggregate training gate"),
        (aggregate, "prediction_commitment_authorized", False, "aggregate prediction gate"),
        (aggregate, "holdout_scoring_authorized", False, "aggregate holdout gate"),
        (details, "analysis_eligible_comparable_family_increment", 0, "COMPLETE comparable increment"),
        (details, "model_ready_family_increment", 0, "COMPLETE model-ready increment"),
        (details, "training_authorized", False, "COMPLETE training gate"),
        (details, "holdout_scoring_authorized", False, "COMPLETE holdout gate"),
    ):
        _equal(current.get(key), expected, label)
    _equal(
        aggregate.get("support_pass_equals_measurement_comparability"),
        False,
        "support/comparability boundary",
    )
    _equal(
        aggregate.get("candidate_implementation_is_model_performance_evidence"),
        False,
        "model-performance boundary",
    )

    inspection = aggregate.get("inspection_process_diagnostics")
    if not isinstance(inspection, Mapping):
        raise MichiganStateTransitionError("inspection diagnostics are absent")
    _equal(
        inspection.get("planned_schedule_provenance"),
        "not_established_by_candidate_adapter",
        "planned schedule provenance",
    )
    reason_audit = inspection.get("capacity_row_reason_and_position_audit")
    if not isinstance(reason_audit, Mapping):
        raise MichiganStateTransitionError("capacity reason audit is absent")
    _equal(
        reason_audit.get("common_schedule_sensitivity_executed"),
        False,
        "common-schedule sensitivity",
    )
    boundary = reason_audit.get("capacity_QC_failure_vs_absent_future_record_boundary")
    if not isinstance(boundary, str) or "cannot distinguish" not in boundary:
        raise MichiganStateTransitionError("CAR/inspection boundary is overstated")

    finalized = complete.get("finalized_at_local")
    if not isinstance(finalized, str) or not finalized:
        raise MichiganStateTransitionError("completion timestamp is missing")
    return MichiganTerminalEvidence(
        aggregate_sha256=aggregate_hash,
        complete_sha256=complete_hash,
        payload_manifest_sha256=payload_hash,
        finalized_at_local=finalized,
        at_risk=40,
        interval_events=40,
        right_censored=0,
        support_status="passed_support_gate",
        planned_schedule_provenance="not_established_by_candidate_adapter",
        common_schedule_sensitivity_executed=False,
        car_identified=False,
        comparable_increment=0,
        model_ready_increment=0,
        holdout_increment=0,
    )


def _load_current_pointer_inputs(root: Path) -> tuple[dict[Path, bytes], dict[str, Any]]:
    raw: dict[Path, bytes] = {}
    parsed: dict[str, Any] = {}
    names = {
        "protocol": PROTOCOL_POINTER,
        "research": RESEARCH_POINTER,
        "execution": EXECUTION_POINTER,
        "endpoint": ENDPOINT_POINTER,
        "source": SOURCE_POINTER,
        "transaction": TRANSACTION_POINTER,
    }
    for role, relative in names.items():
        path = root / relative
        content = path.read_bytes()
        raw[relative] = content
        try:
            value = json.loads(content)
        except json.JSONDecodeError as exc:
            raise MichiganStateTransitionError(f"invalid current {role} pointer") from exc
        if not isinstance(value, dict):
            raise MichiganStateTransitionError(f"current {role} pointer is not an object")
        parsed[role] = value
    raw[CURRENT_STATUS] = (root / CURRENT_STATUS).read_bytes()

    protocol = parsed["protocol"]
    transaction = parsed["transaction"]
    _equal(protocol.get("effective_protocol_id"), PROTOCOL_ID, "current protocol")
    _equal(transaction.get("protocol_id"), PROTOCOL_ID, "current transaction protocol")
    _equal(transaction.get("commit_status"), "committed", "current transaction")
    _equal(transaction.get("commit_pointer_written_last"), True, "prior commit-last")
    _equal(
        transaction.get("effective_protocol_chain_sha256"),
        protocol.get("effective_protocol_chain_sha256"),
        "prior protocol chain",
    )
    _equal(
        transaction.get("activation_commit_token"),
        protocol.get("activation_commit_token"),
        "prior activation token",
    )
    current_hashes = transaction.get("current_files_sha256")
    if not isinstance(current_hashes, Mapping):
        raise MichiganStateTransitionError("prior current-file hashes are absent")
    for relative in (
        PROTOCOL_POINTER,
        RESEARCH_POINTER,
        EXECUTION_POINTER,
        ENDPOINT_POINTER,
        CURRENT_STATUS,
    ):
        _equal(
            current_hashes.get(relative.as_posix()),
            _sha256_bytes(raw[relative]),
            f"prior current hash {relative}",
        )
    _equal(
        transaction.get("source_gate_pointer_sha256"),
        _sha256_bytes(raw[SOURCE_POINTER]),
        "prior source pointer hash",
    )
    _equal(
        parsed["execution"].get("execution_status"),
        "ready_not_started",
        "prior execution status",
    )
    _equal(
        parsed["execution"].get("current_status_json"),
        "CURRENT_EXECUTION_STATUS_V2_1_A35R1_EFFECTIVE_PREEXECUTION_20260825.json",
        "prior execution target",
    )
    _equal(
        parsed["research"].get("current_state_json"),
        "CURRENT_RESEARCH_STATE_V2_1_A35R1_EFFECTIVE_PREEXECUTION_20260825.json",
        "prior research target",
    )
    _equal(
        parsed["endpoint"].get("current_status_json"),
        "CURRENT_ENDPOINT_RECERTIFICATION_STATUS_V2_1_A35R1_EFFECTIVE_PREEXECUTION_20260825.json",
        "prior endpoint target",
    )
    return raw, parsed


def _state_markdown(title: str, status_time: str) -> bytes:
    lines = [
        f"# {title}",
        "",
        f"状态时间：`{status_time}`",
        "",
        "- A35R1 仍是当前有效协议；本次只前向收口 Michigan 第一来源运行。",
        "- Michigan 计算已完成；primary p100 为 40 at-risk、40 interval events、0 right-censored，支持数量门通过。",
        "- Michigan 的可比来源增量为 0，校正后模型就绪来源增量为 0；40/40 不是模型性能或确认性证据。",
        "- 计划巡检来源和 CAR/非信息性巡检假设尚未建立；共同日程敏感性尚未执行。",
        "- Michigan source-lock receipt 的 02:42:00 是错误的计划验证标签；前向勘误已保留原文件并以文件写入、RUN_STARTED 与 COMPLETE 时间为权威。",
        "- 下一固定来源为 MATR，随后 ISU；两者均尚未开始 A35R1 重认证。",
        "- 当前仍为 4 个支持来源、3 个历史可比来源、0 个校正后模型就绪来源、0 个区间内部留出来源。",
        "- 模型训练、预测承诺、留出数值访问和留出评分仍为 No-Go。",
        "- JCR Q1 质量门仍未达到。",
    ]
    return _text_bytes("\n".join(lines))


def _build_state_outputs(
    *,
    status_time: str,
    chain: str,
    evidence: MichiganTerminalEvidence,
    prior_source_pointer: Mapping[str, Any],
    prior_source_pointer_sha256: str,
    time_erratum_sha256: str,
) -> dict[Path, bytes]:
    common = {
        "status_time": status_time,
        "effective_protocol_id": PROTOCOL_ID,
        "effective_protocol_chain_sha256": chain,
        "source_endpoint_recertification_execution_authorized": True,
        "training_authorized": False,
        "prediction_commitment_authorized": False,
        "holdout_numeric_access_authorized": False,
        "holdout_scoring_authorized": False,
        "support_qualified_development_families": 4,
        "historical_interval_analysis_eligible_comparable_development_families": 3,
        "corrected_endpoint_model_ready_development_families": 0,
        "interval_internal_holdout_families": 0,
        "Michigan_source_lock_time_metadata_erratum": {
            "path": TIME_METADATA_ERRATUM_JSON.as_posix(),
            "sha256": time_erratum_sha256,
            "changes_scientific_counts": False,
        },
    }
    terminal = evidence.to_dict()
    research = {
        "schema_version": "lifetwin.current_research_state.v2.1.a35r1.michigan_complete",
        **common,
        "state": "A35R1_michigan_completed_MATR_pending",
        "latest_completed_execution": RUN_ID,
        "in_flight_execution": None,
        "next_fixed_source": NEXT_SOURCE,
        "remaining_fixed_source_order": [NEXT_SOURCE, FINAL_SOURCE],
        "Michigan_A35R1_terminal_evidence": terminal,
        "scientific_evidence_increased_by_state_transition_mechanics": False,
        "JCR_Q1_readiness": "not_reached",
    }
    execution = {
        "schema_version": "lifetwin.current_execution_status.v2.1.a35r1.michigan_complete",
        **common,
        "execution_status": "michigan_completed_matr_pending",
        "latest_completed_execution": {
            "run_id": RUN_ID,
            "source_family_id": SOURCE_FAMILY_ID,
            "computation_status": "completed",
            "scientific_support_gate_status": "passed_support_gate",
            "aggregate_sha256": evidence.aggregate_sha256,
            "complete_sha256": evidence.complete_sha256,
            "payload_manifest_sha256": evidence.payload_manifest_sha256,
        },
        "in_flight_execution": None,
        "next_fixed_source": NEXT_SOURCE,
        "remaining_fixed_source_order": [NEXT_SOURCE, FINAL_SOURCE],
        "same_run_id_retry_resume_or_overwrite": False,
        "Michigan_A35R1_terminal_evidence": terminal,
    }
    source_status = {
        SOURCE_FAMILY_ID: {
            "computation_status": "completed",
            "scientific_support_gate_status": "passed_support_gate",
            "primary_at_risk": 40,
            "primary_interval_events": 40,
            "primary_right_censored": 0,
            "analysis_eligible_comparable_family_increment": 0,
            "corrected_model_ready_family_increment": 0,
            "measurement_comparability_status": (
                "blocked_pending_schedule_and_construct_sensitivity"
            ),
            "planned_schedule_provenance": (
                "not_established_by_candidate_adapter"
            ),
            "CAR_or_noninformative_inspection_established": False,
            "common_schedule_sensitivity_executed": False,
        },
        NEXT_SOURCE: "pending_not_started",
        FINAL_SOURCE: "pending_not_started",
    }
    endpoint = {
        "schema_version": "lifetwin.endpoint_recertification_status.v2.1.a35r1.michigan_complete",
        **common,
        "endpoint_status": "A35R1_michigan_completed_MATR_ISU_pending",
        "source_status": source_status,
        "standard_variants": [
            "primary_80",
            "persistence_80",
            "threshold_79",
            "threshold_81",
        ],
        "support_pass_equals_measurement_comparability": False,
        "measurement_comparability_equals_model_performance": False,
        "Michigan_A35R1_terminal_evidence": terminal,
    }
    source = {
        "schema_version": "lifetwin.current_source_gate_status.v2.1.a35r1.michigan_complete",
        "status_time": status_time,
        "effective_protocol_id": PROTOCOL_ID,
        "effective_protocol_chain_sha256": chain,
        "prior_source_gate_pointer": {
            "sha256": prior_source_pointer_sha256,
            "current_status_json": prior_source_pointer.get("current_status_json"),
            "current_status_markdown": prior_source_pointer.get(
                "current_status_markdown"
            ),
            "historical_state_preserved": True,
        },
        "counts": {
            "interval_support_qualified_development_families": 4,
            "interval_analysis_eligible_comparable_development_families": 3,
            "corrected_endpoint_model_ready_development_families": 0,
            "interval_recertified_process_sealed_internal_holdout_families": 0,
            "required_development_families": 4,
            "required_process_sealed_internal_holdout_families": 2,
        },
        "Michigan_A35R1_terminal_evidence": terminal,
        "Michigan_A35R1_source_gate_transition": {
            "historical_support_count_before": 4,
            "historical_support_count_after": 4,
            "support_was_already_counted_historically": True,
            "A35R1_support_gate_passed": True,
            "analysis_eligible_comparable_increment": 0,
            "corrected_model_ready_increment": 0,
            "holdout_increment": 0,
        },
        "formal_training_authorized": False,
        "formal_prediction_commitment_authorized": False,
        "formal_holdout_numeric_access_authorized": False,
        "formal_holdout_scoring_authorized": False,
        "support_pass_equal_measurement_comparability": False,
        "support_pass_equal_model_ready": False,
        "decision": (
            "Michigan_computation_complete_support_40_40_passed_but_comparable_0_"
            "model_ready_0_training_and_holdout_no_go"
        ),
        "scientific_evidence_increased_by_state_pointer_update": False,
        "tongji_boundary": {
            "canonical_role": (
                "process-sealed internal holdout with aggregate qualification exposure; "
                "individual labels inaccessible to modeling path"
            ),
            "individual_truth_opened": False,
            "model_input_opened": False,
            "scored": False,
        },
    }
    markdown = _state_markdown(
        "LifeTwin A35R1 当前状态｜Michigan 完成、MATR 待开始", status_time
    )
    return {
        RESEARCH_STATE_JSON: _json_bytes(research),
        RESEARCH_STATE_MD: markdown,
        EXECUTION_STATE_JSON: _json_bytes(execution),
        EXECUTION_STATE_MD: markdown,
        ENDPOINT_STATE_JSON: _json_bytes(endpoint),
        ENDPOINT_STATE_MD: markdown,
        SOURCE_STATE_JSON: _json_bytes(source),
        SOURCE_STATE_MD: markdown,
        CURRENT_STATUS_SNAPSHOT: markdown,
    }


def _pointer_outputs(
    *,
    parsed: Mapping[str, Any],
    states: Mapping[Path, bytes],
    status_time: str,
    evidence: MichiganTerminalEvidence,
) -> dict[Path, bytes]:
    protocol = copy.deepcopy(parsed["protocol"])
    chain = str(protocol["effective_protocol_chain_sha256"])
    transition_token = _sha256_bytes(
        _json_bytes(
            {
                "purpose": "A35R1_Michigan_complete_current_state_transition",
                "protocol_id": PROTOCOL_ID,
                "chain": chain,
                "status_time": status_time,
                "aggregate_sha256": evidence.aggregate_sha256,
            }
        )
    )
    protocol.update(
        {
            "current_state_transition_id": TRANSITION_ID,
            "current_state_transition_commit_token": transition_token,
            "current_state_status": "michigan_completed_matr_pending",
            "latest_completed_execution": {
                "run_id": RUN_ID,
                "source_family_id": SOURCE_FAMILY_ID,
                "computation_status": "completed",
                "scientific_support_gate_status": "passed_support_gate",
            },
            "in_flight_execution": None,
            "next_fixed_source": NEXT_SOURCE,
            "Michigan_A35R1_comparable_increment": 0,
            "Michigan_A35R1_model_ready_increment": 0,
            "training_authorized": False,
            "prediction_commitment_authorized": False,
            "holdout_numeric_access_or_scoring_authorized": False,
            "scientific_evidence_increased_by_pointer_update": False,
        }
    )
    research_pointer = {
        "schema_version": "lifetwin.current_research_state_pointer.v1",
        "current_state_json": RESEARCH_STATE_JSON.name,
        "current_state_markdown": RESEARCH_STATE_MD.name,
        "sha256": {
            RESEARCH_STATE_JSON.name: _sha256_bytes(states[RESEARCH_STATE_JSON]),
            RESEARCH_STATE_MD.name: _sha256_bytes(states[RESEARCH_STATE_MD]),
        },
        "protocol_pointer": "../q1_protocol_v2/PROTOCOL_CURRENT_POINTER.json",
        "execution_pointer": EXECUTION_POINTER.name,
        "source_gate_pointer": SOURCE_POINTER.name,
        "historical_state_files_preserved": True,
        "scientific_evidence_increased_by_pointer_update": False,
    }
    execution_pointer = {
        "schema_version": "lifetwin.execution_status_current_pointer.v1",
        "current_status_json": EXECUTION_STATE_JSON.name,
        "current_status_markdown": EXECUTION_STATE_MD.name,
        "sha256": {
            EXECUTION_STATE_JSON.name: _sha256_bytes(states[EXECUTION_STATE_JSON]),
            EXECUTION_STATE_MD.name: _sha256_bytes(states[EXECUTION_STATE_MD]),
        },
        "effective_protocol_id": PROTOCOL_ID,
        "effective_protocol_pointer": "../q1_protocol_v2/PROTOCOL_CURRENT_POINTER.json",
        "current_research_state_pointer": RESEARCH_POINTER.name,
        "source_gate_pointer_remains": SOURCE_POINTER.name,
        "execution_status": "michigan_completed_matr_pending",
        "historical_execution_files_preserved": True,
        "scientific_evidence_increased_by_pointer_update": False,
    }
    endpoint_pointer = {
        "schema_version": "lifetwin.endpoint_recertification_current_pointer.v1",
        "current_status_json": ENDPOINT_STATE_JSON.name,
        "current_status_markdown": ENDPOINT_STATE_MD.name,
        "sha256": {
            ENDPOINT_STATE_JSON.name: _sha256_bytes(states[ENDPOINT_STATE_JSON]),
            ENDPOINT_STATE_MD.name: _sha256_bytes(states[ENDPOINT_STATE_MD]),
        },
        "effective_protocol_pointer": "../q1_protocol_v2/PROTOCOL_CURRENT_POINTER.json",
        "source_gate_pointer": SOURCE_POINTER.name,
        "corrected_endpoint_model_ready_family_count": 0,
        "interval_internal_holdout_family_count": 0,
        "training_authorized": False,
        "historical_endpoint_outputs_preserved": True,
        "scientific_evidence_increased_by_pointer_update": False,
    }
    old_source = parsed["source"]
    old_supersedes = old_source.get("supersedes", [])
    if not isinstance(old_supersedes, list):
        old_supersedes = []
    supersedes = [
        old_source.get("current_status_json"),
        old_source.get("current_status_markdown"),
        *old_supersedes,
    ]
    source_pointer = {
        "schema_version": "lifetwin.source_gate_current_pointer.v1",
        "current_status_json": SOURCE_STATE_JSON.name,
        "current_status_markdown": SOURCE_STATE_MD.name,
        "sha256": {
            SOURCE_STATE_JSON.name: _sha256_bytes(states[SOURCE_STATE_JSON]),
            SOURCE_STATE_MD.name: _sha256_bytes(states[SOURCE_STATE_MD]),
        },
        "historical_files_preserved": True,
        "supersedes": [value for value in supersedes if isinstance(value, str)],
        "scientific_evidence_increased_by_pointer_update": False,
    }
    return {
        PROTOCOL_POINTER: _json_bytes(protocol),
        RESEARCH_POINTER: _json_bytes(research_pointer),
        EXECUTION_POINTER: _json_bytes(execution_pointer),
        ENDPOINT_POINTER: _json_bytes(endpoint_pointer),
        SOURCE_POINTER: _json_bytes(source_pointer),
        CURRENT_STATUS: states[CURRENT_STATUS_SNAPSHOT],
    }


def _preimage_journal(raw_current: Mapping[Path, bytes]) -> bytes:
    entries = {
        path.as_posix(): {
            "size_bytes": len(content),
            "sha256": _sha256_bytes(content),
            "content_base64": base64.b64encode(content).decode("ascii"),
        }
        for path, content in sorted(
            raw_current.items(), key=lambda item: item[0].as_posix()
        )
    }
    return _json_bytes(
        {
            "schema_version": "lifetwin.a35r1.michigan_complete.preimage_journal.v1",
            "transition_id": TRANSITION_ID,
            "preimage_entries": entries,
        }
    )


def build_michigan_state_transition_plan(
    workspace_root: Path,
    *,
    status_time: str,
) -> MichiganStateTransitionPlan:
    """Build deterministic bytes without writing any transition artifact."""

    root = workspace_root.resolve()
    normalized_time = _validate_status_time(status_time)
    evidence = verify_michigan_terminal(root)
    raw_current, parsed = _load_current_pointer_inputs(root)
    complete_for_time = _load_json(root / MICHIGAN_COMPLETE, "Michigan COMPLETE")
    erratum_json, erratum_md, time_inputs = _build_time_metadata_erratum(
        root,
        status_time=normalized_time,
        complete=complete_for_time,
    )
    erratum_sha = _sha256_bytes(erratum_json)
    chain = str(parsed["protocol"]["effective_protocol_chain_sha256"])
    prior_source_sha = _sha256_bytes(raw_current[SOURCE_POINTER])
    states = _build_state_outputs(
        status_time=normalized_time,
        chain=chain,
        evidence=evidence,
        prior_source_pointer=parsed["source"],
        prior_source_pointer_sha256=prior_source_sha,
        time_erratum_sha256=erratum_sha,
    )
    current_outputs = _pointer_outputs(
        parsed=parsed,
        states=states,
        status_time=normalized_time,
        evidence=evidence,
    )
    journal_bytes = _preimage_journal(raw_current)
    immutable: dict[Path, bytes] = {
        PREIMAGE_JOURNAL: journal_bytes,
        TIME_METADATA_ERRATUM_JSON: erratum_json,
        TIME_METADATA_ERRATUM_MD: erratum_md,
        **states,
    }
    authenticated_inputs = {
        **{path: _sha256_bytes(content) for path, content in raw_current.items()},
        MICHIGAN_AGGREGATE: evidence.aggregate_sha256,
        MICHIGAN_COMPLETE: evidence.complete_sha256,
        MICHIGAN_PAYLOAD_MANIFEST: evidence.payload_manifest_sha256,
        **time_inputs,
    }
    prior_transaction = parsed["transaction"]
    transition_token = json.loads(current_outputs[PROTOCOL_POINTER])[  # type: ignore[arg-type]
        "current_state_transition_commit_token"
    ]
    transaction = {
        "schema_version": "lifetwin.a35r1.michigan_complete.current_state_transaction.v1",
        "transaction_status": "prepared_payload_not_commit_marker",
        "transition_id": TRANSITION_ID,
        "status_time": normalized_time,
        "protocol_id": PROTOCOL_ID,
        "effective_protocol_chain_sha256": chain,
        "activation_commit_token": parsed["protocol"]["activation_commit_token"],
        "state_transition_commit_token": transition_token,
        "prior_transaction_pointer_sha256": _sha256_bytes(
            raw_current[TRANSACTION_POINTER]
        ),
        "prior_transaction_manifest": prior_transaction.get("transaction_manifest"),
        "prior_transaction_manifest_sha256": prior_transaction.get(
            "transaction_manifest_sha256"
        ),
        "pre_update_sha256": {
            path.as_posix(): digest
            for path, digest in sorted(
                authenticated_inputs.items(), key=lambda item: item[0].as_posix()
            )
            if path in CURRENT_MUTABLE_PATHS
        },
        "Michigan_terminal_evidence": evidence.to_dict(),
        "Michigan_source_lock_time_metadata_erratum": {
            "path": TIME_METADATA_ERRATUM_JSON.as_posix(),
            "sha256": erratum_sha,
            "affected_files_rewritten": False,
            "scientific_counts_changed": False,
        },
        "immutable_output_sha256": {
            path.as_posix(): _sha256_bytes(content)
            for path, content in sorted(
                immutable.items(), key=lambda item: item[0].as_posix()
            )
        },
        "current_pointer_candidate_sha256": {
            path.as_posix(): _sha256_bytes(content)
            for path, content in sorted(
                current_outputs.items(), key=lambda item: item[0].as_posix()
            )
        },
        "source_gate_pointer_sha256": _sha256_bytes(
            current_outputs[SOURCE_POINTER]
        ),
        "current_counts": {
            "support_qualified_development_families": 4,
            "historical_interval_analysis_eligible_comparable_development_families": 3,
            "corrected_endpoint_model_ready_development_families": 0,
            "interval_internal_holdout_families": 0,
        },
        "training_authorized": False,
        "holdout_numeric_access_or_scoring_authorized": False,
        "individual_JSONL_opened_by_state_transition": False,
        "scientific_evidence_increased_by_transaction_mechanics": False,
        "commit_pointer_must_be_written_last": True,
    }
    transaction_bytes = _json_bytes(transaction)
    immutable[TRANSACTION_MANIFEST] = transaction_bytes
    commit = {
        "schema_version": "lifetwin.current_state_transaction_pointer.v2.a35r1.michigan_complete",
        "commit_status": "committed",
        "commit_pointer_written_last": True,
        "transition_id": TRANSITION_ID,
        "protocol_id": PROTOCOL_ID,
        "effective_protocol_chain_sha256": chain,
        "activation_commit_token": parsed["protocol"]["activation_commit_token"],
        "state_transition_commit_token": transition_token,
        "activation_lock_path": str(
            prior_transaction.get(
                "activation_lock_path",
                "research/early_cycle_shift/q1_v2_outputs/.A35R1_EFFECTIVE_ACTIVATION_TRANSACTION.lock",
            )
        ),
        "activation_lock_must_be_absent_for_effective_evidence_or_source_execution": True,
        "state_transition_lock_path": APPLY_LOCK.as_posix(),
        "state_transition_lock_must_be_absent_after_commit": True,
        "prior_transaction_pointer_sha256": _sha256_bytes(
            raw_current[TRANSACTION_POINTER]
        ),
        "transaction_manifest": TRANSACTION_MANIFEST.name,
        "transaction_manifest_sha256": _sha256_bytes(transaction_bytes),
        "current_files_sha256": {
            path.as_posix(): _sha256_bytes(content)
            for path, content in sorted(
                current_outputs.items(), key=lambda item: item[0].as_posix()
            )
        },
        "source_gate_pointer_sha256": _sha256_bytes(
            current_outputs[SOURCE_POINTER]
        ),
        "Michigan_terminal_evidence_sha256": {
            MICHIGAN_AGGREGATE.as_posix(): evidence.aggregate_sha256,
            MICHIGAN_COMPLETE.as_posix(): evidence.complete_sha256,
            MICHIGAN_PAYLOAD_MANIFEST.as_posix(): evidence.payload_manifest_sha256,
        },
        "scientific_evidence_increased_by_commit_pointer": False,
    }
    commit_bytes = _json_bytes(commit)
    output_sha = {
        path.as_posix(): _sha256_bytes(content)
        for path, content in sorted(
            {
                **immutable,
                **current_outputs,
                TRANSACTION_POINTER: commit_bytes,
            }.items(),
            key=lambda item: item[0].as_posix(),
        )
    }
    input_sha = {
        path.as_posix(): digest
        for path, digest in sorted(
            authenticated_inputs.items(), key=lambda item: item[0].as_posix()
        )
    }
    reviewed_digest = _sha256_bytes(
        _json_bytes(
            {"authenticated_input_sha256": input_sha, "output_sha256": output_sha}
        )
    )
    summary = {
        "mode": "dry_run_no_files_written",
        "transition_id": TRANSITION_ID,
        "status_time": normalized_time,
        "reviewed_digest": reviewed_digest,
        "authenticated_input_sha256": input_sha,
        "output_sha256": output_sha,
        "Michigan_terminal_evidence": evidence.to_dict(),
        "Michigan_source_lock_time_metadata_erratum": {
            "path": TIME_METADATA_ERRATUM_JSON.as_posix(),
            "sha256": erratum_sha,
            "scientific_counts_changed": False,
        },
        "current_counts_after_apply": transaction["current_counts"],
        "next_fixed_source_after_apply": NEXT_SOURCE,
        "training_authorized_after_apply": False,
        "holdout_access_or_scoring_authorized_after_apply": False,
        "individual_JSONL_opened": False,
        "pointer_switch_executed": False,
        "commit_pointer_written_last_on_apply": True,
    }
    return MichiganStateTransitionPlan(
        reviewed_digest=reviewed_digest,
        evidence=evidence,
        authenticated_input_sha256=authenticated_inputs,
        immutable_outputs=immutable,
        current_outputs_before_commit=current_outputs,
        commit_pointer_output=(TRANSACTION_POINTER, commit_bytes),
        summary=summary,
    )


def recompute_plan_digest(
    plan: MichiganStateTransitionPlan,
) -> tuple[str, dict[str, str], dict[str, str]]:
    immutable_paths = set(plan.immutable_outputs)
    current_paths = set(plan.current_outputs_before_commit)
    commit_path = plan.commit_pointer_output[0]
    if immutable_paths & current_paths:
        raise MichiganStateTransitionError("immutable/current output path collision")
    if commit_path in immutable_paths or commit_path in current_paths:
        raise MichiganStateTransitionError("commit pointer path collision")
    output_sha = {
        path.as_posix(): _sha256_bytes(content)
        for path, content in sorted(
            plan.all_outputs.items(), key=lambda item: item[0].as_posix()
        )
    }
    input_sha = {
        path.as_posix(): digest
        for path, digest in sorted(
            plan.authenticated_input_sha256.items(),
            key=lambda item: item[0].as_posix(),
        )
    }
    digest = _sha256_bytes(
        _json_bytes(
            {"authenticated_input_sha256": input_sha, "output_sha256": output_sha}
        )
    )
    return digest, output_sha, input_sha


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


@contextmanager
def _transition_lock(root: Path, reviewed_digest: str):
    path = root / APPLY_LOCK
    path.parent.mkdir(parents=True, exist_ok=True)
    try:
        descriptor = os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
    except FileExistsError as exc:
        raise MichiganStateTransitionError("state-transition lock already exists") from exc
    handle = _LockHandle()
    try:
        with os.fdopen(descriptor, "wb") as stream:
            stream.write((reviewed_digest + "\n").encode("ascii"))
            stream.flush()
            os.fsync(stream.fileno())
        yield handle
    finally:
        if handle.safe_to_release and path.exists():
            path.unlink()


def _verify_inputs(root: Path, expected: Mapping[Path, str], label: str) -> None:
    for relative, digest in expected.items():
        path = root / relative
        if not path.is_file() or _sha256(path) != digest:
            raise MichiganStateTransitionError(
                f"{label} authenticated input drift: {relative}"
            )


def _decode_preimage(content: bytes) -> dict[Path, bytes]:
    payload = json.loads(content)
    entries = payload.get("preimage_entries")
    if not isinstance(entries, Mapping):
        raise MichiganStateTransitionError("preimage journal entries are invalid")
    decoded: dict[Path, bytes] = {}
    for relative, record in entries.items():
        if not isinstance(record, Mapping):
            raise MichiganStateTransitionError("preimage record is invalid")
        raw = base64.b64decode(str(record.get("content_base64")), validate=True)
        _equal(len(raw), record.get("size_bytes"), "preimage size")
        _equal(_sha256_bytes(raw), record.get("sha256"), "preimage hash")
        decoded[Path(str(relative))] = raw
    _equal(set(decoded), set(CURRENT_MUTABLE_PATHS), "preimage path set")
    return decoded


def _verify_outputs(root: Path, outputs: Mapping[Path, bytes], label: str) -> None:
    for relative, content in outputs.items():
        path = root / relative
        if not path.is_file() or path.read_bytes() != content:
            raise MichiganStateTransitionError(f"{label} mismatch: {relative}")


def apply_michigan_state_transition_plan(
    workspace_root: Path,
    plan: MichiganStateTransitionPlan,
    *,
    reviewed_digest: str,
    _failure_after_current_write: int | None = None,
    _before_commit_hook: Callable[[], None] | None = None,
) -> dict[str, Any]:
    """Apply reviewed bytes with rollback and the transaction pointer last."""

    recomputed, output_sha, input_sha = recompute_plan_digest(plan)
    if not (
        reviewed_digest == plan.reviewed_digest == recomputed
        and plan.summary.get("reviewed_digest") == recomputed
        and plan.summary.get("output_sha256") == output_sha
        and plan.summary.get("authenticated_input_sha256") == input_sha
    ):
        raise MichiganStateTransitionError("reviewed digest or plan bytes do not match")
    root = workspace_root.resolve()
    with _transition_lock(root, reviewed_digest) as lock:
        originals = _decode_preimage(plan.immutable_outputs[PREIMAGE_JOURNAL])
        created: list[Path] = []
        try:
            _verify_inputs(root, plan.authenticated_input_sha256, "prewrite")
            for relative, original in originals.items():
                _equal((root / relative).read_bytes(), original, f"preimage {relative}")
            for relative, content in plan.immutable_outputs.items():
                destination = root / relative
                if destination.exists():
                    _equal(destination.read_bytes(), content, f"immutable {relative}")
                else:
                    _atomic_write(destination, content)
                    created.append(relative)
            for index, (relative, content) in enumerate(
                plan.current_outputs_before_commit.items(), start=1
            ):
                _atomic_write(root / relative, content)
                if _failure_after_current_write == index:
                    raise MichiganStateTransitionError(
                        f"injected failure after current write {index}"
                    )
            if _before_commit_hook is not None:
                _before_commit_hook()
            immutable_inputs = {
                path: digest
                for path, digest in plan.authenticated_input_sha256.items()
                if path not in CURRENT_MUTABLE_PATHS
            }
            _verify_inputs(root, immutable_inputs, "precommit")
            _verify_outputs(root, plan.immutable_outputs, "immutable output")
            _verify_outputs(
                root, plan.current_outputs_before_commit, "current candidate"
            )
            old_transaction_hash = plan.authenticated_input_sha256[TRANSACTION_POINTER]
            _equal(
                _sha256(root / TRANSACTION_POINTER),
                old_transaction_hash,
                "old transaction pointer before commit",
            )
            commit_path, commit_content = plan.commit_pointer_output
            _atomic_write(root / commit_path, commit_content)
            _verify_outputs(root, {commit_path: commit_content}, "commit pointer")
            validate_michigan_state_transition(root, _allow_apply_lock=True)
        except BaseException:
            try:
                for relative in (
                    PROTOCOL_POINTER,
                    RESEARCH_POINTER,
                    EXECUTION_POINTER,
                    ENDPOINT_POINTER,
                    SOURCE_POINTER,
                    CURRENT_STATUS,
                    TRANSACTION_POINTER,
                ):
                    _atomic_write(root / relative, originals[relative])
                for relative in reversed(created):
                    if relative != PREIMAGE_JOURNAL and (root / relative).exists():
                        (root / relative).unlink()
                for relative, content in originals.items():
                    _equal((root / relative).read_bytes(), content, "rollback")
            except BaseException as exc:
                raise MichiganStateTransitionError(
                    "state-transition rollback failed; lock retained"
                ) from exc
            lock.safe_to_release = True
            raise
        lock.safe_to_release = True
    return {
        **plan.summary,
        "mode": "applied_reviewed_digest",
        "pointer_switch_executed": True,
        "commit_pointer_sha256": _sha256_bytes(plan.commit_pointer_output[1]),
    }


def _load_pointer_target(
    root: Path, pointer: Mapping[str, Any], name_key: str
) -> dict[str, Any]:
    name = pointer.get(name_key)
    if not isinstance(name, str):
        raise MichiganStateTransitionError(f"pointer missing {name_key}")
    target = root / OUTPUTS / name
    _equal(_sha256(target), pointer.get("sha256", {}).get(name), name_key)
    return _load_json(target, name_key)


def validate_michigan_state_transition(
    workspace_root: Path, *, _allow_apply_lock: bool = False
) -> dict[str, Any]:
    """Validate a committed transition without reading individual JSONL payloads."""

    root = workspace_root.resolve()
    evidence = verify_michigan_terminal(root)
    commit = _load_json(root / TRANSACTION_POINTER, "transaction pointer")
    _equal(
        commit.get("schema_version"),
        "lifetwin.current_state_transaction_pointer.v2.a35r1.michigan_complete",
        "commit schema",
    )
    _equal(commit.get("commit_status"), "committed", "commit status")
    _equal(commit.get("commit_pointer_written_last"), True, "commit-last marker")
    _equal(commit.get("transition_id"), TRANSITION_ID, "transition ID")
    _equal(commit.get("protocol_id"), PROTOCOL_ID, "commit protocol")
    if (root / APPLY_LOCK).exists() and not _allow_apply_lock:
        raise MichiganStateTransitionError("state-transition lock remains present")
    transaction_path = root / OUTPUTS / str(commit.get("transaction_manifest", ""))
    _equal(
        _sha256(transaction_path),
        commit.get("transaction_manifest_sha256"),
        "transaction manifest hash",
    )
    transaction = _load_json(transaction_path, "transaction manifest")
    _equal(transaction.get("transition_id"), TRANSITION_ID, "manifest transition")
    _equal(
        transaction.get("effective_protocol_chain_sha256"),
        commit.get("effective_protocol_chain_sha256"),
        "transaction chain",
    )
    _equal(
        transaction.get("activation_commit_token"),
        commit.get("activation_commit_token"),
        "activation token",
    )
    _equal(
        transaction.get("state_transition_commit_token"),
        commit.get("state_transition_commit_token"),
        "transition token",
    )
    _equal(
        transaction.get("current_pointer_candidate_sha256"),
        commit.get("current_files_sha256"),
        "current-file hash map",
    )
    for relative, digest in commit.get("current_files_sha256", {}).items():
        _equal(_sha256(root / relative), digest, f"current file {relative}")
    for relative, digest in transaction.get("immutable_output_sha256", {}).items():
        _equal(_sha256(root / relative), digest, f"immutable file {relative}")
    evidence_hashes = commit.get("Michigan_terminal_evidence_sha256")
    _equal(
        evidence_hashes,
        {
            MICHIGAN_AGGREGATE.as_posix(): evidence.aggregate_sha256,
            MICHIGAN_COMPLETE.as_posix(): evidence.complete_sha256,
            MICHIGAN_PAYLOAD_MANIFEST.as_posix(): evidence.payload_manifest_sha256,
        },
        "Michigan terminal evidence hashes",
    )

    protocol = _load_json(root / PROTOCOL_POINTER, "protocol pointer")
    execution_pointer = _load_json(root / EXECUTION_POINTER, "execution pointer")
    research_pointer = _load_json(root / RESEARCH_POINTER, "research pointer")
    endpoint_pointer = _load_json(root / ENDPOINT_POINTER, "endpoint pointer")
    source_pointer = _load_json(root / SOURCE_POINTER, "source pointer")
    execution = _load_pointer_target(
        root, execution_pointer, "current_status_json"
    )
    research = _load_pointer_target(root, research_pointer, "current_state_json")
    endpoint = _load_pointer_target(root, endpoint_pointer, "current_status_json")
    source = _load_pointer_target(root, source_pointer, "current_status_json")
    _equal(protocol.get("current_state_transition_id"), TRANSITION_ID, "protocol transition")
    _equal(
        protocol.get("current_state_transition_commit_token"),
        commit.get("state_transition_commit_token"),
        "protocol transition token",
    )
    _equal(execution.get("execution_status"), "michigan_completed_matr_pending", "execution status")
    _equal(execution.get("in_flight_execution"), None, "execution in-flight")
    _equal(research.get("latest_completed_execution"), RUN_ID, "latest completed run")
    _equal(research.get("next_fixed_source"), NEXT_SOURCE, "next fixed source")
    _equal(
        endpoint.get("endpoint_status"),
        "A35R1_michigan_completed_MATR_ISU_pending",
        "endpoint status",
    )
    source_evidence = source.get("Michigan_A35R1_terminal_evidence", {})
    for key, expected in (
        ("computation_status", "completed"),
        ("scientific_support_gate_status", "passed_support_gate"),
        ("primary_at_risk", 40),
        ("primary_interval_events", 40),
        ("analysis_eligible_comparable_family_increment", 0),
        ("corrected_model_ready_family_increment", 0),
        ("CAR_or_noninformative_inspection_established", False),
        ("common_schedule_sensitivity_executed", False),
    ):
        _equal(source_evidence.get(key), expected, f"source evidence {key}")
    counts = source.get("counts", {})
    _equal(counts.get("interval_support_qualified_development_families"), 4, "support count")
    _equal(counts.get("interval_analysis_eligible_comparable_development_families"), 3, "historical comparable count")
    _equal(counts.get("corrected_endpoint_model_ready_development_families"), 0, "model-ready count")
    _equal(counts.get("interval_recertified_process_sealed_internal_holdout_families"), 0, "holdout count")
    for current, key, label in (
        (protocol, "training_authorized", "protocol training"),
        (execution, "training_authorized", "execution training"),
        (research, "training_authorized", "research training"),
        (endpoint, "training_authorized", "endpoint training"),
        (source, "formal_training_authorized", "source training"),
        (execution, "holdout_scoring_authorized", "execution holdout"),
        (research, "holdout_scoring_authorized", "research holdout"),
        (endpoint, "holdout_scoring_authorized", "endpoint holdout"),
        (source, "formal_holdout_scoring_authorized", "source holdout"),
    ):
        _equal(current.get(key), False, label)
    status = (root / CURRENT_STATUS).read_text(encoding="utf-8")
    for fragment in (
        "Michigan 计算已完成",
        "40 at-risk、40 interval events、0 right-censored",
        "可比来源增量为 0，校正后模型就绪来源增量为 0",
        "计划巡检来源和 CAR/非信息性巡检假设尚未建立",
        "共同日程敏感性尚未执行",
        "下一固定来源为 MATR",
        "模型训练、预测承诺、留出数值访问和留出评分仍为 No-Go",
        "JCR Q1 质量门仍未达到",
    ):
        if fragment not in status:
            raise MichiganStateTransitionError(
                f"CURRENT_STATUS missing transition fragment: {fragment}"
            )
    return {
        "validation_status": "passed",
        "transition_id": TRANSITION_ID,
        "latest_completed_execution": RUN_ID,
        "next_fixed_source": NEXT_SOURCE,
        "Michigan_primary_at_risk": 40,
        "Michigan_primary_interval_events": 40,
        "Michigan_support_gate_status": "passed_support_gate",
        "analysis_eligible_comparable_increment": 0,
        "corrected_model_ready_increment": 0,
        "interval_internal_holdout_families": 0,
        "training_authorized": False,
        "individual_JSONL_opened_by_validator": False,
        "scientific_evidence_increased_by_validation": False,
    }
