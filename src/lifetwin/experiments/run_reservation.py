from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import re
import shlex
import subprocess
import sys
from typing import Any, Literal, Mapping, Sequence
import uuid

from lifetwin.atomic_publish import publish_directory


RUN_STARTED_FILENAME = "RUN_STARTED.json"
RESERVATION_HASH_FILENAME = "RUN_STARTED.sha256"
RESERVATION_REJECTED_FILENAME = "RESERVATION_REJECTED.json"
FINALIZE_STARTED_FILENAME = "FINALIZE_STARTED.json"
PAYLOAD_MANIFEST_FILENAME = "PAYLOAD_MANIFEST.json"
TERMINAL_STATES = frozenset({"COMPLETE", "FAILED"})
_SHA256_PATTERN = re.compile(r"[0-9a-f]{64}")
_WINDOWS_DANGEROUS_FILENAME_CHARACTERS = frozenset('<>:"|?*')
_WINDOWS_RESERVED_FILENAME_STEMS = frozenset(
    {"CON", "PRN", "AUX", "NUL"}
    | {f"COM{index}" for index in range(1, 10)}
    | {f"LPT{index}" for index in range(1, 10)}
)


class RunReservationError(RuntimeError):
    """Base class for run-reservation failures."""


class RunAlreadyExistsError(RunReservationError):
    """A run basename has already been claimed or has prior output."""


class ReservationIntegrityError(RunReservationError):
    """A reservation changed after its immutable start record was written."""


_TOP_LEVEL_LIFECYCLE_FILENAMES = frozenset(
    {
        FINALIZE_STARTED_FILENAME,
        PAYLOAD_MANIFEST_FILENAME,
        *(f"{status}.json" for status in TERMINAL_STATES),
    }
)


@dataclass(frozen=True)
class RunReservation:
    """Paths and identity needed to finalize one irrevocably claimed run."""

    output_root: Path
    basename: str
    run_id: str
    reservation_id: str
    reservation_directory: Path
    inprogress_directory: Path
    final_directory: Path
    started_record: Path
    reservation_hash_record: Path
    reservation_sha256: str


def _canonical_json_bytes(payload: Mapping[str, Any]) -> bytes:
    return (
        json.dumps(
            payload,
            ensure_ascii=False,
            indent=2,
            sort_keys=True,
        )
        + "\n"
    ).encode("utf-8")


def _sha256_bytes(payload: bytes) -> str:
    return hashlib.sha256(payload).hexdigest()


def _write_exclusive(path: Path, payload: bytes) -> None:
    try:
        with path.open("xb") as stream:
            stream.write(payload)
            stream.flush()
            os.fsync(stream.fileno())
    except FileExistsError as error:
        raise RunAlreadyExistsError(
            f"Reservation artifact already exists and is never overwritten: {path}"
        ) from error


def _validate_trimmed_printable(name: str, value: str) -> str:
    if not isinstance(value, str) or not value:
        raise ValueError(f"{name} must be a non-empty string")
    if value != value.strip():
        raise ValueError(f"{name} must not have leading or trailing whitespace")
    if not value.isprintable():
        raise ValueError(f"{name} must contain only printable characters")
    return value


def _validate_basename(value: str) -> str:
    value = _validate_trimmed_printable("Run basename", value)
    if value in {".", ".."}:
        raise ValueError("Run basename must be a non-empty plain filename")
    if Path(value).name != value or "/" in value or "\\" in value:
        raise ValueError("Run basename must not contain a path separator")
    dangerous = sorted(
        character
        for character in _WINDOWS_DANGEROUS_FILENAME_CHARACTERS
        if character in value
    )
    if dangerous:
        raise ValueError(
            "Run basename contains Windows-reserved filename characters: "
            f"{''.join(dangerous)}"
        )
    if value.endswith("."):
        raise ValueError("Run basename must not end with a dot")
    windows_stem = value.split(".", maxsplit=1)[0].upper()
    if windows_stem in _WINDOWS_RESERVED_FILENAME_STEMS:
        raise ValueError(f"Run basename uses a Windows-reserved name: {value}")
    if value.endswith(".reservation") or ".inprogress-" in value:
        raise ValueError("Run basename must not contain a reservation-state suffix")
    return value


