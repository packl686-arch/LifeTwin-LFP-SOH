"""Build an authenticated replacement receipt for the LifeTwin V2 methods.

This builder is deliberately separate from the scientific protocol and source
gate state.  It runs only a fixed engineering verification matrix, hashes an
explicit allowlist after verification, validates the prospective receipt chain
through a temporary pointer, writes an external trust anchor, and replaces the
mutable CURRENT pointer as its final filesystem mutation.

Running this script does not authorize data access, model fitting, scoring, or
any increase in scientific evidence.  The production entry point is intentionally
not invoked by its own unit tests.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import platform
import re
import stat
import subprocess
import tempfile
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path, PurePosixPath
from typing import Callable, Mapping, Sequence

from lifetwin.experiments.engineering_receipt import (
    AUTHENTICATED_POINTER_INTERPRETATION,
    AUTHENTICATED_REPLACEMENT_STATUS,
    NO_CURRENT_STATUS,
    POINTER_SCHEMA,
    RECEIPT_INTERPRETATION,
    REPLACEMENT_RECEIPT_SCHEMA,
    EngineeringReceiptValidationError,
    sha256_regular_file,
    validate_engineering_receipt_pointer,
)


TRUST_ANCHOR_SCHEMA = "lifetwin.engineering_receipt_external_trust_anchor.v1"
VERIFICATION_SUMMARY_SCHEMA = "lifetwin.v2_method_foundation_verification_summary.v1"
TRUST_ANCHOR_INTERPRETATION = (
    "This caller-held trust anchor authenticates the designated CURRENT pointer "
    "bytes and their transitive engineering receipt chain only. It is not "
    "scientific evidence."
)
SUMMARY_INTERPRETATION = (
    "Commands and counts in this summary establish engineering consistency only. "
    "They do not establish endpoint validity, model performance, source "
    "transportability, holdout confirmation, or JCR-Q1 readiness."
)

PRODUCTION_PRIOR_POINTER_SHA256 = (
    "591bd1649d46fa45fa99721bffec5ab977dd8517fcd8a7f3ee190323cd44da09"
)
PRODUCTION_CURRENT_POINTER = (
    "research/early_cycle_shift/q1_v2_outputs/"
    "V2_METHOD_FOUNDATION_ENGINEERING_RECEIPT_CURRENT_POINTER.json"
)
PRODUCTION_RECEIPT = (
    "research/early_cycle_shift/q1_v2_outputs/"
    "V2_METHOD_FOUNDATION_ENGINEERING_RECEIPT_V2_20260824.json"
)
PRODUCTION_SUMMARY = (
    "research/early_cycle_shift/q1_v2_outputs/"
    "V2_METHOD_FOUNDATION_VERIFICATION_SUMMARY_V2_20260824.json"
)
PRODUCTION_POINTER_SNAPSHOT = (
    "research/early_cycle_shift/q1_v2_outputs/"
    "V2_METHOD_FOUNDATION_NO_CURRENT_POINTER_SNAPSHOT_V2_20260824.json"
)
PRODUCTION_TRUST_ANCHOR = (
    "research/early_cycle_shift/q1_v2_outputs/"
    "V2_METHOD_FOUNDATION_ENGINEERING_RECEIPT_TRUST_ANCHOR_V2_20260824.json"
)

PRODUCTION_IMPLEMENTATION_PATHS = (
    "src/lifetwin/evaluation/interval_survival_scoring.py",
    "src/lifetwin/evaluation/interval_time_origin.py",
    "src/lifetwin/evaluation/interval_survival_v3.py",
    "src/lifetwin/models/survival_baselines_v2.py",
    "src/lifetwin/models/interval_discrete_time.py",
    "src/lifetwin/data/multi_source_left_truncation.py",
    "src/lifetwin/experiments/run_reservation.py",
    "src/lifetwin/experiments/engineering_receipt.py",
    "src/lifetwin/evaluation/selective_identifiability_v2.py",
    "scripts/build_v2_method_foundation_engineering_receipt_v2.py",
)
PRODUCTION_TEST_PATHS = (
    "tests/test_interval_survival_scoring.py",
    "tests/test_interval_time_origin.py",
    "tests/test_interval_survival_v3.py",
    "tests/test_interval_survival_a5.py",
    "tests/test_interval_endpoint_left_truncation_a30.py",
    "tests/test_survival_baselines_v2_a4.py",
    "tests/test_interval_discrete_time.py",
    "tests/test_multi_source_left_truncation.py",
    "tests/test_run_reservation.py",
    "tests/test_engineering_receipt.py",
    "tests/test_selective_identifiability_v2.py",
    "tests/test_build_v2_method_foundation_engineering_receipt_v2.py",
)
PRODUCTION_STATIC_ARTIFACT_PATHS = (
    "research/early_cycle_shift/"
    "V2_MODEL_BASELINE_AND_INTERVAL_EVALUATION_READINESS_20260824.md",
    "research/early_cycle_shift/"
    "V2_PRIMARY_METHOD_CLAIM_AND_ABLATION_CANDIDATE_V0_20260824.md",
    # Immutable A4 history is authenticated as a regression artifact, rather
    # than being confused with the forward V3 implementation role.
    "src/lifetwin/evaluation/interval_survival.py",
    "tests/test_interval_survival_evaluation_v2_a4.py",
    "research/early_cycle_shift/q1_protocol_v2/"
    "INTERVAL_SURVIVAL_IMPLEMENTATION_LOCK_V2_1_A4_20260824.json",
    "research/early_cycle_shift/q1_protocol_v2/"
    "INTERVAL_SURVIVAL_IMPLEMENTATION_LOCK_V2_1_A4_RECEIPT.json",
)
PRODUCTION_PYTEST_PATHS = (
    *PRODUCTION_TEST_PATHS,
    # This historical regression remains executable while its bytes are
    # authenticated in the artifact role to avoid duplicate receipt paths.
    "tests/test_interval_survival_evaluation_v2_a4.py",
)


class EngineeringReceiptBuildError(RuntimeError):
    """Raised when the builder fails closed before CURRENT is replaced."""


@dataclass(frozen=True)
class CommandResult:
    """A completed verification command and its captured evidence."""

    argv: tuple[str, ...]
    started_at: str
    finished_at: str
    exit_code: int
    stdout: str
    stderr: str


@dataclass(frozen=True)
class ReceiptBuildConfig:
    """Explicit immutable inputs and outputs for one replacement receipt."""

    current_pointer_path: str
    expected_prior_pointer_sha256: str
    receipt_path: str
    verification_summary_path: str
    prior_pointer_snapshot_path: str
    external_trust_anchor_path: str
    implementation_paths: tuple[str, ...]
    test_paths: tuple[str, ...]
    static_artifact_paths: tuple[str, ...]
    pytest_paths: tuple[str, ...]
    python_command: str = ".venv/Scripts/python.exe"


CommandRunner = Callable[[Path, tuple[str, ...]], CommandResult]
Clock = Callable[[], datetime]


def _now() -> datetime:
    return datetime.now().astimezone()


def _iso(clock: Clock) -> str:
    value = clock()
    if value.tzinfo is None or value.utcoffset() is None:
        raise EngineeringReceiptBuildError("clock must return timezone-aware values")
    return value.isoformat()


def _json_bytes(payload: Mapping[str, object]) -> bytes:
    return (
        json.dumps(payload, indent=2, ensure_ascii=False, sort_keys=False) + "\n"
    ).encode("utf-8")


def _sha256_bytes(payload: bytes) -> str:
    return hashlib.sha256(payload).hexdigest()


def _canonical_relative(value: str, label: str) -> PurePosixPath:
    if not isinstance(value, str) or not value or "\\" in value:
        raise EngineeringReceiptBuildError(
            f"{label} must be a nonempty POSIX workspace-relative path"
        )
    pure = PurePosixPath(value)
    if (
        pure.is_absolute()
        or pure.as_posix() != value
        or any(part in {"", ".", ".."} for part in pure.parts)
    ):
        raise EngineeringReceiptBuildError(
            f"{label} is not a canonical workspace-relative path: {value!r}"
        )
    return pure


def _workspace_path(root: Path, value: str, label: str) -> Path:
    pure = _canonical_relative(value, label)
    candidate = root.joinpath(*pure.parts)
    try:
        candidate.resolve(strict=False).relative_to(root)
    except ValueError as error:
        raise EngineeringReceiptBuildError(
            f"{label} resolves outside the workspace: {value!r}"
        ) from error
    return candidate


def _regular_input(root: Path, value: str, label: str) -> Path:
    candidate = _workspace_path(root, value, label)
    current = root
    for part in _canonical_relative(value, label).parts:
        current = current / part
        if not os.path.lexists(current):
            raise EngineeringReceiptBuildError(f"{label} is missing: {value}")
        if current.is_symlink():
            raise EngineeringReceiptBuildError(f"{label} traverses a symlink: {value}")
    if not stat.S_ISREG(candidate.lstat().st_mode):
        raise EngineeringReceiptBuildError(f"{label} is not a regular file: {value}")
    return candidate


def _require_absent_output(root: Path, value: str, label: str) -> Path:
    target = _workspace_path(root, value, label)
    if os.path.lexists(target):
        raise EngineeringReceiptBuildError(
            f"refusing to overwrite existing {label}: {value}"
        )
    return target


def _write_new_atomic_bytes(path: Path, payload: bytes) -> None:
    """Publish immutable bytes without exposing a partially written target."""

    path.parent.mkdir(parents=True, exist_ok=True)
    if os.path.lexists(path):
        raise EngineeringReceiptBuildError(f"refusing to overwrite {path}")
    descriptor, temporary_name = tempfile.mkstemp(
        prefix=f".{path.name}.", suffix=".tmp", dir=path.parent
    )
    temporary = Path(temporary_name)
    try:
        with os.fdopen(descriptor, "wb") as stream:
            stream.write(payload)
            stream.flush()
            os.fsync(stream.fileno())
        try:
            os.link(temporary, path)
        except FileExistsError as error:
            raise EngineeringReceiptBuildError(
                f"refusing to overwrite {path}"
            ) from error
        except OSError as error:
            raise EngineeringReceiptBuildError(
                f"could not atomically publish immutable output {path}: {error}"
            ) from error
    finally:
        temporary.unlink(missing_ok=True)


def _atomic_replace_pointer(path: Path, payload: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    descriptor, temporary_name = tempfile.mkstemp(
        prefix=f".{path.name}.", suffix=".replacement", dir=path.parent
    )
    temporary = Path(temporary_name)
    try:
        with os.fdopen(descriptor, "wb") as stream:
            stream.write(payload)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temporary, path)
    finally:
        temporary.unlink(missing_ok=True)


def _default_command_runner(root: Path, argv: tuple[str, ...]) -> CommandResult:
    started_at = _now().isoformat()
    command = list(argv)
    executable = Path(command[0])
    if not executable.is_absolute():
        command[0] = str(_regular_input(root, command[0], "Python executable"))
    completed = subprocess.run(
        command,
        cwd=root,
        check=False,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    return CommandResult(
        argv=argv,
        started_at=started_at,
        finished_at=_now().isoformat(),
        exit_code=completed.returncode,
        stdout=completed.stdout,
        stderr=completed.stderr,
    )


def _production_commands(config: ReceiptBuildConfig) -> tuple[tuple[str, ...], ...]:
    ruff_paths = tuple(
        dict.fromkeys((*config.implementation_paths, *config.test_paths))
    )
    pytest_command = (
        config.python_command,
        "-m",
        "pytest",
        "-q",
        *config.pytest_paths,
    )
    explicit_basetemp = os.environ.get("LIFETWIN_PYTEST_BASETEMP")
    if explicit_basetemp:
        pytest_command = (*pytest_command, "--basetemp", explicit_basetemp)
    return (
        pytest_command,
        (config.python_command, "-m", "ruff", "check", *ruff_paths),
        (
            config.python_command,
            "-m",
            "ruff",
            "format",
            "--check",
            *ruff_paths,
        ),
    )


def _pytest_counts(result: CommandResult) -> dict[str, int]:
    combined = f"{result.stdout}\n{result.stderr}"
    passed_matches = re.findall(r"(?<!\d)(\d+) passed\b", combined)
    skipped_matches = re.findall(r"(?<!\d)(\d+) skipped\b", combined)
    if not passed_matches:
        raise EngineeringReceiptBuildError(
            "pytest succeeded but its passed count could not be parsed"
        )
    return {
        "passed": int(passed_matches[-1]),
        "skipped": int(skipped_matches[-1]) if skipped_matches else 0,
    }


def _parse_aware_timestamp(value: str, label: str) -> datetime:
    if not isinstance(value, str) or not value:
        raise EngineeringReceiptBuildError(f"{label} timestamp is missing")
    normalized = value[:-1] + "+00:00" if value.endswith("Z") else value
    try:
        parsed = datetime.fromisoformat(normalized)
    except ValueError as error:
        raise EngineeringReceiptBuildError(
            f"{label} is not an ISO-8601 timestamp"
        ) from error
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        raise EngineeringReceiptBuildError(
            f"{label} must include an explicit UTC offset"
        )
    return parsed


def _authenticated_entry(root: Path, relative: str) -> dict[str, object]:
    path = _regular_input(root, relative, "authenticated file")
    return {
        "path": relative,
        "size_bytes": path.stat().st_size,
        "sha256": sha256_regular_file(path),
    }


def _generated_entry(relative: str, payload: bytes) -> dict[str, object]:
    return {
        "path": relative,
        "size_bytes": len(payload),
        "sha256": _sha256_bytes(payload),
    }


def _validate_unique_allowlist(config: ReceiptBuildConfig) -> None:
    roles = {
        "implementation": config.implementation_paths,
        "test": config.test_paths,
        "artifact": config.static_artifact_paths,
    }
    seen: dict[str, str] = {}
    for role, entries in roles.items():
        if not entries:
            raise EngineeringReceiptBuildError(f"{role} allowlist must not be empty")
        if len(entries) != len(set(entries)):
            raise EngineeringReceiptBuildError(
                f"duplicate path inside {role} allowlist"
            )
        for relative in entries:
            _canonical_relative(relative, f"{role} allowlist")
            if relative in seen:
                raise EngineeringReceiptBuildError(
                    f"path appears in both {seen[relative]} and {role}: {relative}"
                )
            seen[relative] = role
    missing_from_test_role = set(config.pytest_paths).difference(
        {*config.test_paths, *config.static_artifact_paths}
    )
    if missing_from_test_role:
        raise EngineeringReceiptBuildError(
            "pytest path is not authenticated as test/artifact: "
            f"{sorted(missing_from_test_role)}"
        )


def production_config() -> ReceiptBuildConfig:
    """Return the fixed production allowlist and output contract."""

    return ReceiptBuildConfig(
        current_pointer_path=PRODUCTION_CURRENT_POINTER,
        expected_prior_pointer_sha256=PRODUCTION_PRIOR_POINTER_SHA256,
        receipt_path=PRODUCTION_RECEIPT,
        verification_summary_path=PRODUCTION_SUMMARY,
        prior_pointer_snapshot_path=PRODUCTION_POINTER_SNAPSHOT,
        external_trust_anchor_path=PRODUCTION_TRUST_ANCHOR,
        implementation_paths=PRODUCTION_IMPLEMENTATION_PATHS,
        test_paths=PRODUCTION_TEST_PATHS,
        static_artifact_paths=PRODUCTION_STATIC_ARTIFACT_PATHS,
        pytest_paths=PRODUCTION_PYTEST_PATHS,
    )


def build_replacement_engineering_receipt(
    workspace_root: Path,
    *,
    config: ReceiptBuildConfig,
    command_runner: CommandRunner = _default_command_runner,
    clock: Clock = _now,
) -> dict[str, object]:
    """Build one immutable receipt chain and replace CURRENT only on success."""

    root_input = Path(workspace_root)
    if root_input.is_symlink() or not root_input.is_dir():
        raise EngineeringReceiptBuildError("workspace root must be a real directory")
    root = root_input.resolve(strict=True)
    _validate_unique_allowlist(config)

    expected_prior_sha = config.expected_prior_pointer_sha256
    if not re.fullmatch(r"[0-9a-f]{64}", expected_prior_sha):
        raise EngineeringReceiptBuildError(
            "expected prior pointer SHA-256 must be lowercase hexadecimal"
        )
    current_pointer = _regular_input(
        root, config.current_pointer_path, "current pointer"
    )
    prior_pointer_bytes = current_pointer.read_bytes()
    if _sha256_bytes(prior_pointer_bytes) != expected_prior_sha:
        raise EngineeringReceiptBuildError(
            "current pointer does not match the pinned no-current snapshot digest"
        )
    try:
        prior_validation = validate_engineering_receipt_pointer(
            root,
            current_pointer,
            trusted_pointer_sha256=expected_prior_sha,
        )
    except EngineeringReceiptValidationError as error:
        raise EngineeringReceiptBuildError(
            f"prior no-current pointer is invalid: {error}"
        ) from error
    if prior_validation["current_receipt_status"] != NO_CURRENT_STATUS:
        raise EngineeringReceiptBuildError(
            "builder requires the pinned no-current receipt pointer"
        )

    receipt_path = _require_absent_output(root, config.receipt_path, "receipt")
    summary_path = _require_absent_output(
        root, config.verification_summary_path, "verification summary"
    )
    snapshot_path = _require_absent_output(
        root, config.prior_pointer_snapshot_path, "pointer snapshot"
    )
    anchor_path = _require_absent_output(
        root, config.external_trust_anchor_path, "external trust anchor"
    )

    for role, relative_paths in (
        ("implementation", config.implementation_paths),
        ("test", config.test_paths),
        ("artifact", config.static_artifact_paths),
    ):
        for relative in relative_paths:
            _regular_input(root, relative, f"{role} allowlisted file")

    commands = _production_commands(config)
    command_results: list[CommandResult] = []
    prior_finished_at: datetime | None = None
    for argv in commands:
        result = command_runner(root, argv)
        if result.argv != argv:
            raise EngineeringReceiptBuildError(
                "command runner returned evidence for a different argv"
            )
        started_at = _parse_aware_timestamp(result.started_at, "command started_at")
        finished_at = _parse_aware_timestamp(result.finished_at, "command finished_at")
        if finished_at < started_at:
            raise EngineeringReceiptBuildError("command finished before it started")
        if prior_finished_at is not None and started_at < prior_finished_at:
            raise EngineeringReceiptBuildError(
                "verification command timestamps are not sequential"
            )
        prior_finished_at = finished_at
        command_results.append(result)
        if result.exit_code != 0:
            raise EngineeringReceiptBuildError(
                f"verification command failed ({result.exit_code}): {' '.join(argv)}"
            )
    pytest_counts = _pytest_counts(command_results[0])
    verification_finished_at = command_results[-1].finished_at
    summary_payload: dict[str, object] = {
        "schema_version": VERIFICATION_SUMMARY_SCHEMA,
        "verification_finished_at": verification_finished_at,
        "classification": "engineering_verification_only_not_scientific_evidence",
        "environment": {
            "python_executable": config.python_command,
            "python_version": platform.python_version(),
            "python_implementation": platform.python_implementation(),
            "platform": platform.platform(),
            "working_directory": ".",
        },
        "commands": [
            {
                "argv": list(result.argv),
                "started_at": result.started_at,
                "finished_at": result.finished_at,
                "exit_code": result.exit_code,
                "stdout": result.stdout,
                "stderr": result.stderr,
            }
            for result in command_results
        ],
        "pytest_counts": pytest_counts,
        "all_commands_succeeded": True,
        "scientific_evidence_increased": False,
        "mandatory_interpretation_boundary": SUMMARY_INTERPRETATION,
    }
    summary_bytes = _json_bytes(summary_payload)

    authenticated_files = {
        "implementation": [
            _authenticated_entry(root, relative)
            for relative in config.implementation_paths
        ],
        "test": [
            _authenticated_entry(root, relative) for relative in config.test_paths
        ],
        "artifact": [
            *(
                _authenticated_entry(root, relative)
                for relative in config.static_artifact_paths
            ),
            _generated_entry(config.verification_summary_path, summary_bytes),
            _generated_entry(config.prior_pointer_snapshot_path, prior_pointer_bytes),
        ],
    }
    hash_computed_at = _iso(clock)
    receipt_time = _iso(clock)
    if _parse_aware_timestamp(hash_computed_at, "hash_computed_at") < (
        _parse_aware_timestamp(verification_finished_at, "verification_finished_at")
    ):
        raise EngineeringReceiptBuildError(
            "authenticated-file hashing cannot predate verification completion"
        )
    if _parse_aware_timestamp(receipt_time, "receipt_time") < (
        _parse_aware_timestamp(hash_computed_at, "hash_computed_at")
    ):
        raise EngineeringReceiptBuildError(
            "receipt_time cannot predate authenticated-file hashing"
        )
    receipt_payload: dict[str, object] = {
        "schema_version": REPLACEMENT_RECEIPT_SCHEMA,
        "receipt_time": receipt_time,
        "test_finished_at": verification_finished_at,
        "hash_computed_at": hash_computed_at,
        "classification": "engineering_traceability_only_not_scientific_evidence",
        "authenticated_files": authenticated_files,
        "scientific_evidence_boundary": {
            "engineering_traceability_only": True,
            "scientific_evidence_increased": False,
            "development_family_count_increment": 0,
            "holdout_family_count_increment": 0,
        },
        "mandatory_interpretation_boundary": RECEIPT_INTERPRETATION,
    }
    receipt_bytes = _json_bytes(receipt_payload)
    receipt_sha = _sha256_bytes(receipt_bytes)

    anchor_recorded_at = _iso(clock)
    pointer_updated_at = _iso(clock)
    prior_pointer_payload = json.loads(prior_pointer_bytes.decode("utf-8"))
    pointer_payload: dict[str, object] = {
        "schema_version": POINTER_SCHEMA,
        "updated_at": pointer_updated_at,
        "current_receipt_status": AUTHENTICATED_REPLACEMENT_STATUS,
        "supersession_record": prior_pointer_payload["supersession_record"],
        "superseded_receipt": prior_pointer_payload["superseded_receipt"],
        "replacement_receipt": {
            "path": config.receipt_path,
            "sha256": receipt_sha,
        },
        "mandatory_interpretation": AUTHENTICATED_POINTER_INTERPRETATION,
    }
    pointer_bytes = _json_bytes(pointer_payload)
    pointer_sha = _sha256_bytes(pointer_bytes)
    anchor_payload: dict[str, object] = {
        "schema_version": TRUST_ANCHOR_SCHEMA,
        "recorded_at": anchor_recorded_at,
        "classification": "external_engineering_pointer_trust_anchor_only",
        "authenticated_current_pointer": {
            "path": config.current_pointer_path,
            "sha256": pointer_sha,
        },
        "replacement_receipt": {
            "path": config.receipt_path,
            "sha256": receipt_sha,
        },
        "prior_no_current_pointer_snapshot": {
            "path": config.prior_pointer_snapshot_path,
            "sha256": expected_prior_sha,
        },
        "scientific_evidence_increased": False,
        "mandatory_interpretation": TRUST_ANCHOR_INTERPRETATION,
    }
    anchor_bytes = _json_bytes(anchor_payload)

    _write_new_atomic_bytes(snapshot_path, prior_pointer_bytes)
    _write_new_atomic_bytes(summary_path, summary_bytes)
    _write_new_atomic_bytes(receipt_path, receipt_bytes)

    temporary_pointer = current_pointer.parent / (
        f".{current_pointer.name}.prospective-{os.getpid()}"
    )
    if os.path.lexists(temporary_pointer):
        raise EngineeringReceiptBuildError(
            f"temporary validation pointer already exists: {temporary_pointer}"
        )
    try:
        _write_new_atomic_bytes(temporary_pointer, pointer_bytes)
        validate_engineering_receipt_pointer(
            root,
            temporary_pointer,
            trusted_pointer_sha256=pointer_sha,
        )
    except EngineeringReceiptValidationError as error:
        raise EngineeringReceiptBuildError(
            f"prospective authenticated pointer validation failed: {error}"
        ) from error
    finally:
        temporary_pointer.unlink(missing_ok=True)

    # The caller-pinned prior pointer must still be unchanged immediately before
    # publication.  A concurrent state change fails closed rather than being lost.
    if current_pointer.read_bytes() != prior_pointer_bytes:
        raise EngineeringReceiptBuildError(
            "current pointer changed during verification; refusing replacement"
        )

    # The trust anchor must exist before CURRENT changes.  The pointer replacement
    # below is intentionally the final filesystem mutation in this function.
    _write_new_atomic_bytes(anchor_path, anchor_bytes)
    _atomic_replace_pointer(current_pointer, pointer_bytes)
    return {
        "build_status": "completed",
        "current_pointer_path": config.current_pointer_path,
        "current_pointer_sha256": pointer_sha,
        "receipt_path": config.receipt_path,
        "receipt_sha256": receipt_sha,
        "external_trust_anchor_path": config.external_trust_anchor_path,
        "authenticated_file_count": sum(
            len(entries) for entries in authenticated_files.values()
        ),
        "pytest_passed": pytest_counts["passed"],
        "pytest_skipped": pytest_counts["skipped"],
        "scientific_evidence_increased": False,
    }


def validate_external_trust_anchor(
    workspace_root: Path,
    anchor_path: Path,
) -> dict[str, object]:
    """Validate an external anchor and its transitive CURRENT receipt chain."""

    root = Path(workspace_root).resolve(strict=True)
    try:
        relative_anchor = Path(anchor_path).resolve(strict=True).relative_to(root)
    except ValueError as error:
        raise EngineeringReceiptBuildError(
            "trust anchor is outside workspace"
        ) from error
    anchor_file = _regular_input(
        root, PurePosixPath(*relative_anchor.parts).as_posix(), "trust anchor"
    )
    try:
        anchor = json.loads(anchor_file.read_text(encoding="utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as error:
        raise EngineeringReceiptBuildError(
            "trust anchor is not valid UTF-8 JSON"
        ) from error
    expected_keys = {
        "schema_version",
        "recorded_at",
        "classification",
        "authenticated_current_pointer",
        "replacement_receipt",
        "prior_no_current_pointer_snapshot",
        "scientific_evidence_increased",
        "mandatory_interpretation",
    }
    if not isinstance(anchor, dict) or set(anchor) != expected_keys:
        raise EngineeringReceiptBuildError("trust anchor keys differ from contract")
    if anchor["schema_version"] != TRUST_ANCHOR_SCHEMA:
        raise EngineeringReceiptBuildError("trust anchor schema differs")
    if anchor["classification"] != "external_engineering_pointer_trust_anchor_only":
        raise EngineeringReceiptBuildError("trust anchor classification differs")
    if anchor["scientific_evidence_increased"] is not False:
        raise EngineeringReceiptBuildError(
            "trust anchor cannot increase science evidence"
        )
    if anchor["mandatory_interpretation"] != TRUST_ANCHOR_INTERPRETATION:
        raise EngineeringReceiptBuildError("trust anchor interpretation differs")
    pointer = anchor["authenticated_current_pointer"]
    receipt = anchor["replacement_receipt"]
    snapshot = anchor["prior_no_current_pointer_snapshot"]
    for label, item in (
        ("pointer", pointer),
        ("receipt", receipt),
        ("snapshot", snapshot),
    ):
        if not isinstance(item, dict) or set(item) != {"path", "sha256"}:
            raise EngineeringReceiptBuildError(f"trust anchor {label} entry differs")
        if not isinstance(item["sha256"], str) or not re.fullmatch(
            r"[0-9a-f]{64}", item["sha256"]
        ):
            raise EngineeringReceiptBuildError(
                f"trust anchor {label} digest is invalid"
            )
        target = _regular_input(root, item["path"], f"trust anchor {label}")
        if sha256_regular_file(target) != item["sha256"]:
            raise EngineeringReceiptBuildError(f"trust anchor {label} digest mismatch")
    try:
        validation = validate_engineering_receipt_pointer(
            root,
            _workspace_path(root, pointer["path"], "anchored pointer"),
            trusted_pointer_sha256=pointer["sha256"],
        )
    except EngineeringReceiptValidationError as error:
        raise EngineeringReceiptBuildError(
            f"anchored pointer chain is invalid: {error}"
        ) from error
    replacement = validation.get("replacement", {})
    if replacement.get("receipt_path") != receipt["path"]:
        raise EngineeringReceiptBuildError("anchor and pointer receipt paths differ")
    if replacement.get("receipt_sha256") != receipt["sha256"]:
        raise EngineeringReceiptBuildError("anchor and pointer receipt digests differ")
    return {
        "validation_status": "passed",
        "engineering_traceability_authenticated": True,
        "scientific_evidence_increased": False,
        "current_pointer_sha256": pointer["sha256"],
        "receipt_sha256": receipt["sha256"],
        "authenticated_file_count": validation["authenticated_file_count"],
        "mandatory_interpretation": RECEIPT_INTERPRETATION,
    }


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--workspace-root",
        type=Path,
        default=Path(__file__).resolve().parents[1],
    )
    args = parser.parse_args(argv)
    result = build_replacement_engineering_receipt(
        args.workspace_root,
        config=production_config(),
    )
    print(json.dumps(result, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
