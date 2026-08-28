from __future__ import annotations

import hashlib
import json
import os
import shutil
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

import pytest

import lifetwin.experiments.stanford_a34_closeout as a34_closeout
from lifetwin.experiments.stanford_a34_closeout import (
    A34_OUTPUT_NAME,
    A34_PROTOCOL_SHA256,
    A34_RUN_ID,
    A34CloseoutError,
    A34TerminalEvidence,
    CURRENT_STATUS,
    OUTPUTS,
    POINTER_NAMES,
    PROTOCOLS,
    apply_a34_closeout_plan,
    build_a34_closeout_plan,
    render_current_status_closeout,
    validate_a34_closeout_commit,
    verify_a34_terminal,
)


REPOSITORY = Path(__file__).resolve().parents[1]
PRIMARY = "primary80_first_crossing_primary_reference"


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _write_json(path: Path, payload: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )


def _write_jsonl(path: Path, count: int) -> None:
    path.write_text("".join("{}\n" for _ in range(count)), encoding="utf-8")


def _complete_fixture(
    root: Path, *, support_pass: bool = True, prefix_rows: int = 40
) -> Path:
    directory = root / OUTPUTS / A34_OUTPUT_NAME
    directory.mkdir(parents=True)
    ledger = directory / "prefix_qualification_ledger_181.jsonl"
    prefix = directory / "prefix_position_100_development_only.jsonl"
    endpoint = directory / "interval_endpoints_development_only.jsonl"
    result_path = directory / (
        "stanford_positional_prefix_suffix_interval_support_audit.json"
    )
    manifest_path = directory / "manifest.json"
    complete_path = directory / "COMPLETE.json"
    _write_jsonl(ledger, 181)
    _write_jsonl(prefix, prefix_rows)
    _write_jsonl(endpoint, 181)
    at_risk = 50 if support_pass else 20
    events = 30 if support_pass else 10
    right = at_risk - events
    result = {
        "run_id": A34_RUN_ID,
        "execution_status": "completed",
        "A30_prefix_reused_or_model_eligible": False,
        "numeric_interval_support_audit": {
            "aggregate": {
                "computation_status": "completed",
                "expected_member_count": 181,
                "completed_member_count": 181,
                "prefix_qualification_ledger_row_count": 181,
                "prefix_feature_eligible_member_count": prefix_rows,
                "endpoint_semantic_QC_pass_member_count": 181,
                "endpoint_semantic_QC_failure_member_count": 0,
                "all_variant_flow_conservation_passed": True,
                "scientific_support_gate_status": (
                    "passed" if support_pass else "failed"
                ),
                "support_qualified_provisional_development_increment": int(
                    support_pass
                ),
                "measurement_comparability_status": "not_evaluated_blocked",
                "analysis_eligible_comparable_development_increment": 0,
                "holdout_family_increment": 0,
                "variant_flows": {
                    PRIMARY: {
                        "terminal_reason_counts": {"at_risk": at_risk},
                        "interval_event": events,
                        "right_censored": right,
                    }
                },
            }
        },
        "prefix_qualification_ledger_path": ledger.name,
        "prefix_release_path": prefix.name,
        "endpoint_release_path": endpoint.name,
        "training_or_model_selection_performed": False,
        "holdout_input_truth_or_score_accessed": False,
        "public_release_authorized": False,
    }
    _write_json(result_path, result)
    manifest = {
        "run_id": A34_RUN_ID,
        "protocol_effective_sha256": A34_PROTOCOL_SHA256,
        "result_sha256": _sha256(result_path),
        "prefix_qualification_ledger_sha256": _sha256(ledger),
        "prefix_release_sha256": _sha256(prefix),
        "endpoint_release_sha256": _sha256(endpoint),
        "prefix_qualification_ledger_row_count": 181,
        "prefix_row_count": prefix_rows,
        "endpoint_row_count": 181,
        "A30_prefix_model_eligible": False,
        "model_or_holdout_access": False,
        "public_release_authorized": False,
        "completion_marker_written_last": True,
    }
    _write_json(manifest_path, manifest)
    _write_json(
        complete_path,
        {
            "run_id": A34_RUN_ID,
            "computation_status": "completed",
            "result_sha256": _sha256(result_path),
            "manifest_sha256": _sha256(manifest_path),
            "completion_marker_written_last": True,
        },
    )
    base = 1_700_000_000_000_000_000
    for path in directory.iterdir():
        os.utime(path, ns=(base, base))
    os.utime(complete_path, ns=(base + 10_000, base + 10_000))
    return directory


