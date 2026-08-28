from __future__ import annotations

import json
from pathlib import Path
import shutil

import pytest

from scripts.validate_a55r2_source_specific_coarsening import (
    A55R2ValidationError,
    DEFAULT_RESULT,
    validate,
)


def _copy_result(tmp_path: Path) -> Path:
    target = tmp_path / "result"
    shutil.copytree(DEFAULT_RESULT, target)
    return target


def test_completed_payload_validates() -> None:
    assert validate()["validation_status"] == "passed"


def test_payload_byte_tamper_fails(tmp_path: Path) -> None:
    target = _copy_result(tmp_path)
    path = target / "source_specific_coarsening_report.md"
    path.write_text(path.read_text(encoding="utf-8") + "tamper\n", encoding="utf-8")
    with pytest.raises(A55R2ValidationError, match="payload bytes changed"):
        validate(target)


def test_semantic_tamper_fails_even_if_manifest_binding_is_updated(tmp_path: Path) -> None:
    target = _copy_result(tmp_path)
    aggregate_path = target / "aggregate_source_specific_coarsening.json"
    aggregate = json.loads(aggregate_path.read_text(encoding="utf-8"))
    aggregate["sources"][1]["raw_at_risk"] = 188
    aggregate_path.write_text(json.dumps(aggregate), encoding="utf-8")
    manifest_path = target / "PAYLOAD_MANIFEST.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    import hashlib

    manifest["payloads"][aggregate_path.name] = {
        "bytes": aggregate_path.stat().st_size,
        "sha256": hashlib.sha256(aggregate_path.read_bytes()).hexdigest(),
    }
    manifest_path.write_text(json.dumps(manifest), encoding="utf-8")
    complete_path = target / "COMPLETE.json"
    complete = json.loads(complete_path.read_text(encoding="utf-8"))
    complete["payload_manifest_sha256"] = hashlib.sha256(
        manifest_path.read_bytes()
    ).hexdigest()
    complete_path.write_text(json.dumps(complete), encoding="utf-8")
    with pytest.raises(A55R2ValidationError, match="raw flow changed"):
        validate(target)


def test_complete_manifest_hash_tamper_fails(tmp_path: Path) -> None:
    target = _copy_result(tmp_path)
    complete_path = target / "COMPLETE.json"
    complete = json.loads(complete_path.read_text(encoding="utf-8"))
    complete["payload_manifest_sha256"] = "0" * 64
    complete_path.write_text(json.dumps(complete), encoding="utf-8")
    with pytest.raises(A55R2ValidationError, match="COMPLETE manifest hash"):
        validate(target)
