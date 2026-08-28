"""Authenticate LifeTwin engineering receipts without upgrading science claims.

The trust anchor for the mutable ``CURRENT`` pointer is deliberately supplied by
the caller.  A digest stored inside the pointer would be self-authenticating and
would not detect a coordinated pointer edit.  Receipt and file digests are then
checked transitively from that caller-pinned pointer digest.

A successful validation means only that a declared engineering snapshot is
traceable.  It is not evidence of endpoint validity, model performance,
transportability, holdout confirmation, or journal readiness.
"""

from __future__ import annotations

import hashlib
import json
import os
import stat
from datetime import datetime
from pathlib import Path, PurePosixPath
from typing import Any, Mapping


POINTER_SCHEMA = "lifetwin.engineering_receipt_pointer.v1"
SUPERSESSION_SCHEMA = "lifetwin.engineering_receipt_supersession.v1"
REPLACEMENT_RECEIPT_SCHEMA = "lifetwin.v2_method_foundation_engineering_receipt.v2"

NO_CURRENT_STATUS = "no_current_authenticated_receipt_code_integration_in_progress"
AUTHENTICATED_REPLACEMENT_STATUS = "authenticated_replacement"

NO_CURRENT_POINTER_INTERPRETATION = (
    "Do not use the superseded 130-test receipt to authenticate the current "
    "implementation. A replacement may be designated only after the final test "
    "matrix, formatting checks, and post-test hashes complete."
)
SUPERSESSION_INTERPRETATION = (
    "The superseded receipt and its 130-passed statement do not authenticate the "
    "current file set and must not be cited as a current reproducibility receipt "
    "or scientific result."
)
AUTHENTICATED_POINTER_INTERPRETATION = (
    "The authenticated replacement establishes engineering traceability only "
    "and is not scientific evidence."
)
RECEIPT_INTERPRETATION = (
    "Passing authenticated engineering checks establishes file traceability "
    "only. It does not establish endpoint validity, model accuracy, source "
    "transportability, holdout confirmation, or JCR-Q1 readiness."
)

_HEX_DIGITS = frozenset("0123456789abcdef")
_FILE_ROLES = ("implementation", "test", "artifact")


class EngineeringReceiptValidationError(ValueError):
    """Raised when an engineering receipt trust chain fails closed."""


def sha256_regular_file(path: Path) -> str:
    """Return a streaming SHA-256 digest for an existing regular file."""

    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _require_mapping(value: Any, label: str) -> Mapping[str, Any]:
    if not isinstance(value, Mapping):
        raise EngineeringReceiptValidationError(f"{label} must be a mapping")
    return value


def _require_exact_keys(
    value: Mapping[str, Any],
    expected: set[str],
    label: str,
) -> None:
    actual = set(value)
    if actual != expected:
        raise EngineeringReceiptValidationError(
            f"{label} keys differ: expected={sorted(expected)}, actual={sorted(actual)}"
        )


def _require_equal(actual: Any, expected: Any, label: str) -> None:
    if actual != expected:
        raise EngineeringReceiptValidationError(
            f"{label} differs: expected={expected!r}, actual={actual!r}"
        )


def _require_sha256(value: Any, label: str) -> str:
    if (
        not isinstance(value, str)
        or len(value) != 64
        or any(character not in _HEX_DIGITS for character in value)
    ):
        raise EngineeringReceiptValidationError(
            f"{label} must be a lowercase 64-character SHA-256 digest"
        )
    return value


def _parse_timestamp(value: Any, label: str) -> datetime:
    if not isinstance(value, str) or not value:
        raise EngineeringReceiptValidationError(f"{label} is missing")
    normalized = value[:-1] + "+00:00" if value.endswith("Z") else value
    try:
        parsed = datetime.fromisoformat(normalized)
    except ValueError as error:
        raise EngineeringReceiptValidationError(
            f"{label} is not an ISO-8601 timestamp"
        ) from error
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        raise EngineeringReceiptValidationError(
            f"{label} must include an explicit UTC offset"
        )
    return parsed


def _reject_duplicate_object_pairs(
    pairs: list[tuple[str, Any]],
) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise EngineeringReceiptValidationError(
                f"JSON object contains duplicate key: {key!r}"
            )
        result[key] = value
    return result


def _load_json(path: Path, label: str) -> dict[str, Any]:
    try:
        payload = json.loads(
            path.read_text(encoding="utf-8"),
            object_pairs_hook=_reject_duplicate_object_pairs,
        )
    except UnicodeDecodeError as error:
        raise EngineeringReceiptValidationError(
            f"{label} is not valid UTF-8"
        ) from error
    except json.JSONDecodeError as error:
        raise EngineeringReceiptValidationError(f"{label} is not valid JSON") from error
    if not isinstance(payload, dict):
        raise EngineeringReceiptValidationError(f"{label} must contain an object")
    return payload


