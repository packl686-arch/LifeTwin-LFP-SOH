"""Verify and close the Stanford A34 terminal state without touching its runner.

The A34 process publishes by atomically renaming an exact final directory.  This
module intentionally reads only that exact final directory; it never enumerates
or opens any ``.inprogress-*`` sibling.  A dry-run plan is the default.  Applying
the plan requires the digest printed by the dry run and coordinates the protocol,
source-gate, research, execution, endpoint, and human-readable current views.
An authenticated transaction pointer is written last so interrupted multi-file
replacement is detectable on Windows.

A successful engineering close is not a model result.  In particular, A34 can
add at most one *provisional support-qualified* development family.  It cannot
add a measurement-comparable, model-ready, or holdout family under A34.
"""

from __future__ import annotations

import copy
import hashlib
import json
import os
import re
import uuid
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Any, Mapping
from zoneinfo import ZoneInfo


OUTPUTS = Path("research/early_cycle_shift/q1_v2_outputs")
PROTOCOLS = Path("research/early_cycle_shift/q1_protocol_v2")
CURRENT_STATUS = Path("research/early_cycle_shift/CURRENT_STATUS.md")
A34_OUTPUT_NAME = (
    "stanford_positional_prefix_suffix_firewall_interval_support_v2_1_a34_a1"
)
A34_RUN_ID = "STANFORD_POSITIONAL_PREFIX_SUFFIX_FIREWALL_INTERVAL_SUPPORT_V2_1_A34_A1"
A34_PROTOCOL_ID = "LIFETWIN_Q1_V2_1_A34_20260824"
A34_PROTOCOL_SHA256 = "eb383af6f0b29304e9ca12912d45e4ade248919584bb141e15ff7db6553326f9"
PRIMARY_ENDPOINT_ID = "primary80_first_crossing_primary_reference"
EXPECTED_COMPLETE_FILES = frozenset(
    {
        "COMPLETE.json",
        "manifest.json",
        "stanford_positional_prefix_suffix_interval_support_audit.json",
        "prefix_qualification_ledger_181.jsonl",
        "prefix_position_100_development_only.jsonl",
        "interval_endpoints_development_only.jsonl",
    }
)
POINTER_NAMES = {
    "research": "CURRENT_RESEARCH_STATE_POINTER.json",
    "execution": "EXECUTION_STATUS_CURRENT_POINTER.json",
    "endpoint": "ENDPOINT_RECERTIFICATION_CURRENT_POINTER.json",
}
SOURCE_POINTER_NAME = "SOURCE_GATE_CURRENT_POINTER.json"
PROTOCOL_POINTER_NAME = "PROTOCOL_CURRENT_POINTER.json"
TRANSACTION_POINTER_NAME = "CURRENT_STATE_TRANSACTION_POINTER.json"


class A34CloseoutError(ValueError):
    """Raised when A34 terminal evidence or a closeout transaction is unsafe."""


@dataclass(frozen=True)
class A34TerminalEvidence:
    """Authenticated A34 terminal facts with separated evidence levels."""

    terminal_kind: str
    computation_status: str
    scientific_gate_status: str
    support_increment: int
    comparable_increment: int
    model_ready_increment: int
    holdout_increment: int
    terminal_marker_name: str
    terminal_marker_sha256: str
    terminal_marker_mtime_ns: int
    terminal_marker_not_earlier_than_payloads: bool
    payload_manifest_sha256: str
    payload_files: tuple[dict[str, Any], ...]
    result_sha256: str | None
    manifest_sha256: str | None
    prefix_row_count: int | None
    endpoint_row_count: int | None
    completed_member_count: int | None
    endpoint_qc_pass_member_count: int | None
    endpoint_qc_failure_member_count: int | None
    primary_at_risk: int | None
    primary_interval_events: int | None
    primary_right_censored: int | None

    def to_dict(self) -> dict[str, Any]:
        return {
            "terminal_kind": self.terminal_kind,
            "computation_status": self.computation_status,
            "scientific_gate_status": self.scientific_gate_status,
            "support_increment": self.support_increment,
            "comparable_increment": self.comparable_increment,
            "model_ready_increment": self.model_ready_increment,
            "holdout_increment": self.holdout_increment,
            "terminal_marker_name": self.terminal_marker_name,
            "terminal_marker_sha256": self.terminal_marker_sha256,
            "terminal_marker_mtime_ns": self.terminal_marker_mtime_ns,
            "terminal_marker_not_earlier_than_payloads": (
                self.terminal_marker_not_earlier_than_payloads
            ),
            "payload_manifest_sha256": self.payload_manifest_sha256,
            "payload_files": list(self.payload_files),
            "result_sha256": self.result_sha256,
            "manifest_sha256": self.manifest_sha256,
            "prefix_row_count": self.prefix_row_count,
            "endpoint_row_count": self.endpoint_row_count,
            "completed_member_count": self.completed_member_count,
            "endpoint_qc_pass_member_count": self.endpoint_qc_pass_member_count,
            "endpoint_qc_failure_member_count": (self.endpoint_qc_failure_member_count),
            "primary_at_risk": self.primary_at_risk,
            "primary_interval_events": self.primary_interval_events,
            "primary_right_censored": self.primary_right_censored,
        }


@dataclass(frozen=True)
class A34CloseoutPlan:
    """All immutable and mutable bytes needed for one closeout transaction."""

    plan_sha256: str
    evidence: A34TerminalEvidence
    immutable_files: tuple[tuple[Path, bytes], ...]
    pointer_files: tuple[tuple[Path, bytes], ...]
    current_status_bytes: bytes
    transaction_pointer_bytes: bytes
    input_sha256: dict[str, str]

    def summary(self) -> dict[str, Any]:
        return {
            "mode": "dry_run_no_files_written",
            "plan_sha256": self.plan_sha256,
            "terminal_evidence": self.evidence.to_dict(),
            "immutable_files": [path.as_posix() for path, _ in self.immutable_files],
            "pointer_files": [path.as_posix() for path, _ in self.pointer_files],
            "current_status_path": CURRENT_STATUS.as_posix(),
            "transaction_pointer_path": (OUTPUTS / TRANSACTION_POINTER_NAME).as_posix(),
            "input_sha256": self.input_sha256,
            "protocol_pointer_will_be_modified": True,
            "source_gate_pointer_will_be_modified": True,
            "transaction_pointer_will_be_written_last": True,
            "scientific_evidence_increased_by_closeout_mechanics": False,
        }


def _sha256_bytes(payload: bytes) -> str:
    return hashlib.sha256(payload).hexdigest()


def _sha256(path: Path) -> str:
    return _sha256_bytes(path.read_bytes())


def _canonical_json_bytes(payload: Mapping[str, Any]) -> bytes:
    return (json.dumps(payload, indent=2, sort_keys=True) + "\n").encode("utf-8")


def _load_json(path: Path) -> dict[str, Any]:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        raise A34CloseoutError(f"invalid JSON: {path}") from exc
    if not isinstance(value, dict):
        raise A34CloseoutError(f"JSON root is not an object: {path}")
    return value


def _equal(actual: Any, expected: Any, label: str) -> None:
    if actual != expected:
        raise A34CloseoutError(f"{label} drifted: {actual!r} != {expected!r}")


def _safe_final_directory(root: Path) -> Path:
    root = root.resolve()
    directory = (root / OUTPUTS / A34_OUTPUT_NAME).resolve()
    try:
        directory.relative_to(root)
    except ValueError as exc:
        raise A34CloseoutError("A34 final directory escapes the workspace") from exc
    if ".inprogress-" in directory.name.casefold():
        raise A34CloseoutError("in-progress directories are never valid closeout input")
    if not directory.is_dir() or directory.is_symlink():
        raise A34CloseoutError("exact A34 formal output directory is absent")
    return directory


def _jsonl_row_count(path: Path) -> int:
    count = 0
    with path.open("r", encoding="utf-8") as stream:
        for line_number, line in enumerate(stream, start=1):
            if not line.strip():
                raise A34CloseoutError(
                    f"blank JSONL row in {path.name} at line {line_number}"
                )
            try:
                value = json.loads(line)
            except json.JSONDecodeError as exc:
                raise A34CloseoutError(
                    f"invalid JSONL row in {path.name} at line {line_number}"
                ) from exc
            if not isinstance(value, dict):
                raise A34CloseoutError(
                    f"non-object JSONL row in {path.name} at line {line_number}"
                )
            count += 1
    return count


