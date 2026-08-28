from __future__ import annotations

import hashlib
import json
from pathlib import Path

import pytest

from scripts.audit_stanford_prefix_suffix_firewall_a31 import (
    A30_OUTPUT,
    A30_RUN_ID,
    _validate_a30_atomic_diagnostic_close,
)


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _write(path: Path, value: object) -> None:
    path.write_text(
        json.dumps(value, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )


def _a30_close_fixture(root: Path) -> Path:
    directory = root / A30_OUTPUT
    directory.mkdir(parents=True)
    result = directory / "stanford_numeric_interval_support_audit.json"
    prefix = directory / "prefix_position_100_development_only.jsonl"
    endpoint = directory / "interval_endpoints_development_only.jsonl"
    result.write_text("{}\n", encoding="utf-8")
    prefix.write_text("{}\n", encoding="utf-8")
    endpoint.write_text("{}\n", encoding="utf-8")
    manifest = directory / "manifest.json"
    _write(
        manifest,
        {
            "result_sha256": _sha256(result),
            "prefix_release_sha256": _sha256(prefix),
            "endpoint_release_sha256": _sha256(endpoint),
        },
    )
    complete = directory / "COMPLETE.json"
    _write(
        complete,
        {
            "run_id": A30_RUN_ID,
            "result_sha256": _sha256(result),
            "manifest_sha256": _sha256(manifest),
            "completion_marker_written_last": True,
        },
    )
    return directory


def test_a31_requires_cross_hashed_A30_atomic_close(tmp_path: Path) -> None:
    _a30_close_fixture(tmp_path)
    result = _validate_a30_atomic_diagnostic_close(tmp_path)
    assert result["A30_prefix_model_eligible"] is False


def test_a31_rejects_A30_prefix_mutation_after_complete(tmp_path: Path) -> None:
    directory = _a30_close_fixture(tmp_path)
    (directory / "prefix_position_100_development_only.jsonl").write_text(
        '{"mutated":true}\n', encoding="utf-8"
    )
    with pytest.raises(RuntimeError, match="prefix_release_sha256"):
        _validate_a30_atomic_diagnostic_close(tmp_path)


def test_a31_rejects_manifest_complete_result_hash_disagreement(
    tmp_path: Path,
) -> None:
    directory = _a30_close_fixture(tmp_path)
    manifest_path = directory / "manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    manifest["result_sha256"] = "0" * 64
    _write(manifest_path, manifest)
    complete_path = directory / "COMPLETE.json"
    complete = json.loads(complete_path.read_text(encoding="utf-8"))
    complete["manifest_sha256"] = _sha256(manifest_path)
    _write(complete_path, complete)
    with pytest.raises(RuntimeError, match="disagrees"):
        _validate_a30_atomic_diagnostic_close(tmp_path)
