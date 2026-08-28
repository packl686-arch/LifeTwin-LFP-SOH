from __future__ import annotations

import hashlib
import json
from pathlib import Path
from zipfile import ZipFile

from scripts.validate_release_candidate_manifest import validate_manifest


ROOT = Path(__file__).resolve().parents[1]
POINTER = ROOT / "research/early_cycle_shift/reproducibility/CURRENT_RELEASE_CANDIDATE_POINTER.json"


def current_manifest_path() -> Path:
    pointer = json.loads(POINTER.read_text(encoding="utf-8"))
    return ROOT / pointer["current_manifest"]["path"]


def test_current_candidate_has_byte_integrity_and_closed_archive() -> None:
    result = validate_manifest(current_manifest_path(), ROOT)
    assert result["validation_status"] == "passed"
    assert result["path_hash_check"] == "passed"
    assert result["release_closure"] == "closed"
    assert result["errors"] == []
    assert all(item["exists"] and item["hash_ok"] for item in result["checked_files"])


def test_hash_mismatch_is_not_hidden_by_open_closure(tmp_path: Path) -> None:
    payload = tmp_path / "payload.txt"
    payload.write_text("payload", encoding="utf-8")
    digest = hashlib.sha256(payload.read_bytes()).hexdigest()
    manifest = tmp_path / "manifest.json"
    manifest.write_text(
        json.dumps(
            {
                "included_files": {
                    "payload": {"path": "payload.txt", "sha256": "0" * 64, "archived": False}
                },
                "validation": {"whitespace_check": "passed"},
            }
        ),
        encoding="utf-8",
    )
    result = validate_manifest(manifest, tmp_path)
    assert result["validation_status"] == "failed"
    assert result["path_hash_check"] == "failed"
    assert result["release_closure"] == "open_untracked_or_unarchived"
    assert digest not in result["errors"][0]


def test_archived_payloads_are_verified_inside_declared_zip(tmp_path: Path) -> None:
    payload = tmp_path / "payload.txt"
    payload.write_text("payload", encoding="utf-8")
    digest = hashlib.sha256(payload.read_bytes()).hexdigest()
    archive = tmp_path / "release.zip"
    with ZipFile(archive, "w") as handle:
        handle.write(payload, arcname="payload.txt")
    archive_digest = hashlib.sha256(archive.read_bytes()).hexdigest()
    manifest = tmp_path / "manifest.json"
    manifest.write_text(
        json.dumps(
            {
                "included_files": {
                    "payload": {"path": "payload.txt", "sha256": digest, "archived": True}
                },
                "archive": {"path": "release.zip", "sha256": archive_digest},
                "validation": {"whitespace_check": "passed"},
            }
        ),
        encoding="utf-8",
    )

    result = validate_manifest(manifest, tmp_path)

    assert result["validation_status"] == "passed"
    assert result["release_closure"] == "closed"
    assert result["checked_files"][0]["tracked_or_archived"] is True


def test_archive_member_mismatch_fails_closed(tmp_path: Path) -> None:
    payload = tmp_path / "payload.txt"
    payload.write_text("payload", encoding="utf-8")
    archive = tmp_path / "release.zip"
    with ZipFile(archive, "w") as handle:
        handle.writestr("payload.txt", "different")
    manifest = tmp_path / "manifest.json"
    manifest.write_text(
        json.dumps(
            {
                "included_files": {
                    "payload": {
                        "path": "payload.txt",
                        "sha256": hashlib.sha256(payload.read_bytes()).hexdigest(),
                        "archived": True,
                    }
                },
                "archive": {
                    "path": "release.zip",
                    "sha256": hashlib.sha256(archive.read_bytes()).hexdigest(),
                },
                "validation": {"whitespace_check": "passed"},
            }
        ),
        encoding="utf-8",
    )

    result = validate_manifest(manifest, tmp_path)

    assert result["validation_status"] == "failed"
    assert result["release_closure"] == "open_untracked_or_unarchived"
    assert any("member sha256 mismatch" in error for error in result["errors"])