def _failed_fixture(root: Path) -> Path:
    directory = root / OUTPUTS / A34_OUTPUT_NAME
    directory.mkdir(parents=True)
    partial = directory / "prefix_qualification_ledger_181.jsonl"
    _write_jsonl(partial, 4)
    failed = directory / "FAILED.json"
    _write_json(
        failed,
        {
            "run_id": A34_RUN_ID,
            "computation_status": "failed",
            "training_or_model_selection_performed": False,
            "holdout_input_truth_or_score_accessed": False,
            "source_count_increment": 0,
        },
    )
    base = 1_700_000_000_000_000_000
    os.utime(partial, ns=(base, base))
    os.utime(failed, ns=(base + 10_000, base + 10_000))
    return directory


def _copy_current_inputs(root: Path) -> None:
    (root / OUTPUTS).mkdir(parents=True, exist_ok=True)
    (root / PROTOCOLS).mkdir(parents=True, exist_ok=True)
    protocol_source = REPOSITORY / PROTOCOLS / "PROTOCOL_CURRENT_POINTER.json"
    protocol = json.loads(protocol_source.read_text(encoding="utf-8"))
    protocol["execution_status"] = "running"
    protocol["in_flight_execution"] = {"run_id": A34_RUN_ID, "status": "running"}
    for key in tuple(protocol):
        if key.startswith("A34_terminal"):
            protocol.pop(key)
    _write_json(root / PROTOCOLS / "PROTOCOL_CURRENT_POINTER.json", protocol)

    historical = {
        POINTER_NAMES["research"]: (
            "current_state_json",
            "current_state_markdown",
            "CURRENT_RESEARCH_STATE_V2_1_A34_RUNNING_A30_COMPLETE_A33_INTERRUPTED_20260824",
        ),
        POINTER_NAMES["execution"]: (
            "current_status_json",
            "current_status_markdown",
            "CURRENT_EXECUTION_STATUS_V2_1_A30_COMPLETE_A33_INTERRUPTED_A34_RUNNING_R1_20260824",
        ),
        POINTER_NAMES["endpoint"]: (
            "current_status_json",
            "current_status_markdown",
            "CURRENT_ENDPOINT_RECERTIFICATION_STATUS_V2_1_A34_RUNNING_20260824",
        ),
        "SOURCE_GATE_CURRENT_POINTER.json": (
            "current_status_json",
            "current_status_markdown",
            "CURRENT_SOURCE_GATE_STATUS_V2_1_A8_R2_20260824",
        ),
    }
    for pointer_name, (json_key, md_key, stem) in historical.items():
        json_name = f"{stem}.json"
        md_name = f"{stem}.md"
        for name in (json_name, md_name):
            shutil.copy2(REPOSITORY / OUTPUTS / name, root / OUTPUTS / name)
        pointer = {
            json_key: json_name,
            md_key: md_name,
            "sha256": {
                json_name: _sha256(root / OUTPUTS / json_name),
                md_name: _sha256(root / OUTPUTS / md_name),
            },
            "supersedes": [],
        }
        _write_json(root / OUTPUTS / pointer_name, pointer)
    status_target = root / CURRENT_STATUS
    status_target.parent.mkdir(parents=True, exist_ok=True)
    status_target.write_text(_running_status_fixture(), encoding="utf-8")


