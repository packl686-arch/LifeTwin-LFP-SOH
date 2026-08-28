"""Fail-closed candidate runner for a future effective Michigan A35R1 run.

Importing this module does not authorize or start source access.  The public
``execute_michigan_a35r1`` entry point requires a future effective A35R1
manifest plus a post-effective implementation lock.  It validates both before
irrevocably reserving the run ID, and it reserves the run before hashing or
opening either development input.
"""

from __future__ import annotations

from dataclasses import dataclass
import hashlib
import json
import os
from pathlib import Path
import re
from typing import Any, Mapping, Sequence

from lifetwin.data.michigan_p100_recertification_a35r1_candidate import (
    CAPACITY_REASON_EXPECTED_ELIGIBILITY,
    EXPECTED_ITT_CELL_COUNT,
    RUN_BASENAME,
    RUN_ID,
    SOURCE_FAMILY_ID,
    MichiganRecertificationCandidateResult,
    derive_reproducible_pseudonym_key,
    load_michigan_development_input,
    prefix_jsonl_bytes,
    recertify_michigan_development_input,
)
from lifetwin.experiments.run_reservation import (
    RunReservation,
    finalize_run,
    reserve_run,
    verify_finalized_run,
)


EFFECTIVE_MANIFEST_RELATIVE_PATH = Path(
    "research/early_cycle_shift/q1_protocol_v2/"
    "PROTOCOL_V2_1_A35R1_EFFECTIVE_MANIFEST.json"
)
PROTOCOL_CURRENT_POINTER_RELATIVE_PATH = Path(
    "research/early_cycle_shift/q1_protocol_v2/PROTOCOL_CURRENT_POINTER.json"
)
CURRENT_STATE_TRANSACTION_POINTER_RELATIVE_PATH = Path(
    "research/early_cycle_shift/q1_v2_outputs/CURRENT_STATE_TRANSACTION_POINTER.json"
)
CURRENT_RESEARCH_STATE_POINTER_RELATIVE_PATH = Path(
    "research/early_cycle_shift/q1_v2_outputs/CURRENT_RESEARCH_STATE_POINTER.json"
)
EXECUTION_STATUS_CURRENT_POINTER_RELATIVE_PATH = Path(
    "research/early_cycle_shift/q1_v2_outputs/EXECUTION_STATUS_CURRENT_POINTER.json"
)
ENDPOINT_RECERTIFICATION_CURRENT_POINTER_RELATIVE_PATH = Path(
    "research/early_cycle_shift/q1_v2_outputs/"
    "ENDPOINT_RECERTIFICATION_CURRENT_POINTER.json"
)
SOURCE_GATE_CURRENT_POINTER_RELATIVE_PATH = Path(
    "research/early_cycle_shift/q1_v2_outputs/SOURCE_GATE_CURRENT_POINTER.json"
)
CURRENT_STATUS_RELATIVE_PATH = Path("research/early_cycle_shift/CURRENT_STATUS.md")
ACTIVATION_LOCK_RELATIVE_PATH = Path(
    "research/early_cycle_shift/q1_v2_outputs/"
    ".A35R1_EFFECTIVE_ACTIVATION_TRANSACTION.lock"
)
PROTOCOL_WIDE_IMPLEMENTATION_LOCK_RELATIVE_PATH = Path(
    "research/early_cycle_shift/q1_protocol_v2/"
    "DEVELOPMENT_P100_DELAYED_ENTRY_RECERTIFICATION_IMPLEMENTATION_LOCK_"
    "A35R1_20260825.json"
)
IMPLEMENTATION_LOCK_RELATIVE_PATH = Path(
    "research/early_cycle_shift/q1_protocol_v2/"
    "MICHIGAN_P100_RECERTIFICATION_IMPLEMENTATION_LOCK_A35R1_20260825.json"
)
IMPLEMENTATION_LOCK_RECEIPT_RELATIVE_PATH = Path(
    "research/early_cycle_shift/q1_protocol_v2/"
    "MICHIGAN_P100_RECERTIFICATION_IMPLEMENTATION_LOCK_A35R1_"
    "RECEIPT_20260825.json"
)
CAPACITY_INPUT_RELATIVE_PATH = Path(
    "research/early_cycle_shift/q1_v2_outputs/"
    "michigan_formation_qualification_v2_a1/"
    "capacity_observations_development_only.csv"
)
CELL_INPUT_RELATIVE_PATH = Path(
    "research/early_cycle_shift/q1_v2_outputs/"
    "michigan_formation_qualification_v2_a1/"
    "cell_qualification_development_only.csv"
)
CAPACITY_INPUT_SHA256 = (
    "016c2f813f276dfbb2d11b121a24cf324d66d1b10ee63338feba9f89e946bebe"
)
CELL_INPUT_SHA256 = "e27bbc1886b7397f0f81fc17760cf84bcebf0dce057f4d7f5cc7d73a4f4b994c"

ADAPTER_RELATIVE_PATH = Path(
    "src/lifetwin/data/michigan_p100_recertification_a35r1_candidate.py"
)
RUNNER_RELATIVE_PATH = Path(
    "src/lifetwin/experiments/michigan_p100_recertification_a35r1_candidate_run.py"
)
CLI_RELATIVE_PATH = Path("scripts/recertify_michigan_p100_a35r1_candidate.py")
IMPLEMENTATION_PATHS = (
    ADAPTER_RELATIVE_PATH,
    RUNNER_RELATIVE_PATH,
    CLI_RELATIVE_PATH,
)
TEST_PATHS = (
    Path("tests/test_michigan_p100_recertification_a35r1_candidate.py"),
    Path("tests/test_michigan_p100_recertification_a35r1_candidate_run.py"),
)
FROZEN_SYNTHETIC_TEST_BASETEMP = (
    "D:/LFPData/_lifetwin_pytest/michigan_a35r1_source_lock"
)
PRODUCER_REASON_EVIDENCE_RELATIVE_PATH = Path(
    "src/lifetwin/data/michigan_formation_qualification_v2.py"
)