def _validate_run_id(value: str) -> str:
    return _validate_trimmed_printable("run_id", value)


def _validate_sha256(name: str, value: str) -> str:
    normalized = value.lower()
    if _SHA256_PATTERN.fullmatch(normalized) is None:
        raise ValueError(f"{name} must be exactly 64 hexadecimal SHA-256 digits")
    return normalized


def _absolute_path(value: str | os.PathLike[str], *, cwd: Path) -> Path:
    path = Path(value)
    if not path.is_absolute():
        path = cwd / path
    return path.resolve(strict=False)


def _timestamps() -> dict[str, str]:
    utc_now = datetime.now(timezone.utc)
    local_now = utc_now.astimezone()
    return {
        "started_at_utc": utc_now.isoformat().replace("+00:00", "Z"),
        "started_at_local": local_now.isoformat(),
        "local_timezone": str(local_now.tzinfo),
    }


def _terminal_timestamps() -> dict[str, str]:
    utc_now = datetime.now(timezone.utc)
    local_now = utc_now.astimezone()
    return {
        "finalized_at_utc": utc_now.isoformat().replace("+00:00", "Z"),
        "finalized_at_local": local_now.isoformat(),
        "local_timezone": str(local_now.tzinfo),
    }


def _command_record(argv: Sequence[str]) -> tuple[list[str], str, str]:
    arguments = [str(argument) for argument in argv]
    if os.name == "nt":
        return arguments, subprocess.list2cmdline(arguments), "windows_list2cmdline"
    return arguments, shlex.join(arguments), "posix_shell_escaped"


def _state_conflicts(output_root: Path, basename: str) -> list[Path]:
    conflicts: list[Path] = []
    final_directory = output_root / basename
    if os.path.lexists(final_directory):
        conflicts.append(final_directory)

    for sibling in output_root.iterdir():
        name = sibling.name
        if name.startswith(f"{basename}.inprogress-"):
            conflicts.append(sibling)
        elif name in {
            f"{basename}.FAILED",
            f"{basename}.FAILED.json",
            f"{basename}.COMPLETE",
            f"{basename}.COMPLETE.json",
        }:
            conflicts.append(sibling)
    return sorted(conflicts, key=lambda path: path.name)


def _write_rejection_record(
    reservation_directory: Path,
    *,
    basename: str,
    conflicts: Sequence[Path],
) -> None:
    payload = {
        "schema_version": 1,
        "event": "RESERVATION_REJECTED",
        "run_basename": basename,
        "reason": "PRIOR_STATE_FOR_SAME_BASENAME",
        "conflicts": [str(path) for path in conflicts],
        **_terminal_timestamps(),
    }
    _write_exclusive(
        reservation_directory / RESERVATION_REJECTED_FILENAME,
        _canonical_json_bytes(payload),
    )