def _running_status_fixture() -> str:
    return """# Synthetic A34 running status fixture

当前有效协议为 **A34**。
eb383af6f0b29304e9ca12912d45e4ade248919584bb141e15ff7db6553326f9

不重试或恢复。A34 因而以新 run ID 冻结为机械执行恢复：占位文本和中间进度均不增加来源、模型或 Q1 证据。

Stanford 当前没有按 A32 位置级前缀—后缀防火墙原子完成的数值语义、端点或支持聚合；占位文本；来源增量仍为 0。

| 当前协议 / 最近执行 | **A34 running** |

q1_v2_latest_completed_execution = a30_complete
q1_v2_latest_terminal_attempt = a33_interrupted
q1_v2_in_flight_execution = a34_a1_running_since_20260824T205746
q1_v2_a34 = running_since_20260824T205746
q1_v2_source_gate_snapshot = current_a8_r2
q1_v2_interval_support_qualified_development_families = 4

A33 以新 run ID 前向修复为模块入口；占位文本；以上均未建立科学支持或测量可比性。

只有 A33 以新 run ID 通过真实归档运行并原子完成；占位文本；中间序号进度不能增加科学证据等级。

- V2.1 已进入 A34 区间端点与来源重认证运行阶段：占位文本；结果前统计设计；达到 4 个测量可比开发来源 + 2 个 process-sealed internal holdout 的冻结门前不启动正式模型选择；
"""


def _synthetic_evidence() -> A34TerminalEvidence:
    return A34TerminalEvidence(
        terminal_kind="complete",
        computation_status="completed",
        scientific_gate_status="passed",
        support_increment=1,
        comparable_increment=0,
        model_ready_increment=0,
        holdout_increment=0,
        terminal_marker_name="COMPLETE.json",
        terminal_marker_sha256="a" * 64,
        terminal_marker_mtime_ns=2,
        terminal_marker_not_earlier_than_payloads=True,
        payload_manifest_sha256="b" * 64,
        payload_files=(),
        result_sha256="c" * 64,
        manifest_sha256="d" * 64,
        prefix_row_count=40,
        endpoint_row_count=181,
        completed_member_count=181,
        endpoint_qc_pass_member_count=181,
        endpoint_qc_failure_member_count=0,
        primary_at_risk=50,
        primary_interval_events=30,
        primary_right_censored=20,
    )


def test_complete_terminal_authenticates_and_separates_evidence(tmp_path: Path) -> None:
    _complete_fixture(tmp_path, support_pass=True)
    evidence = verify_a34_terminal(tmp_path)
    assert evidence.terminal_kind == "complete"
    assert evidence.scientific_gate_status == "passed"
    assert evidence.support_increment == 1
    assert evidence.comparable_increment == 0
    assert evidence.model_ready_increment == 0
    assert evidence.holdout_increment == 0
    assert evidence.primary_at_risk == 50
    assert evidence.primary_interval_events == 30
    assert evidence.primary_right_censored == 20


def test_failed_terminal_is_not_a_scientific_failure(tmp_path: Path) -> None:
    _failed_fixture(tmp_path)
    evidence = verify_a34_terminal(tmp_path)
    assert evidence.terminal_kind == "failed"
    assert evidence.computation_status == "failed"
    assert evidence.scientific_gate_status == "not_evaluated"
    assert evidence.support_increment == 0
    assert evidence.result_sha256 is None


def test_inprogress_sibling_is_never_used_as_terminal_input(tmp_path: Path) -> None:
    (tmp_path / OUTPUTS / f"{A34_OUTPUT_NAME}.inprogress-123").mkdir(parents=True)
    with pytest.raises(A34CloseoutError, match="formal output directory is absent"):
        verify_a34_terminal(tmp_path)


def test_tampered_payload_fails_hash_chain(tmp_path: Path) -> None:
    directory = _complete_fixture(tmp_path)
    (directory / "prefix_position_100_development_only.jsonl").write_text(
        "{}\n", encoding="utf-8"
    )
    with pytest.raises(A34CloseoutError, match="prefix_release_sha256"):
        verify_a34_terminal(tmp_path)