WINDOWS_PATH_SAFETY_LIMIT = 240
EXPECTED_PROTOCOL_ID = "LIFETWIN_Q1_V2_1_A35R1_20260825"
EXPECTED_SOURCE_ORDER = (
    SOURCE_FAMILY_ID,
    "MATR_A123_FASTCHARGE",
    "UCONN_ISU_ILCC_AGING",
)
EXPECTED_CURRENT_FILE_PATHS = frozenset(
    {
        PROTOCOL_CURRENT_POINTER_RELATIVE_PATH.as_posix(),
        CURRENT_RESEARCH_STATE_POINTER_RELATIVE_PATH.as_posix(),
        EXECUTION_STATUS_CURRENT_POINTER_RELATIVE_PATH.as_posix(),
        ENDPOINT_RECERTIFICATION_CURRENT_POINTER_RELATIVE_PATH.as_posix(),
        CURRENT_STATUS_RELATIVE_PATH.as_posix(),
    }
)
_PLANNED_PAYLOAD_FILENAMES = (
    "prefix_inputs_development_only.jsonl",
    "cell_interval_endpoints_development_only.jsonl",
    "aggregate_recertification.json",
    "recertification_report.md",
    "recertification_manifest.json",
    "failure_report.json",
    "FINALIZE_STARTED.json",
    "PAYLOAD_MANIFEST.json",
    "COMPLETE.json",
    "FAILED.json",
)

_SHA256 = re.compile(r"[0-9a-f]{64}")


class MichiganA35R1ExecutionGateError(RuntimeError):
    """Raised before source access when future execution authority is absent."""


@dataclass(frozen=True)
class MichiganA35R1ExecutionAuthority:
    """Validated, post-effective authority needed to reserve one source run."""

    workspace_root: Path
    effective_manifest_path: Path
    effective_manifest_sha256: str
    effective_protocol_chain_sha256: str
    activation_commit_token: str
    protocol_current_pointer_sha256: str
    current_state_transaction_pointer_sha256: str
    implementation_lock_path: Path
    implementation_lock_sha256: str
    implementation_lock_receipt_path: Path
    implementation_lock_receipt_sha256: str
    implementation_bundle_sha256: str
    protocol_wide_implementation_lock_path: Path
    protocol_wide_implementation_lock_sha256: str
    capacity_input_path: Path
    capacity_input_sha256: str
    cell_input_path: Path
    cell_input_sha256: str


def _canonical_json_bytes(value: object) -> bytes:
    return (
        json.dumps(value, ensure_ascii=False, indent=2, sort_keys=True) + "\n"
    ).encode("utf-8")


def _sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def _require_regular_file(path: Path, *, label: str) -> None:
    if path.is_symlink() or not path.is_file():
        raise MichiganA35R1ExecutionGateError(
            f"{label} must be a regular non-symlink file"
        )


def _read_json(path: Path, *, label: str) -> Mapping[str, Any]:
    _require_regular_file(path, label=label)
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as error:
        raise MichiganA35R1ExecutionGateError(
            f"{label} is not valid UTF-8 JSON"
        ) from error
    if not isinstance(value, Mapping):
        raise MichiganA35R1ExecutionGateError(f"{label} must be a JSON object")
    return value


def _sha256_value(value: object, *, label: str) -> str:
    if not isinstance(value, str) or _SHA256.fullmatch(value) is None:
        raise MichiganA35R1ExecutionGateError(
            f"{label} must be 64 lowercase SHA-256 digits"
        )
    return value


def _safe_workspace_path(root: Path, relative: object, *, label: str) -> Path:
    if not isinstance(relative, str) or not relative:
        raise MichiganA35R1ExecutionGateError(f"{label} path must be nonempty")
    relative_path = Path(relative)
    if relative_path.is_absolute() or ".." in relative_path.parts:
        raise MichiganA35R1ExecutionGateError(
            f"{label} path must be a safe workspace-relative path"
        )
    resolved = (root / relative_path).resolve(strict=False)
    try:
        resolved.relative_to(root)
    except ValueError as error:
        raise MichiganA35R1ExecutionGateError(
            f"{label} path escapes the workspace"
        ) from error
    return resolved


def _implementation_bundle_sha256(entries: Sequence[Mapping[str, Any]]) -> str:
    canonical = [
        {"path": str(entry["path"]), "sha256": str(entry["sha256"])}
        for entry in entries
    ]
    return hashlib.sha256(
        json.dumps(canonical, sort_keys=True, separators=(",", ":")).encode("utf-8")
    ).hexdigest()


def _require_exact_hash_map(
    root: Path,
    value: object,
    *,
    label: str,
    exact_paths: frozenset[str] | None = None,
) -> dict[str, str]:
    if not isinstance(value, Mapping):
        raise MichiganA35R1ExecutionGateError(f"{label} must be a hash map")
    normalized: dict[str, str] = {}
    for raw_path, raw_hash in value.items():
        if not isinstance(raw_path, str):
            raise MichiganA35R1ExecutionGateError(f"{label} contains a non-string path")
        path = _safe_workspace_path(root, raw_path, label=label)
        _require_regular_file(path, label=label)
        recorded = _sha256_value(raw_hash, label=f"{label} hash")
        if _sha256_file(path) != recorded:
            raise MichiganA35R1ExecutionGateError(
                f"{label} file changed after the activation transaction"
            )
        normalized[Path(raw_path).as_posix()] = recorded
    if exact_paths is not None and frozenset(normalized) != exact_paths:
        raise MichiganA35R1ExecutionGateError(f"{label} path set drifted")
    return normalized


def _read_bound_current_state(
    root: Path,
    *,
    pointer_relative_path: Path,
    state_key: str,
    immutable_hashes: Mapping[str, str],
    label: str,
) -> Mapping[str, Any]:
    pointer = _read_json(root / pointer_relative_path, label=f"{label} pointer")
    state_name = pointer.get(state_key)
    if (
        not isinstance(state_name, str)
        or not state_name
        or Path(state_name).name != state_name
    ):
        raise MichiganA35R1ExecutionGateError(
            f"{label} pointer target must be one basename"
        )
    hashes = pointer.get("sha256")
    if not isinstance(hashes, Mapping) or state_name not in hashes:
        raise MichiganA35R1ExecutionGateError(
            f"{label} pointer does not bind its JSON state"
        )
    recorded = _sha256_value(hashes[state_name], label=f"{label} state hash")
    relative = Path("research/early_cycle_shift/q1_v2_outputs") / state_name
    state_path = root / relative
    _require_regular_file(state_path, label=f"{label} state")
    if _sha256_file(state_path) != recorded:
        raise MichiganA35R1ExecutionGateError(f"{label} state hash drifted")
    if immutable_hashes.get(relative.as_posix()) != recorded:
        raise MichiganA35R1ExecutionGateError(
            f"{label} state is not bound by the activation transaction"
        )
    return _read_json(state_path, label=f"{label} state")