def reserve_run(
    output_root: str | os.PathLike[str],
    *,
    basename: str,
    run_id: str,
    implementation_sha256: str,
    protocol_sha256: str,
    stdout_path: str | os.PathLike[str],
    stderr_path: str | os.PathLike[str],
    argv: Sequence[str] | None = None,
    cwd: str | os.PathLike[str] | None = None,
) -> RunReservation:
    """Irrevocably reserve a basename before any caller payload access.

    The caller must make this its first operation before opening scientific or
    sealed payloads. The fixed ``.reservation`` directory is the atomic claim;
    it is deliberately never removed, even when setup later fails. Stale
    ``.inprogress-*`` directories are conflicts regardless of their PID text or
    whether that PID is currently alive. The stdout and stderr paths are only
    locked into immutable reservation metadata. This function does not create,
    open, redirect, capture, or continuously write either log; a future runner
    or process wrapper remains responsible for those operations.
    """

    basename = _validate_basename(basename)
    run_id = _validate_run_id(run_id)
    implementation_sha256 = _validate_sha256(
        "implementation_sha256", implementation_sha256
    )
    protocol_sha256 = _validate_sha256("protocol_sha256", protocol_sha256)

    caller_cwd = Path.cwd() if cwd is None else Path(cwd)
    caller_cwd = caller_cwd.resolve(strict=False)
    root = _absolute_path(output_root, cwd=caller_cwd)
    if not root.is_dir():
        raise NotADirectoryError(
            f"Run output root must already exist as a directory: {root}"
        )
    absolute_stdout_path = _absolute_path(stdout_path, cwd=caller_cwd)
    absolute_stderr_path = _absolute_path(stderr_path, cwd=caller_cwd)
    if os.path.normcase(str(absolute_stdout_path)) == os.path.normcase(
        str(absolute_stderr_path)
    ):
        raise ValueError("stdout_path and stderr_path must resolve to different paths")

    reservation_directory = root / f"{basename}.reservation"
    try:
        reservation_directory.mkdir(exist_ok=False)
    except FileExistsError as error:
        raise RunAlreadyExistsError(
            "Run basename already has an irrevocable reservation: "
            f"{reservation_directory}"
        ) from error

    reservation_id = uuid.uuid4().hex
    inprogress_directory = root / f"{basename}.inprogress-{reservation_id}"
    final_directory = root / basename
    arguments, command, command_format = _command_record(
        sys.argv if argv is None else argv
    )
    started_record = reservation_directory / RUN_STARTED_FILENAME
    hash_record = reservation_directory / RESERVATION_HASH_FILENAME
    started_payload = {
        "schema_version": 1,
        "event": "RUN_STARTED",
        "run_id": run_id,
        "run_basename": basename,
        "reservation_id": reservation_id,
        **_timestamps(),
        "pid": os.getpid(),
        "argv": arguments,
        "command": command,
        "command_format": command_format,
        "working_directory": str(caller_cwd),
        "implementation_sha256": implementation_sha256,
        "protocol_sha256": protocol_sha256,
        "stdout_path": str(absolute_stdout_path),
        "stderr_path": str(absolute_stderr_path),
        "log_target_semantics": (
            "immutable_metadata_targets_only_future_runner_or_wrapper_must_"
            "create_and_write"
        ),
        "log_capture_performed_by_reservation_tool": False,
        "output_root": str(root),
        "reservation_directory": str(reservation_directory),
        "inprogress_directory": str(inprogress_directory),
        "final_directory": str(final_directory),
    }
    started_bytes = _canonical_json_bytes(started_payload)
    reservation_sha256 = _sha256_bytes(started_bytes)
    _write_exclusive(started_record, started_bytes)
    _write_exclusive(hash_record, f"{reservation_sha256}\n".encode("ascii"))

    conflicts = _state_conflicts(root, basename)
    if conflicts:
        _write_rejection_record(
            reservation_directory,
            basename=basename,
            conflicts=conflicts,
        )
        conflict_text = ", ".join(str(path) for path in conflicts)
        raise RunAlreadyExistsError(
            f"Run basename has prior in-progress or terminal state: {conflict_text}"
        )

    try:
        inprogress_directory.mkdir(exist_ok=False)
    except FileExistsError as error:
        raise RunAlreadyExistsError(
            f"Run in-progress directory already exists: {inprogress_directory}"
        ) from error

    other_inprogress = [
        path
        for path in _state_conflicts(root, basename)
        if path != inprogress_directory
    ]
    if other_inprogress:
        _write_rejection_record(
            reservation_directory,
            basename=basename,
            conflicts=other_inprogress,
        )
        conflict_text = ", ".join(str(path) for path in other_inprogress)
        raise RunAlreadyExistsError(
            f"A competing legacy state appeared during reservation: {conflict_text}"
        )

    return RunReservation(
        output_root=root,
        basename=basename,
        run_id=run_id,
        reservation_id=reservation_id,
        reservation_directory=reservation_directory,
        inprogress_directory=inprogress_directory,
        final_directory=final_directory,
        started_record=started_record,
        reservation_hash_record=hash_record,
        reservation_sha256=reservation_sha256,
    )


