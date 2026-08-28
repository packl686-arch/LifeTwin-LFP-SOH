from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
from typing import Any

import pytest

from lifetwin.experiments.engineering_receipt import (
    AUTHENTICATED_POINTER_INTERPRETATION,
    AUTHENTICATED_REPLACEMENT_STATUS,
    NO_CURRENT_POINTER_INTERPRETATION,
    NO_CURRENT_STATUS,
    POINTER_SCHEMA,
    RECEIPT_INTERPRETATION,
    REPLACEMENT_RECEIPT_SCHEMA,
    SUPERSESSION_INTERPRETATION,
    SUPERSESSION_SCHEMA,
    EngineeringReceiptValidationError,
    sha256_regular_file,
    validate_engineering_receipt_pointer,
)


def _write_json(path: Path, payload: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(payload, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )


def _sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _build_lineage(root: Path, *, authenticated: bool) -> dict[str, Path]:
    old_path = root / "records/old_receipt.json"
    old_payload = {
        "schema_version": "legacy.engineering.v1",
        "receipt_time": "2026-08-24T10:00:00+08:00",
        "classification": "engineering_only",
    }
    _write_json(old_path, old_payload)
    supersession_path = root / "records/supersession.json"
    supersession = {
        "schema_version": SUPERSESSION_SCHEMA,
        "recorded_at": "2026-08-24T10:30:00+08:00",
        "superseded_receipt": {
            "path": "records/old_receipt.json",
            "sha256": sha256_regular_file(old_path),
            "receipt_time": old_payload["receipt_time"],
        },
        "status": "superseded_intermediate_engineering_snapshot",
        "reason": "Certified files changed after the intermediate receipt.",
        "mandatory_interpretation": SUPERSESSION_INTERPRETATION,
        "replacement_status": "pending_stable_code_matrix_and_post_test_hashing",
        "scientific_count_increment": {
            "development_families": 0,
            "holdout_families": 0,
        },
    }
    _write_json(supersession_path, supersession)

    pointer_path = root / "records/current_pointer.json"
    pointer: dict[str, Any] = {
        "schema_version": POINTER_SCHEMA,
        "updated_at": "2026-08-24T11:00:00+08:00",
        "current_receipt_status": NO_CURRENT_STATUS,
        "supersession_record": "records/supersession.json",
        "superseded_receipt": "records/old_receipt.json",
        "replacement_receipt": None,
        "mandatory_interpretation": NO_CURRENT_POINTER_INTERPRETATION,
    }
    paths = {
        "old": old_path,
        "supersession": supersession_path,
        "pointer": pointer_path,
    }
    if authenticated:
        files: dict[str, Path] = {}
        for role, contents in (
            ("implementation", b"implementation\n"),
            ("test", b"test\n"),
            ("artifact", b"artifact\n"),
        ):
            file_path = root / f"authenticated/{role}.txt"
            file_path.parent.mkdir(parents=True, exist_ok=True)
            file_path.write_bytes(contents)
            files[role] = file_path
        receipt_path = root / "records/replacement_receipt.json"
        receipt = {
            "schema_version": REPLACEMENT_RECEIPT_SCHEMA,
            "receipt_time": "2026-08-24T10:55:00+08:00",
            "test_finished_at": "2026-08-24T10:45:00+08:00",
            "hash_computed_at": "2026-08-24T10:50:00+08:00",
            "classification": ("engineering_traceability_only_not_scientific_evidence"),
            "authenticated_files": {
                role: [
                    {
                        "path": path.relative_to(root).as_posix(),
                        "size_bytes": path.stat().st_size,
                        "sha256": sha256_regular_file(path),
                    }
                ]
                for role, path in files.items()
            },
            "scientific_evidence_boundary": {
                "engineering_traceability_only": True,
                "scientific_evidence_increased": False,
                "development_family_count_increment": 0,
                "holdout_family_count_increment": 0,
            },
            "mandatory_interpretation_boundary": RECEIPT_INTERPRETATION,
        }
        _write_json(receipt_path, receipt)
        pointer.update(
            {
                "current_receipt_status": AUTHENTICATED_REPLACEMENT_STATUS,
                "replacement_receipt": {
                    "path": receipt_path.relative_to(root).as_posix(),
                    "sha256": sha256_regular_file(receipt_path),
                },
                "mandatory_interpretation": AUTHENTICATED_POINTER_INTERPRETATION,
            }
        )
        paths.update(files)
        paths["receipt"] = receipt_path
    _write_json(pointer_path, pointer)
    return paths


def _validate(root: Path, pointer: Path) -> dict[str, Any]:
    return validate_engineering_receipt_pointer(
        root,
        pointer,
        trusted_pointer_sha256=sha256_regular_file(pointer),
    )


def test_no_current_pointer_authenticates_supersession_only(tmp_path: Path) -> None:
    paths = _build_lineage(tmp_path, authenticated=False)
    result = _validate(tmp_path, paths["pointer"])
    assert result["validation_status"] == "passed"
    assert result["current_receipt_status"] == NO_CURRENT_STATUS
    assert result["engineering_traceability_authenticated"] is False
    assert result["authenticated_file_count"] == 0
    assert result["scientific_evidence_increased"] is False
    assert result["supersession"]["old_receipt_sha256"] == sha256_regular_file(
        paths["old"]
    )


def test_no_current_rejects_superseded_receipt_content_drift(tmp_path: Path) -> None:
    paths = _build_lineage(tmp_path, authenticated=False)
    paths["old"].write_text("changed\n", encoding="utf-8")
    with pytest.raises(EngineeringReceiptValidationError, match="SHA-256"):
        _validate(tmp_path, paths["pointer"])


def test_no_current_rejects_old_receipt_path_mismatch(tmp_path: Path) -> None:
    paths = _build_lineage(tmp_path, authenticated=False)
    pointer = json.loads(paths["pointer"].read_text(encoding="utf-8"))
    pointer["superseded_receipt"] = "records/different.json"
    _write_json(paths["pointer"], pointer)
    with pytest.raises(EngineeringReceiptValidationError, match="old receipt path"):
        _validate(tmp_path, paths["pointer"])


def test_authenticated_replacement_validates_all_roles(tmp_path: Path) -> None:
    paths = _build_lineage(tmp_path, authenticated=True)
    result = _validate(tmp_path, paths["pointer"])
    assert result["engineering_traceability_authenticated"] is True
    assert result["authenticated_file_count"] == 3
    assert result["scientific_evidence_increased"] is False
    assert {item["role"] for item in result["replacement"]["authenticated_files"]} == {
        "implementation",
        "test",
        "artifact",
    }


@pytest.mark.parametrize("role", ["implementation", "test", "artifact"])
def test_authenticated_file_content_or_size_drift_fails(
    tmp_path: Path, role: str
) -> None:
    paths = _build_lineage(tmp_path, authenticated=True)
    with paths[role].open("ab") as stream:
        stream.write(b"drift")
    with pytest.raises(EngineeringReceiptValidationError, match="SHA-256"):
        _validate(tmp_path, paths["pointer"])


def test_receipt_tamper_fails_against_pointer_digest(tmp_path: Path) -> None:
    paths = _build_lineage(tmp_path, authenticated=True)
    trusted_pointer_sha = sha256_regular_file(paths["pointer"])
    receipt = json.loads(paths["receipt"].read_text(encoding="utf-8"))
    receipt["classification"] = "scientific_success"
    _write_json(paths["receipt"], receipt)
    with pytest.raises(EngineeringReceiptValidationError, match="receipt SHA-256"):
        validate_engineering_receipt_pointer(
            tmp_path,
            paths["pointer"],
            trusted_pointer_sha256=trusted_pointer_sha,
        )


def test_pointer_tamper_fails_against_external_trust_anchor(tmp_path: Path) -> None:
    paths = _build_lineage(tmp_path, authenticated=True)
    trusted_pointer_sha = sha256_regular_file(paths["pointer"])
    pointer = json.loads(paths["pointer"].read_text(encoding="utf-8"))
    pointer["updated_at"] = "2026-08-24T12:00:00+08:00"
    _write_json(paths["pointer"], pointer)
    with pytest.raises(EngineeringReceiptValidationError, match="trusted pointer"):
        validate_engineering_receipt_pointer(
            tmp_path,
            paths["pointer"],
            trusted_pointer_sha256=trusted_pointer_sha,
        )


@pytest.mark.parametrize(
    ("field", "value", "message"),
    [
        ("test_finished_at", "2026-08-24T10:56:00+08:00", "test completion"),
        ("hash_computed_at", "2026-08-24T10:56:00+08:00", "hash computation"),
        ("receipt_time", "2026-08-24T11:01:00+08:00", "pointer predates"),
    ],
)
def test_timestamp_order_is_fail_closed(
    tmp_path: Path, field: str, value: str, message: str
) -> None:
    paths = _build_lineage(tmp_path, authenticated=True)
    receipt = json.loads(paths["receipt"].read_text(encoding="utf-8"))
    receipt[field] = value
    _write_json(paths["receipt"], receipt)
    pointer = json.loads(paths["pointer"].read_text(encoding="utf-8"))
    pointer["replacement_receipt"]["sha256"] = sha256_regular_file(paths["receipt"])
    _write_json(paths["pointer"], pointer)
    with pytest.raises(EngineeringReceiptValidationError, match=message):
        _validate(tmp_path, paths["pointer"])


@pytest.mark.parametrize("unsafe_path", ["../outside.txt", "/absolute.txt", "a\\b"])
def test_unsafe_authenticated_path_fails(tmp_path: Path, unsafe_path: str) -> None:
    paths = _build_lineage(tmp_path, authenticated=True)
    receipt = json.loads(paths["receipt"].read_text(encoding="utf-8"))
    receipt["authenticated_files"]["artifact"][0]["path"] = unsafe_path
    _write_json(paths["receipt"], receipt)
    pointer = json.loads(paths["pointer"].read_text(encoding="utf-8"))
    pointer["replacement_receipt"]["sha256"] = sha256_regular_file(paths["receipt"])
    _write_json(paths["pointer"], pointer)
    with pytest.raises(EngineeringReceiptValidationError, match="path"):
        _validate(tmp_path, paths["pointer"])


def test_authenticated_symlink_fails(tmp_path: Path) -> None:
    paths = _build_lineage(tmp_path, authenticated=True)
    link = tmp_path / "authenticated/link.txt"
    try:
        os.symlink(paths["artifact"], link)
    except OSError:
        pytest.skip("symlink creation is unavailable on this platform")
    receipt = json.loads(paths["receipt"].read_text(encoding="utf-8"))
    receipt["authenticated_files"]["artifact"][0] = {
        "path": link.relative_to(tmp_path).as_posix(),
        "sha256": sha256_regular_file(link),
        "size_bytes": link.stat().st_size,
    }
    _write_json(paths["receipt"], receipt)
    pointer = json.loads(paths["pointer"].read_text(encoding="utf-8"))
    pointer["replacement_receipt"]["sha256"] = sha256_regular_file(paths["receipt"])
    _write_json(paths["pointer"], pointer)
    with pytest.raises(EngineeringReceiptValidationError, match="symlink"):
        _validate(tmp_path, paths["pointer"])


def test_duplicate_authenticated_path_fails(tmp_path: Path) -> None:
    paths = _build_lineage(tmp_path, authenticated=True)
    receipt = json.loads(paths["receipt"].read_text(encoding="utf-8"))
    duplicate = dict(receipt["authenticated_files"]["implementation"][0])
    receipt["authenticated_files"]["artifact"] = [duplicate]
    _write_json(paths["receipt"], receipt)
    pointer = json.loads(paths["pointer"].read_text(encoding="utf-8"))
    pointer["replacement_receipt"]["sha256"] = sha256_regular_file(paths["receipt"])
    _write_json(paths["pointer"], pointer)
    with pytest.raises(EngineeringReceiptValidationError, match="more than once"):
        _validate(tmp_path, paths["pointer"])


def test_duplicate_json_key_fails(tmp_path: Path) -> None:
    paths = _build_lineage(tmp_path, authenticated=False)
    original = paths["pointer"].read_text(encoding="utf-8")
    paths["pointer"].write_text(
        original[:-2] + ',\n  "updated_at": "2026-08-24T11:00:00+08:00"\n}\n',
        encoding="utf-8",
    )
    with pytest.raises(EngineeringReceiptValidationError, match="duplicate key"):
        validate_engineering_receipt_pointer(
            tmp_path,
            paths["pointer"],
            trusted_pointer_sha256=_sha256_bytes(paths["pointer"].read_bytes()),
        )