def _payload_inventory(directory: Path) -> tuple[dict[str, Any], ...]:
    rows: list[dict[str, Any]] = []
    for child in sorted(directory.iterdir(), key=lambda item: item.name.casefold()):
        if child.is_symlink() or not child.is_file():
            raise A34CloseoutError("A34 final directory contains non-regular payload")
        rows.append(
            {
                "relative_path": child.name,
                "size_bytes": child.stat().st_size,
                "sha256": _sha256(child),
                "mtime_ns": child.stat().st_mtime_ns,
            }
        )
    return tuple(rows)


def _payload_manifest_digest(rows: tuple[dict[str, Any], ...]) -> str:
    return _sha256_bytes(_canonical_json_bytes({"files": list(rows)}))


def _verify_terminal_marker_last(
    payloads: tuple[dict[str, Any], ...], marker_name: str
) -> tuple[int, bool]:
    marker_rows = [row for row in payloads if row["relative_path"] == marker_name]
    if len(marker_rows) != 1:
        raise A34CloseoutError("A34 terminal marker count is not exactly one")
    marker_time = int(marker_rows[0]["mtime_ns"])
    latest_other = max(
        (
            int(row["mtime_ns"])
            for row in payloads
            if row["relative_path"] != marker_name
        ),
        default=marker_time,
    )
    if marker_time < latest_other:
        raise A34CloseoutError("A34 terminal marker is older than a payload")
    return marker_time, True


def _verify_complete(
    directory: Path, payloads: tuple[dict[str, Any], ...]
) -> A34TerminalEvidence:
    names = {str(row["relative_path"]) for row in payloads}
    _equal(names, set(EXPECTED_COMPLETE_FILES), "A34 complete file set")
    complete_path = directory / "COMPLETE.json"
    manifest_path = directory / "manifest.json"
    result_path = directory / (
        "stanford_positional_prefix_suffix_interval_support_audit.json"
    )
    ledger_path = directory / "prefix_qualification_ledger_181.jsonl"
    prefix_path = directory / "prefix_position_100_development_only.jsonl"
    endpoint_path = directory / "interval_endpoints_development_only.jsonl"
    complete = _load_json(complete_path)
    manifest = _load_json(manifest_path)
    result = _load_json(result_path)
    for payload, label in (
        (complete, "COMPLETE"),
        (manifest, "manifest"),
        (result, "result"),
    ):
        _equal(payload.get("run_id"), A34_RUN_ID, f"A34 {label} run ID")
    _equal(complete.get("computation_status"), "completed", "A34 computation status")
    _equal(complete.get("completion_marker_written_last"), True, "A34 COMPLETE marker")
    _equal(manifest.get("completion_marker_written_last"), True, "A34 manifest marker")
    _equal(result.get("execution_status"), "completed", "A34 result status")

    result_hash = _sha256(result_path)
    manifest_hash = _sha256(manifest_path)
    _equal(complete.get("result_sha256"), result_hash, "COMPLETE-to-result hash")
    _equal(complete.get("manifest_sha256"), manifest_hash, "COMPLETE-to-manifest hash")
    _equal(manifest.get("result_sha256"), result_hash, "manifest-to-result hash")
    _equal(
        manifest.get("protocol_effective_sha256"),
        A34_PROTOCOL_SHA256,
        "A34 protocol chain",
    )
    for manifest_key, path in (
        ("prefix_qualification_ledger_sha256", ledger_path),
        ("prefix_release_sha256", prefix_path),
        ("endpoint_release_sha256", endpoint_path),
    ):
        _equal(manifest.get(manifest_key), _sha256(path), manifest_key)

    ledger_rows = _jsonl_row_count(ledger_path)
    prefix_rows = _jsonl_row_count(prefix_path)
    endpoint_rows = _jsonl_row_count(endpoint_path)
    _equal(ledger_rows, 181, "A34 ITT ledger row count")
    _equal(endpoint_rows, 181, "A34 endpoint row count")
    _equal(
        manifest.get("prefix_qualification_ledger_row_count"),
        ledger_rows,
        "manifest ledger row count",
    )
    _equal(manifest.get("prefix_row_count"), prefix_rows, "manifest prefix row count")
    _equal(
        manifest.get("endpoint_row_count"), endpoint_rows, "manifest endpoint row count"
    )
    _equal(
        result.get("prefix_qualification_ledger_path"),
        ledger_path.name,
        "result ledger path",
    )
    _equal(result.get("prefix_release_path"), prefix_path.name, "result prefix path")
    _equal(
        result.get("endpoint_release_path"), endpoint_path.name, "result endpoint path"
    )

    audit = result.get("numeric_interval_support_audit")
    if not isinstance(audit, Mapping):
        raise A34CloseoutError("A34 result has no numeric interval audit")
    aggregate = audit.get("aggregate")
    if not isinstance(aggregate, Mapping):
        raise A34CloseoutError("A34 result has no aggregate")
    _equal(aggregate.get("computation_status"), "completed", "aggregate computation")
    _equal(aggregate.get("expected_member_count"), 181, "aggregate expected members")
    _equal(aggregate.get("completed_member_count"), 181, "aggregate completed members")
    _equal(
        aggregate.get("prefix_qualification_ledger_row_count"),
        ledger_rows,
        "aggregate ledger rows",
    )
    _equal(
        aggregate.get("prefix_feature_eligible_member_count"),
        prefix_rows,
        "aggregate prefix rows",
    )
    qc_pass = aggregate.get("endpoint_semantic_QC_pass_member_count")
    qc_fail = aggregate.get("endpoint_semantic_QC_failure_member_count")
    if not isinstance(qc_pass, int) or not isinstance(qc_fail, int):
        raise A34CloseoutError("A34 endpoint QC counts are invalid")
    _equal(qc_pass + qc_fail, 181, "A34 endpoint QC flow")
    _equal(
        aggregate.get("all_variant_flow_conservation_passed"),
        True,
        "A34 endpoint flow conservation",
    )
    scientific = aggregate.get("scientific_support_gate_status")
    if scientific not in {"passed", "failed"}:
        raise A34CloseoutError("A34 scientific support status is invalid")
    support_increment = aggregate.get(
        "support_qualified_provisional_development_increment"
    )
    _equal(support_increment, int(scientific == "passed"), "A34 support increment")
    _equal(
        aggregate.get("measurement_comparability_status"),
        "not_evaluated_blocked",
        "A34 measurement comparability",
    )
    _equal(
        aggregate.get("analysis_eligible_comparable_development_increment"),
        0,
        "A34 comparable increment",
    )
    _equal(aggregate.get("holdout_family_increment"), 0, "A34 holdout increment")
    variants = aggregate.get("variant_flows")
    if not isinstance(variants, Mapping) or PRIMARY_ENDPOINT_ID not in variants:
        raise A34CloseoutError("A34 primary endpoint flow is absent")
    primary = variants[PRIMARY_ENDPOINT_ID]
    if not isinstance(primary, Mapping):
        raise A34CloseoutError("A34 primary endpoint flow is invalid")
    reasons = primary.get("terminal_reason_counts")
    if not isinstance(reasons, Mapping):
        raise A34CloseoutError("A34 primary terminal-reason flow is invalid")
    at_risk = reasons.get("at_risk")
    interval_events = primary.get("interval_event")
    right_censored = primary.get("right_censored")
    if not all(
        isinstance(value, int) for value in (at_risk, interval_events, right_censored)
    ):
        raise A34CloseoutError("A34 primary counts are invalid")
    _equal(at_risk, interval_events + right_censored, "A34 primary risk flow")
    if scientific == "passed" and (at_risk < 25 or interval_events < 25):
        raise A34CloseoutError("A34 support pass violates the frozen 25/25 gate")
    for payload, key, label in (
        (result, "training_or_model_selection_performed", "result training boundary"),
        (result, "holdout_input_truth_or_score_accessed", "result holdout boundary"),
        (result, "public_release_authorized", "result release boundary"),
        (manifest, "model_or_holdout_access", "manifest model/holdout boundary"),
        (manifest, "public_release_authorized", "manifest release boundary"),
    ):
        _equal(payload.get(key), False, label)
    _equal(
        result.get("A30_prefix_reused_or_model_eligible"), False, "A30 prefix boundary"
    )
    _equal(
        manifest.get("A30_prefix_model_eligible"), False, "manifest A30 prefix boundary"
    )
    marker_time, not_earlier = _verify_terminal_marker_last(payloads, "COMPLETE.json")
    return A34TerminalEvidence(
        terminal_kind="complete",
        computation_status="completed",
        scientific_gate_status=str(scientific),
        support_increment=int(support_increment),
        comparable_increment=0,
        model_ready_increment=0,
        holdout_increment=0,
        terminal_marker_name="COMPLETE.json",
        terminal_marker_sha256=_sha256(complete_path),
        terminal_marker_mtime_ns=marker_time,
        terminal_marker_not_earlier_than_payloads=not_earlier,
        payload_manifest_sha256=_payload_manifest_digest(payloads),
        payload_files=payloads,
        result_sha256=result_hash,
        manifest_sha256=manifest_hash,
        prefix_row_count=prefix_rows,
        endpoint_row_count=endpoint_rows,
        completed_member_count=181,
        endpoint_qc_pass_member_count=qc_pass,
        endpoint_qc_failure_member_count=qc_fail,
        primary_at_risk=at_risk,
        primary_interval_events=interval_events,
        primary_right_censored=right_censored,
    )


