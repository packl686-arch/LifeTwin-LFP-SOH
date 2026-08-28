from __future__ import annotations

import hashlib
import json
import subprocess
from pathlib import Path

import pytest

from lifetwin.experiments.matlab_mat_header_inventory_a53 import (
    A53ContractError,
    _inventory_file,
    parse_header_lines,
    run_a53,
)


def test_parser_keeps_only_explicit_metadata_lines() -> None:
    output = (
        "startup text\n"
        "A53VAR|batch|[1 47]|struct|2015724346\n"
        "A53VAR|final_4C|[]|table|186179\n"
    )
    assert parse_header_lines(output) == [
        {
            "name": "batch",
            "shape_text": "[1 47]",
            "matlab_class": "struct",
            "bytes": 2015724346,
        },
        {
            "name": "final_4C",
            "shape_text": "[]",
            "matlab_class": "table",
            "bytes": 186179,
        },
    ]


@pytest.mark.parametrize(
    "line",
    [
        "A53VAR|batch|[1]|struct|not-int",
        "A53VAR|batch|1|struct|10",
        "A53VAR|batch|[1]| |10",
        "A53VAR|batch|[1]|struct|10|extra",
    ],
)
def test_malformed_header_metadata_fails_closed(line: str) -> None:
    with pytest.raises(A53ContractError):
        parse_header_lines(line)


def _candidate(tmp_path, *, name: str = "candidate.mat") -> tuple[dict[str, str], object]:
    path = tmp_path / name
    path.write_bytes(b"fixture-mat-bytes")
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    return {"path": str(path), "sha256": digest}, path


def _fake_matlab(tmp_path):
    path = tmp_path / "matlab.exe"
    path.write_bytes(b"matlab-fixture")
    return path


def test_empty_metadata_stdout_fails_closed(monkeypatch, tmp_path) -> None:
    candidate, _ = _candidate(tmp_path)
    matlab = _fake_matlab(tmp_path)

    monkeypatch.setattr(
        "lifetwin.experiments.matlab_mat_header_inventory_a53.subprocess.run",
        lambda *args, **kwargs: subprocess.CompletedProcess(
            args=args[0], returncode=0, stdout="MATLAB startup text\n", stderr=""
        ),
    )

    result = _inventory_file(candidate, matlab, timeout_seconds=3)

    assert result["metadata_read_status"] == "failed_header_read"
    assert result["metadata_error_type"] == "empty_metadata_protocol"
    assert result["variables"] == []
    assert result["payload_values_read"] is False


def test_candidate_hash_drift_fails_before_matlab(monkeypatch, tmp_path) -> None:
    candidate, _ = _candidate(tmp_path)
    candidate["sha256"] = "0" * 64
    matlab = _fake_matlab(tmp_path)
    called = False

    def fail_if_called(*args, **kwargs):
        nonlocal called
        called = True
        raise AssertionError("MATLAB must not run after candidate hash drift")

    monkeypatch.setattr(
        "lifetwin.experiments.matlab_mat_header_inventory_a53.subprocess.run",
        fail_if_called,
    )
    with pytest.raises(A53ContractError, match="candidate hash mismatch"):
        _inventory_file(candidate, matlab, timeout_seconds=3)
    assert called is False


def test_matlab_hash_drift_fails_before_candidate_inventory(tmp_path) -> None:
    candidate, _ = _candidate(tmp_path)
    matlab = _fake_matlab(tmp_path)
    protocol = {
        "status": "preexecution_metadata_only",
        "protocol_id": "A53R3_TEST",
        "run_id": "a53r3-test",
        "matlab_executable": str(matlab),
        "matlab_executable_sha256": "0" * 64,
        "candidates": [candidate],
    }
    protocol_path = tmp_path / "protocol.json"
    output_path = tmp_path / "output.json"
    protocol_path.write_text(json.dumps(protocol), encoding="utf-8")

    with pytest.raises(A53ContractError, match="MATLAB executable identity mismatch"):
        run_a53(protocol_path, output_path)
    assert not output_path.exists()