def _safe_relative_path(value: Any, label: str) -> PurePosixPath:
    if not isinstance(value, str) or not value:
        raise EngineeringReceiptValidationError(f"{label} path is missing")
    if "\\" in value:
        raise EngineeringReceiptValidationError(
            f"{label} path must use POSIX separators"
        )
    pure = PurePosixPath(value)
    if (
        pure.is_absolute()
        or pure.as_posix() != value
        or any(part in {"", ".", ".."} for part in pure.parts)
    ):
        raise EngineeringReceiptValidationError(
            f"{label} is not a canonical workspace-relative path: {value!r}"
        )
    return pure


def _regular_workspace_file(root: Path, value: Any, label: str) -> Path:
    pure = _safe_relative_path(value, label)
    candidate = root.joinpath(*pure.parts)
    current = root
    for index, part in enumerate(pure.parts):
        current = current / part
        if not os.path.lexists(current):
            raise EngineeringReceiptValidationError(
                f"{label} does not exist: {pure.as_posix()}"
            )
        if current.is_symlink():
            raise EngineeringReceiptValidationError(
                f"{label} traverses a symlink: {pure.as_posix()}"
            )
        mode = current.lstat().st_mode
        if index < len(pure.parts) - 1 and not stat.S_ISDIR(mode):
            raise EngineeringReceiptValidationError(
                f"{label} parent is not a directory: {pure.as_posix()}"
            )
    if not stat.S_ISREG(candidate.lstat().st_mode):
        raise EngineeringReceiptValidationError(
            f"{label} is not a regular file: {pure.as_posix()}"
        )
    try:
        candidate.resolve(strict=True).relative_to(root)
    except ValueError as error:
        raise EngineeringReceiptValidationError(
            f"{label} resolves outside the workspace: {pure.as_posix()}"
        ) from error
    return candidate


def _pointer_relative_path(root: Path, pointer_path: Path) -> str:
    supplied = Path(pointer_path)
    if supplied.is_absolute():
        try:
            relative = supplied.relative_to(root)
        except ValueError as error:
            raise EngineeringReceiptValidationError(
                "pointer path is outside the workspace"
            ) from error
    else:
        relative = supplied
    return PurePosixPath(*relative.parts).as_posix()


def _validate_supersession(
    root: Path,
    *,
    pointer: Mapping[str, Any],
    pointer_updated_at: datetime,
) -> dict[str, Any]:
    record_path = _regular_workspace_file(
        root,
        pointer.get("supersession_record"),
        "supersession record",
    )
    record = _load_json(record_path, "supersession record")
    _require_exact_keys(
        record,
        {
            "schema_version",
            "recorded_at",
            "superseded_receipt",
            "status",
            "reason",
            "mandatory_interpretation",
            "replacement_status",
            "scientific_count_increment",
        },
        "supersession record",
    )
    _require_equal(
        record.get("schema_version"), SUPERSESSION_SCHEMA, "supersession schema"
    )
    _require_equal(
        record.get("status"),
        "superseded_intermediate_engineering_snapshot",
        "supersession status",
    )
    _require_equal(
        record.get("mandatory_interpretation"),
        SUPERSESSION_INTERPRETATION,
        "supersession evidence boundary",
    )
    _require_equal(
        record.get("replacement_status"),
        "pending_stable_code_matrix_and_post_test_hashing",
        "supersession replacement status",
    )
    reason = record.get("reason")
    if not isinstance(reason, str) or not reason.strip():
        raise EngineeringReceiptValidationError("supersession reason is missing")
    _require_equal(
        record.get("scientific_count_increment"),
        {"development_families": 0, "holdout_families": 0},
        "supersession scientific count boundary",
    )

    recorded_at = _parse_timestamp(record.get("recorded_at"), "recorded_at")
    if recorded_at > pointer_updated_at:
        raise EngineeringReceiptValidationError(
            "supersession record is newer than the pointer"
        )
    old = _require_mapping(record.get("superseded_receipt"), "superseded receipt")
    _require_exact_keys(old, {"path", "sha256", "receipt_time"}, "superseded receipt")
    _require_equal(
        pointer.get("superseded_receipt"),
        old.get("path"),
        "pointer/supersession old receipt path",
    )
    old_path = _regular_workspace_file(root, old.get("path"), "superseded receipt")
    expected_old_sha = _require_sha256(old.get("sha256"), "superseded receipt SHA-256")
    _require_equal(
        sha256_regular_file(old_path),
        expected_old_sha,
        "superseded receipt SHA-256",
    )
    old_payload = _load_json(old_path, "superseded receipt")
    old_receipt_time = _parse_timestamp(
        old_payload.get("receipt_time"), "superseded receipt receipt_time"
    )
    declared_old_time = _parse_timestamp(
        old.get("receipt_time"), "declared superseded receipt_time"
    )
    _require_equal(
        old_receipt_time,
        declared_old_time,
        "superseded receipt timestamp binding",
    )
    if old_receipt_time > recorded_at:
        raise EngineeringReceiptValidationError(
            "supersession predates the superseded receipt"
        )
    return {
        "record_path": record_path.relative_to(root).as_posix(),
        "old_receipt_path": old_path.relative_to(root).as_posix(),
        "old_receipt_sha256": expected_old_sha,
    }