def _verify_failed(
    directory: Path, payloads: tuple[dict[str, Any], ...]
) -> A34TerminalEvidence:
    names = {str(row["relative_path"]) for row in payloads}
    if "FAILED.json" not in names or "COMPLETE.json" in names:
        raise A34CloseoutError(
            "A34 failed directory has an invalid terminal marker set"
        )
    failed_path = directory / "FAILED.json"
    failed = _load_json(failed_path)
    _equal(failed.get("run_id"), A34_RUN_ID, "A34 FAILED run ID")
    _equal(failed.get("computation_status"), "failed", "A34 failed computation")
    _equal(
        failed.get("training_or_model_selection_performed"),
        False,
        "A34 failed training boundary",
    )
    _equal(
        failed.get("holdout_input_truth_or_score_accessed"),
        False,
        "A34 failed holdout boundary",
    )
    _equal(failed.get("source_count_increment"), 0, "A34 failed source increment")
    marker_time, not_earlier = _verify_terminal_marker_last(payloads, "FAILED.json")
    return A34TerminalEvidence(
        terminal_kind="failed",
        computation_status="failed",
        scientific_gate_status="not_evaluated",
        support_increment=0,
        comparable_increment=0,
        model_ready_increment=0,
        holdout_increment=0,
        terminal_marker_name="FAILED.json",
        terminal_marker_sha256=_sha256(failed_path),
        terminal_marker_mtime_ns=marker_time,
        terminal_marker_not_earlier_than_payloads=not_earlier,
        payload_manifest_sha256=_payload_manifest_digest(payloads),
        payload_files=payloads,
        result_sha256=None,
        manifest_sha256=None,
        prefix_row_count=None,
        endpoint_row_count=None,
        completed_member_count=None,
        endpoint_qc_pass_member_count=None,
        endpoint_qc_failure_member_count=None,
        primary_at_risk=None,
        primary_interval_events=None,
        primary_right_censored=None,
    )


def verify_a34_terminal(workspace_root: Path) -> A34TerminalEvidence:
    """Authenticate the exact A34 final directory and classify its evidence."""

    directory = _safe_final_directory(workspace_root)
    payloads = _payload_inventory(directory)
    names = {str(row["relative_path"]) for row in payloads}
    terminal_count = int("COMPLETE.json" in names) + int("FAILED.json" in names)
    _equal(terminal_count, 1, "A34 terminal marker count")
    if "COMPLETE.json" in names:
        return _verify_complete(directory, payloads)
    return _verify_failed(directory, payloads)


def _load_pointer_target(
    root: Path, pointer_name: str, name_key: str
) -> tuple[dict[str, Any], dict[str, Any], Path]:
    pointer_path = root / OUTPUTS / pointer_name
    pointer = _load_json(pointer_path)
    target_name = pointer.get(name_key)
    if not isinstance(target_name, str) or not target_name:
        raise A34CloseoutError(f"{pointer_name} is missing {name_key}")
    target = root / OUTPUTS / target_name
    expected = pointer.get("sha256", {}).get(target_name)
    _equal(_sha256(target), expected, f"{pointer_name} target hash")
    return pointer, _load_json(target), target


def _status_time(value: datetime | None) -> str:
    current = value or datetime.now(ZoneInfo("Asia/Shanghai"))
    if current.tzinfo is None:
        raise A34CloseoutError("status time must be timezone aware")
    return current.isoformat(timespec="seconds")


def _terminal_label(evidence: A34TerminalEvidence) -> str:
    if evidence.terminal_kind == "failed":
        return "failed_computation_scientific_gate_not_evaluated"
    return f"completed_atomic_scientific_support_{evidence.scientific_gate_status}"


def _latest_completed_payload(evidence: A34TerminalEvidence) -> dict[str, Any] | None:
    if evidence.terminal_kind != "complete":
        return None
    return {
        "run_id": A34_RUN_ID,
        "status": _terminal_label(evidence),
        "completion_marker_sha256": evidence.terminal_marker_sha256,
        "manifest_sha256": evidence.manifest_sha256,
        "result_sha256": evidence.result_sha256,
        "prefix_row_count": evidence.prefix_row_count,
        "endpoint_row_count": evidence.endpoint_row_count,
        "scientific_support_gate_status": evidence.scientific_gate_status,
        "support_qualified_provisional_development_increment": (
            evidence.support_increment
        ),
        "analysis_eligible_comparable_development_increment": 0,
        "corrected_endpoint_model_ready_increment": 0,
        "interval_internal_holdout_increment": 0,
        "prefix_model_eligible_after_measurement_harmonization": False,
    }


def _latest_terminal_payload(evidence: A34TerminalEvidence) -> dict[str, Any]:
    return {
        "run_id": A34_RUN_ID,
        "status": _terminal_label(evidence),
        "terminal_marker": evidence.terminal_marker_name,
        "terminal_marker_sha256": evidence.terminal_marker_sha256,
        "payload_manifest_sha256": evidence.payload_manifest_sha256,
        "scientific_gate_status": evidence.scientific_gate_status,
        "support_increment": evidence.support_increment,
        "comparable_increment": 0,
        "model_ready_increment": 0,
        "holdout_increment": 0,
    }


def _build_source_payload(
    *,
    evidence: A34TerminalEvidence,
    source: Mapping[str, Any],
    status_time: str,
) -> dict[str, Any]:
    source_new = copy.deepcopy(dict(source))
    source_new["schema_version"] = (
        f"lifetwin.current_source_gate_status.v2.1.a34.{evidence.terminal_kind}.terminal"
    )
    source_new["status_time"] = status_time
    source_new["A34_terminal_evidence"] = evidence.to_dict()
    counts = source_new.get("counts")
    if not isinstance(counts, dict):
        raise A34CloseoutError("current source-gate counts are invalid")
    baseline_support = counts.get("interval_support_qualified_development_families")
    if not isinstance(baseline_support, int):
        raise A34CloseoutError("current source-gate support count is invalid")
    current_support = baseline_support + evidence.support_increment
    counts["interval_support_qualified_development_families"] = current_support
    counts["corrected_endpoint_model_ready_development_families"] = 0
    counts["interval_recertified_process_sealed_internal_holdout_families"] = 0
    source_new["A34_source_gate_transition"] = {
        "baseline_support_count": baseline_support,
        "provisional_support_increment": evidence.support_increment,
        "current_support_count": current_support,
        "measurement_comparable_increment": 0,
        "corrected_model_ready_increment": 0,
        "holdout_increment": 0,
        "support_pass_equal_measurement_comparability": False,
        "support_pass_equal_model_ready": False,
    }
    source_rows = source_new.get("source_rows")
    if not isinstance(source_rows, list):
        raise A34CloseoutError("current source-gate rows are invalid")
    matches = [
        row
        for row in source_rows
        if isinstance(row, dict)
        and row.get("source_family_id") == "STANFORD_FORMATION_NMC"
    ]
    if len(matches) != 1:
        raise A34CloseoutError("Stanford source-gate row count is not exactly one")
    stanford = matches[0]
    stanford["historical_pre_A34_representation_status"] = stanford.get(
        "interval_execution_status"
    )
    stanford["A34_execution_status"] = _terminal_label(evidence)
    stanford["A34_terminal_marker_sha256"] = evidence.terminal_marker_sha256
    stanford["A34_scientific_support_gate_status"] = evidence.scientific_gate_status
    stanford["A34_support_count_contribution"] = evidence.support_increment
    stanford["A34_analysis_comparable_contribution"] = 0
    stanford["A34_corrected_model_ready_contribution"] = 0
    stanford["A34_holdout_contribution"] = 0
    stanford["measurement_comparability_status"] = "not_evaluated_blocked"
    stanford["analysis_eligibility"] = (
        "withheld_pending_pre_model_measurement_construct_harmonization"
    )
    stanford["interval_primary_counts"] = (
        {
            "p100_at_risk": evidence.primary_at_risk,
            "p100_interval_events": evidence.primary_interval_events,
            "p100_right_censored": evidence.primary_right_censored,
        }
        if evidence.terminal_kind == "complete"
        else None
    )
    stanford["evidence_artifact"] = (
        f"{OUTPUTS.as_posix()}/{A34_OUTPUT_NAME}/"
        "stanford_positional_prefix_suffix_interval_support_audit.json"
        if evidence.terminal_kind == "complete"
        else f"{OUTPUTS.as_posix()}/{A34_OUTPUT_NAME}/FAILED.json"
    )
    source_new["decision"] = (
        f"A34_terminal_support_{current_support}_comparable_3_"
        "corrected_model_ready_0_holdout_0_training_prediction_scoring_no_go"
    )
    for key in (
        "formal_training_authorized",
        "formal_holdout_prediction_commitment_authorized",
        "formal_holdout_scoring_authorized",
        "holdout_prediction_commitment_authorized",
        "holdout_scoring_authorized",
    ):
        source_new[key] = False
    source_new["scientific_evidence_increased_by_state_pointer_update"] = False
    return source_new