def _validate_activation_transaction(
    root: Path,
    *,
    effective: Mapping[str, Any],
    effective_sha256: str,
    protocol_wide_lock_sha256: str,
) -> tuple[str, str, str, str]:
    """Prove the effective manifest was atomically activated, not just written."""

    activation_lock_path = root / ACTIVATION_LOCK_RELATIVE_PATH
    if os.path.lexists(activation_lock_path):
        raise MichiganA35R1ExecutionGateError(
            "persistent A35R1 activation lock requires manual review"
        )
    chain = _sha256_value(
        effective.get("effective_protocol_chain_sha256"),
        label="effective protocol chain",
    )
    token = _sha256_value(
        effective.get("activation_commit_token"),
        label="activation commit token",
    )
    if (
        effective.get("protocol_id") != EXPECTED_PROTOCOL_ID
        or effective.get(
            "activation_requires_matching_CURRENT_STATE_TRANSACTION_POINTER"
        )
        is not True
        or effective.get("activation_lock_path")
        != ACTIVATION_LOCK_RELATIVE_PATH.as_posix()
        or effective.get(
            "activation_lock_must_be_absent_for_effective_evidence_or_source_execution"
        )
        is not True
        or effective.get("standalone_manifest_is_not_activation_evidence") is not True
        or tuple(effective.get("fixed_source_order", ())) != EXPECTED_SOURCE_ORDER
        or not isinstance(effective.get("run_ids"), Mapping)
        or effective["run_ids"].get(SOURCE_FAMILY_ID) != RUN_ID
    ):
        raise MichiganA35R1ExecutionGateError(
            "effective manifest activation or fixed-order contract drifted"
        )

    protocol_pointer_path = root / PROTOCOL_CURRENT_POINTER_RELATIVE_PATH
    transaction_pointer_path = root / CURRENT_STATE_TRANSACTION_POINTER_RELATIVE_PATH
    protocol_pointer = _read_json(
        protocol_pointer_path, label="A35R1 protocol current pointer"
    )
    transaction_pointer = _read_json(
        transaction_pointer_path, label="A35R1 state transaction commit pointer"
    )
    protocol_pointer_sha256 = _sha256_file(protocol_pointer_path)
    transaction_pointer_sha256 = _sha256_file(transaction_pointer_path)

    if (
        protocol_pointer.get("effective_protocol_id") != EXPECTED_PROTOCOL_ID
        or protocol_pointer.get("effective_protocol_chain_sha256") != chain
        or protocol_pointer.get("effective_manifest")
        != EFFECTIVE_MANIFEST_RELATIVE_PATH.name
        or protocol_pointer.get("effective_manifest_sha256") != effective_sha256
        or protocol_pointer.get("implementation_lock")
        != PROTOCOL_WIDE_IMPLEMENTATION_LOCK_RELATIVE_PATH.name
        or protocol_pointer.get("implementation_lock_sha256")
        != protocol_wide_lock_sha256
        or protocol_pointer.get("activation_commit_token") != token
        or protocol_pointer.get(
            "activation_requires_matching_CURRENT_STATE_TRANSACTION_POINTER"
        )
        is not True
        or protocol_pointer.get("source_endpoint_recertification_execution_authorized")
        is not True
        or protocol_pointer.get("training_authorized") is not False
        or protocol_pointer.get("prediction_commitment_authorized") is not False
        or protocol_pointer.get("holdout_numeric_access_or_scoring_authorized")
        is not False
    ):
        raise MichiganA35R1ExecutionGateError(
            "PROTOCOL_CURRENT_POINTER does not activate the exact A35R1 chain"
        )
    if (
        transaction_pointer.get("schema_version")
        != "lifetwin.current_state_transaction_pointer.v1"
        or transaction_pointer.get("commit_status") != "committed"
        or transaction_pointer.get("commit_pointer_written_last") is not True
        or transaction_pointer.get("protocol_id") != EXPECTED_PROTOCOL_ID
        or transaction_pointer.get("effective_protocol_chain_sha256") != chain
        or transaction_pointer.get("activation_commit_token") != token
        or transaction_pointer.get("activation_lock_path")
        != ACTIVATION_LOCK_RELATIVE_PATH.as_posix()
        or transaction_pointer.get(
            "activation_lock_must_be_absent_for_effective_evidence_or_source_execution"
        )
        is not True
    ):
        raise MichiganA35R1ExecutionGateError(
            "CURRENT_STATE_TRANSACTION_POINTER is not the matching commit"
        )

    current_hashes = _require_exact_hash_map(
        root,
        transaction_pointer.get("current_files_sha256"),
        label="activation current-files",
        exact_paths=EXPECTED_CURRENT_FILE_PATHS,
    )
    if (
        current_hashes.get(PROTOCOL_CURRENT_POINTER_RELATIVE_PATH.as_posix())
        != protocol_pointer_sha256
    ):
        raise MichiganA35R1ExecutionGateError(
            "activation transaction does not bind PROTOCOL_CURRENT_POINTER"
        )
    source_pointer_path = root / SOURCE_GATE_CURRENT_POINTER_RELATIVE_PATH
    _require_regular_file(source_pointer_path, label="source-gate current pointer")
    if _sha256_file(source_pointer_path) != transaction_pointer.get(
        "source_gate_pointer_sha256"
    ):
        raise MichiganA35R1ExecutionGateError(
            "source-gate pointer changed after A35R1 activation"
        )

    transaction_name = transaction_pointer.get("transaction_manifest")
    if (
        not isinstance(transaction_name, str)
        or not transaction_name
        or Path(transaction_name).name != transaction_name
    ):
        raise MichiganA35R1ExecutionGateError(
            "activation transaction manifest must be one basename"
        )
    transaction_path = (
        root / "research/early_cycle_shift/q1_v2_outputs" / transaction_name
    )
    transaction = _read_json(transaction_path, label="activation transaction manifest")
    if _sha256_file(transaction_path) != transaction_pointer.get(
        "transaction_manifest_sha256"
    ):
        raise MichiganA35R1ExecutionGateError(
            "activation transaction manifest hash drifted"
        )
    if (
        transaction.get("transaction_status") != "prepared_payload_not_commit_marker"
        or transaction.get("protocol_id") != EXPECTED_PROTOCOL_ID
        or transaction.get("effective_protocol_chain_sha256") != chain
        or transaction.get("activation_commit_token") != token
        or transaction.get("activation_lock_path")
        != ACTIVATION_LOCK_RELATIVE_PATH.as_posix()
        or transaction.get(
            "activation_lock_must_be_absent_for_effective_evidence_or_source_execution"
        )
        is not True
        or transaction.get("commit_pointer_must_be_written_last") is not True
        or transaction.get("current_pointer_candidate_sha256") != current_hashes
    ):
        raise MichiganA35R1ExecutionGateError(
            "activation transaction manifest and commit pointer disagree"
        )
    immutable_hashes = _require_exact_hash_map(
        root,
        transaction.get("immutable_output_sha256"),
        label="activation immutable outputs",
    )
    if (
        immutable_hashes.get(EFFECTIVE_MANIFEST_RELATIVE_PATH.as_posix())
        != effective_sha256
        or immutable_hashes.get(
            PROTOCOL_WIDE_IMPLEMENTATION_LOCK_RELATIVE_PATH.as_posix()
        )
        != protocol_wide_lock_sha256
    ):
        raise MichiganA35R1ExecutionGateError(
            "activation transaction does not bind manifest and protocol-wide lock"
        )

    research_state = _read_bound_current_state(
        root,
        pointer_relative_path=CURRENT_RESEARCH_STATE_POINTER_RELATIVE_PATH,
        state_key="current_state_json",
        immutable_hashes=immutable_hashes,
        label="research",
    )
    execution_state = _read_bound_current_state(
        root,
        pointer_relative_path=EXECUTION_STATUS_CURRENT_POINTER_RELATIVE_PATH,
        state_key="current_status_json",
        immutable_hashes=immutable_hashes,
        label="execution",
    )
    endpoint_state = _read_bound_current_state(
        root,
        pointer_relative_path=ENDPOINT_RECERTIFICATION_CURRENT_POINTER_RELATIVE_PATH,
        state_key="current_status_json",
        immutable_hashes=immutable_hashes,
        label="endpoint",
    )
    if (
        research_state.get("effective_protocol_id") != EXPECTED_PROTOCOL_ID
        or research_state.get("effective_protocol_chain_sha256") != chain
        or research_state.get("state")
        != "A35R1_effective_development_recertification_ready_not_started"
        or research_state.get("in_flight_execution") is not None
        or research_state.get("next_fixed_source") != SOURCE_FAMILY_ID
    ):
        raise MichiganA35R1ExecutionGateError(
            "research state does not authorize Michigan as the next fixed source"
        )
    if (
        execution_state.get("effective_protocol_id") != EXPECTED_PROTOCOL_ID
        or execution_state.get("effective_protocol_chain_sha256") != chain
        or execution_state.get("execution_status") != "ready_not_started"
        or execution_state.get("in_flight_execution") is not None
        or tuple(execution_state.get("fixed_source_order", ())) != EXPECTED_SOURCE_ORDER
        or not isinstance(execution_state.get("run_ids"), Mapping)
        or execution_state["run_ids"].get(SOURCE_FAMILY_ID) != RUN_ID
    ):
        raise MichiganA35R1ExecutionGateError(
            "execution state does not retain the fixed Michigan-first order"
        )
    source_status = endpoint_state.get("source_status")
    if (
        endpoint_state.get("effective_protocol_id") != EXPECTED_PROTOCOL_ID
        or endpoint_state.get("effective_protocol_chain_sha256") != chain
        or not isinstance(source_status, Mapping)
        or source_status.get(SOURCE_FAMILY_ID) != "pending_not_started"
    ):
        raise MichiganA35R1ExecutionGateError(
            "endpoint state does not show Michigan pending and unstarted"
        )
    return chain, token, protocol_pointer_sha256, transaction_pointer_sha256