def _read_and_verify_reservation(
    reservation: RunReservation,
) -> dict[str, Any]:
    for path in (reservation.started_record, reservation.reservation_hash_record):
        if path.is_symlink() or not path.is_file():
            raise ReservationIntegrityError(
                f"Reservation artifact is missing, non-regular, or a symlink: {path}"
            )

    started_bytes = reservation.started_record.read_bytes()
    actual_sha256 = _sha256_bytes(started_bytes)
    recorded_sha256 = reservation.reservation_hash_record.read_text(
        encoding="ascii"
    ).strip()
    if not (actual_sha256 == recorded_sha256 == reservation.reservation_sha256):
        raise ReservationIntegrityError(
            "RUN_STARTED reservation hash mismatch: "
            f"expected={reservation.reservation_sha256}, "
            f"recorded={recorded_sha256}, actual={actual_sha256}"
        )

    try:
        payload = json.loads(started_bytes)
    except (UnicodeDecodeError, json.JSONDecodeError) as error:
        raise ReservationIntegrityError(
            "RUN_STARTED is not valid UTF-8 JSON"
        ) from error
    expected_fields = {
        "event": "RUN_STARTED",
        "run_id": reservation.run_id,
        "run_basename": reservation.basename,
        "reservation_id": reservation.reservation_id,
        "reservation_directory": str(reservation.reservation_directory),
        "inprogress_directory": str(reservation.inprogress_directory),
        "final_directory": str(reservation.final_directory),
    }
    mismatches = {
        key: (payload.get(key), expected)
        for key, expected in expected_fields.items()
        if payload.get(key) != expected
    }
    if mismatches:
        raise ReservationIntegrityError(
            f"RUN_STARTED identity does not match reservation handle: {mismatches}"
        )
    return payload


def _sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _payload_entries(directory: Path) -> list[dict[str, Any]]:
    """Inventory every regular payload file while excluding lifecycle records."""

    if directory.is_symlink() or not directory.is_dir():
        raise ReservationIntegrityError(
            f"Run directory is missing, non-directory, or a symlink: {directory}"
        )
    entries: list[dict[str, Any]] = []
    for path in sorted(
        directory.rglob("*"),
        key=lambda item: item.relative_to(directory).as_posix(),
    ):
        relative = path.relative_to(directory)
        if path.is_symlink():
            raise ReservationIntegrityError(
                f"Run payload must not contain symlinks: {relative.as_posix()}"
            )
        if path.is_dir():
            continue
        if not path.is_file():
            raise ReservationIntegrityError(
                "Run payload must contain only regular files and directories: "
                f"{relative.as_posix()}"
            )
        if len(relative.parts) == 1 and relative.name in _TOP_LEVEL_LIFECYCLE_FILENAMES:
            continue
        entries.append(
            {
                "relative_path": relative.as_posix(),
                "size_bytes": path.stat().st_size,
                "sha256": _sha256_file(path),
            }
        )
    return entries


def _existing_lifecycle_artifacts(directory: Path) -> list[Path]:
    return sorted(
        (
            directory / filename
            for filename in _TOP_LEVEL_LIFECYCLE_FILENAMES
            if os.path.lexists(directory / filename)
        ),
        key=lambda path: path.name,
    )


def _payload_manifest(
    reservation: RunReservation,
    *,
    entries: Sequence[Mapping[str, Any]],
) -> dict[str, Any]:
    return {
        "schema_version": 1,
        "event": "PAYLOAD_MANIFEST_SEALED_BEFORE_TERMINAL_MARKER",
        "run_id": reservation.run_id,
        "run_basename": reservation.basename,
        "reservation_id": reservation.reservation_id,
        "hash_algorithm": "sha256",
        "relative_path_encoding": "posix",
        "payload_file_count": len(entries),
        "payload_total_size_bytes": sum(int(entry["size_bytes"]) for entry in entries),
        "payload_entries": [dict(entry) for entry in entries],
        **_terminal_timestamps(),
    }