def _build_state_payloads(
    *,
    evidence: A34TerminalEvidence,
    research: Mapping[str, Any],
    execution: Mapping[str, Any],
    endpoint: Mapping[str, Any],
    source_before: Mapping[str, Any],
    source_after: Mapping[str, Any],
    status_time: str,
) -> tuple[dict[str, Any], dict[str, Any], dict[str, Any]]:
    research_new = copy.deepcopy(dict(research))
    execution_new = copy.deepcopy(dict(execution))
    endpoint_new = copy.deepcopy(dict(endpoint))
    suffix = evidence.terminal_kind
    research_new["schema_version"] = (
        f"lifetwin.current_research_state.v2.1.a34.{suffix}.terminal"
    )
    research_new["status_time"] = status_time
    prior_latest = copy.deepcopy(research_new.get("latest_completed_execution"))
    latest_completed = _latest_completed_payload(evidence)
    if latest_completed is not None:
        research_new["prior_completed_execution"] = prior_latest
        research_new["latest_completed_execution"] = latest_completed
    research_new["prior_terminal_attempt"] = copy.deepcopy(
        research_new.get("latest_terminal_attempt")
    )
    research_new["latest_terminal_attempt"] = _latest_terminal_payload(evidence)
    research_new["in_flight_execution"] = None
    research_new["A34_terminal_evidence"] = evidence.to_dict()
    gate = research_new.setdefault("scientific_source_gate", {})
    gate["A34_support_qualified_provisional_increment"] = evidence.support_increment
    gate["A34_measurement_comparable_increment"] = 0
    gate["corrected_endpoint_model_ready_development_families"] = 0
    gate["interval_internal_holdout_families"] = 0
    gate["training_gate_passed"] = False
    boundaries = research_new.setdefault("evidence_boundaries", {})
    boundaries.update(
        {
            "A34_terminal_close_equal_model_performance": False,
            "A34_support_pass_equal_measurement_comparability": False,
            "A34_support_pass_equal_model_ready": False,
            "V2_interval_model_results_exist": False,
            "strong_baseline_results_under_current_protocol_exist": False,
            "training_authorized": False,
            "holdout_scoring_authorized": False,
            "JCR_Q1_readiness": "not_reached",
        }
    )

    execution_new["schema_version"] = (
        f"lifetwin.current_execution_status.v2.1.a34.{suffix}.terminal"
    )
    execution_new["status_time"] = status_time
    current_protocol = execution_new.setdefault("current_effective_protocol", {})
    current_protocol["execution_status"] = _terminal_label(evidence)
    prior_execution_latest = copy.deepcopy(
        execution_new.get("latest_completed_execution")
    )
    if latest_completed is not None:
        execution_new["prior_completed_execution"] = prior_execution_latest
        execution_latest = copy.deepcopy(latest_completed)
        execution_latest["execution_status"] = execution_latest.pop("status")
        execution_new["latest_completed_execution"] = execution_latest
    execution_new["earlier_terminal_attempt"] = copy.deepcopy(
        execution_new.get("prior_terminal_attempt")
    )
    execution_new["prior_terminal_attempt"] = copy.deepcopy(
        execution_new.get("latest_terminal_attempt")
    )
    terminal_execution = _latest_terminal_payload(evidence)
    terminal_execution["execution_status"] = terminal_execution.pop("status")
    execution_new["latest_terminal_attempt"] = terminal_execution
    execution_new["in_flight_execution"] = None
    execution_new["A34_terminal_evidence"] = evidence.to_dict()
    scientific = execution_new.setdefault("scientific_status", {})
    scientific.update(
        {
            "A34_support_qualified_provisional_increment": evidence.support_increment,
            "A34_measurement_comparable_increment": 0,
            "corrected_endpoint_model_ready_development_families": 0,
            "interval_internal_holdout_families": 0,
            "V2_interval_model_results_exist": False,
            "strong_baseline_results_under_current_protocol_exist": False,
            "training_authorized": False,
            "holdout_scoring_authorized": False,
            "JCR_Q1_readiness": "not_reached",
            "engineering_close_equal_scientific_validation": False,
        }
    )

    endpoint_new["schema_version"] = (
        f"lifetwin.current_endpoint_recertification_status.v2.1.a34.{suffix}.terminal"
    )
    endpoint_new["status_time"] = status_time
    endpoint_new["A34_terminal_evidence"] = evidence.to_dict()
    stanford = endpoint_new.setdefault("Stanford", {})
    stanford.update(
        {
            "A34_status": _terminal_label(evidence),
            "A34_terminal_marker_sha256": evidence.terminal_marker_sha256,
            "A34_scientific_support_gate_status": evidence.scientific_gate_status,
            "A34_support_qualified_provisional_increment": evidence.support_increment,
            "A34_measurement_comparability_status": "not_evaluated_blocked",
            "A34_comparable_increment": 0,
            "A34_model_ready_increment": 0,
            "A34_holdout_increment": 0,
            "A34_primary_at_risk": evidence.primary_at_risk,
            "A34_primary_interval_events": evidence.primary_interval_events,
            "A34_primary_right_censored": evidence.primary_right_censored,
        }
    )
    endpoint_new.setdefault("source_status", {})["Stanford"] = _terminal_label(evidence)
    endpoint_new["corrected_endpoint_model_ready_family_count"] = 0
    endpoint_new["interval_internal_holdout_family_count"] = 0
    endpoint_new["training_authorized"] = False
    endpoint_new["holdout_scoring_authorized"] = False

    source_counts_before = source_before.get("counts", {})
    source_counts_after = source_after.get("counts", {})
    baseline_support = source_counts_before.get(
        "interval_support_qualified_development_families"
    )
    current_support = source_counts_after.get(
        "interval_support_qualified_development_families"
    )
    if not isinstance(baseline_support, int) or not isinstance(current_support, int):
        raise A34CloseoutError("current source-gate support count is invalid")
    gate["historical_support_qualified_development_families"] = current_support
    for payload in (research_new, execution_new, endpoint_new):
        payload["source_gate_baseline_support_count"] = baseline_support
        payload["source_gate_current_support_count_including_A34"] = current_support
        payload["source_gate_pointer_updated_by_A34_closeout"] = True
        payload["scientific_evidence_increased_by_state_pointer_update"] = False
    return research_new, execution_new, endpoint_new


def _render_state_markdown(role: str, payload: Mapping[str, Any]) -> str:
    evidence = payload["A34_terminal_evidence"]
    return (
        f"# A34 terminal {role} state\n\n"
        f"Status time: `{payload['status_time']}`\n\n"
        f"- Run: `{A34_RUN_ID}`\n"
        f"- Computation: `{evidence['computation_status']}`\n"
        f"- Scientific support gate: `{evidence['scientific_gate_status']}`\n"
        f"- Provisional support increment: `{evidence['support_increment']}`\n"
        "- Measurement-comparable increment: `0`\n"
        "- Corrected model-ready increment: `0`\n"
        "- Holdout increment: `0`\n"
        "- Training and holdout scoring: `not authorized`\n\n"
        "The terminal marker and every formal payload were hash checked. This "
        "state closeout is traceability evidence, not model performance or JCR Q1 "
        "readiness evidence. The protocol and source-gate current views are updated "
        "inside the same hash-bound transaction.\n"
    )