def test_terminal_marker_must_not_precede_payload(tmp_path: Path) -> None:
    directory = _complete_fixture(tmp_path)
    complete = directory / "COMPLETE.json"
    result = directory / "stanford_positional_prefix_suffix_interval_support_audit.json"
    marker_time = complete.stat().st_mtime_ns
    os.utime(result, ns=(marker_time + 10_000, marker_time + 10_000))
    with pytest.raises(A34CloseoutError, match="terminal marker is older"):
        verify_a34_terminal(tmp_path)


def test_current_status_renderer_removes_active_running_claims() -> None:
    current = _running_status_fixture()
    rendered = render_current_status_closeout(
        current,
        _synthetic_evidence(),
        source_gate_name="CURRENT_SOURCE_GATE_STATUS_V2_1_A34_COMPLETE_20260824.json",
        source_gate_sha256="e" * 64,
        current_support_count=5,
    )
    assert "q1_v2_in_flight_execution = none_a34_atomic_terminal_verified" in rendered
    assert "q1_v2_a34_provisional_support_increment = 1" in rendered
    assert "running_since_20260824T205746" not in rendered
    assert "A34 位置级前缀—后缀防火墙已形成正式终态" in rendered
    assert "测量可比性仍未评价" in rendered
    assert "q1_v2_interval_support_qualified_development_families = 5" in rendered


def test_build_plan_is_dry_run_and_apply_requires_reviewed_digest(
    tmp_path: Path,
) -> None:
    _copy_current_inputs(tmp_path)
    _complete_fixture(tmp_path, support_pass=False, prefix_rows=25)
    pointer_paths = [tmp_path / OUTPUTS / name for name in POINTER_NAMES.values()]
    pointer_paths.extend(
        [
            tmp_path / OUTPUTS / "SOURCE_GATE_CURRENT_POINTER.json",
            tmp_path / PROTOCOLS / "PROTOCOL_CURRENT_POINTER.json",
        ]
    )
    pointer_paths.append(tmp_path / CURRENT_STATUS)
    before = {path: path.read_bytes() for path in pointer_paths}
    plan = build_a34_closeout_plan(
        tmp_path,
        status_time=datetime(2026, 8, 24, 23, 0, tzinfo=ZoneInfo("Asia/Shanghai")),
    )
    assert plan.summary()["mode"] == "dry_run_no_files_written"
    assert plan.summary()["protocol_pointer_will_be_modified"] is True
    assert plan.summary()["source_gate_pointer_will_be_modified"] is True
    assert all(path.read_bytes() == before[path] for path in pointer_paths)
    assert all(not (tmp_path / path).exists() for path, _ in plan.immutable_files)
    source_payload = next(
        payload
        for path, payload in plan.immutable_files
        if path.name.startswith("CURRENT_SOURCE_GATE_STATUS") and path.suffix == ".json"
    )
    source = json.loads(source_payload)
    assert source["counts"]["interval_support_qualified_development_families"] == 4
    assert source["counts"]["corrected_endpoint_model_ready_development_families"] == 0
    with pytest.raises(A34CloseoutError, match="reviewed closeout plan"):
        apply_a34_closeout_plan(tmp_path, plan, expected_plan_sha256="0" * 64)
    assert all(path.read_bytes() == before[path] for path in pointer_paths)