def validate_future_a35r1_michigan_authority(
    workspace_root: Path,
) -> MichiganA35R1ExecutionAuthority:
    """Validate a future effective chain and lock without source-data access.

    No Michigan CSV is opened or hashed here.  Their exact paths and historical
    development-release hashes are checked as decision-bearing lock metadata;
    actual input bytes are authenticated only after ``reserve_run`` succeeds.
    """

    root = workspace_root.resolve()
    if root.is_symlink() or not root.is_dir():
        raise MichiganA35R1ExecutionGateError(
            "workspace root must be a regular directory"
        )
    effective_path = root / EFFECTIVE_MANIFEST_RELATIVE_PATH
    protocol_wide_lock_path = root / PROTOCOL_WIDE_IMPLEMENTATION_LOCK_RELATIVE_PATH
    lock_path = root / IMPLEMENTATION_LOCK_RELATIVE_PATH
    effective = _read_json(effective_path, label="A35R1 effective manifest")
    _read_json(
        protocol_wide_lock_path,
        label="A35R1 protocol-wide implementation lock",
    )
    lock = _read_json(lock_path, label="A35R1 implementation lock")

    if effective.get("status") != "effective":
        raise MichiganA35R1ExecutionGateError("A35R1 protocol is not effective")
    if (
        effective.get("source_endpoint_recertification_execution_authorized")
        is not True
    ):
        raise MichiganA35R1ExecutionGateError(
            "effective A35R1 chain does not authorize endpoint recertification"
        )
    if effective.get("training_authorized") is not False:
        raise MichiganA35R1ExecutionGateError(
            "A35R1 effective manifest must keep training closed"
        )
    if (
        effective.get("prediction_commitment_authorized") is not False
        or effective.get("holdout_numeric_access_authorized") is not False
        or effective.get("holdout_scoring_authorized") is not False
    ):
        raise MichiganA35R1ExecutionGateError(
            "A35R1 effective manifest must keep prediction and holdout access closed"
        )
    effective_sha256 = _sha256_file(effective_path)
    protocol_wide_lock_sha256 = _sha256_file(protocol_wide_lock_path)
    (
        chain_sha256,
        activation_commit_token,
        protocol_current_pointer_sha256,
        current_state_transaction_pointer_sha256,
    ) = _validate_activation_transaction(
        root,
        effective=effective,
        effective_sha256=effective_sha256,
        protocol_wide_lock_sha256=protocol_wide_lock_sha256,
    )

    exact_lock_keys = {
        "schema_version",
        "status",
        "source_family_id",
        "execution_order",
        "run_id",
        "run_basename",
        "effective_protocol",
        "activation_transaction",
        "protocol_wide_implementation_lock",
        "implementation_files",
        "test_files",
        "implementation_bundle_sha256",
        "engineering_verification",
        "capacity_reason_taxonomy",
        "input_files",
        "execution_boundary",
    }
    if set(lock) != exact_lock_keys:
        raise MichiganA35R1ExecutionGateError(
            "A35R1 implementation lock field set drifted"
        )
    if lock.get("schema_version") != (
        "lifetwin.michigan_p100_recertification.a35r1.implementation_lock.v0.1"
    ):
        raise MichiganA35R1ExecutionGateError("implementation-lock schema drifted")
    if lock.get("status") != "locked_after_A35R1_effective_chain":
        raise MichiganA35R1ExecutionGateError(
            "implementation was not locked after the effective chain"
        )
    expected_scalars = {
        "source_family_id": SOURCE_FAMILY_ID,
        "execution_order": 1,
        "run_id": RUN_ID,
        "run_basename": RUN_BASENAME,
    }
    if any(lock.get(key) != value for key, value in expected_scalars.items()):
        raise MichiganA35R1ExecutionGateError("Michigan execution identity drifted")

    effective_binding = lock.get("effective_protocol")
    if not isinstance(effective_binding, Mapping) or set(effective_binding) != {
        "manifest_path",
        "manifest_sha256",
        "effective_protocol_chain_sha256",
    }:
        raise MichiganA35R1ExecutionGateError(
            "implementation lock effective-protocol binding drifted"
        )
    if effective_binding.get("manifest_path") != (
        EFFECTIVE_MANIFEST_RELATIVE_PATH.as_posix()
    ):
        raise MichiganA35R1ExecutionGateError("effective manifest path drifted")
    if effective_binding.get("manifest_sha256") != effective_sha256:
        raise MichiganA35R1ExecutionGateError("effective manifest hash drifted")
    if effective_binding.get("effective_protocol_chain_sha256") != chain_sha256:
        raise MichiganA35R1ExecutionGateError("effective chain binding drifted")

    activation_binding = lock.get("activation_transaction")
    expected_activation_binding = {
        "protocol_current_pointer_path": (
            PROTOCOL_CURRENT_POINTER_RELATIVE_PATH.as_posix()
        ),
        "protocol_current_pointer_sha256": protocol_current_pointer_sha256,
        "current_state_transaction_pointer_path": (
            CURRENT_STATE_TRANSACTION_POINTER_RELATIVE_PATH.as_posix()
        ),
        "current_state_transaction_pointer_sha256": (
            current_state_transaction_pointer_sha256
        ),
        "activation_commit_token": activation_commit_token,
        "effective_protocol_chain_sha256": chain_sha256,
        "next_fixed_source": SOURCE_FAMILY_ID,
    }
    if activation_binding != expected_activation_binding:
        raise MichiganA35R1ExecutionGateError(
            "source-specific lock does not bind the committed activation transaction"
        )

    protocol_wide_binding = lock.get("protocol_wide_implementation_lock")
    if not isinstance(protocol_wide_binding, Mapping) or set(protocol_wide_binding) != {
        "path",
        "sha256",
    }:
        raise MichiganA35R1ExecutionGateError(
            "source-specific lock protocol-wide binding drifted"
        )
    if (
        protocol_wide_binding.get("path")
        != (PROTOCOL_WIDE_IMPLEMENTATION_LOCK_RELATIVE_PATH.as_posix())
        or protocol_wide_binding.get("sha256") != protocol_wide_lock_sha256
    ):
        raise MichiganA35R1ExecutionGateError(
            "source-specific lock does not bind the protocol-wide lock"
        )

    implementation_files = lock.get("implementation_files")
    if not isinstance(implementation_files, list) or len(implementation_files) != len(
        IMPLEMENTATION_PATHS
    ):
        raise MichiganA35R1ExecutionGateError(
            "implementation lock must bind the exact three candidate files"
        )
    expected_paths = [path.as_posix() for path in IMPLEMENTATION_PATHS]
    actual_paths = [
        entry.get("path") if isinstance(entry, Mapping) else None
        for entry in implementation_files
    ]
    if actual_paths != expected_paths:
        raise MichiganA35R1ExecutionGateError(
            "implementation-file order or path set drifted"
        )
    checked_implementation_entries: list[dict[str, str]] = []
    for entry, expected_path in zip(implementation_files, IMPLEMENTATION_PATHS):
        assert isinstance(entry, Mapping)
        if set(entry) != {"path", "sha256"}:
            raise MichiganA35R1ExecutionGateError(
                "implementation-file record field set drifted"
            )
        path = _safe_workspace_path(root, entry["path"], label="implementation")
        if path != (root / expected_path).resolve(strict=False):
            raise MichiganA35R1ExecutionGateError("implementation path drifted")
        _require_regular_file(path, label="implementation file")
        recorded = _sha256_value(entry.get("sha256"), label="implementation hash")
        if _sha256_file(path) != recorded:
            raise MichiganA35R1ExecutionGateError(
                "implementation changed after its future lock"
            )
        checked_implementation_entries.append(
            {"path": expected_path.as_posix(), "sha256": recorded}
        )
    test_files = lock.get("test_files")
    if not isinstance(test_files, list) or len(test_files) != len(TEST_PATHS):
        raise MichiganA35R1ExecutionGateError(
            "implementation lock must bind the exact two synthetic test files"
        )
    expected_test_paths = [path.as_posix() for path in TEST_PATHS]
    actual_test_paths = [
        entry.get("path") if isinstance(entry, Mapping) else None
        for entry in test_files
    ]
    if actual_test_paths != expected_test_paths:
        raise MichiganA35R1ExecutionGateError("test-file order or path set drifted")
    checked_test_entries: list[dict[str, str]] = []
    for entry, expected_path in zip(test_files, TEST_PATHS):
        assert isinstance(entry, Mapping)
        if set(entry) != {"path", "sha256"}:
            raise MichiganA35R1ExecutionGateError("test-file record field set drifted")
        path = _safe_workspace_path(root, entry["path"], label="synthetic test")
        if path != (root / expected_path).resolve(strict=False):
            raise MichiganA35R1ExecutionGateError("synthetic-test path drifted")
        _require_regular_file(path, label="synthetic test file")
        recorded = _sha256_value(entry.get("sha256"), label="synthetic test hash")
        if _sha256_file(path) != recorded:
            raise MichiganA35R1ExecutionGateError(
                "synthetic test changed after its future lock"
            )
        checked_test_entries.append(
            {"path": expected_path.as_posix(), "sha256": recorded}
        )
    verification = lock.get("engineering_verification")
    expected_command = [
        "python",
        "-m",
        "pytest",
        "-q",
        f"--basetemp={FROZEN_SYNTHETIC_TEST_BASETEMP}",
        *expected_test_paths,
    ]
    if not isinstance(verification, Mapping) or set(verification) != {
        "test_command",
        "passed_count",
        "failed_count",
        "synthetic_only",
        "real_Michigan_CSV_read",
        "tests_are_scientific_evidence",
    }:
        raise MichiganA35R1ExecutionGateError(
            "source-specific engineering verification field set drifted"
        )
    passed_count = verification.get("passed_count")
    if (
        verification.get("test_command") != expected_command
        or isinstance(passed_count, bool)
        or not isinstance(passed_count, int)
        or passed_count < 1
        or verification.get("failed_count") != 0
        or verification.get("synthetic_only") is not True
        or verification.get("real_Michigan_CSV_read") is not False
        or verification.get("tests_are_scientific_evidence") is not False
    ):
        raise MichiganA35R1ExecutionGateError(
            "source-specific engineering verification did not pass its lock"
        )
    bundle_sha256 = _implementation_bundle_sha256(
        [*checked_implementation_entries, *checked_test_entries]
    )
    if lock.get("implementation_bundle_sha256") != bundle_sha256:
        raise MichiganA35R1ExecutionGateError(
            "implementation bundle hash is inconsistent"
        )

    taxonomy = lock.get("capacity_reason_taxonomy")
    producer_path = root / PRODUCER_REASON_EVIDENCE_RELATIVE_PATH
    _require_regular_file(producer_path, label="capacity-reason producer evidence")
    expected_taxonomy = {
        "producer_evidence_path": PRODUCER_REASON_EVIDENCE_RELATIVE_PATH.as_posix(),
        "producer_evidence_sha256": _sha256_file(producer_path),
        "producer_reason_expected_eligibility": dict(
            sorted(CAPACITY_REASON_EXPECTED_ELIGIBILITY.items())
        ),
        "reason_classes_are_mutually_exclusive": True,
        "eligible_requires_reason_qualified": True,
        "noneligible_requires_one_frozen_failure_reason": True,
        "unknown_reason_silently_accepted": False,
        "planned_inspection_schedule_provenance": "not_established",
        "common_schedule_sensitivity_executed": False,
        "entry_shift_sensitivity_executed": False,
    }
    if taxonomy != expected_taxonomy:
        raise MichiganA35R1ExecutionGateError(
            "capacity-reason taxonomy or its pre-existing producer evidence drifted"
        )

    input_files = lock.get("input_files")
    expected_inputs = {
        "capacity": {
            "path": CAPACITY_INPUT_RELATIVE_PATH.as_posix(),
            "sha256": CAPACITY_INPUT_SHA256,
        },
        "cells": {
            "path": CELL_INPUT_RELATIVE_PATH.as_posix(),
            "sha256": CELL_INPUT_SHA256,
        },
    }
    if input_files != expected_inputs:
        raise MichiganA35R1ExecutionGateError(
            "Michigan development input paths or hashes drifted"
        )

    execution_boundary = lock.get("execution_boundary")
    expected_boundary = {
        "source_payload_access_before_run_reservation": False,
        "same_run_id_retry_resume_or_overwrite_allowed": False,
        "exactly_40_ITT_cells_required": True,
        "exactly_four_standard_variants_required": True,
        "prefix_may_depend_on_post_p100_data": False,
        "plain_cell_identity_may_be_exported": False,
        "pseudonym_key_is_deterministically_domain_derived": True,
        "pseudonymous_keys_claim_privacy_anonymity": False,
        "pseudonym_key_may_be_exported": False,
        "terminal_marker_written_last": True,
        "training_authorized": False,
        "holdout_scoring_authorized": False,
        "committed_activation_transaction_required_before_source_access": True,
        "persistent_activation_lock_must_be_absent": True,
        "fixed_order_next_source_must_be_Michigan": True,
        "unknown_capacity_reason_silently_accepted": False,
        "planned_inspection_schedule_established": False,
        "common_schedule_sensitivity_executed": False,
        "entry_shift_sensitivity_executed": False,
        "measurement_comparability_increment": 0,
        "model_ready_family_increment": 0,
    }
    if execution_boundary != expected_boundary:
        raise MichiganA35R1ExecutionGateError("execution boundary drifted")

    # The receipt is intentionally written after the implementation lock.  A
    # lock without this independently authenticated receipt is an interrupted
    # publication and cannot authorize source access.
    from lifetwin.experiments.michigan_a35r1_source_lock import (
        MichiganA35R1SourceLockError,
        validate_applied_michigan_a35r1_source_lock_receipt,
    )

    try:
        source_lock_plan = validate_applied_michigan_a35r1_source_lock_receipt(root)
    except MichiganA35R1SourceLockError as error:
        raise MichiganA35R1ExecutionGateError(
            f"source-specific implementation-lock receipt is invalid: {error}"
        ) from error
    if (
        source_lock_plan.implementation_lock_sha256 != _sha256_file(lock_path)
        or source_lock_plan.implementation_lock_path != lock_path
    ):
        raise MichiganA35R1ExecutionGateError(
            "source-specific lock and receipt do not bind identical bytes"
        )

    return MichiganA35R1ExecutionAuthority(
        workspace_root=root,
        effective_manifest_path=effective_path,
        effective_manifest_sha256=effective_sha256,
        effective_protocol_chain_sha256=chain_sha256,
        activation_commit_token=activation_commit_token,
        protocol_current_pointer_sha256=protocol_current_pointer_sha256,
        current_state_transaction_pointer_sha256=(
            current_state_transaction_pointer_sha256
        ),
        implementation_lock_path=lock_path,
        implementation_lock_sha256=_sha256_file(lock_path),
        implementation_lock_receipt_path=source_lock_plan.receipt_path,
        implementation_lock_receipt_sha256=source_lock_plan.receipt_sha256,
        implementation_bundle_sha256=bundle_sha256,
        protocol_wide_implementation_lock_path=protocol_wide_lock_path,
        protocol_wide_implementation_lock_sha256=protocol_wide_lock_sha256,
        capacity_input_path=(root / CAPACITY_INPUT_RELATIVE_PATH).resolve(strict=False),
        capacity_input_sha256=CAPACITY_INPUT_SHA256,
        cell_input_path=(root / CELL_INPUT_RELATIVE_PATH).resolve(strict=False),
        cell_input_sha256=CELL_INPUT_SHA256,
    )