def _build_protocol_pointer(
    current: Mapping[str, Any], evidence: A34TerminalEvidence
) -> dict[str, Any]:
    payload = copy.deepcopy(dict(current))
    payload["execution_status"] = _terminal_label(evidence)
    latest_completed = _latest_completed_payload(evidence)
    if latest_completed is not None:
        payload["prior_completed_execution"] = copy.deepcopy(
            payload.get("latest_completed_execution")
        )
        payload["latest_completed_execution"] = latest_completed
    payload["prior_terminal_attempt"] = copy.deepcopy(
        payload.get("latest_terminal_attempt")
    )
    payload["latest_terminal_attempt"] = _latest_terminal_payload(evidence)
    payload["in_flight_execution"] = None
    payload["A34_numeric_access_started"] = True
    payload["A34_terminal_marker"] = evidence.terminal_marker_name
    payload["A34_terminal_marker_sha256"] = evidence.terminal_marker_sha256
    payload["A34_terminal_payload_manifest_sha256"] = evidence.payload_manifest_sha256
    payload["source_count_increment"] = evidence.support_increment
    payload["A34_support_increment_observed"] = evidence.support_increment
    payload["A34_comparable_increment_observed"] = 0
    payload["corrected_endpoint_model_ready_family_count"] = 0
    payload["interval_internal_holdout_family_count"] = 0
    payload["training_authorized"] = False
    payload["scientific_evidence_increased_by_pointer_update"] = False
    payload.pop("A34_support_increment_if_future_pass", None)
    return payload


def _replace_span(text: str, start: str, end: str, replacement: str) -> str:
    start_index = text.find(start)
    if start_index < 0:
        raise A34CloseoutError(f"CURRENT_STATUS start anchor missing: {start}")
    end_index = text.find(end, start_index)
    if end_index < 0:
        raise A34CloseoutError(f"CURRENT_STATUS end anchor missing: {end}")
    if text.find(start, start_index + 1) >= 0:
        raise A34CloseoutError(f"CURRENT_STATUS start anchor is not unique: {start}")
    end_index += len(end)
    return text[:start_index] + replacement + text[end_index:]


def _replace_line(text: str, prefix: str, replacement: str) -> str:
    pattern = re.compile(rf"^{re.escape(prefix)}.*$", re.MULTILINE)
    matches = pattern.findall(text)
    if len(matches) != 1:
        raise A34CloseoutError(
            f"CURRENT_STATUS line prefix count is {len(matches)}: {prefix}"
        )
    return pattern.sub(replacement, text, count=1)


def _terminal_summary_cn(evidence: A34TerminalEvidence) -> str:
    if evidence.terminal_kind == "failed":
        return (
            "A34/A1 已发布计算失败终态；科学支持门未评价，支持、可比、模型就绪与"
            "留出增量均为 0。该结果不是电芯无事件、来源无效或模型性能结论。"
        )
    return (
        "A34/A1 已原子完成并通过正式目录、全 payload 哈希链与终态最后写入核验："
        f"181/181 成员完成，p100 前缀 {evidence.prefix_row_count} 行，主端点 at-risk "
        f"{evidence.primary_at_risk}、区间事件 {evidence.primary_interval_events}、"
        f"右删失 {evidence.primary_right_censored}；科学支持门为"
        f"{evidence.scientific_gate_status}，暂定支持增量 {evidence.support_increment}。"
        "测量可比性仍未评价，可比、校正后模型就绪及留出增量均为 0；未训练、未评分。"
    )


def render_current_status_closeout(
    current_text: str,
    evidence: A34TerminalEvidence,
    *,
    source_gate_name: str,
    source_gate_sha256: str,
    current_support_count: int,
) -> str:
    """Replace bounded A34-running claims with one terminal interpretation."""

    summary = _terminal_summary_cn(evidence)
    text = _replace_span(
        current_text,
        "不重试或恢复。A34 因而以新 run ID 冻结为机械执行恢复：",
        "和中间进度均不增加来源、模型或 Q1 证据。",
        "不重试或恢复。A34 因而以新 run ID 冻结为机械执行恢复，并已自然关闭。"
        + summary
        + "终态收口本身不增加模型或 Q1 证据。",
    )
    text = _replace_span(
        text,
        "Stanford 当前没有按 A32 位置级前缀—后缀防火墙原子完成的数值语义、端点或支持聚合；",
        "来源增量仍为 0。",
        "Stanford A34 位置级前缀—后缀防火墙已形成正式终态。" + summary,
    )
    table_summary = (
        "| 当前协议 / 最近执行 | **有效协议 V2.1 A34。"
        + summary
        + "校正后模型就绪端点来源数仍为 0，区间内部留出为 0，无 V2 模型或强基线结果。** |"
    )
    text = _replace_line(text, "| 当前协议 / 最近执行 |", table_summary)
    latest_completed = (
        "a34_a1_completed_atomic_terminal_verified_"
        f"scientific_support_{evidence.scientific_gate_status}_"
        f"provisional_support_increment_{evidence.support_increment}_"
        "comparable_0_model_ready_0_holdout_0"
        if evidence.terminal_kind == "complete"
        else "a30_a1_completed_diagnostic_scientific_support_failed_181_semantic_qc_fail_prefix_0_not_model_eligible"
    )
    text = _replace_line(
        text,
        "q1_v2_latest_completed_execution = ",
        f"q1_v2_latest_completed_execution = {latest_completed}",
    )
    text = _replace_line(
        text,
        "q1_v2_latest_terminal_attempt = ",
        "q1_v2_latest_terminal_attempt = a34_a1_"
        + _terminal_label(evidence)
        + "_payload_hash_chain_verified",
    )
    text = _replace_line(
        text,
        "q1_v2_in_flight_execution = ",
        "q1_v2_in_flight_execution = none_a34_atomic_terminal_verified",
    )
    text = _replace_line(
        text,
        "q1_v2_a34 = ",
        "q1_v2_a34 = "
        + _terminal_label(evidence)
        + f"_support_{evidence.support_increment}_comparable_0_model_ready_0_holdout_0",
    )
    marker = "q1_v2_a34_provisional_support_increment = "
    if marker not in text:
        anchor = (
            "q1_v2_a34 = "
            + _terminal_label(evidence)
            + f"_support_{evidence.support_increment}_comparable_0_model_ready_0_holdout_0"
        )
        text = text.replace(
            anchor,
            anchor
            + f"\nq1_v2_a34_provisional_support_increment = {evidence.support_increment}"
            + "\nq1_v2_a34_measurement_comparable_increment = 0"
            + "\nq1_v2_a34_corrected_model_ready_increment = 0"
            + "\nq1_v2_a34_holdout_increment = 0",
            1,
        )
    text = _replace_line(
        text,
        "q1_v2_source_gate_snapshot = ",
        "q1_v2_source_gate_snapshot = "
        + source_gate_name
        + "_sha256_"
        + source_gate_sha256
        + f"_support_{current_support_count}_comparable_3_model_ready_0_holdout_0",
    )
    text = _replace_line(
        text,
        "q1_v2_interval_support_qualified_development_families = ",
        "q1_v2_interval_support_qualified_development_families = "
        + str(current_support_count),
    )
    text = _replace_span(
        text,
        "A33 以新 run ID 前向修复为模块入口",
        "以上均未建立科学支持或测量可比性。",
        "A33 以新 run ID 前向修复为模块入口，但其运行中断且科学门未评价；A34 随后以新 run ID 机械恢复并自然关闭。"
        + summary,
    )
    old_source_sentence = (
        "科学来源计数仍由\n  A8 R2 快照 "
        "`758f5bd87fe10a3372280348d4681765ac0435f8b9294906357250195ecc0298` 管理，二者职责不混用。"
    )
    if old_source_sentence in text:
        text = text.replace(
            old_source_sentence,
            "科学来源计数已由新的 A34 终态 source-gate 快照 `"
            + source_gate_name
            + "`（SHA-256 `"
            + source_gate_sha256
            + "`）前向接管；支持数与可比/模型就绪数仍分开管理。",
            1,
        )
    text = _replace_span(
        text,
        "只有 A33 以新 run ID 通过真实归档运行并原子完成",
        "中间序号进度不能增加科学证据等级。",
        "A33 已中断且没有完成结果；A34 的正式终态已经过验真。"
        + summary
        + "匿名中间序号进度本身从不增加科学证据等级。",
    )
    text = _replace_span(
        text,
        "- V2.1 已进入 A34 区间端点与来源重认证运行阶段：",
        "结果前统计设计；达到 4 个测量可比开发来源 + 2 个 process-sealed internal holdout 的冻结门前不启动正式模型选择；",
        "- V2.1 A34 已形成正式终态；下一阶段继续做许可、身份、端点资格、测量构造、强基线可执行性和结果前统计设计；达到 4 个测量可比开发来源 + 2 个 process-sealed internal holdout 的冻结门前不启动正式模型选择；",
    )
    forbidden = (
        "q1_v2_in_flight_execution = a34_a1_running",
        "running_since_20260824T205746",
        "真实 A34 归档执行已于 2026-08-24 20:57:46 启动，当前正等待",
        "真实归档执行已于 2026-08-24 20:57:46 启动并等待自然原子关闭",
        "当前只接受匿名进度并等待自然原子关闭",
        "V2.1 已进入 A34 区间端点与来源重认证运行阶段",
        "只有 A33 以新 run ID 通过真实归档运行并原子完成",
    )
    stale = [fragment for fragment in forbidden if fragment in text]
    if stale:
        raise A34CloseoutError(f"CURRENT_STATUS retains running claims: {stale}")
    return text


