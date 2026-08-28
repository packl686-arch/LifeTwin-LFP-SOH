from __future__ import annotations

import hashlib
from collections.abc import Mapping
from pathlib import Path, PurePosixPath
from typing import Any

from lifetwin.data.integrity import canonical_json_sha256


SNAPSHOT_MANIFEST_SCHEMA_VERSION = "lifetwin.snapshot_manifest.v0.1"


class SnapshotManifestError(ValueError):
    """Raised when a candidate snapshot is incomplete, mutable, or ambiguous."""


def _explicit_text(value: object, *, name: str) -> str:
    text = str(value).strip()
    if not text:
        raise SnapshotManifestError(f"{name} must be explicit")
    return text


def _normalise_relative_path(value: object) -> str:
    raw = str(value).strip().replace("\\", "/")
    path = PurePosixPath(raw)
    if not raw or path.is_absolute() or any(part in {"", ".", ".."} for part in path.parts):
        raise SnapshotManifestError(f"Unsafe snapshot relative path: {value!r}")
    return path.as_posix()


def _sha256_file(path: Path) -> tuple[int, str]:
    before = path.stat()
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    after = path.stat()
    if (before.st_size, before.st_mtime_ns) != (after.st_size, after.st_mtime_ns):
        raise SnapshotManifestError(f"Snapshot file changed while hashing: {path.name}")
    return int(after.st_size), digest.hexdigest()


def _actual_inventory(root: Path) -> set[str]:
    paths: set[str] = set()
    for path in root.rglob("*"):
        if path.is_symlink():
            raise SnapshotManifestError(
                f"Snapshot inventory cannot contain symbolic links: {path.name}"
            )
        if path.is_file():
            paths.add(path.relative_to(root).as_posix())
    return paths


def build_snapshot_manifest(
    root: str | Path,
    *,
    campaign_id: str,
    source_family_id: str,
    snapshot_id: str,
    source_uri: str,
    license_id: str,
    expected_files: Mapping[str, str],
    require_exact_inventory: bool = True,
) -> dict[str, Any]:
    """Hash an explicitly enumerated snapshot without semantically parsing files."""

    source_root = Path(root)
    if not source_root.is_dir():
        raise SnapshotManifestError(f"Snapshot root is missing: {source_root}")
    identifiers = {
        "campaign_id": _explicit_text(campaign_id, name="campaign_id"),
        "source_family_id": _explicit_text(
            source_family_id, name="source_family_id"
        ),
        "snapshot_id": _explicit_text(snapshot_id, name="snapshot_id"),
        "source_uri": _explicit_text(source_uri, name="source_uri"),
        "license_id": _explicit_text(license_id, name="license_id"),
    }
    if not expected_files:
        raise SnapshotManifestError("expected_files cannot be empty")

    normalised_roles: dict[str, str] = {}
    for raw_path, raw_role in expected_files.items():
        relative_path = _normalise_relative_path(raw_path)
        if relative_path in normalised_roles:
            raise SnapshotManifestError(
                f"Duplicate normalized snapshot path: {relative_path}"
            )
        normalised_roles[relative_path] = _explicit_text(raw_role, name="file role")

    expected_paths = set(normalised_roles)
    actual_paths = _actual_inventory(source_root)
    missing = sorted(expected_paths - actual_paths)
    unexpected = sorted(actual_paths - expected_paths)
    if missing:
        raise SnapshotManifestError(f"Expected snapshot files are missing: {missing}")
    if require_exact_inventory and unexpected:
        raise SnapshotManifestError(
            f"Snapshot contains unexpected files: {unexpected}"
        )

    entries: list[dict[str, Any]] = []
    for relative_path in sorted(expected_paths):
        candidate = source_root.joinpath(*PurePosixPath(relative_path).parts)
        if candidate.is_symlink() or not candidate.is_file():
            raise SnapshotManifestError(
                f"Snapshot entry is not a regular file: {relative_path}"
            )
        size_bytes, sha256 = _sha256_file(candidate)
        entries.append(
            {
                "relative_path": relative_path,
                "file_role": normalised_roles[relative_path],
                "size_bytes": size_bytes,
                "sha256": sha256,
            }
        )

    payload: dict[str, Any] = {
        "schema_version": SNAPSHOT_MANIFEST_SCHEMA_VERSION,
        **identifiers,
        "file_count": len(entries),
        "total_bytes": sum(int(entry["size_bytes"]) for entry in entries),
        "entries": entries,
        "assertions": {
            "all_expected_files_present": True,
            "no_unexpected_files": bool(not unexpected),
            "symbolic_links_absent": True,
            "file_bytes_streamed_for_hash_only": True,
            "semantic_content_parse_performed": False,
            "individual_outcomes_materialized": False,
            "training_authorized_by_manifest": False,
        },
    }
    return {
        **payload,
        "manifest_content_sha256": canonical_json_sha256(payload),
    }


def verify_snapshot_manifest(
    root: str | Path,
    manifest: Mapping[str, Any],
    *,
    require_exact_inventory: bool = True,
) -> None:
    """Rebuild and exactly compare a frozen snapshot manifest."""

    required_keys = {
        "schema_version",
        "campaign_id",
        "source_family_id",
        "snapshot_id",
        "source_uri",
        "license_id",
        "file_count",
        "total_bytes",
        "entries",
        "assertions",
        "manifest_content_sha256",
    }
    if set(manifest) != required_keys:
        raise SnapshotManifestError("Snapshot manifest top-level keys changed")
    if manifest["schema_version"] != SNAPSHOT_MANIFEST_SCHEMA_VERSION:
        raise SnapshotManifestError("Snapshot manifest schema version changed")
    entries = manifest["entries"]
    if not isinstance(entries, list) or not entries:
        raise SnapshotManifestError("Snapshot manifest entries must be a non-empty list")

    expected_files: dict[str, str] = {}
    for entry in entries:
        if not isinstance(entry, Mapping) or set(entry) != {
            "relative_path",
            "file_role",
            "size_bytes",
            "sha256",
        }:
            raise SnapshotManifestError("Snapshot manifest entry schema changed")
        relative_path = _normalise_relative_path(entry["relative_path"])
        if relative_path in expected_files:
            raise SnapshotManifestError("Snapshot manifest contains duplicate paths")
        expected_files[relative_path] = _explicit_text(
            entry["file_role"], name="file role"
        )

    rebuilt = build_snapshot_manifest(
        root,
        campaign_id=str(manifest["campaign_id"]),
        source_family_id=str(manifest["source_family_id"]),
        snapshot_id=str(manifest["snapshot_id"]),
        source_uri=str(manifest["source_uri"]),
        license_id=str(manifest["license_id"]),
        expected_files=expected_files,
        require_exact_inventory=require_exact_inventory,
    )
    if dict(manifest) != rebuilt:
        raise SnapshotManifestError(
            "Snapshot bytes, inventory, metadata, or manifest hash changed"
        )