def verify_finalized_run(final_directory: str | os.PathLike[str]) -> dict[str, Any]:
    """Recompute a published run's complete payload contract.

    This verifier detects additions, deletions, content changes, manifest changes,
    and ambiguous terminal markers. Passing it authenticates an engineering
    artifact lifecycle only; it is not evidence of scientific validity.
    """

    directory = Path(final_directory).resolve(strict=False)
    if directory.is_symlink() or not directory.is_dir():
        raise ReservationIntegrityError(
            f"Final run directory is missing, non-directory, or a symlink: {directory}"
        )
    terminal_records = [
        directory / f"{status}.json"
        for status in sorted(TERMINAL_STATES)
        if (directory / f"{status}.json").is_file()
    ]
    if len(terminal_records) != 1:
        raise ReservationIntegrityError(
            "Final run must contain exactly one COMPLETE.json or FAILED.json"
        )
    required_lifecycle = {
        FINALIZE_STARTED_FILENAME,
        PAYLOAD_MANIFEST_FILENAME,
        terminal_records[0].name,
    }
    actual_lifecycle = {
        path.name
        for path in directory.iterdir()
        if path.name in _TOP_LEVEL_LIFECYCLE_FILENAMES
    }
    if actual_lifecycle != required_lifecycle:
        raise ReservationIntegrityError(
            "Final run lifecycle file set mismatch: "
            f"expected={sorted(required_lifecycle)}, actual={sorted(actual_lifecycle)}"
        )
    for filename in required_lifecycle:
        path = directory / filename
        if path.is_symlink() or not path.is_file():
            raise ReservationIntegrityError(
                f"Lifecycle artifact is missing, non-regular, or a symlink: {path}"
            )

    try:
        terminal_payload = json.loads(terminal_records[0].read_bytes())
        manifest_bytes = (directory / PAYLOAD_MANIFEST_FILENAME).read_bytes()
        manifest_payload = json.loads(manifest_bytes)
    except (UnicodeDecodeError, json.JSONDecodeError) as error:
        raise ReservationIntegrityError(
            "Terminal record or payload manifest is not valid UTF-8 JSON"
        ) from error
    expected_manifest_sha256 = terminal_payload.get("payload_manifest_sha256")
    actual_manifest_sha256 = _sha256_bytes(manifest_bytes)
    if expected_manifest_sha256 != actual_manifest_sha256:
        raise ReservationIntegrityError(
            "Payload manifest hash mismatch: "
            f"expected={expected_manifest_sha256}, actual={actual_manifest_sha256}"
        )
    if terminal_payload.get("event") != terminal_records[0].stem:
        raise ReservationIntegrityError("Terminal event does not match marker filename")
    identity_fields = ("run_id", "run_basename", "reservation_id")
    identity_mismatches = {
        field: (terminal_payload.get(field), manifest_payload.get(field))
        for field in identity_fields
        if terminal_payload.get(field) != manifest_payload.get(field)
    }
    if identity_mismatches:
        raise ReservationIntegrityError(
            f"Terminal and payload manifest identities differ: {identity_mismatches}"
        )
    actual_entries = _payload_entries(directory)
    if manifest_payload.get("payload_entries") != actual_entries:
        raise ReservationIntegrityError(
            "Published payload differs from the sealed payload manifest"
        )
    if manifest_payload.get("payload_file_count") != len(actual_entries):
        raise ReservationIntegrityError("Payload manifest file count mismatch")
    actual_size = sum(int(entry["size_bytes"]) for entry in actual_entries)
    if manifest_payload.get("payload_total_size_bytes") != actual_size:
        raise ReservationIntegrityError("Payload manifest total size mismatch")
    terminal_mtime = terminal_records[0].stat().st_mtime_ns
    earlier_mtimes = [
        (directory / FINALIZE_STARTED_FILENAME).stat().st_mtime_ns,
        (directory / PAYLOAD_MANIFEST_FILENAME).stat().st_mtime_ns,
        *[
            (directory / entry["relative_path"]).stat().st_mtime_ns
            for entry in actual_entries
        ],
    ]
    if earlier_mtimes and terminal_mtime < max(earlier_mtimes):
        raise ReservationIntegrityError(
            "Terminal marker timestamp is earlier than a sealed payload artifact"
        )
    return terminal_payload