def _pointer_payload(
    current: Mapping[str, Any],
    *,
    json_name: str,
    md_name: str,
    json_bytes: bytes,
    md_bytes: bytes,
) -> dict[str, Any]:
    payload = copy.deepcopy(dict(current))
    if "current_state_json" in payload:
        old_json = payload["current_state_json"]
        old_md = payload["current_state_markdown"]
        payload["current_state_json"] = json_name
        payload["current_state_markdown"] = md_name
    else:
        old_json = payload["current_status_json"]
        old_md = payload["current_status_markdown"]
        payload["current_status_json"] = json_name
        payload["current_status_markdown"] = md_name
    payload["sha256"] = {
        json_name: _sha256_bytes(json_bytes),
        md_name: _sha256_bytes(md_bytes),
    }
    supersedes = list(payload.get("supersedes", []))
    for item in (old_json, old_md):
        if item not in supersedes:
            supersedes.insert(0, item)
    payload["supersedes"] = supersedes
    payload["A34_terminal_closeout_applied"] = True
    payload["scientific_evidence_increased_by_pointer_update"] = False
    return payload


def _plan_digest(
    *,
    evidence: A34TerminalEvidence,
    immutable: tuple[tuple[Path, bytes], ...],
    pointers: tuple[tuple[Path, bytes], ...],
    current_status_bytes: bytes,
    transaction_pointer_bytes: bytes,
    input_sha256: Mapping[str, str],
) -> str:
    payload = {
        "run_id": A34_RUN_ID,
        "terminal_marker_sha256": evidence.terminal_marker_sha256,
        "immutable": {
            path.as_posix(): _sha256_bytes(content) for path, content in immutable
        },
        "pointers": {
            path.as_posix(): _sha256_bytes(content) for path, content in pointers
        },
        "current_status_sha256": _sha256_bytes(current_status_bytes),
        "transaction_pointer_sha256": _sha256_bytes(transaction_pointer_bytes),
        "input_sha256": dict(sorted(input_sha256.items())),
    }
    return _sha256_bytes(_canonical_json_bytes(payload))


def build_a34_closeout_plan(
    workspace_root: Path, *, status_time: datetime | None = None
) -> A34CloseoutPlan:
    """Build a deterministic dry-run plan from authenticated terminal evidence."""

    root = workspace_root.resolve()
    evidence = verify_a34_terminal(root)
    protocol_pointer_path = root / PROTOCOLS / "PROTOCOL_CURRENT_POINTER.json"
    protocol = _load_json(protocol_pointer_path)
    _equal(
        protocol.get("effective_protocol_id"), A34_PROTOCOL_ID, "current protocol ID"
    )
    _equal(
        protocol.get("effective_protocol_chain_sha256"),
        A34_PROTOCOL_SHA256,
        "current protocol chain",
    )
    _equal(
        protocol.get("in_flight_execution", {}).get("run_id"),
        A34_RUN_ID,
        "current protocol A34 in-flight run",
    )
    research_pointer, research, research_target = _load_pointer_target(
        root, POINTER_NAMES["research"], "current_state_json"
    )
    execution_pointer, execution, execution_target = _load_pointer_target(
        root, POINTER_NAMES["execution"], "current_status_json"
    )
    endpoint_pointer, endpoint, endpoint_target = _load_pointer_target(
        root, POINTER_NAMES["endpoint"], "current_status_json"
    )
    source_pointer_path = root / OUTPUTS / SOURCE_POINTER_NAME
    source_pointer = _load_json(source_pointer_path)
    source_name = source_pointer.get("current_status_json")
    if not isinstance(source_name, str):
        raise A34CloseoutError("source-gate pointer is invalid")
    source_path = root / OUTPUTS / source_name
    _equal(
        _sha256(source_path),
        source_pointer.get("sha256", {}).get(source_name),
        "source-gate target hash",
    )
    source = _load_json(source_path)
    status_value = _status_time(status_time)
    source_new = _build_source_payload(
        evidence=evidence,
        source=source,
        status_time=status_value,
    )
    research_new, execution_new, endpoint_new = _build_state_payloads(
        evidence=evidence,
        research=research,
        execution=execution,
        endpoint=endpoint,
        source_before=source,
        source_after=source_new,
        status_time=status_value,
    )
    protocol_new = _build_protocol_pointer(protocol, evidence)
    kind = evidence.terminal_kind.upper()
    names = {
        "research_json": f"CURRENT_RESEARCH_STATE_V2_1_A34_{kind}_20260824.json",
        "research_md": f"CURRENT_RESEARCH_STATE_V2_1_A34_{kind}_20260824.md",
        "execution_json": f"CURRENT_EXECUTION_STATUS_V2_1_A34_{kind}_20260824.json",
        "execution_md": f"CURRENT_EXECUTION_STATUS_V2_1_A34_{kind}_20260824.md",
        "endpoint_json": f"CURRENT_ENDPOINT_RECERTIFICATION_STATUS_V2_1_A34_{kind}_20260824.json",
        "endpoint_md": f"CURRENT_ENDPOINT_RECERTIFICATION_STATUS_V2_1_A34_{kind}_20260824.md",
        "source_json": f"CURRENT_SOURCE_GATE_STATUS_V2_1_A34_{kind}_20260824.json",
        "source_md": f"CURRENT_SOURCE_GATE_STATUS_V2_1_A34_{kind}_20260824.md",
        "pointer_bundle": f"A34_TERMINAL_CURRENT_POINTER_BUNDLE_{kind}_20260824.json",
        "current_status_snapshot": f"CURRENT_STATUS_A34_TERMINAL_{kind}_20260824.md",
        "transaction": f"A34_TERMINAL_CLOSEOUT_TRANSACTION_{kind}_20260824.json",
    }
    state_bytes = {
        "research_json": _canonical_json_bytes(research_new),
        "research_md": _render_state_markdown("research", research_new).encode("utf-8"),
        "execution_json": _canonical_json_bytes(execution_new),
        "execution_md": _render_state_markdown("execution", execution_new).encode(
            "utf-8"
        ),
        "endpoint_json": _canonical_json_bytes(endpoint_new),
        "endpoint_md": _render_state_markdown("endpoint", endpoint_new).encode("utf-8"),
        "source_json": _canonical_json_bytes(source_new),
        "source_md": _render_state_markdown("source gate", source_new).encode("utf-8"),
    }
    state_immutable = tuple(
        (OUTPUTS / names[key], state_bytes[key])
        for key in (
            "research_json",
            "research_md",
            "execution_json",
            "execution_md",
            "endpoint_json",
            "endpoint_md",
            "source_json",
            "source_md",
        )
    )
    pointer_payloads = {
        "research": _pointer_payload(
            research_pointer,
            json_name=names["research_json"],
            md_name=names["research_md"],
            json_bytes=state_bytes["research_json"],
            md_bytes=state_bytes["research_md"],
        ),
        "execution": _pointer_payload(
            execution_pointer,
            json_name=names["execution_json"],
            md_name=names["execution_md"],
            json_bytes=state_bytes["execution_json"],
            md_bytes=state_bytes["execution_md"],
        ),
        "endpoint": _pointer_payload(
            endpoint_pointer,
            json_name=names["endpoint_json"],
            md_name=names["endpoint_md"],
            json_bytes=state_bytes["endpoint_json"],
            md_bytes=state_bytes["endpoint_md"],
        ),
        "source": _pointer_payload(
            source_pointer,
            json_name=names["source_json"],
            md_name=names["source_md"],
            json_bytes=state_bytes["source_json"],
            md_bytes=state_bytes["source_md"],
        ),
    }
    pointers = (
        (
            PROTOCOLS / PROTOCOL_POINTER_NAME,
            _canonical_json_bytes(protocol_new),
        ),
        (
            OUTPUTS / SOURCE_POINTER_NAME,
            _canonical_json_bytes(pointer_payloads["source"]),
        ),
    ) + tuple(
        (
            OUTPUTS / POINTER_NAMES[role],
            _canonical_json_bytes(pointer_payloads[role]),
        )
        for role in ("research", "execution", "endpoint")
    )
    current_status_path = root / CURRENT_STATUS
    current_status_original = current_status_path.read_bytes()
    current_status_text = current_status_original.decode("utf-8")
    source_json_sha = _sha256_bytes(state_bytes["source_json"])
    current_support = source_new["counts"][
        "interval_support_qualified_development_families"
    ]
    current_status_bytes = render_current_status_closeout(
        current_status_text,
        evidence,
        source_gate_name=names["source_json"],
        source_gate_sha256=source_json_sha,
        current_support_count=current_support,
    ).encode("utf-8")
    input_paths = [
        protocol_pointer_path,
        source_pointer_path,
        source_path,
        root / OUTPUTS / POINTER_NAMES["research"],
        root / OUTPUTS / POINTER_NAMES["execution"],
        root / OUTPUTS / POINTER_NAMES["endpoint"],
        research_target,
        execution_target,
        endpoint_target,
        current_status_path,
    ]
    input_sha256 = {
        path.relative_to(root).as_posix(): _sha256(path) for path in input_paths
    }
    pointer_bundle_bytes = _canonical_json_bytes(
        {
            "schema_version": "lifetwin.a34_terminal_current_pointer_bundle.v1",
            "run_id": A34_RUN_ID,
            "status_time": status_value,
            "pointer_candidates": {
                path.as_posix(): json.loads(payload) for path, payload in pointers
            },
            "current_status_snapshot": names["current_status_snapshot"],
            "current_status_snapshot_sha256": _sha256_bytes(current_status_bytes),
            "scientific_evidence_increased_by_pointer_bundle": False,
        }
    )
    audit_immutable = state_immutable + (
        (OUTPUTS / names["pointer_bundle"], pointer_bundle_bytes),
        (OUTPUTS / names["current_status_snapshot"], current_status_bytes),
    )
    transaction_payload = {
        "schema_version": "lifetwin.a34_terminal_closeout_transaction.v1",
        "run_id": A34_RUN_ID,
        "transaction_status": "prepared_payload_not_commit_marker",
        "status_time": status_value,
        "terminal_evidence": evidence.to_dict(),
        "pre_update_sha256": dict(sorted(input_sha256.items())),
        "immutable_state_sha256": {
            path.as_posix(): _sha256_bytes(payload) for path, payload in audit_immutable
        },
        "current_pointer_candidate_sha256": {
            path.as_posix(): _sha256_bytes(payload) for path, payload in pointers
        },
        "current_status_candidate_sha256": _sha256_bytes(current_status_bytes),
        "windows_cross_file_atomic_transaction_available": False,
        "commit_pointer_must_be_written_last": True,
        "partial_update_without_commit_pointer_is_current": False,
        "scientific_evidence_increased_by_transaction": False,
    }
    transaction_bytes = _canonical_json_bytes(transaction_payload)
    immutable = audit_immutable + ((OUTPUTS / names["transaction"], transaction_bytes),)
    transaction_pointer_payload = {
        "schema_version": "lifetwin.current_state_transaction_pointer.v1",
        "commit_status": "committed",
        "run_id": A34_RUN_ID,
        "transaction_manifest": names["transaction"],
        "transaction_manifest_sha256": _sha256_bytes(transaction_bytes),
        "current_files_sha256": {
            path.as_posix(): _sha256_bytes(payload) for path, payload in pointers
        }
        | {CURRENT_STATUS.as_posix(): _sha256_bytes(current_status_bytes)},
        "terminal_marker_sha256": evidence.terminal_marker_sha256,
        "commit_pointer_written_last": True,
        "scientific_evidence_increased_by_commit_pointer": False,
    }
    transaction_pointer_bytes = _canonical_json_bytes(transaction_pointer_payload)
    digest = _plan_digest(
        evidence=evidence,
        immutable=immutable,
        pointers=pointers,
        current_status_bytes=current_status_bytes,
        transaction_pointer_bytes=transaction_pointer_bytes,
        input_sha256=input_sha256,
    )
    return A34CloseoutPlan(
        plan_sha256=digest,
        evidence=evidence,
        immutable_files=immutable,
        pointer_files=pointers,
        current_status_bytes=current_status_bytes,
        transaction_pointer_bytes=transaction_pointer_bytes,
        input_sha256=input_sha256,
    )