def _write_exclusive(path: Path, payload: bytes) -> None:
    try:
        with path.open("xb") as stream:
            stream.write(payload)
            stream.flush()
            os.fsync(stream.fileno())
    except FileExistsError as error:
        raise MichiganA35R1ExecutionGateError(
            "candidate run attempted to overwrite an artifact"
        ) from error


def validate_output_path_budget(output_root: Path) -> None:
    """Fail before reservation if a Windows path is too close to MAX_PATH.

    The reservation UUID is 32 hexadecimal characters.  The conservative 240
    character ceiling leaves room for filesystem and wrapper behavior while
    avoiding the mid-run path failure seen with long experimental basenames.
    """

    if os.name != "nt":
        return
    output = output_root.resolve(strict=False)
    candidates = [
        *(
            output / f"{RUN_BASENAME}.inprogress-{'0' * 32}" / filename
            for filename in _PLANNED_PAYLOAD_FILENAMES
        ),
        *(output / RUN_BASENAME / filename for filename in _PLANNED_PAYLOAD_FILENAMES),
        output / f"{RUN_BASENAME}.reservation" / "RUN_STARTED.json",
        output / f"{RUN_BASENAME}.reservation" / "RUN_STARTED.sha256",
        output / f"{RUN_BASENAME}.reservation" / "RESERVATION_REJECTED.json",
    ]
    longest = max(len(str(path)) for path in candidates)
    if longest > WINDOWS_PATH_SAFETY_LIMIT:
        raise MichiganA35R1ExecutionGateError(
            "output path exceeds the frozen conservative Windows path budget"
        )


