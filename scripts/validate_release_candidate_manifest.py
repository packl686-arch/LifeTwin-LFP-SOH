"""Validate paths and digests in a release-candidate manifest.

This validator deliberately separates byte/path integrity from release closure:
an untracked working-tree file may be hash-correct while still being unavailable
to a clean clone.  It therefore reports ``release_closure`` explicitly instead of
calling ``git diff --check`` a reproducibility proof.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
from zipfile import BadZipFile, ZipFile
from pathlib import Path
from typing import Any


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _sha256_bytes(value: bytes) -> str:
    return hashlib.sha256(value).hexdigest()


def _is_within(path: Path, root: Path) -> bool:
    try:
        path.relative_to(root)
    except ValueError:
        return False
    return True


def _is_git_tracked(root: Path, relative: str) -> bool:
    result = subprocess.run(
        ["git", "-C", str(root), "ls-files", "--error-unmatch", "--", relative],
        capture_output=True,
        text=True,
        check=False,
    )
    return result.returncode == 0


def validate_manifest(manifest_path: Path, workspace_root: Path) -> dict[str, Any]:
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    entries = manifest.get("included_files", {})
    if not isinstance(entries, dict) or not entries:
        raise ValueError("included_files must be a non-empty mapping")

    checked: list[dict[str, Any]] = []
    errors: list[str] = []
    all_closed = True
    root = workspace_root.resolve()
    archived_keys: list[tuple[str, str, str]] = []
    for key, raw_entry in entries.items():
        if not isinstance(raw_entry, dict):
            errors.append(f"{key}: entry must be an object")
            continue
        relative = raw_entry.get("path")
        expected = raw_entry.get("sha256")
        if not isinstance(relative, str) or not isinstance(expected, str):
            errors.append(f"{key}: path and sha256 are required")
            continue
        if Path(relative).is_absolute() or ".." in Path(relative).parts:
            errors.append(f"{key}: path must be workspace-relative")
            continue
        path = (root / relative).resolve()
        if not _is_within(path, root):
            errors.append(f"{key}: path escapes workspace")
            continue
        exists = path.is_file()
        actual = _sha256(path) if exists else None
        hash_ok = exists and actual == expected.lower()
        tracked = _is_git_tracked(root, relative) if exists else False
        archived = bool(raw_entry.get("archived", False))
        if archived:
            archived_keys.append((str(key), relative, expected.lower()))
        closed = tracked
        all_closed = all_closed and closed
        if not exists:
            errors.append(f"{key}: missing file {relative}")
        elif not hash_ok:
            errors.append(f"{key}: sha256 mismatch for {relative}")
        checked.append(
            {
                "key": key,
                "path": relative,
                "exists": exists,
                "hash_ok": hash_ok,
                "git_tracked": tracked,
                "archived": archived,
                "tracked_or_archived": closed,
            }
        )

    archive_verified = not archived_keys
    archive_info = manifest.get("archive")
    if archived_keys:
        if not isinstance(archive_info, dict):
            errors.append("archive: required when any included file is marked archived")
        else:
            archive_relative = archive_info.get("path")
            archive_expected = archive_info.get("sha256")
            if (
                not isinstance(archive_relative, str)
                or not isinstance(archive_expected, str)
            ):
                errors.append("archive: path and sha256 are required")
            elif (
                Path(archive_relative).is_absolute()
                or ".." in Path(archive_relative).parts
            ):
                errors.append("archive: path must be workspace-relative")
            else:
                archive_path = (root / archive_relative).resolve()
                if not _is_within(archive_path, root):
                    errors.append("archive: path escapes workspace")
                elif not archive_path.is_file():
                    errors.append(f"archive: missing file {archive_relative}")
                elif _sha256(archive_path) != archive_expected.lower():
                    errors.append(f"archive: sha256 mismatch for {archive_relative}")
                else:
                    try:
                        with ZipFile(archive_path) as archive:
                            infos = archive.infolist()
                            names = [info.filename for info in infos]
                            if len(names) != len(set(names)):
                                errors.append("archive: duplicate member names are forbidden")
                            else:
                                members = set(names)
                                for key, relative, expected in archived_keys:
                                    if relative not in members:
                                        errors.append(
                                            f"archive: missing member for {key}: {relative}"
                                        )
                                        continue
                                    try:
                                        actual = _sha256_bytes(archive.read(relative))
                                    except (BadZipFile, OSError, KeyError) as exc:
                                        errors.append(
                                            f"archive: unreadable member for {key}: {relative} ({type(exc).__name__})"
                                        )
                                        continue
                                    if actual != expected:
                                        errors.append(
                                            f"archive: member sha256 mismatch for {key}: {relative}"
                                        )
                                extra_members = archive_info.get("extra_members", [])
                                if not isinstance(extra_members, list):
                                    errors.append("archive: extra_members must be a list")
                                else:
                                    for extra in extra_members:
                                        if not isinstance(extra, dict):
                                            errors.append("archive: extra member must be an object")
                                            continue
                                        extra_path = extra.get("path")
                                        extra_expected = extra.get("sha256")
                                        if (
                                            not isinstance(extra_path, str)
                                            or not isinstance(extra_expected, str)
                                        ):
                                            errors.append(
                                                "archive: extra member path and sha256 are required"
                                            )
                                            continue
                                        if extra_path not in members:
                                            errors.append(
                                                f"archive: missing extra member {extra_path}"
                                            )
                                            continue
                                        try:
                                            extra_actual = _sha256_bytes(archive.read(extra_path))
                                        except (BadZipFile, OSError, KeyError) as exc:
                                            errors.append(
                                                f"archive: unreadable extra member {extra_path} ({type(exc).__name__})"
                                            )
                                            continue
                                        if extra_actual != extra_expected.lower():
                                            errors.append(
                                                f"archive: extra member sha256 mismatch for {extra_path}"
                                            )
                                archive_verified = not any(
                                    error.startswith("archive:") for error in errors
                                )
                    except (BadZipFile, OSError) as exc:
                        errors.append(f"archive: invalid ZIP ({type(exc).__name__})")

    for item in checked:
        if item["archived"]:
            item["tracked_or_archived"] = archive_verified
    all_closed = all(bool(item["tracked_or_archived"]) for item in checked)

    return {
        "validation_status": "passed" if not errors else "failed",
        "whitespace_check": manifest.get("validation", {}).get("whitespace_check", "not_claimed"),
        "path_hash_check": "passed" if not errors else "failed",
        "release_closure": "closed" if all_closed and not errors else "open_untracked_or_unarchived",
        "clean_clone_replay": manifest.get("validation", {}).get("clean_clone_replay", "not_run"),
        "checked_files": checked,
        "errors": errors,
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("manifest", type=Path)
    parser.add_argument("--workspace-root", type=Path, default=Path("."))
    parser.add_argument("--require-closed", action="store_true")
    args = parser.parse_args()
    result = validate_manifest(args.manifest, args.workspace_root)
    print(json.dumps(result, indent=2))
    if result["validation_status"] != "passed":
        return 1
    if args.require_closed and result["release_closure"] != "closed":
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