@pytest.mark.parametrize(
    ("side_effect", "expected"),
    [
        (
            subprocess.TimeoutExpired(cmd="matlab", timeout=3),
            "TimeoutExpired",
        ),
        (
            subprocess.CompletedProcess(
                args=["matlab"], returncode=7, stdout="", stderr="error"
            ),
            "MATLABNonzeroExit",
        ),
    ],
)
def test_timeout_and_nonzero_exit_are_header_failures(
    monkeypatch, tmp_path, side_effect, expected
) -> None:
    candidate, _ = _candidate(tmp_path)
    matlab = _fake_matlab(tmp_path)

    def invoke(*args, **kwargs):
        if isinstance(side_effect, BaseException):
            raise side_effect
        return side_effect

    monkeypatch.setattr(
        "lifetwin.experiments.matlab_mat_header_inventory_a53.subprocess.run",
        invoke,
    )
    result = _inventory_file(candidate, matlab, timeout_seconds=3)

    assert result["metadata_read_status"] == "failed_header_read"
    assert result["metadata_error_type"] == expected
    assert result["payload_values_read"] is False


def test_matlab_command_is_whos_file_metadata_only(monkeypatch, tmp_path) -> None:
    candidate, _ = _candidate(tmp_path)
    matlab = _fake_matlab(tmp_path)
    captured = {}

    def invoke(args, **kwargs):
        captured["args"] = args
        return subprocess.CompletedProcess(
            args=args, returncode=0,
            stdout="A53VAR|batch|[1 2]|struct|20\n", stderr=""
        )

    monkeypatch.setattr(
        "lifetwin.experiments.matlab_mat_header_inventory_a53.subprocess.run",
        invoke,
    )
    result = _inventory_file(candidate, matlab, timeout_seconds=3)

    script = captured["args"][2]
    assert "whos('-file'" in script
    assert all(token not in script for token in ("load(", "eval(", "table(", "struct("))
    assert result["metadata_read_status"] == "completed_header_only"


def _run_protocol(tmp_path, candidate_count: int = 5) -> tuple[object, object]:
    candidates = []
    for index in range(candidate_count):
        candidate, _ = _candidate(tmp_path, name=f"candidate-{index}.mat")
        candidates.append(candidate)
    matlab = _fake_matlab(tmp_path)
    protocol = {
        "status": "preexecution_metadata_only",
        "protocol_id": "A53R3_TEST",
        "run_id": "a53r3-test",
        "matlab_executable": str(matlab),
        "matlab_executable_sha256": hashlib.sha256(matlab.read_bytes()).hexdigest(),
        "candidates": candidates,
    }
    protocol_path = tmp_path / "protocol.json"
    output_path = tmp_path / "output.json"
    protocol_path.write_text(json.dumps(protocol), encoding="utf-8")
    return protocol_path, output_path


@pytest.mark.parametrize("failed_indices", [[0], [0, 1, 2, 3, 4]])
def test_run_a53_propagates_file_failures_to_top_level(
    monkeypatch, tmp_path, failed_indices
) -> None:
    protocol_path, output_path = _run_protocol(tmp_path)

    def inventory(candidate, matlab, timeout_seconds):
        index = int(Path(candidate["path"]).stem.split("-")[-1])
        if index in failed_indices:
            return {
                "path": candidate["path"],
                "sha256": candidate["sha256"],
                "file_size_bytes": 1,
                "metadata_read_status": "failed_header_read",
                "metadata_error_type": "empty_metadata_protocol",
                "payload_values_read": False,
                "variables": [],
            }
        return {
            "path": candidate["path"],
            "sha256": candidate["sha256"],
            "file_size_bytes": 1,
            "metadata_read_status": "completed_header_only",
            "matlab_exit_code": 0,
            "payload_values_read": False,
            "variables": [{"name": "batch", "shape_text": "[1]", "matlab_class": "struct", "bytes": 1}],
        }

    monkeypatch.setattr(
        "lifetwin.experiments.matlab_mat_header_inventory_a53._inventory_file",
        inventory,
    )
    result = run_a53(protocol_path, output_path)
    assert output_path.is_file()
    assert result["failed_file_count"] == len(failed_indices)
    assert result["status"] != "completed_outcome_free_matlab_header_inventory"
    assert result["payload_values_read"] is False
