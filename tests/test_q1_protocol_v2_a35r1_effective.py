from __future__ import annotations

import base64
import copy
import hashlib
import json
from pathlib import Path

import pytest

import lifetwin.experiments.a35r1_effective_builder as builder
import lifetwin.experiments.q1_protocol_v2_a35r1 as protocol
from lifetwin.experiments.a35r1_effective_builder import (
    A35R1ActivationError,
    EngineeringCheckResult,
    FreezePlan,
    apply_freeze_plan,
    build_freeze_plan,
)
from lifetwin.experiments.q1_protocol_v2_a35r1 import (
    A35R1_EFFECTIVE_MANIFEST,
    A35R1_FINAL_JSON,
    A35R1_IMPLEMENTATION_LOCK,
    A35R1_RECEIPT,
    ProtocolA35R1ValidationError,
    validate_a35r1_final_payload,
    validate_protocol_a35r1_final,
)


ROOT = Path(__file__).resolve().parents[1]
CURRENT_PROTOCOL_POINTER = (
    ROOT
    / "research/early_cycle_shift/q1_protocol_v2/PROTOCOL_CURRENT_POINTER.json"
)


def _a35r1_is_already_activated() -> bool:
    if not CURRENT_PROTOCOL_POINTER.is_file():
        return False
    current = json.loads(CURRENT_PROTOCOL_POINTER.read_text(encoding="utf-8"))
    return current.get("effective_protocol_id") == "LIFETWIN_Q1_V2_1_A35R1_20260825"


PREACTIVATION_ROOT_STATE_ONLY = pytest.mark.skipif(
    _a35r1_is_already_activated(),
    reason=(
        "historical preactivation root-state assertion; A35R1 is already committed, "
        "so postactivation hashes are checked instead"
    ),
)
SYNTHETIC_CHECKS = EngineeringCheckResult(
    pytest_exit_code=0,
    pytest_passed_count=267,
    ruff_exit_code=0,
    tested_file_sha256=builder.engineering_input_snapshot(ROOT),
)


def _payload() -> dict[str, object]:
    return json.loads((ROOT / A35R1_FINAL_JSON).read_text(encoding="utf-8"))


def _set_path(payload: dict[str, object], path: tuple[str, ...], value: object) -> None:
    cursor: object = payload
    for part in path[:-1]:
        cursor = cursor[part]  # type: ignore[index]
    cursor[path[-1]] = value  # type: ignore[index]


@PREACTIVATION_ROOT_STATE_ONLY
def test_final_a35r1_validates_without_data_or_writes() -> None:
    before = {
        path: (ROOT / path).read_bytes() if (ROOT / path).exists() else None
        for path in (A35R1_RECEIPT, A35R1_EFFECTIVE_MANIFEST, A35R1_IMPLEMENTATION_LOCK)
    }
    result = validate_protocol_a35r1_final(ROOT)
    after = {
        path: (ROOT / path).read_bytes() if (ROOT / path).exists() else None
        for path in before
    }
    assert result["validation_status"] == (
        "final_freeze_validated_pending_reviewed_receipt"
    )
    assert result["training_authorized"] is False
    assert result["holdout_access_or_scoring_authorized"] is False
    assert result["data_read_by_validator"] is False
    assert before == after


def test_final_protocol_json_and_markdown_are_exactly_byte_locked() -> None:
    assert protocol.sha256_file(ROOT / protocol.A35R1_FINAL_JSON) == (
        protocol.EXPECTED_FINAL_JSON_RAW_SHA256
    )
    assert protocol.sha256_file(ROOT / protocol.A35R1_FINAL_MD) == (
        protocol.EXPECTED_FINAL_MD_RAW_SHA256
    )


def test_final_protocol_rejects_duplicate_json_keys() -> None:
    duplicate = '{"status":"pending","status":"effective"}'
    with pytest.raises(ProtocolA35R1ValidationError, match="duplicate key"):
        protocol._loads_json_without_duplicate_keys(duplicate)