def test_apply_writes_coordinated_states_and_commit_pointer_last(
    tmp_path: Path,
) -> None:
    _copy_current_inputs(tmp_path)
    _complete_fixture(tmp_path, support_pass=True)
    protocol_before = (
        tmp_path / PROTOCOLS / "PROTOCOL_CURRENT_POINTER.json"
    ).read_bytes()
    source_before = (
        tmp_path / OUTPUTS / "SOURCE_GATE_CURRENT_POINTER.json"
    ).read_bytes()
    plan = build_a34_closeout_plan(
        tmp_path,
        status_time=datetime(2026, 8, 24, 23, 1, tzinfo=ZoneInfo("Asia/Shanghai")),
    )
    result = apply_a34_closeout_plan(
        tmp_path, plan, expected_plan_sha256=plan.plan_sha256
    )
    assert result["application_status"] == "completed"
    assert len(result["pointers_updated"]) == 5
    assert all((tmp_path / path).is_file() for path, _ in plan.immutable_files)
    assert (tmp_path / PROTOCOLS / "PROTOCOL_CURRENT_POINTER.json").read_bytes() != (
        protocol_before
    )
    assert (tmp_path / OUTPUTS / "SOURCE_GATE_CURRENT_POINTER.json").read_bytes() != (
        source_before
    )
    current = (tmp_path / CURRENT_STATUS).read_text(encoding="utf-8")
    assert "q1_v2_in_flight_execution = none_a34_atomic_terminal_verified" in current
    transaction = validate_a34_closeout_commit(tmp_path)
    assert transaction["validation_status"] == "passed"
    assert transaction["current_file_count"] == 6
    assert transaction["current_support_count"] == 5
    assert not (tmp_path / OUTPUTS / "A34_TERMINAL_CLOSEOUT_APPLY.lock").exists()


def test_apply_refuses_input_drift_after_dry_run(tmp_path: Path) -> None:
    _copy_current_inputs(tmp_path)
    _complete_fixture(tmp_path)
    plan = build_a34_closeout_plan(tmp_path)
    status = tmp_path / CURRENT_STATUS
    status.write_text(
        status.read_text(encoding="utf-8") + "\nchanged\n", encoding="utf-8"
    )
    with pytest.raises(A34CloseoutError, match="closeout input"):
        apply_a34_closeout_plan(tmp_path, plan, expected_plan_sha256=plan.plan_sha256)
    assert all(not (tmp_path / path).exists() for path, _ in plan.immutable_files)


def test_commit_validator_rejects_post_commit_pointer_tampering(tmp_path: Path) -> None:
    _copy_current_inputs(tmp_path)
    _complete_fixture(tmp_path)
    plan = build_a34_closeout_plan(tmp_path)
    apply_a34_closeout_plan(tmp_path, plan, expected_plan_sha256=plan.plan_sha256)
    pointer = tmp_path / OUTPUTS / POINTER_NAMES["endpoint"]
    pointer.write_bytes(pointer.read_bytes() + b" ")
    with pytest.raises(A34CloseoutError, match="committed current file"):
        validate_a34_closeout_commit(tmp_path)


def test_apply_rolls_back_current_files_if_pointer_replace_fails(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _copy_current_inputs(tmp_path)
    _complete_fixture(tmp_path)
    plan = build_a34_closeout_plan(tmp_path)
    mutable = [tmp_path / path for path, _ in plan.pointer_files] + [
        tmp_path / CURRENT_STATUS
    ]
    before = {path: path.read_bytes() for path in mutable}
    real_replace = a34_closeout._atomic_replace
    calls = 0

    def fail_once(path: Path, payload: bytes) -> None:
        nonlocal calls
        calls += 1
        if calls == 3:
            raise OSError("synthetic coordinated-pointer failure")
        real_replace(path, payload)

    monkeypatch.setattr(a34_closeout, "_atomic_replace", fail_once)
    with pytest.raises(OSError, match="coordinated-pointer failure"):
        apply_a34_closeout_plan(tmp_path, plan, expected_plan_sha256=plan.plan_sha256)
    assert all(path.read_bytes() == before[path] for path in mutable)
    assert not (tmp_path / OUTPUTS / a34_closeout.TRANSACTION_POINTER_NAME).exists()
    assert not (tmp_path / OUTPUTS / "A34_TERMINAL_CLOSEOUT_APPLY.lock").exists()