def validate_canonical_output_root(workspace_root: Path, output_root: Path) -> Path:
    """Bind the run reservation to the single canonical Q1 output directory."""

    root = workspace_root.resolve()
    output = output_root.resolve(strict=False)
    expected = (root / "research/early_cycle_shift/q1_v2_outputs").resolve(strict=False)
    if output != expected:
        raise MichiganA35R1ExecutionGateError(
            "output root is not the canonical q1_v2_outputs directory"
        )
    if output.is_symlink() or not output.is_dir():
        raise MichiganA35R1ExecutionGateError(
            "canonical output root must already be a regular directory"
        )
    validate_output_path_budget(output)
    return output


def _write_json(path: Path, value: object) -> None:
    _write_exclusive(path, _canonical_json_bytes(value))


def _write_jsonl(path: Path, records: Sequence[Mapping[str, Any]]) -> None:
    _write_exclusive(
        path,
        b"".join(_canonical_json_bytes(record) for record in records),
    )


def _artifact_entry(path: Path) -> dict[str, Any]:
    return {
        "relative_path": path.name,
        "size_bytes": path.stat().st_size,
        "sha256": _sha256_file(path),
    }


def _report_text(aggregate: Mapping[str, Any]) -> str:
    primary = aggregate["primary_support_gate"]
    return "\n".join(
        [
            "# Michigan A35R1 p100 development recertification",
            "",
            "This artifact is a post-result mechanical development correction,",
            "not confirmation, model performance, or external validation.",
            "",
            f"- ITT cells: {aggregate['ITT_physical_cell_count']}",
            f"- Endpoint rows: {aggregate['endpoint_row_count']}",
            f"- Primary at risk/events: {primary['observed_at_risk']} / "
            f"{primary['observed_interval_events']}",
            f"- Support gate: `{primary['scientific_support_gate_status']}`",
            "- Dense entry: exact p100 with E remaining = 0",
            "- Comparable/model-ready increment: 0 / 0",
            "- Training, prediction commitment, and holdout scoring: No-Go",
            "",
            "All four variant-specific 40-cell ITT flows and failures are retained.",
            "The prefix artifact contains positions 1–100 only; endpoint and suffix",
            "facts are stored separately. Passing the engineering lifecycle marker",
            "does not establish scientific success.",
            "",
        ]
    )