def test_final_protocol_rejects_markdown_decision_rewrite(tmp_path: Path) -> None:
    final_json = tmp_path / protocol.A35R1_FINAL_JSON
    final_md = tmp_path / protocol.A35R1_FINAL_MD
    final_json.parent.mkdir(parents=True, exist_ok=True)
    final_json.write_bytes((ROOT / protocol.A35R1_FINAL_JSON).read_bytes())
    markdown = (ROOT / protocol.A35R1_FINAL_MD).read_text(encoding="utf-8")
    final_md.write_text(
        markdown.replace(
            "模型训练、预测承诺、留出数值访问和评分仍为 No-Go",
            "模型训练、预测承诺、留出数值访问和评分已授权",
        ),
        encoding="utf-8",
    )
    with pytest.raises(ProtocolA35R1ValidationError, match="Markdown raw hash"):
        protocol._load_exact_final_protocol_sources(tmp_path)


@pytest.mark.parametrize(
    ("path", "value"),
    [
        (("status",), "effective_without_receipt"),
        (("classification",), "post_result_success"),
        (
            ("parent_and_A34_terminal_boundary", "A34_terminal_marker_path"),
            "wrong/FAILED.json",
        ),
        (
            ("parent_and_A34_terminal_boundary", "A34_terminal_marker_sha256"),
            "0" * 64,
        ),
        (
            (
                "candidate_ancestry_and_supersession",
                "A35_original_candidate_may_receive_a_receipt_or_be_made_effective",
            ),
            True,
        ),
        (
            ("parent_and_A34_terminal_boundary", "A34_scientific_gate_status"),
            "passed",
        ),
        (
            ("statistical_estimand_contract", "interval_event_probability"),
            "S(L)-S(R)",
        ),
        (
            ("statistical_estimand_contract", "sparse_two_sided_entry_mode"),
            "p100_unconditional_entry",
        ),
        (
            ("statistical_estimand_contract", "ordering"),
            "0<=L<E<R",
        ),
        (
            (
                "statistical_estimand_contract",
                "post_p100_entry_or_inspection_information_may_be_used_as_prediction_feature",
            ),
            True,
        ),
        (
            ("fixed_development_execution_contract", "source_family_order"),
            list(reversed(builder.EXPECTED_SOURCE_ORDER)),
        ),
        (
            (
                "fixed_development_execution_contract",
                "run_ids",
                "MICHIGAN_BATTERY_LAB_NMC",
            ),
            "MICHIGAN_P100_LEFT_TRUNCATION_RECERTIFICATION_V2_1_A35_A1",
        ),
        (
            (
                "fixed_development_execution_contract",
                "ITT_physical_cell_counts",
                "MATR_A123_FASTCHARGE",
            ),
            134,
        ),
        (
            (
                "fixed_development_execution_contract",
                "Tongji_RWTH_Stanford_A34_or_A34_partial_rows_in_scope",
            ),
            True,
        ),
        (
            (
                "current_counts_and_authorization",
                "corrected_endpoint_model_ready_development_families",
            ),
            3,
        ),
        (("current_counts_and_authorization", "training_authorized"), True),
        (
            ("inspection_process_contract", "primary_assumption"),
            "inspection_process_is_always_ignorable",
        ),
        (
            ("inspection_process_contract", "frozen_sensitivities"),
            ["common_sparse_schedule"],
        ),
        (
            ("endpoint_and_flow_contract", "terminal_conservation"),
            "best_effort",
        ),
        (
            ("bound_method_engineering_receipt", "current_pointer_path"),
            "wrong/current.json",
        ),
        (
            (
                "activation_and_transaction_contract",
                "apply_requires_exact_reviewed_digest_from_main_agent",
            ),
            False,
        ),
    ],
)
def test_final_a35r1_mutations_fail_closed(
    path: tuple[str, ...], value: object
) -> None:
    payload = copy.deepcopy(_payload())
    _set_path(payload, path, value)
    with pytest.raises(ProtocolA35R1ValidationError):
        validate_a35r1_final_payload(payload)


def test_final_a35r1_rejects_nested_extra_permission_key() -> None:
    payload = copy.deepcopy(_payload())
    payload["activation_and_transaction_contract"]["developer_may_open_Tongji"] = True
    with pytest.raises(ProtocolA35R1ValidationError):
        validate_a35r1_final_payload(payload)