def finalize_run(
    reservation: RunReservation,
    *,
    status: Literal["COMPLETE", "FAILED"],
    details: Mapping[str, Any] | None = None,
) -> Path:
    """Verify and publish an engineering lifecycle terminal marker.

    ``FINALIZE_STARTED.json`` is written first, then a complete regular-file
    payload manifest, and the status-specific marker is the last file created.
    The terminal marker binds the manifest hash. After atomic publication, the
    whole file set and every payload hash are recomputed. No sidecar is written
    afterward. A ``COMPLETE`` lifecycle state does not imply scientific success.
    """

    if status not in TERMINAL_STATES:
        raise ValueError(f"status must be one of {sorted(TERMINAL_STATES)}")
    started_payload = _read_and_verify_reservation(reservation)
    if not reservation.inprogress_directory.is_dir():
        raise RunReservationError(
            "Reserved in-progress directory is missing or not a directory: "
            f"{reservation.inprogress_directory}"
        )
    if os.path.lexists(reservation.final_directory):
        raise RunAlreadyExistsError(
            "Final run directory already exists and is never overwritten: "
            f"{reservation.final_directory}"
        )
    lifecycle_conflicts = _existing_lifecycle_artifacts(
        reservation.inprogress_directory
    )
    if lifecycle_conflicts:
        raise RunAlreadyExistsError(
            "In-progress run already contains reserved lifecycle artifacts: "
            + ", ".join(str(path) for path in lifecycle_conflicts)
        )
    terminal_details = {} if details is None else dict(details)
    try:
        _canonical_json_bytes(terminal_details)
    except (TypeError, ValueError) as error:
        raise ValueError("Terminal details must be JSON serializable") from error

    terminal_record = reservation.inprogress_directory / f"{status}.json"
    finalize_started = {
        "schema_version": 1,
        "event": "FINALIZE_STARTED",
        "terminal_status": status,
        "run_id": reservation.run_id,
        "run_basename": reservation.basename,
        "reservation_id": reservation.reservation_id,
        "reservation_sha256": reservation.reservation_sha256,
        **_terminal_timestamps(),
    }
    _write_exclusive(
        reservation.inprogress_directory / FINALIZE_STARTED_FILENAME,
        _canonical_json_bytes(finalize_started),
    )
    payload_entries = _payload_entries(reservation.inprogress_directory)
    manifest_payload = _payload_manifest(reservation, entries=payload_entries)
    manifest_bytes = _canonical_json_bytes(manifest_payload)
    payload_manifest_sha256 = _sha256_bytes(manifest_bytes)
    _write_exclusive(
        reservation.inprogress_directory / PAYLOAD_MANIFEST_FILENAME,
        manifest_bytes,
    )
    if _payload_entries(reservation.inprogress_directory) != payload_entries:
        raise ReservationIntegrityError(
            "Run payload changed while finalization was sealing its manifest"
        )
    terminal_payload = {
        "schema_version": 2,
        "event": status,
        "run_id": reservation.run_id,
        "run_basename": reservation.basename,
        "reservation_id": reservation.reservation_id,
        "reservation_integrity_verified": True,
        "payload_manifest": PAYLOAD_MANIFEST_FILENAME,
        "payload_manifest_sha256": payload_manifest_sha256,
        "payload_file_count": len(payload_entries),
        "terminal_status_scope": (
            "engineering_run_lifecycle_only_not_scientific_success"
        ),
        **_terminal_timestamps(),
        "reservation": {
            "reservation_id": reservation.reservation_id,
            "directory": str(reservation.reservation_directory),
            "run_started_record": str(reservation.started_record),
            "sha256": reservation.reservation_sha256,
            "run_started": started_payload,
        },
        "details": terminal_details,
    }
    terminal_bytes = _canonical_json_bytes(terminal_payload)
    expected_terminal_sha256 = _sha256_bytes(terminal_bytes)
    _write_exclusive(terminal_record, terminal_bytes)
    publish_directory(
        reservation.inprogress_directory,
        reservation.final_directory,
    )
    published_terminal_record = reservation.final_directory / terminal_record.name
    if (
        published_terminal_record.is_symlink()
        or not published_terminal_record.is_file()
    ):
        raise ReservationIntegrityError(
            "Published terminal marker is missing, non-regular, or a symlink: "
            f"{published_terminal_record}"
        )
    actual_terminal_sha256 = _sha256_bytes(published_terminal_record.read_bytes())
    if actual_terminal_sha256 != expected_terminal_sha256:
        raise ReservationIntegrityError(
            "Published terminal marker hash mismatch: "
            f"expected={expected_terminal_sha256}, actual={actual_terminal_sha256}"
        )
    verify_finalized_run(reservation.final_directory)
    return published_terminal_record