def publish_reserved_candidate_result(
    reservation: RunReservation,
    result: MichiganRecertificationCandidateResult,
    *,
    protocol_chain_sha256: str,
    implementation_bundle_sha256: str,
    implementation_lock_sha256: str,
    implementation_lock_receipt_sha256: str,
    protocol_wide_implementation_lock_sha256: str,
    effective_manifest_sha256: str,
    activation_commit_token: str,
    protocol_current_pointer_sha256: str,
    current_state_transaction_pointer_sha256: str,
    capacity_input_sha256: str,
    cell_input_sha256: str,
) -> Path:
    """Write, seal, and atomically publish a previously derived result.

    This helper is public for synthetic lifecycle tests.  It never reads source
    data and cannot create a reservation; production execution calls it only
    after the authority, reservation, reproducible pseudonym key, and source
    hashes are fixed.
    """

    for label, value in (
        ("protocol chain", protocol_chain_sha256),
        ("implementation bundle", implementation_bundle_sha256),
        ("implementation lock", implementation_lock_sha256),
        ("implementation-lock receipt", implementation_lock_receipt_sha256),
        (
            "protocol-wide implementation lock",
            protocol_wide_implementation_lock_sha256,
        ),
        ("effective manifest", effective_manifest_sha256),
        ("activation commit token", activation_commit_token),
        ("protocol current pointer", protocol_current_pointer_sha256),
        (
            "current-state transaction pointer",
            current_state_transaction_pointer_sha256,
        ),
        ("capacity input", capacity_input_sha256),
        ("cell input", cell_input_sha256),
    ):
        _sha256_value(value, label=label)
    directory = reservation.inprogress_directory
    prefix_path = directory / "prefix_inputs_development_only.jsonl"
    endpoint_path = directory / "cell_interval_endpoints_development_only.jsonl"
    aggregate_path = directory / "aggregate_recertification.json"
    report_path = directory / "recertification_report.md"
    _write_exclusive(prefix_path, prefix_jsonl_bytes(result.prefix_records))
    _write_jsonl(endpoint_path, result.endpoint_records)
    _write_json(aggregate_path, result.aggregate)
    _write_exclusive(report_path, _report_text(result.aggregate).encode("utf-8"))

    source_artifacts = [prefix_path, endpoint_path, aggregate_path, report_path]
    scientific_manifest = {
        "schema_version": "lifetwin.michigan_a35r1.recertification_manifest.v0.1",
        "run_id": RUN_ID,
        "source_family_id": SOURCE_FAMILY_ID,
        "engineering_execution_status": "payload_complete_pending_terminal_seal",
        "scientific_support_gate_status": result.aggregate["primary_support_gate"][
            "scientific_support_gate_status"
        ],
        "evidence_role": "post_result_mechanical_development_correction_not_confirmation",
        "protocol_chain_sha256": protocol_chain_sha256,
        "effective_manifest_sha256": effective_manifest_sha256,
        "activation_commit_token": activation_commit_token,
        "protocol_current_pointer_sha256": protocol_current_pointer_sha256,
        "current_state_transaction_pointer_sha256": (
            current_state_transaction_pointer_sha256
        ),
        "implementation_lock_sha256": implementation_lock_sha256,
        "implementation_lock_receipt_path": (
            IMPLEMENTATION_LOCK_RECEIPT_RELATIVE_PATH.as_posix()
        ),
        "implementation_lock_receipt_sha256": (
            implementation_lock_receipt_sha256
        ),
        "protocol_wide_implementation_lock_sha256": (
            protocol_wide_implementation_lock_sha256
        ),
        "implementation_bundle_sha256": implementation_bundle_sha256,
        "input_sha256": {
            "capacity_observations_development_only.csv": capacity_input_sha256,
            "cell_qualification_development_only.csv": cell_input_sha256,
        },
        "pseudonymization_domain": result.aggregate["pseudonymization_domain"],
        "pseudonym_key_sha256": result.aggregate["pseudonym_key_sha256"],
        "pseudonym_key_exported": False,
        "pseudonymous_not_privacy_anonymous": True,
        "pseudonymous_row_keys_byte_reproducible_from_bound_public_inputs": True,
        "plain_cell_identity_exported": False,
        "payload_files_before_lifecycle_seal": [
            _artifact_entry(path) for path in source_artifacts
        ],
        "full_payload_manifest_generated_by_run_reservation_after_this_file": (
            "PAYLOAD_MANIFEST.json"
        ),
        "training_authorized": False,
        "prediction_commitment_authorized": False,
        "holdout_scoring_authorized": False,
        "COMPLETE_would_mean_scientific_success": False,
    }
    # Windows treats PAYLOAD_MANIFEST.json and payload_manifest.json as the
    # same name.  The scientific receipt therefore has a distinct name, while
    # run_reservation creates the one authoritative all-payload manifest.
    _write_json(directory / "recertification_manifest.json", scientific_manifest)
    terminal = finalize_run(
        reservation,
        status="COMPLETE",
        details={
            "computation_status": "completed",
            "scientific_support_gate_status": result.aggregate["primary_support_gate"][
                "scientific_support_gate_status"
            ],
            "ITT_cell_count": EXPECTED_ITT_CELL_COUNT,
            "endpoint_row_count": EXPECTED_ITT_CELL_COUNT * 4,
            "analysis_eligible_comparable_family_increment": 0,
            "model_ready_family_increment": 0,
            "training_authorized": False,
            "holdout_scoring_authorized": False,
            "terminal_status_scope": "engineering_lifecycle_only_not_scientific_success",
        },
    )
    verify_finalized_run(reservation.final_directory)
    return terminal