def test_pre_effective_invalidated_freeze_is_preserved() -> None:
    ancestry = _payload()["candidate_ancestry_and_supersession"]
    invalidated = ancestry["pre_effective_freeze_invalidated"]
    assert invalidated["status"] == "invalidated_before_receipt_and_before_effective"
    assert invalidated["prior_claimed_freeze_time"] == "2026-08-25T01:26:30+08:00"
    assert invalidated["superseded_by_review_revision_at"] == (
        "2026-08-25T01:29:30+08:00"
    )
    assert invalidated["prior_receipt_effective_manifest_or_pointer_created"] is False
    assert invalidated["prior_freeze_may_be_cited_as_effective_or_current"] is False
    revision = ancestry["pre_effective_review_revision"]
    assert revision["status"] == "revised_before_receipt_and_before_effective"
    assert revision["prior_claimed_freeze_time"] == "2026-08-25T01:29:30+08:00"
    assert revision["current_stable_freeze_time"] == "2026-08-25T01:51:00+08:00"
    assert revision["prior_receipt_effective_manifest_or_pointer_created"] is False
    assert revision["prior_revision_may_be_cited_as_effective_or_current"] is False


def test_postactivation_artifacts_match_the_reviewed_commit() -> None:
    if not _a35r1_is_already_activated():
        pytest.skip("A35R1 has not yet been activated")
    expected = {
        A35R1_EFFECTIVE_MANIFEST: (
            "2bf7e456d46f423d05ac2ce2e888f3a3b46f5968ed5f1d8a709eeb1ea75ccce1"
        ),
        A35R1_IMPLEMENTATION_LOCK: (
            "3e0f9e6933bdb11e79e3ff500401c260c9ba04abf723cd3195cf1e01f5d80f0b"
        ),
        builder.TRANSACTION_POINTER: (
            "91323a6b5c7aad58172a730010fb01b40b217a7b10c696f656eee67b0301e3ad"
        ),
    }
    for relative, digest in expected.items():
        assert hashlib.sha256((ROOT / relative).read_bytes()).hexdigest() == digest
    commit = json.loads((ROOT / builder.TRANSACTION_POINTER).read_text(encoding="utf-8"))
    assert commit["commit_status"] == "committed"
    assert commit["effective_protocol_chain_sha256"] == (
        "e630317c20d3acb90dfb936791a4f652be7eb8eef25998f2fe6121c185251180"
    )
    assert not (ROOT / builder.ACTIVATION_LOCK).exists()


@PREACTIVATION_ROOT_STATE_ONLY
def test_dry_run_plan_is_byte_deterministic_and_does_not_write() -> None:
    candidate_paths = (
        A35R1_RECEIPT,
        A35R1_EFFECTIVE_MANIFEST,
        A35R1_IMPLEMENTATION_LOCK,
        builder.TRANSACTION_MANIFEST,
    )
    before = {
        path: (ROOT / path).read_bytes() if (ROOT / path).exists() else None
        for path in candidate_paths
    }
    first = build_freeze_plan(ROOT, SYNTHETIC_CHECKS)
    second = build_freeze_plan(ROOT, SYNTHETIC_CHECKS)
    after = {
        path: (ROOT / path).read_bytes() if (ROOT / path).exists() else None
        for path in candidate_paths
    }
    assert first.reviewed_digest == second.reviewed_digest
    assert first.all_outputs == second.all_outputs
    assert before == after
    assert first.summary["mode"] == "dry_run_no_files_written"
    assert first.summary["source_or_holdout_data_read"] is False
    assert first.summary["training_authorized_after_apply"] is False
    assert builder.SOURCE_POINTER not in first.current_outputs_before_commit
    assert first.commit_pointer_output[0] == builder.TRANSACTION_POINTER


