from __future__ import annotations

import json
import os
import shutil
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

import pytest

import lifetwin.experiments.michigan_a35r1_state_transition as transition
from lifetwin.experiments.current_state_consistency import validate_cross_state
from lifetwin.experiments.michigan_a35r1_state_transition import (
    CURRENT_STATUS,
    ENDPOINT_POINTER,
    EXECUTION_POINTER,
    MICHIGAN_AGGREGATE,
    MICHIGAN_COMPLETE,
    MICHIGAN_DIRECTORY,
    MICHIGAN_PAYLOAD_MANIFEST,
    MICHIGAN_SOURCE_LOCK,
    MICHIGAN_SOURCE_LOCK_RECEIPT,
    PROTOCOL_POINTER,
    RESEARCH_POINTER,
    RUN_ID,
    SOURCE_FAMILY_ID,
    SOURCE_POINTER,
    TIME_METADATA_ERRATUM_JSON,
    TRANSACTION_POINTER,
    MichiganStateTransitionError,
    apply_michigan_state_transition_plan,
    build_michigan_state_transition_plan,
    validate_michigan_state_transition,
    verify_michigan_terminal,
)


REPOSITORY = Path(__file__).resolve().parents[1]
STATUS_TIME = "2026-08-25T02:50:00+08:00"


def _sha256(path: Path) -> str:
    return transition._sha256(path)


def _write_json(path: Path, payload: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )


def _copy_current_preactivation_surfaces(root: Path) -> None:
    for relative in (
        PROTOCOL_POINTER,
        RESEARCH_POINTER,
        EXECUTION_POINTER,
        ENDPOINT_POINTER,
        SOURCE_POINTER,
        TRANSACTION_POINTER,
        CURRENT_STATUS,
    ):
        target = root / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(REPOSITORY / relative, target)


def _source_lock_fixture(root: Path) -> None:
    lock_path = root / MICHIGAN_SOURCE_LOCK
    receipt_path = root / MICHIGAN_SOURCE_LOCK_RECEIPT
    _write_json(lock_path, {"run_id": RUN_ID})
    _write_json(
        receipt_path,
        {
            "run_id": RUN_ID,
            "content_time_basis": "2026-08-25T02:42:00+08:00",
            "source_implementation_lock": {"sha256": _sha256(lock_path)},
        },
    )
    observed = datetime(
        2026, 8, 25, 2, 41, 2, tzinfo=ZoneInfo("Asia/Shanghai")
    ).timestamp()
    os.utime(lock_path, (observed, observed))
    os.utime(receipt_path, (observed, observed))


def _aggregate_fixture() -> dict[str, object]:
    flow = {
        "total": 40,
        "interval_event": 40,
        "right_censored": 0,
        "terminal_reason_counts": {"at_risk": 40},
        "at_risk_event_censor_equation_passed": True,
        "total_terminal_reason_equation_passed": True,
    }
    return {
        "run_id": RUN_ID,
        "source_family_id": SOURCE_FAMILY_ID,
        "primary_support_gate": {
            "variant": "primary_80",
            "minimum_at_risk": 25,
            "minimum_interval_events": 25,
            "observed_at_risk": 40,
            "observed_interval_events": 40,
            "scientific_support_gate_status": "passed_support_gate",
        },
        "variant_flows": {"primary_80": flow},
        "analysis_eligible_comparable_family_increment": 0,
        "model_ready_family_increment": 0,
        "training_authorized": False,
        "prediction_commitment_authorized": False,
        "holdout_scoring_authorized": False,
        "support_pass_equals_measurement_comparability": False,
        "candidate_implementation_is_model_performance_evidence": False,
        "inspection_process_diagnostics": {
            "planned_schedule_provenance": "not_established_by_candidate_adapter",
            "capacity_row_reason_and_position_audit": {
                "common_schedule_sensitivity_executed": False,
                "capacity_QC_failure_vs_absent_future_record_boundary": (
                    "recorded failures are QC failures; absence cannot distinguish "
                    "missing visit or early termination"
                ),
            },
        },
    }