def _validate_authenticated_file_entry(
    root: Path,
    entry: Any,
    *,
    role: str,
    seen_paths: set[str],
) -> dict[str, Any]:
    item = _require_mapping(entry, f"{role} file entry")
    allowed_keys = {"path", "sha256", "size_bytes"}
    if set(item) not in ({"path", "sha256"}, allowed_keys):
        raise EngineeringReceiptValidationError(
            f"{role} file entry keys are invalid: {sorted(item)}"
        )
    pure = _safe_relative_path(item.get("path"), f"{role} file")
    relative = pure.as_posix()
    if relative in seen_paths:
        raise EngineeringReceiptValidationError(
            f"authenticated path occurs more than once: {relative}"
        )
    seen_paths.add(relative)
    target = _regular_workspace_file(root, relative, f"{role} file")
    expected_sha = _require_sha256(item.get("sha256"), f"{role} file SHA-256")
    _require_equal(sha256_regular_file(target), expected_sha, f"{role} file SHA-256")
    if "size_bytes" in item:
        expected_size = item["size_bytes"]
        if (
            isinstance(expected_size, bool)
            or not isinstance(expected_size, int)
            or expected_size < 0
        ):
            raise EngineeringReceiptValidationError(
                f"{role} file size_bytes must be a nonnegative integer"
            )
        _require_equal(target.stat().st_size, expected_size, f"{role} file size")
    return {"role": role, "path": relative, "sha256": expected_sha}


def _validate_replacement_receipt(
    root: Path,
    *,
    pointer: Mapping[str, Any],
    pointer_updated_at: datetime,
) -> dict[str, Any]:
    replacement = _require_mapping(
        pointer.get("replacement_receipt"), "replacement receipt pointer"
    )
    _require_exact_keys(replacement, {"path", "sha256"}, "replacement receipt pointer")
    receipt_path = _regular_workspace_file(
        root, replacement.get("path"), "replacement receipt"
    )
    expected_receipt_sha = _require_sha256(
        replacement.get("sha256"), "replacement receipt SHA-256"
    )
    _require_equal(
        sha256_regular_file(receipt_path),
        expected_receipt_sha,
        "replacement receipt SHA-256",
    )
    receipt = _load_json(receipt_path, "replacement receipt")
    _require_exact_keys(
        receipt,
        {
            "schema_version",
            "receipt_time",
            "test_finished_at",
            "hash_computed_at",
            "classification",
            "authenticated_files",
            "scientific_evidence_boundary",
            "mandatory_interpretation_boundary",
        },
        "replacement receipt",
    )
    _require_equal(
        receipt.get("schema_version"),
        REPLACEMENT_RECEIPT_SCHEMA,
        "replacement receipt schema",
    )
    _require_equal(
        receipt.get("classification"),
        "engineering_traceability_only_not_scientific_evidence",
        "replacement receipt classification",
    )
    _require_equal(
        receipt.get("mandatory_interpretation_boundary"),
        RECEIPT_INTERPRETATION,
        "replacement receipt interpretation boundary",
    )
    _require_equal(
        receipt.get("scientific_evidence_boundary"),
        {
            "engineering_traceability_only": True,
            "scientific_evidence_increased": False,
            "development_family_count_increment": 0,
            "holdout_family_count_increment": 0,
        },
        "replacement receipt scientific boundary",
    )

    test_finished_at = _parse_timestamp(
        receipt.get("test_finished_at"), "test_finished_at"
    )
    hash_computed_at = _parse_timestamp(
        receipt.get("hash_computed_at"), "hash_computed_at"
    )
    receipt_time = _parse_timestamp(receipt.get("receipt_time"), "receipt_time")
    if test_finished_at > hash_computed_at:
        raise EngineeringReceiptValidationError(
            "hash computation predates test completion"
        )
    if hash_computed_at > receipt_time:
        raise EngineeringReceiptValidationError(
            "receipt predates authenticated-file hash computation"
        )
    if receipt_time > pointer_updated_at:
        raise EngineeringReceiptValidationError(
            "pointer predates the authenticated replacement receipt"
        )

    authenticated = _require_mapping(
        receipt.get("authenticated_files"), "authenticated files"
    )
    _require_exact_keys(authenticated, set(_FILE_ROLES), "authenticated files")
    seen_paths: set[str] = set()
    verified: list[dict[str, Any]] = []
    for role in _FILE_ROLES:
        entries = authenticated.get(role)
        if not isinstance(entries, list) or not entries:
            raise EngineeringReceiptValidationError(
                f"authenticated {role} files must be a nonempty list"
            )
        for entry in entries:
            verified.append(
                _validate_authenticated_file_entry(
                    root, entry, role=role, seen_paths=seen_paths
                )
            )
    return {
        "receipt_path": receipt_path.relative_to(root).as_posix(),
        "receipt_sha256": expected_receipt_sha,
        "receipt_time": receipt.get("receipt_time"),
        "authenticated_file_count": len(verified),
        "authenticated_files": verified,
    }