def _finalize_failed_without_identity(
    reservation: RunReservation,
    *,
    failure_stage: str,
    error: BaseException,
) -> None:
    failure = {
        "schema_version": "lifetwin.michigan_a35r1.failure.v0.1",
        "run_id": RUN_ID,
        "computation_status": "failed",
        "scientific_support_gate_status": "not_evaluable_execution_failure",
        "failure_stage": failure_stage,
        "exception_type": type(error).__name__,
        "exception_message_exported": False,
        "plain_cell_identity_exported": False,
        "same_run_id_retry_resume_or_overwrite_allowed": False,
        "training_authorized": False,
        "holdout_scoring_authorized": False,
    }
    _write_json(reservation.inprogress_directory / "failure_report.json", failure)
    finalize_run(
        reservation,
        status="FAILED",
        details={
            "computation_status": "failed",
            "scientific_support_gate_status": "not_evaluable_execution_failure",
            "failure_stage": failure_stage,
            "exception_type": type(error).__name__,
            "same_run_id_retry_allowed": False,
            "training_authorized": False,
            "holdout_scoring_authorized": False,
        },
    )


def _terminal_sealing_already_started(reservation: RunReservation) -> bool:
    """Return true once a second terminalization attempt would be destructive."""

    if os.path.lexists(reservation.final_directory):
        return True
    return any(
        os.path.lexists(reservation.inprogress_directory / filename)
        for filename in (
            "FINALIZE_STARTED.json",
            "PAYLOAD_MANIFEST.json",
            "COMPLETE.json",
            "FAILED.json",
        )
    )


def execute_michigan_a35r1(
    workspace_root: Path,
    output_root: Path,
    *,
    stdout_path: Path,
    stderr_path: Path,
    argv: Sequence[str] | None = None,
) -> Path:
    """Execute exactly once after a future effective protocol and lock exist."""

    authority = validate_future_a35r1_michigan_authority(workspace_root)
    output = validate_canonical_output_root(authority.workspace_root, output_root)
    reservation = reserve_run(
        output,
        basename=RUN_BASENAME,
        run_id=RUN_ID,
        implementation_sha256=authority.implementation_bundle_sha256,
        protocol_sha256=authority.effective_protocol_chain_sha256,
        stdout_path=stdout_path,
        stderr_path=stderr_path,
        argv=argv,
        cwd=authority.workspace_root,
    )
    pseudonym_key = derive_reproducible_pseudonym_key(
        effective_protocol_chain_sha256=(authority.effective_protocol_chain_sha256),
        capacity_input_sha256=authority.capacity_input_sha256,
        cell_input_sha256=authority.cell_input_sha256,
    )
    stage = "authenticate_locked_development_inputs"
    try:
        for path, expected_hash, label in (
            (
                authority.capacity_input_path,
                authority.capacity_input_sha256,
                "capacity input",
            ),
            (authority.cell_input_path, authority.cell_input_sha256, "cell input"),
        ):
            _require_regular_file(path, label=label)
            if _sha256_file(path) != expected_hash:
                raise MichiganA35R1ExecutionGateError(f"{label} hash drifted")
        stage = "load_locked_development_inputs"
        source = load_michigan_development_input(
            authority.capacity_input_path,
            authority.cell_input_path,
            expected_cell_count=EXPECTED_ITT_CELL_COUNT,
        )
        stage = "derive_four_variant_ITT_endpoints"
        result = recertify_michigan_development_input(
            source, pseudonym_key=pseudonym_key
        )
        stage = "write_seal_and_publish"
        return publish_reserved_candidate_result(
            reservation,
            result,
            protocol_chain_sha256=authority.effective_protocol_chain_sha256,
            implementation_bundle_sha256=authority.implementation_bundle_sha256,
            implementation_lock_sha256=authority.implementation_lock_sha256,
            implementation_lock_receipt_sha256=(
                authority.implementation_lock_receipt_sha256
            ),
            protocol_wide_implementation_lock_sha256=(
                authority.protocol_wide_implementation_lock_sha256
            ),
            effective_manifest_sha256=authority.effective_manifest_sha256,
            activation_commit_token=authority.activation_commit_token,
            protocol_current_pointer_sha256=(authority.protocol_current_pointer_sha256),
            current_state_transaction_pointer_sha256=(
                authority.current_state_transaction_pointer_sha256
            ),
            capacity_input_sha256=authority.capacity_input_sha256,
            cell_input_sha256=authority.cell_input_sha256,
        )
    except Exception as error:
        # Once the all-payload seal has begun, never attempt a second terminal
        # state.  The irrevocable reservation and partial lifecycle evidence
        # remain for manual closeout, and the same run ID cannot be retried.
        if not _terminal_sealing_already_started(reservation):
            _finalize_failed_without_identity(
                reservation,
                failure_stage=stage,
                error=error,
            )
        raise