def _michigan_terminal_fixture(root: Path) -> None:
    directory = root / MICHIGAN_DIRECTORY
    directory.mkdir(parents=True, exist_ok=True)
    aggregate_path = root / MICHIGAN_AGGREGATE
    payload_path = root / MICHIGAN_PAYLOAD_MANIFEST
    complete_path = root / MICHIGAN_COMPLETE
    _write_json(aggregate_path, _aggregate_fixture())
    payload = {
        "run_id": RUN_ID,
        "payload_entries": [
            {
                "relative_path": "aggregate_recertification.json",
                "sha256": _sha256(aggregate_path),
                "size_bytes": aggregate_path.stat().st_size,
            },
            {
                "relative_path": "cell_interval_endpoints_development_only.jsonl",
                "sha256": "1" * 64,
                "size_bytes": 100,
            },
            {
                "relative_path": "prefix_inputs_development_only.jsonl",
                "sha256": "2" * 64,
                "size_bytes": 100,
            },
            {
                "relative_path": "recertification_manifest.json",
                "sha256": "3" * 64,
                "size_bytes": 100,
            },
            {
                "relative_path": "recertification_report.md",
                "sha256": "4" * 64,
                "size_bytes": 100,
            },
        ],
        "payload_file_count": 5,
    }
    _write_json(payload_path, payload)
    _write_json(
        complete_path,
        {
            "event": "COMPLETE",
            "run_id": RUN_ID,
            "payload_manifest": payload_path.name,
            "payload_manifest_sha256": _sha256(payload_path),
            "payload_file_count": 5,
            "reservation_integrity_verified": True,
            "finalized_at_local": "2026-08-25T02:41:39.370859+08:00",
            "reservation": {
                "run_started": {
                    "started_at_local": "2026-08-25T02:41:39.170826+08:00"
                }
            },
            "details": {
                "computation_status": "completed",
                "analysis_eligible_comparable_family_increment": 0,
                "model_ready_family_increment": 0,
                "training_authorized": False,
                "holdout_scoring_authorized": False,
            },
        },
    )


def _fixture(root: Path) -> None:
    _copy_current_preactivation_surfaces(root)
    _source_lock_fixture(root)
    _michigan_terminal_fixture(root)


def _json_output(plan: transition.MichiganStateTransitionPlan, path: Path) -> dict:
    return json.loads(plan.immutable_outputs[path])