@PREACTIVATION_ROOT_STATE_ONLY
def test_plan_binds_protocol_method_tooling_and_tested_snapshot() -> None:
    plan = build_freeze_plan(ROOT, SYNTHETIC_CHECKS)
    expected_paths = {
        protocol.A35R1_FINAL_JSON,
        protocol.A35R1_FINAL_MD,
        Path("src/lifetwin/data/multi_source_left_truncation.py"),
        builder.BUILDER_SOURCE,
        builder.VALIDATOR_SOURCE,
        builder.CLI_SOURCE,
        builder.BUILDER_TEST,
        protocol.METHOD_RECEIPT,
        protocol.METHOD_RECEIPT_TRUST_ANCHOR,
    }
    assert expected_paths <= set(plan.authenticated_input_sha256)
    lock = json.loads(plan.immutable_outputs[A35R1_IMPLEMENTATION_LOCK])
    assert (
        lock["engineering_inputs_unchanged_from_pretest_snapshot_through_lock_build"]
        is True
    )
    assert lock["engineering_check_input_sha256"] == dict(
        SYNTHETIC_CHECKS.tested_file_sha256
    )


def test_engineering_snapshot_drift_blocks_plan_construction() -> None:
    snapshot = list(SYNTHETIC_CHECKS.tested_file_sha256)
    snapshot[0] = (snapshot[0][0], "0" * 64)
    drifted = EngineeringCheckResult(
        pytest_exit_code=0,
        pytest_passed_count=SYNTHETIC_CHECKS.pytest_passed_count,
        ruff_exit_code=0,
        tested_file_sha256=tuple(snapshot),
    )
    with pytest.raises(A35R1ActivationError, match="drifted after"):
        build_freeze_plan(ROOT, drifted)


@PREACTIVATION_ROOT_STATE_ONLY
def test_effective_manifest_interface_is_fail_closed_for_source_runner() -> None:
    plan = build_freeze_plan(ROOT, SYNTHETIC_CHECKS)
    manifest = json.loads(plan.immutable_outputs[A35R1_EFFECTIVE_MANIFEST])
    assert manifest["status"] == "effective"
    assert manifest["source_endpoint_recertification_execution_authorized"] is True
    assert (
        manifest["source_specific_implementation_lock_required_before_execution"]
        is True
    )
    assert manifest["training_authorized"] is False
    assert manifest["holdout_scoring_authorized"] is False
    assert manifest["fixed_source_order"] == builder.EXPECTED_SOURCE_ORDER
    assert manifest["activation_lock_path"] == builder.ACTIVATION_LOCK.as_posix()
    assert (
        manifest[
            "activation_lock_must_be_absent_for_effective_evidence_or_source_execution"
        ]
        is True
    )


@PREACTIVATION_ROOT_STATE_ONLY
def test_reviewed_digest_mismatch_fails_before_any_write() -> None:
    plan = build_freeze_plan(ROOT, SYNTHETIC_CHECKS)
    with pytest.raises(A35R1ActivationError, match="reviewed digest"):
        apply_freeze_plan(ROOT, plan, reviewed_digest="0" * 64)