def validate_engineering_receipt_pointer(
    workspace_root: Path,
    pointer_path: Path,
    *,
    trusted_pointer_sha256: str,
) -> dict[str, Any]:
    """Validate a no-current or authenticated-replacement receipt pointer.

    ``trusted_pointer_sha256`` must come from a caller-controlled manifest,
    release record, or other trust anchor.  Computing it from the pointer and
    immediately passing it here proves only current-byte consistency and cannot
    authenticate the pointer's provenance.
    """

    root_input = Path(workspace_root)
    if root_input.is_symlink() or not root_input.is_dir():
        raise EngineeringReceiptValidationError(
            "workspace root is missing, non-directory, or a symlink"
        )
    root = root_input.resolve(strict=True)
    pointer_relative = _pointer_relative_path(root, Path(pointer_path))
    pointer_file = _regular_workspace_file(root, pointer_relative, "pointer")
    expected_pointer_sha = _require_sha256(
        trusted_pointer_sha256, "trusted pointer SHA-256"
    )
    _require_equal(
        sha256_regular_file(pointer_file),
        expected_pointer_sha,
        "trusted pointer SHA-256",
    )
    pointer = _load_json(pointer_file, "pointer")
    _require_exact_keys(
        pointer,
        {
            "schema_version",
            "updated_at",
            "current_receipt_status",
            "supersession_record",
            "superseded_receipt",
            "replacement_receipt",
            "mandatory_interpretation",
        },
        "pointer",
    )
    _require_equal(pointer.get("schema_version"), POINTER_SCHEMA, "pointer schema")
    pointer_updated_at = _parse_timestamp(pointer.get("updated_at"), "updated_at")
    supersession = _validate_supersession(
        root, pointer=pointer, pointer_updated_at=pointer_updated_at
    )

    status = pointer.get("current_receipt_status")
    if status == NO_CURRENT_STATUS:
        _require_equal(
            pointer.get("replacement_receipt"),
            None,
            "no-current replacement receipt",
        )
        _require_equal(
            pointer.get("mandatory_interpretation"),
            NO_CURRENT_POINTER_INTERPRETATION,
            "no-current pointer interpretation",
        )
        return {
            "validation_status": "passed",
            "current_receipt_status": status,
            "pointer_path": pointer_file.relative_to(root).as_posix(),
            "pointer_sha256": expected_pointer_sha,
            "supersession": supersession,
            "engineering_traceability_authenticated": False,
            "authenticated_file_count": 0,
            "scientific_evidence_increased": False,
            "mandatory_interpretation": (
                "Supersession lineage is intact, but no current engineering "
                "receipt is authenticated. This is not scientific evidence."
            ),
        }
    if status == AUTHENTICATED_REPLACEMENT_STATUS:
        _require_equal(
            pointer.get("mandatory_interpretation"),
            AUTHENTICATED_POINTER_INTERPRETATION,
            "authenticated pointer interpretation",
        )
        replacement = _validate_replacement_receipt(
            root, pointer=pointer, pointer_updated_at=pointer_updated_at
        )
        return {
            "validation_status": "passed",
            "current_receipt_status": status,
            "pointer_path": pointer_file.relative_to(root).as_posix(),
            "pointer_sha256": expected_pointer_sha,
            "supersession": supersession,
            "replacement": replacement,
            "engineering_traceability_authenticated": True,
            "authenticated_file_count": replacement["authenticated_file_count"],
            "scientific_evidence_increased": False,
            "mandatory_interpretation": RECEIPT_INTERPRETATION,
        }
    raise EngineeringReceiptValidationError(
        f"unsupported current_receipt_status: {status!r}"
    )