def _exclusive_write(path: Path, payload: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("xb") as stream:
        stream.write(payload)
        stream.flush()
        os.fsync(stream.fileno())


def _atomic_replace(path: Path, payload: bytes) -> None:
    temporary = path.with_name(f".{path.name}.a34-closeout-{uuid.uuid4().hex}.tmp")
    try:
        _exclusive_write(temporary, payload)
        os.replace(temporary, path)
    finally:
        if temporary.exists():
            temporary.unlink()


def _verify_plan_inputs(root: Path, plan: A34CloseoutPlan) -> None:
    for relative, expected in plan.input_sha256.items():
        path = root / relative
        _equal(_sha256(path), expected, f"closeout input {relative}")


def validate_a34_closeout_commit(workspace_root: Path) -> dict[str, Any]:
    """Verify the final transaction pointer and every coordinated current file."""

    root = workspace_root.resolve()
    pointer_path = root / OUTPUTS / TRANSACTION_POINTER_NAME
    pointer = _load_json(pointer_path)
    _equal(
        pointer.get("schema_version"),
        "lifetwin.current_state_transaction_pointer.v1",
        "A34 transaction pointer schema",
    )
    _equal(pointer.get("commit_status"), "committed", "A34 transaction commit")
    _equal(pointer.get("run_id"), A34_RUN_ID, "A34 transaction run ID")
    _equal(
        pointer.get("commit_pointer_written_last"),
        True,
        "A34 transaction last-write claim",
    )
    manifest_name = pointer.get("transaction_manifest")
    if not isinstance(manifest_name, str) or not manifest_name:
        raise A34CloseoutError("A34 transaction manifest name is absent")
    manifest_path = root / OUTPUTS / manifest_name
    _equal(
        _sha256(manifest_path),
        pointer.get("transaction_manifest_sha256"),
        "A34 transaction manifest hash",
    )
    manifest = _load_json(manifest_path)
    _equal(
        manifest.get("transaction_status"),
        "prepared_payload_not_commit_marker",
        "A34 prepared transaction status",
    )
    _equal(manifest.get("run_id"), A34_RUN_ID, "A34 transaction manifest run ID")
    immutable_hashes = manifest.get("immutable_state_sha256")
    if not isinstance(immutable_hashes, Mapping) or not immutable_hashes:
        raise A34CloseoutError("A34 transaction immutable-state set is invalid")
    for relative, expected in immutable_hashes.items():
        if not isinstance(relative, str) or not isinstance(expected, str):
            raise A34CloseoutError("A34 transaction immutable-state entry is invalid")
        target = (root / relative).resolve()
        try:
            target.relative_to(root)
        except ValueError as exc:
            raise A34CloseoutError(
                "A34 transaction immutable file escapes workspace"
            ) from exc
        _equal(_sha256(target), expected, f"A34 immutable state {relative}")
    current_hashes = pointer.get("current_files_sha256")
    if not isinstance(current_hashes, Mapping) or len(current_hashes) != 6:
        raise A34CloseoutError("A34 transaction current-file set is invalid")
    for relative, expected in current_hashes.items():
        if not isinstance(relative, str) or not isinstance(expected, str):
            raise A34CloseoutError("A34 transaction current-file entry is invalid")
        target = (root / relative).resolve()
        try:
            target.relative_to(root)
        except ValueError as exc:
            raise A34CloseoutError(
                "A34 transaction current file escapes workspace"
            ) from exc
        _equal(_sha256(target), expected, f"A34 committed current file {relative}")
    evidence = verify_a34_terminal(root)
    _equal(
        evidence.terminal_marker_sha256,
        pointer.get("terminal_marker_sha256"),
        "A34 committed terminal marker",
    )
    protocol = _load_json(root / PROTOCOLS / PROTOCOL_POINTER_NAME)
    source_pointer, source, _ = _load_pointer_target(
        root, SOURCE_POINTER_NAME, "current_status_json"
    )
    research_pointer, research, _ = _load_pointer_target(
        root, POINTER_NAMES["research"], "current_state_json"
    )
    execution_pointer, execution, _ = _load_pointer_target(
        root, POINTER_NAMES["execution"], "current_status_json"
    )
    endpoint_pointer, endpoint, _ = _load_pointer_target(
        root, POINTER_NAMES["endpoint"], "current_status_json"
    )
    del source_pointer, research_pointer, execution_pointer, endpoint_pointer
    terminal_label = _terminal_label(evidence)
    _equal(
        protocol.get("effective_protocol_id"), A34_PROTOCOL_ID, "committed protocol ID"
    )
    _equal(
        protocol.get("effective_protocol_chain_sha256"),
        A34_PROTOCOL_SHA256,
        "committed protocol chain",
    )
    _equal(
        protocol.get("execution_status"), terminal_label, "committed protocol status"
    )
    _equal(protocol.get("in_flight_execution"), None, "committed protocol in-flight")
    _equal(
        protocol.get("latest_terminal_attempt", {}).get("run_id"),
        A34_RUN_ID,
        "committed protocol terminal run",
    )
    _equal(
        research.get("latest_terminal_attempt", {}).get("run_id"),
        A34_RUN_ID,
        "committed research terminal run",
    )
    _equal(research.get("in_flight_execution"), None, "committed research in-flight")
    _equal(
        execution.get("latest_terminal_attempt", {}).get("run_id"),
        A34_RUN_ID,
        "committed execution terminal run",
    )
    _equal(execution.get("in_flight_execution"), None, "committed execution in-flight")
    if evidence.terminal_kind == "complete":
        for payload, label in (
            (protocol, "protocol"),
            (research, "research"),
            (execution, "execution"),
        ):
            _equal(
                payload.get("latest_completed_execution", {}).get("run_id"),
                A34_RUN_ID,
                f"committed {label} latest completed run",
            )
    counts = source.get("counts", {})
    transition = source.get("A34_source_gate_transition", {})
    current_support = transition.get("current_support_count")
    _equal(
        counts.get("interval_support_qualified_development_families"),
        current_support,
        "committed source support count",
    )
    _equal(
        transition.get("provisional_support_increment"),
        evidence.support_increment,
        "committed source support increment",
    )
    research_gate = research.get("scientific_source_gate", {})
    _equal(
        research_gate.get("historical_support_qualified_development_families"),
        current_support,
        "committed research support count",
    )
    for actual, label in (
        (
            counts.get("corrected_endpoint_model_ready_development_families"),
            "source model-ready count",
        ),
        (
            research_gate.get("corrected_endpoint_model_ready_development_families"),
            "research model-ready count",
        ),
        (
            execution.get("scientific_status", {}).get(
                "corrected_endpoint_model_ready_development_families"
            ),
            "execution model-ready count",
        ),
        (
            endpoint.get("corrected_endpoint_model_ready_family_count"),
            "endpoint model-ready count",
        ),
    ):
        _equal(actual, 0, label)
    for actual, label in (
        (protocol.get("training_authorized"), "protocol training"),
        (source.get("formal_training_authorized"), "source training"),
        (research_gate.get("training_gate_passed"), "research training"),
        (
            execution.get("scientific_status", {}).get("training_authorized"),
            "execution training",
        ),
        (endpoint.get("training_authorized"), "endpoint training"),
    ):
        _equal(actual, False, label)
    status_text = (root / CURRENT_STATUS).read_text(encoding="utf-8")
    source_name = (root / OUTPUTS / SOURCE_POINTER_NAME).read_text(encoding="utf-8")
    source_pointer_payload = json.loads(source_name)
    current_source_name = source_pointer_payload.get("current_status_json")
    for fragment in (
        "当前有效协议为 **A34**",
        A34_PROTOCOL_SHA256,
        "q1_v2_in_flight_execution = none_a34_atomic_terminal_verified",
        str(current_source_name),
        str(current_support),
    ):
        if fragment not in status_text:
            raise A34CloseoutError(
                f"committed CURRENT_STATUS is missing fragment: {fragment}"
            )
    if "q1_v2_in_flight_execution = a34_a1_running" in status_text:
        raise A34CloseoutError("committed CURRENT_STATUS retains A34 running state")
    return {
        "validation_status": "passed",
        "run_id": A34_RUN_ID,
        "transaction_manifest_sha256": _sha256(manifest_path),
        "current_file_count": len(current_hashes),
        "current_support_count": current_support,
        "corrected_model_ready_count": 0,
        "interval_holdout_count": 0,
        "terminal_marker_sha256": evidence.terminal_marker_sha256,
        "scientific_evidence_increased_by_transaction_validation": False,
    }


def apply_a34_closeout_plan(
    workspace_root: Path,
    plan: A34CloseoutPlan,
    *,
    expected_plan_sha256: str,
) -> dict[str, Any]:
    """Apply one reviewed plan and write the transaction commit pointer last."""

    root = workspace_root.resolve()
    _equal(plan.plan_sha256, expected_plan_sha256, "reviewed closeout plan")
    _verify_plan_inputs(root, plan)
    evidence_now = verify_a34_terminal(root)
    _equal(
        evidence_now.terminal_marker_sha256,
        plan.evidence.terminal_marker_sha256,
        "A34 terminal marker after dry run",
    )
    _equal(
        evidence_now.payload_manifest_sha256,
        plan.evidence.payload_manifest_sha256,
        "A34 payload manifest after dry run",
    )
    lock_path = root / OUTPUTS / "A34_TERMINAL_CLOSEOUT_APPLY.lock"
    mutable_paths = [root / path for path, _ in plan.pointer_files] + [
        root / CURRENT_STATUS
    ]
    originals = {path: path.read_bytes() for path in mutable_paths}
    transaction_pointer_path = root / OUTPUTS / TRANSACTION_POINTER_NAME
    transaction_pointer_original = (
        transaction_pointer_path.read_bytes()
        if transaction_pointer_path.is_file()
        else None
    )
    _exclusive_write(
        lock_path,
        _canonical_json_bytes(
            {
                "run_id": A34_RUN_ID,
                "plan_sha256": plan.plan_sha256,
                "purpose": "exclusive_A34_terminal_state_closeout",
                "not_scientific_evidence": True,
            }
        ),
    )
    written_immutable: list[str] = []
    try:
        _verify_plan_inputs(root, plan)
        for relative, payload in plan.immutable_files:
            target = root / relative
            _exclusive_write(target, payload)
            written_immutable.append(relative.as_posix())
        for relative, payload in plan.pointer_files:
            _atomic_replace(root / relative, payload)
        _atomic_replace(root / CURRENT_STATUS, plan.current_status_bytes)
        for relative, payload in plan.immutable_files + plan.pointer_files:
            _equal(_sha256(root / relative), _sha256_bytes(payload), str(relative))
        _equal(
            _sha256(root / CURRENT_STATUS),
            _sha256_bytes(plan.current_status_bytes),
            "CURRENT_STATUS closeout",
        )
        _atomic_replace(transaction_pointer_path, plan.transaction_pointer_bytes)
        validate_a34_closeout_commit(root)
    except Exception:
        for path, payload in originals.items():
            _atomic_replace(path, payload)
        if transaction_pointer_original is None:
            if transaction_pointer_path.exists():
                transaction_pointer_path.unlink()
        else:
            _atomic_replace(transaction_pointer_path, transaction_pointer_original)
        raise
    finally:
        if lock_path.exists():
            lock_path.unlink()
    return {
        "application_status": "completed",
        "plan_sha256": plan.plan_sha256,
        "terminal_marker_sha256": plan.evidence.terminal_marker_sha256,
        "immutable_files_written": written_immutable,
        "pointers_updated": [path.as_posix() for path, _ in plan.pointer_files],
        "current_status_updated": True,
        "protocol_pointer_modified": True,
        "source_gate_pointer_modified": True,
        "transaction_pointer_written_last": True,
        "transaction_pointer_sha256": _sha256(transaction_pointer_path),
        "scientific_evidence_increased_by_state_closeout": False,
    }