def _synthetic_apply_fixture(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> tuple[FreezePlan, dict[Path, bytes]]:
    source_relative = builder.SOURCE_POINTER
    source_bytes = b'{"source":"unchanged"}\n'
    immutable_path = Path("immutable/receipt.json")
    current_paths = [
        Path("current/protocol.json"),
        Path("current/research.json"),
        Path("current/endpoint.json"),
    ]
    commit_path = builder.TRANSACTION_POINTER
    authenticated_input = Path("inputs/frozen-method.py")
    authenticated_input_bytes = b"frozen method input\n"
    originals = {
        source_relative: source_bytes,
        commit_path: b"old-commit\n",
        **{path: f"old-{index}\n".encode() for index, path in enumerate(current_paths)},
    }
    for relative, content in originals.items():
        path = tmp_path / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(content)
    input_path = tmp_path / authenticated_input
    input_path.parent.mkdir(parents=True, exist_ok=True)
    input_path.write_bytes(authenticated_input_bytes)
    monkeypatch.setattr(
        builder,
        "CURRENT_POINTER_PRECONDITIONS",
        {
            relative.as_posix(): hashlib.sha256(content).hexdigest()
            for relative, content in originals.items()
        },
    )
    journal = {
        "schema_version": "lifetwin.a35r1.preimage_journal.v1",
        "preimage_entries": {
            relative.as_posix(): {
                "size_bytes": len(content),
                "sha256": hashlib.sha256(content).hexdigest(),
                "content_base64": base64.b64encode(content).decode("ascii"),
            }
            for relative, content in originals.items()
        },
    }
    journal_bytes = (json.dumps(journal, indent=2, sort_keys=True) + "\n").encode()
    provisional = FreezePlan(
        reviewed_digest="pending",
        effective_protocol_chain_sha256="b" * 64,
        authenticated_input_sha256={
            authenticated_input: hashlib.sha256(authenticated_input_bytes).hexdigest()
        },
        immutable_outputs={
            builder.PREIMAGE_JOURNAL: journal_bytes,
            immutable_path: b"receipt\n",
            Path("immutable/manifest.json"): b"manifest\n",
            Path("immutable/implementation-lock.json"): b"implementation lock\n",
        },
        current_outputs_before_commit={
            path: f"new-{index}\n".encode() for index, path in enumerate(current_paths)
        },
        commit_pointer_output=(commit_path, b"commit\n"),
        summary={},
    )
    digest, output_sha, input_sha = builder.recompute_plan_digest(provisional)
    plan = FreezePlan(
        reviewed_digest=digest,
        effective_protocol_chain_sha256=provisional.effective_protocol_chain_sha256,
        authenticated_input_sha256=provisional.authenticated_input_sha256,
        immutable_outputs=provisional.immutable_outputs,
        current_outputs_before_commit=provisional.current_outputs_before_commit,
        commit_pointer_output=provisional.commit_pointer_output,
        summary={
            "synthetic": True,
            "reviewed_digest": digest,
            "output_sha256": output_sha,
            "authenticated_input_sha256": input_sha,
        },
    )
    return plan, originals


def test_apply_writes_commit_pointer_last_in_synthetic_workspace(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    plan, originals = _synthetic_apply_fixture(tmp_path, monkeypatch)
    result = apply_freeze_plan(
        tmp_path,
        plan,
        reviewed_digest=plan.reviewed_digest,
    )
    assert result["applied"] is True
    assert (tmp_path / Path("immutable/receipt.json")).read_bytes() == b"receipt\n"
    for path, content in plan.current_outputs_before_commit.items():
        assert (tmp_path / path).read_bytes() == content
    commit_path = plan.commit_pointer_output[0]
    assert (tmp_path / commit_path).read_bytes() == b"commit\n"
    assert (tmp_path / builder.SOURCE_POINTER).read_bytes() == originals[
        builder.SOURCE_POINTER
    ]
    assert (tmp_path / commit_path).stat().st_mtime_ns >= max(
        (tmp_path / path).stat().st_mtime_ns
        for path in plan.current_outputs_before_commit
    )


@pytest.mark.parametrize("failure_after", [1, 2, 3])
def test_failure_at_each_current_write_rolls_back_old_state(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    failure_after: int,
) -> None:
    plan, originals = _synthetic_apply_fixture(tmp_path, monkeypatch)
    with pytest.raises(A35R1ActivationError, match="injected failure"):
        apply_freeze_plan(
            tmp_path,
            plan,
            reviewed_digest=plan.reviewed_digest,
            _failure_injection_after_current_write=failure_after,
        )
    for relative, content in originals.items():
        assert (tmp_path / relative).read_bytes() == content
    assert not (tmp_path / Path("immutable/receipt.json")).exists()
    assert not (tmp_path / builder.ACTIVATION_LOCK).exists()
    assert (tmp_path / builder.PREIMAGE_JOURNAL).exists()


def test_existing_activation_lock_blocks_concurrent_apply(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    plan, originals = _synthetic_apply_fixture(tmp_path, monkeypatch)
    lock_path = tmp_path / builder.ACTIVATION_LOCK
    lock_path.parent.mkdir(parents=True, exist_ok=True)
    lock_path.write_text("other transaction\n", encoding="utf-8")
    with pytest.raises(A35R1ActivationError, match="lock already exists"):
        apply_freeze_plan(
            tmp_path,
            plan,
            reviewed_digest=plan.reviewed_digest,
        )
    for relative, content in originals.items():
        assert (tmp_path / relative).read_bytes() == content


def test_plan_byte_mutation_after_review_is_rejected_before_write(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    plan, originals = _synthetic_apply_fixture(tmp_path, monkeypatch)
    plan.immutable_outputs[Path("immutable/receipt.json")] = b"mutated after review\n"  # type: ignore[index]
    with pytest.raises(A35R1ActivationError, match="actual plan bytes"):
        apply_freeze_plan(
            tmp_path,
            plan,
            reviewed_digest=plan.reviewed_digest,
        )
    for relative, content in originals.items():
        assert (tmp_path / relative).read_bytes() == content


def test_authenticated_input_plan_mutation_after_review_is_rejected_before_write(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    plan, originals = _synthetic_apply_fixture(tmp_path, monkeypatch)
    input_path = next(iter(plan.authenticated_input_sha256))
    plan.authenticated_input_sha256[input_path] = "0" * 64  # type: ignore[index]
    with pytest.raises(A35R1ActivationError, match="actual plan bytes"):
        apply_freeze_plan(
            tmp_path,
            plan,
            reviewed_digest=plan.reviewed_digest,
        )
    for relative, content in originals.items():
        assert (tmp_path / relative).read_bytes() == content


def test_authenticated_input_drift_after_lock_fails_before_candidate_outputs(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    plan, originals = _synthetic_apply_fixture(tmp_path, monkeypatch)
    target = next(iter(plan.authenticated_input_sha256))

    def rewrite() -> None:
        (tmp_path / target).write_bytes(b"drift after activation lock\n")

    with pytest.raises(A35R1ActivationError, match="prewrite authenticated input"):
        apply_freeze_plan(
            tmp_path,
            plan,
            reviewed_digest=plan.reviewed_digest,
            _test_after_lock_before_input_check_hook=rewrite,
        )
    for relative, content in originals.items():
        assert (tmp_path / relative).read_bytes() == content
    assert not (tmp_path / builder.PREIMAGE_JOURNAL).exists()
    assert not (tmp_path / Path("immutable/receipt.json")).exists()
    assert not (tmp_path / builder.ACTIVATION_LOCK).exists()


def test_authenticated_input_precommit_drift_aborts_and_rolls_back(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    plan, originals = _synthetic_apply_fixture(tmp_path, monkeypatch)
    target = next(iter(plan.authenticated_input_sha256))

    def rewrite() -> None:
        (tmp_path / target).write_bytes(b"drift before commit\n")

    with pytest.raises(A35R1ActivationError, match="precommit authenticated input"):
        apply_freeze_plan(
            tmp_path,
            plan,
            reviewed_digest=plan.reviewed_digest,
            _test_before_precommit_hook=rewrite,
        )
    for relative, content in originals.items():
        assert (tmp_path / relative).read_bytes() == content
    assert not (tmp_path / builder.ACTIVATION_LOCK).exists()


def test_authenticated_input_postcommit_drift_restores_old_commit_last(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    plan, originals = _synthetic_apply_fixture(tmp_path, monkeypatch)
    target = next(iter(plan.authenticated_input_sha256))

    def rewrite() -> None:
        (tmp_path / target).write_bytes(b"drift after commit\n")

    with pytest.raises(A35R1ActivationError, match="postcommit authenticated input"):
        apply_freeze_plan(
            tmp_path,
            plan,
            reviewed_digest=plan.reviewed_digest,
            _test_after_commit_before_postcommit_hook=rewrite,
        )
    for relative, content in originals.items():
        assert (tmp_path / relative).read_bytes() == content
    assert not (tmp_path / builder.ACTIVATION_LOCK).exists()


def test_source_pointer_postcommit_drift_restores_old_commit_and_source(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    plan, originals = _synthetic_apply_fixture(tmp_path, monkeypatch)

    def rewrite() -> None:
        (tmp_path / builder.SOURCE_POINTER).write_bytes(b"source drift after commit\n")

    with pytest.raises(A35R1ActivationError, match="source gate pointer changed after"):
        apply_freeze_plan(
            tmp_path,
            plan,
            reviewed_digest=plan.reviewed_digest,
            _test_after_commit_before_postcommit_hook=rewrite,
        )
    for relative, content in originals.items():
        assert (tmp_path / relative).read_bytes() == content
    assert not (tmp_path / builder.ACTIVATION_LOCK).exists()


def test_external_precommit_rewrite_aborts_and_restores_old_A34_state(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    plan, originals = _synthetic_apply_fixture(tmp_path, monkeypatch)
    target = next(iter(plan.current_outputs_before_commit))

    def rewrite() -> None:
        (tmp_path / target).write_bytes(b"external TOCTOU rewrite\n")

    with pytest.raises(A35R1ActivationError, match="aggregate current"):
        apply_freeze_plan(
            tmp_path,
            plan,
            reviewed_digest=plan.reviewed_digest,
            _test_before_precommit_hook=rewrite,
        )
    for relative, content in originals.items():
        assert (tmp_path / relative).read_bytes() == content
    assert not (tmp_path / builder.ACTIVATION_LOCK).exists()


@pytest.mark.parametrize(
    "target",
    [
        Path("immutable/receipt.json"),
        Path("immutable/manifest.json"),
        Path("immutable/implementation-lock.json"),
    ],
)
def test_external_precommit_immutable_rewrite_aborts_and_rolls_back(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    target: Path,
) -> None:
    plan, originals = _synthetic_apply_fixture(tmp_path, monkeypatch)

    def rewrite() -> None:
        (tmp_path / target).write_bytes(b"external immutable TOCTOU rewrite\n")

    with pytest.raises(A35R1ActivationError, match="precommit immutable"):
        apply_freeze_plan(
            tmp_path,
            plan,
            reviewed_digest=plan.reviewed_digest,
            _test_before_precommit_hook=rewrite,
        )
    for relative, content in originals.items():
        assert (tmp_path / relative).read_bytes() == content
    for immutable in plan.immutable_outputs:
        if immutable != builder.PREIMAGE_JOURNAL:
            assert not (tmp_path / immutable).exists()
    assert not (tmp_path / builder.ACTIVATION_LOCK).exists()


def test_overlapping_output_paths_are_rejected_before_write(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    plan, originals = _synthetic_apply_fixture(tmp_path, monkeypatch)
    overlap = next(iter(plan.current_outputs_before_commit))
    plan.immutable_outputs[overlap] = b"collision\n"  # type: ignore[index]
    with pytest.raises(A35R1ActivationError, match="paths overlap"):
        apply_freeze_plan(
            tmp_path,
            plan,
            reviewed_digest=plan.reviewed_digest,
        )
    for relative, content in originals.items():
        assert (tmp_path / relative).read_bytes() == content


def test_rollback_restores_old_commit_pointer_last(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    plan, originals = _synthetic_apply_fixture(tmp_path, monkeypatch)
    actual_atomic_write = builder._atomic_write
    writes: list[Path] = []

    def recording_atomic_write(path: Path, content: bytes) -> None:
        actual_atomic_write(path, content)
        writes.append(path.relative_to(tmp_path))

    monkeypatch.setattr(builder, "_atomic_write", recording_atomic_write)
    with pytest.raises(A35R1ActivationError, match="injected failure"):
        apply_freeze_plan(
            tmp_path,
            plan,
            reviewed_digest=plan.reviewed_digest,
            _failure_injection_after_current_write=1,
        )
    restored_original_writes = [path for path in writes if path in originals]
    assert restored_original_writes[-1] == builder.TRANSACTION_POINTER
    for relative, content in originals.items():
        assert (tmp_path / relative).read_bytes() == content


def test_rollback_failure_retains_lock_and_journal_for_manual_recovery(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    plan, _ = _synthetic_apply_fixture(tmp_path, monkeypatch)
    with pytest.raises(A35R1ActivationError, match="rollback failed"):
        apply_freeze_plan(
            tmp_path,
            plan,
            reviewed_digest=plan.reviewed_digest,
            _failure_injection_after_current_write=1,
            _test_rollback_failure_after_write=1,
        )
    assert (tmp_path / builder.ACTIVATION_LOCK).exists()
    assert (tmp_path / builder.PREIMAGE_JOURNAL).exists()