def test_terminal_verification_reads_aggregate_only_and_separates_evidence(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _fixture(tmp_path)
    original_read_text = Path.read_text
    original_read_bytes = Path.read_bytes

    def guarded_text(path: Path, *args, **kwargs):
        if path.name in {
            "cell_interval_endpoints_development_only.jsonl",
            "prefix_inputs_development_only.jsonl",
            "recertification_manifest.json",
            "recertification_report.md",
        }:
            raise AssertionError(f"forbidden individual payload read: {path}")
        return original_read_text(path, *args, **kwargs)

    def guarded_bytes(path: Path, *args, **kwargs):
        if path.name in {
            "cell_interval_endpoints_development_only.jsonl",
            "prefix_inputs_development_only.jsonl",
            "recertification_manifest.json",
            "recertification_report.md",
        }:
            raise AssertionError(f"forbidden individual payload read: {path}")
        return original_read_bytes(path, *args, **kwargs)

    monkeypatch.setattr(Path, "read_text", guarded_text)
    monkeypatch.setattr(Path, "read_bytes", guarded_bytes)
    evidence = verify_michigan_terminal(tmp_path)
    assert evidence.at_risk == 40
    assert evidence.interval_events == 40
    assert evidence.support_status == "passed_support_gate"
    assert evidence.comparable_increment == 0
    assert evidence.model_ready_increment == 0
    assert evidence.car_identified is False
    assert evidence.common_schedule_sensitivity_executed is False


def test_dry_run_writes_nothing_and_builds_forward_time_erratum(tmp_path: Path) -> None:
    _fixture(tmp_path)
    before = {
        relative: (tmp_path / relative).read_bytes()
        for relative in (
            PROTOCOL_POINTER,
            RESEARCH_POINTER,
            EXECUTION_POINTER,
            ENDPOINT_POINTER,
            SOURCE_POINTER,
            TRANSACTION_POINTER,
            CURRENT_STATUS,
        )
    }
    plan = build_michigan_state_transition_plan(tmp_path, status_time=STATUS_TIME)
    assert plan.summary["mode"] == "dry_run_no_files_written"
    assert plan.summary["pointer_switch_executed"] is False
    assert plan.summary["current_counts_after_apply"] == {
        "support_qualified_development_families": 4,
        "historical_interval_analysis_eligible_comparable_development_families": 3,
        "corrected_endpoint_model_ready_development_families": 0,
        "interval_internal_holdout_families": 0,
    }
    assert all((tmp_path / path).read_bytes() == content for path, content in before.items())
    assert all(not (tmp_path / path).exists() for path in plan.immutable_outputs)
    erratum = _json_output(plan, TIME_METADATA_ERRATUM_JSON)
    assert erratum["classification"] == "forward_time_metadata_erratum_not_rewrite"
    assert erratum["affected_files_preserved_without_modification"] is True
    assert erratum["source_lock_receipt"]["content_time_basis_as_written"] == (
        "2026-08-25T02:42:00+08:00"
    )
    assert erratum["source_lock_receipt"][
        "planned_label_ahead_of_observed_write_seconds"
    ] > 0
    assert erratum["scientific_counts_or_support_decision_changed_by_erratum"] is False


def test_dry_run_current_views_are_semantically_consistent(tmp_path: Path) -> None:
    _fixture(tmp_path)
    plan = build_michigan_state_transition_plan(tmp_path, status_time=STATUS_TIME)
    protocol = json.loads(plan.current_outputs_before_commit[PROTOCOL_POINTER])
    execution_pointer = json.loads(
        plan.current_outputs_before_commit[EXECUTION_POINTER]
    )
    research_pointer = json.loads(plan.current_outputs_before_commit[RESEARCH_POINTER])
    endpoint_pointer = json.loads(plan.current_outputs_before_commit[ENDPOINT_POINTER])
    source_pointer = json.loads(plan.current_outputs_before_commit[SOURCE_POINTER])
    execution = _json_output(
        plan, transition.OUTPUTS / execution_pointer["current_status_json"]
    )
    research = _json_output(
        plan, transition.OUTPUTS / research_pointer["current_state_json"]
    )
    endpoint = _json_output(
        plan, transition.OUTPUTS / endpoint_pointer["current_status_json"]
    )
    source = _json_output(
        plan, transition.OUTPUTS / source_pointer["current_status_json"]
    )
    validate_cross_state(
        protocol=protocol,
        execution=execution,
        research=research,
        endpoint=endpoint,
        source=source,
        current_status_text=plan.current_outputs_before_commit[
            CURRENT_STATUS
        ].decode("utf-8"),
    )


def test_apply_requires_reviewed_digest_and_commits_last(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _fixture(tmp_path)
    plan = build_michigan_state_transition_plan(tmp_path, status_time=STATUS_TIME)
    with pytest.raises(MichiganStateTransitionError, match="reviewed digest"):
        apply_michigan_state_transition_plan(
            tmp_path, plan, reviewed_digest="0" * 64
        )
    writes: list[Path] = []
    real_atomic = transition._atomic_write

    def recording(path: Path, content: bytes) -> None:
        real_atomic(path, content)
        writes.append(path.relative_to(tmp_path))

    monkeypatch.setattr(transition, "_atomic_write", recording)
    result = apply_michigan_state_transition_plan(
        tmp_path, plan, reviewed_digest=plan.reviewed_digest
    )
    assert result["pointer_switch_executed"] is True
    assert writes[-1] == TRANSACTION_POINTER
    assert validate_michigan_state_transition(tmp_path)["validation_status"] == "passed"
    assert not (tmp_path / transition.APPLY_LOCK).exists()


def test_apply_failure_rolls_back_prior_current_state(tmp_path: Path) -> None:
    _fixture(tmp_path)
    plan = build_michigan_state_transition_plan(tmp_path, status_time=STATUS_TIME)
    before = {
        relative: (tmp_path / relative).read_bytes()
        for relative in transition.CURRENT_MUTABLE_PATHS
    }
    with pytest.raises(MichiganStateTransitionError, match="injected failure"):
        apply_michigan_state_transition_plan(
            tmp_path,
            plan,
            reviewed_digest=plan.reviewed_digest,
            _failure_after_current_write=3,
        )
    assert all(
        (tmp_path / relative).read_bytes() == content
        for relative, content in before.items()
    )
    assert not (tmp_path / transition.APPLY_LOCK).exists()


def test_apply_rejects_aggregate_drift_after_review(tmp_path: Path) -> None:
    _fixture(tmp_path)
    plan = build_michigan_state_transition_plan(tmp_path, status_time=STATUS_TIME)
    aggregate = json.loads((tmp_path / MICHIGAN_AGGREGATE).read_text(encoding="utf-8"))
    aggregate["primary_support_gate"]["observed_at_risk"] = 39
    _write_json(tmp_path / MICHIGAN_AGGREGATE, aggregate)
    with pytest.raises(MichiganStateTransitionError, match="authenticated input drift"):
        apply_michigan_state_transition_plan(
            tmp_path, plan, reviewed_digest=plan.reviewed_digest
        )


@pytest.mark.parametrize(
    ("path", "value", "message"),
    [
        (
            ("analysis_eligible_comparable_family_increment",),
            1,
            "aggregate comparable increment",
        ),
        (("model_ready_family_increment",), 1, "aggregate model-ready increment"),
        (("training_authorized",), True, "aggregate training gate"),
        (
            (
                "inspection_process_diagnostics",
                "capacity_row_reason_and_position_audit",
                "common_schedule_sensitivity_executed",
            ),
            True,
            "common-schedule sensitivity",
        ),
    ],
)
def test_evidence_overclaim_fails_closed(
    tmp_path: Path, path: tuple[str, ...], value: object, message: str
) -> None:
    _fixture(tmp_path)
    aggregate_path = tmp_path / MICHIGAN_AGGREGATE
    aggregate = json.loads(aggregate_path.read_text(encoding="utf-8"))
    target = aggregate
    for key in path[:-1]:
        target = target[key]
    target[path[-1]] = value
    _write_json(aggregate_path, aggregate)
    payload_path = tmp_path / MICHIGAN_PAYLOAD_MANIFEST
    payload = json.loads(payload_path.read_text(encoding="utf-8"))
    payload["payload_entries"][0]["sha256"] = _sha256(aggregate_path)
    payload["payload_entries"][0]["size_bytes"] = aggregate_path.stat().st_size
    _write_json(payload_path, payload)
    complete_path = tmp_path / MICHIGAN_COMPLETE
    complete = json.loads(complete_path.read_text(encoding="utf-8"))
    complete["payload_manifest_sha256"] = _sha256(payload_path)
    _write_json(complete_path, complete)
    with pytest.raises(MichiganStateTransitionError, match=message):
        verify_michigan_terminal(tmp_path)


def test_future_time_label_is_not_silently_normalized(tmp_path: Path) -> None:
    _fixture(tmp_path)
    receipt = tmp_path / MICHIGAN_SOURCE_LOCK_RECEIPT
    payload = json.loads(receipt.read_text(encoding="utf-8"))
    payload["content_time_basis"] = "2026-08-25T02:41:00+08:00"
    _write_json(receipt, payload)
    with pytest.raises(MichiganStateTransitionError, match="planned time label"):
        build_michigan_state_transition_plan(tmp_path, status_time=STATUS_TIME)
