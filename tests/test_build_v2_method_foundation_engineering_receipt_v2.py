from __future__ import annotations

import hashlib
import importlib.util
import json
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

import pytest

from lifetwin.experiments.engineering_receipt import (
    NO_CURRENT_POINTER_INTERPRETATION,
    NO_CURRENT_STATUS,
    POINTER_SCHEMA,
    SUPERSESSION_INTERPRETATION,
    SUPERSESSION_SCHEMA,
    EngineeringReceiptValidationError,
    sha256_regular_file,
)


SCRIPT_PATH = (
    Path(__file__).resolve().parents[1]
    / "scripts/build_v2_method_foundation_engineering_receipt_v2.py"
)
SPEC = importlib.util.spec_from_file_location(
    "lifetwin_receipt_builder_v2", SCRIPT_PATH
)
assert SPEC is not None and SPEC.loader is not None
builder = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = builder
SPEC.loader.exec_module(builder)


def test_production_commands_honor_explicit_pytest_basetemp(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    basetemp = "D:/LFPData/_lifetwin_pytest/receipt-fixture"
    monkeypatch.setenv("LIFETWIN_PYTEST_BASETEMP", basetemp)

    commands = builder._production_commands(builder.production_config())

    assert commands[0][-2:] == ("--basetemp", basetemp)


def _write_json(path: Path, payload: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(payload, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )


def _build_no_current_lineage(root: Path) -> tuple[builder.ReceiptBuildConfig, bytes]:
    old_receipt = root / "records/old_receipt.json"
    old_payload = {
        "schema_version": "legacy.engineering.v1",
        "receipt_time": "2026-08-24T10:00:00+08:00",
        "classification": "engineering_only",
    }
    _write_json(old_receipt, old_payload)
    supersession_path = root / "records/supersession.json"
    _write_json(
        supersession_path,
        {
            "schema_version": SUPERSESSION_SCHEMA,
            "recorded_at": "2026-08-24T10:20:00+08:00",
            "superseded_receipt": {
                "path": "records/old_receipt.json",
                "sha256": sha256_regular_file(old_receipt),
                "receipt_time": old_payload["receipt_time"],
            },
            "status": "superseded_intermediate_engineering_snapshot",
            "reason": "Authenticated files changed after the intermediate receipt.",
            "mandatory_interpretation": SUPERSESSION_INTERPRETATION,
            "replacement_status": "pending_stable_code_matrix_and_post_test_hashing",
            "scientific_count_increment": {
                "development_families": 0,
                "holdout_families": 0,
            },
        },
    )
    pointer_path = root / "records/current_pointer.json"
    _write_json(
        pointer_path,
        {
            "schema_version": POINTER_SCHEMA,
            "updated_at": "2026-08-24T10:30:00+08:00",
            "current_receipt_status": NO_CURRENT_STATUS,
            "supersession_record": "records/supersession.json",
            "superseded_receipt": "records/old_receipt.json",
            "replacement_receipt": None,
            "mandatory_interpretation": NO_CURRENT_POINTER_INTERPRETATION,
        },
    )
    prior_bytes = pointer_path.read_bytes()

    for relative, contents in (
        ("src/impl.py", "VALUE = 1\n"),
        ("tests/test_impl.py", "def test_value():\n    assert 1 == 1\n"),
        ("reports/method.md", "# Method candidate\n\nNot scientific evidence.\n"),
    ):
        path = root / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(contents, encoding="utf-8")

    config = builder.ReceiptBuildConfig(
        current_pointer_path="records/current_pointer.json",
        expected_prior_pointer_sha256=hashlib.sha256(prior_bytes).hexdigest(),
        receipt_path="records/replacement_receipt.json",
        verification_summary_path="records/verification_summary.json",
        prior_pointer_snapshot_path="records/no_current_snapshot.json",
        external_trust_anchor_path="anchors/current_pointer_anchor.json",
        implementation_paths=("src/impl.py",),
        test_paths=("tests/test_impl.py",),
        static_artifact_paths=("reports/method.md",),
        pytest_paths=("tests/test_impl.py",),
        python_command=".venv/Scripts/python.exe",
    )
    return config, prior_bytes


def _clock() -> Any:
    current = datetime(2026, 8, 24, 10, 50, tzinfo=timezone(timedelta(hours=8)))

    def tick() -> datetime:
        nonlocal current
        value = current
        current += timedelta(seconds=1)
        return value

    return tick


def _successful_runner(_root: Path, argv: tuple[str, ...]) -> builder.CommandResult:
    index = 0 if "pytest" in argv else (1 if "check" in argv else 2)
    start = datetime(2026, 8, 24, 10, 40 + index, tzinfo=timezone(timedelta(hours=8)))
    stdout = (
        "12 passed, 1 skipped in 0.10s\n"
        if "pytest" in argv
        else "All checks passed!\n"
    )
    return builder.CommandResult(
        argv=argv,
        started_at=start.isoformat(),
        finished_at=(start + timedelta(seconds=1)).isoformat(),
        exit_code=0,
        stdout=stdout,
        stderr="",
    )


def test_success_writes_anchor_before_pointer_and_authenticates_chain(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    config, prior_bytes = _build_no_current_lineage(tmp_path)
    events: list[tuple[str, str]] = []
    original_new = builder._write_new_atomic_bytes
    original_replace = builder._atomic_replace_pointer

    def tracked_new(path: Path, payload: bytes) -> None:
        original_new(path, payload)
        events.append(("new", path.relative_to(tmp_path).as_posix()))

    def tracked_replace(path: Path, payload: bytes) -> None:
        original_replace(path, payload)
        events.append(("replace", path.relative_to(tmp_path).as_posix()))

    monkeypatch.setattr(builder, "_write_new_atomic_bytes", tracked_new)
    monkeypatch.setattr(builder, "_atomic_replace_pointer", tracked_replace)
    result = builder.build_replacement_engineering_receipt(
        tmp_path,
        config=config,
        command_runner=_successful_runner,
        clock=_clock(),
    )

    assert result["build_status"] == "completed"
    assert result["pytest_passed"] == 12
    assert result["pytest_skipped"] == 1
    assert result["scientific_evidence_increased"] is False
    assert events[-1] == ("replace", config.current_pointer_path)
    anchor_event = ("new", config.external_trust_anchor_path)
    assert anchor_event in events
    assert events.index(anchor_event) < len(events) - 1
    assert (tmp_path / config.prior_pointer_snapshot_path).read_bytes() == prior_bytes

    verification = builder.validate_external_trust_anchor(
        tmp_path, tmp_path / config.external_trust_anchor_path
    )
    assert verification["validation_status"] == "passed"
    assert verification["engineering_traceability_authenticated"] is True
    assert verification["scientific_evidence_increased"] is False
    assert verification["authenticated_file_count"] == 5

    receipt = json.loads((tmp_path / config.receipt_path).read_text(encoding="utf-8"))
    assert set(receipt["authenticated_files"]) == {
        "implementation",
        "test",
        "artifact",
    }
    assert len(receipt["authenticated_files"]["artifact"]) == 3
    summary = json.loads(
        (tmp_path / config.verification_summary_path).read_text(encoding="utf-8")
    )
    assert summary["pytest_counts"] == {"passed": 12, "skipped": 1}
    assert [item["exit_code"] for item in summary["commands"]] == [0, 0, 0]
    assert summary["scientific_evidence_increased"] is False


def test_failed_command_does_not_write_outputs_or_switch_pointer(
    tmp_path: Path,
) -> None:
    config, prior_bytes = _build_no_current_lineage(tmp_path)

    def failed_runner(_root: Path, argv: tuple[str, ...]) -> builder.CommandResult:
        result = _successful_runner(_root, argv)
        if "check" in argv:
            return builder.CommandResult(
                argv=argv,
                started_at=result.started_at,
                finished_at=result.finished_at,
                exit_code=1,
                stdout="",
                stderr="lint failed",
            )
        return result

    with pytest.raises(builder.EngineeringReceiptBuildError, match="command failed"):
        builder.build_replacement_engineering_receipt(
            tmp_path,
            config=config,
            command_runner=failed_runner,
            clock=_clock(),
        )
    assert (tmp_path / config.current_pointer_path).read_bytes() == prior_bytes
    for relative in (
        config.receipt_path,
        config.verification_summary_path,
        config.prior_pointer_snapshot_path,
        config.external_trust_anchor_path,
    ):
        assert not (tmp_path / relative).exists()


def test_missing_reserved_allowlist_file_fails_before_commands(tmp_path: Path) -> None:
    config, prior_bytes = _build_no_current_lineage(tmp_path)
    config = builder.ReceiptBuildConfig(
        **{
            **config.__dict__,
            "implementation_paths": (
                *config.implementation_paths,
                "src/lifetwin/evaluation/selective_identifiability_v2.py",
            ),
        }
    )
    calls: list[tuple[str, ...]] = []

    def recording_runner(_root: Path, argv: tuple[str, ...]) -> builder.CommandResult:
        calls.append(argv)
        return _successful_runner(_root, argv)

    with pytest.raises(builder.EngineeringReceiptBuildError, match="is missing"):
        builder.build_replacement_engineering_receipt(
            tmp_path,
            config=config,
            command_runner=recording_runner,
            clock=_clock(),
        )
    assert calls == []
    assert (tmp_path / config.current_pointer_path).read_bytes() == prior_bytes


@pytest.mark.parametrize(
    "output_field",
    [
        "receipt_path",
        "verification_summary_path",
        "prior_pointer_snapshot_path",
        "external_trust_anchor_path",
    ],
)
def test_existing_immutable_output_blocks_build_without_pointer_change(
    tmp_path: Path, output_field: str
) -> None:
    config, prior_bytes = _build_no_current_lineage(tmp_path)
    existing_output = tmp_path / getattr(config, output_field)
    existing_output.parent.mkdir(parents=True, exist_ok=True)
    existing_output.write_text("must not overwrite\n", encoding="utf-8")
    with pytest.raises(builder.EngineeringReceiptBuildError, match="overwrite"):
        builder.build_replacement_engineering_receipt(
            tmp_path,
            config=config,
            command_runner=_successful_runner,
            clock=_clock(),
        )
    assert existing_output.read_text(encoding="utf-8") == "must not overwrite\n"
    assert (tmp_path / config.current_pointer_path).read_bytes() == prior_bytes


def test_prospective_validation_failure_never_switches_current(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    config, prior_bytes = _build_no_current_lineage(tmp_path)
    original_validate = builder.validate_engineering_receipt_pointer
    calls = 0

    def fail_second_validation(*args: Any, **kwargs: Any) -> dict[str, Any]:
        nonlocal calls
        calls += 1
        if calls == 2:
            raise EngineeringReceiptValidationError("synthetic prospective failure")
        return original_validate(*args, **kwargs)

    monkeypatch.setattr(
        builder, "validate_engineering_receipt_pointer", fail_second_validation
    )
    with pytest.raises(
        builder.EngineeringReceiptBuildError, match="prospective authenticated"
    ):
        builder.build_replacement_engineering_receipt(
            tmp_path,
            config=config,
            command_runner=_successful_runner,
            clock=_clock(),
        )
    assert (tmp_path / config.current_pointer_path).read_bytes() == prior_bytes
    assert not (tmp_path / config.external_trust_anchor_path).exists()


def test_anchor_tamper_is_detected(tmp_path: Path) -> None:
    config, _ = _build_no_current_lineage(tmp_path)
    builder.build_replacement_engineering_receipt(
        tmp_path,
        config=config,
        command_runner=_successful_runner,
        clock=_clock(),
    )
    receipt = tmp_path / config.receipt_path
    receipt.write_text("tampered\n", encoding="utf-8")
    with pytest.raises(builder.EngineeringReceiptBuildError, match="receipt digest"):
        builder.validate_external_trust_anchor(
            tmp_path, tmp_path / config.external_trust_anchor_path
        )


def test_production_allowlist_is_explicit_and_self_authenticating() -> None:
    config = builder.production_config()
    assert "scripts/build_v2_method_foundation_engineering_receipt_v2.py" in (
        config.implementation_paths
    )
    assert "tests/test_build_v2_method_foundation_engineering_receipt_v2.py" in (
        config.test_paths
    )
    assert "src/lifetwin/evaluation/selective_identifiability_v2.py" in (
        config.implementation_paths
    )
    assert "tests/test_selective_identifiability_v2.py" in config.test_paths
    assert "src/lifetwin/evaluation/interval_survival_v3.py" in (
        config.implementation_paths
    )
    assert "src/lifetwin/evaluation/interval_survival.py" in (
        config.static_artifact_paths
    )
    assert "tests/test_interval_survival_evaluation_v2_a4.py" in (
        config.static_artifact_paths
    )
    assert set(config.implementation_paths).isdisjoint(config.test_paths)
    assert set(config.implementation_paths).isdisjoint(config.static_artifact_paths)
    assert set(config.test_paths).isdisjoint(config.static_artifact_paths)
