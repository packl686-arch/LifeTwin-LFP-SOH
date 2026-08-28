from __future__ import annotations

import csv
from datetime import datetime, timezone
import fnmatch
import hashlib
import json
from pathlib import Path
import posixpath
import os
import subprocess
from typing import Any, Iterable


LEGACY_SNAPSHOT_REPORT_PATHS = {
    "research/early_cycle_shift/reproducibility/"
    "WORKTREE_RECOVERY_CHECKPOINT_INVENTORY_20260825.json",
    "research/early_cycle_shift/reproducibility/"
    "WORKTREE_RECOVERY_CHECKPOINT_INVENTORY_20260825.md",
}
R1_SNAPSHOT_REPORT_PATHS = {
    "research/early_cycle_shift/reproducibility/"
    "WORKTREE_RECOVERY_CHECKPOINT_INVENTORY_R1_20260825.json",
    "research/early_cycle_shift/reproducibility/"
    "WORKTREE_RECOVERY_CHECKPOINT_INVENTORY_R1_20260825.md",
}
SNAPSHOT_REPORT_PATHS = LEGACY_SNAPSHOT_REPORT_PATHS | R1_SNAPSHOT_REPORT_PATHS

SCRATCH_ROOT_PATTERNS = (
    ".tmp_pytest_*",
    ".pytest_*",
    ".pytest-tmp-*",
    ".review_tmp_*",
    ".tmp_submission_builder_*",
    ".tmp_v*_supervisor_review",
    ".tmp_uv_cache_*",
)

RELEASE_POLICY_PATH = Path(
    "research/early_cycle_shift/reproducibility/"
    "PAPER_RELEASE_POLICY_V2_20260823.json"
)
RELEASE_MANIFEST_PATH = Path(
    "research/early_cycle_shift/week20_outputs/"
    "reproducibility_manifest_v2_a6/paper_release_candidate_manifest.json"
)
IMPLEMENTATION_LOCK_PATH = Path(
    "research/early_cycle_shift/q1_protocol_v2/"
    "DEVELOPMENT_P100_DELAYED_ENTRY_RECERTIFICATION_IMPLEMENTATION_LOCK_"
    "A35R1_20260825.json"
)
MICHIGAN_SOURCE_LOCK_PATH = Path(
    "research/early_cycle_shift/q1_protocol_v2/"
    "MICHIGAN_P100_RECERTIFICATION_IMPLEMENTATION_LOCK_A35R1_20260825.json"
)
MICHIGAN_SOURCE_RECEIPT_PATH = Path(
    "research/early_cycle_shift/q1_protocol_v2/"
    "MICHIGAN_P100_RECERTIFICATION_IMPLEMENTATION_LOCK_A35R1_RECEIPT_"
    "20260825.json"
)
MICHIGAN_RUN_ROOT = Path("research/early_cycle_shift/q1_v2_outputs/m35r1a1")
MICHIGAN_RESERVATION_ROOT = Path(
    "research/early_cycle_shift/q1_v2_outputs/m35r1a1.reservation"
)
MICHIGAN_PUBLIC_CANDIDATE_PATHS = {
    path.as_posix()
    for path in (
        MICHIGAN_SOURCE_LOCK_PATH,
        MICHIGAN_SOURCE_RECEIPT_PATH,
        MICHIGAN_RESERVATION_ROOT / "RUN_STARTED.json",
        MICHIGAN_RESERVATION_ROOT / "RUN_STARTED.sha256",
        MICHIGAN_RUN_ROOT / "aggregate_recertification.json",
        MICHIGAN_RUN_ROOT / "recertification_manifest.json",
        MICHIGAN_RUN_ROOT / "PAYLOAD_MANIFEST.json",
        MICHIGAN_RUN_ROOT / "FINALIZE_STARTED.json",
        MICHIGAN_RUN_ROOT / "COMPLETE.json",
    )
}
MICHIGAN_PUBLIC_FORBIDDEN_PATHS = {
    path.as_posix()
    for path in (
        MICHIGAN_RUN_ROOT / "prefix_inputs_development_only.jsonl",
        MICHIGAN_RUN_ROOT / "cell_interval_endpoints_development_only.jsonl",
        Path(
        "research/early_cycle_shift/q1_v2_outputs/"
        "michigan_formation_qualification_v2_a1/"
        "capacity_observations_development_only.csv"
        ),
        Path(
        "research/early_cycle_shift/q1_v2_outputs/"
        "michigan_formation_qualification_v2_a1/"
        "cell_qualification_development_only.csv"
        ),
    )
}


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def _git(
    workspace_root: Path,
    *arguments: str,
    check: bool = True,
) -> subprocess.CompletedProcess[bytes]:
    return subprocess.run(
        ["git", "-c", "core.quotepath=false", *arguments],
        cwd=workspace_root,
        check=check,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )


def _nul_paths(payload: bytes) -> list[str]:
    return [
        item.decode("utf-8", errors="surrogateescape")
        for item in payload.split(b"\0")
        if item
    ]


def _lines(payload: bytes) -> list[str]:
    return payload.decode("utf-8", errors="replace").splitlines()


def _normalise(path: str | Path) -> str:
    return posixpath.normpath(str(path).replace("\\", "/"))


def classify_untracked_path(path: str) -> str:
    normalised = _normalise(path)
    root_name = normalised.split("/", maxsplit=1)[0]
    if any(fnmatch.fnmatchcase(root_name, pattern) for pattern in SCRATCH_ROOT_PATTERNS):
        return "scratch"
    if normalised in {"pyproject.toml", "uv.lock", ".gitignore"} or normalised.startswith(
        ("src/", "scripts/", "tests/", "requirements/")
    ):
        return "canonical_source_or_test_candidate"
    if normalised.startswith("research/early_cycle_shift/q1_protocol_v2/"):
        return "protocol_candidate"
    if normalised.startswith("research/early_cycle_shift/q1_v2_outputs/"):
        return "machine_result_or_state_candidate_requires_exact_allowlist"
    if normalised in {
        "research/early_cycle_shift/CURRENT_STATUS.md",
        "research/early_cycle_shift/CURRENT_DELIVERABLES_POINTER.json",
        "research/early_cycle_shift/CURRENT_FORMAL_REPORTS_POINTER.json",
    } or normalised.startswith(
        "research/early_cycle_shift/FINAL_DELIVERABLES_INDEX"
    ):
        return "current_state_or_index_candidate"
    if normalised.startswith(
        (
            "research/early_cycle_shift/authorized_runs/",
            "research/early_cycle_shift/week",
            "research/early_cycle_shift/manuscript/",
            "research/early_cycle_shift/reproducibility/",
            "research/early_cycle_shift/confirmation_prefix_",
        )
    ):
        return "historical_or_reproducibility_evidence"
    if normalised.startswith("deliverables/"):
        return "formal_deliverable_candidate_not_paper_release_member"
    if normalised.startswith("research/"):
        return "other_research_requires_role_review"
    return "other_untracked_requires_review"


def _path_stats(workspace_root: Path, paths: Iterable[str]) -> dict[str, dict[str, int]]:
    result: dict[str, dict[str, int]] = {}
    for path in paths:
        category = classify_untracked_path(path)
        stats = result.setdefault(category, {"file_count": 0, "bytes": 0})
        stats["file_count"] += 1
        absolute = workspace_root / path
        try:
            if absolute.is_file():
                stats["bytes"] += absolute.stat().st_size
        except OSError:
            # Git already supplied the path. Failure to stat it must not make a
            # read-only inventory mutate, retry, or traverse a protected tree.
            pass
    return dict(sorted(result.items()))


def _load_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def _add_relative(
    paths: set[str],
    base: Path,
    value: str | None,
) -> None:
    if value:
        paths.add(_normalise(base / value))


def minimum_a35r1_checkpoint_paths(workspace_root: Path) -> list[str]:
    paths = {
        ".gitignore",
        "pyproject.toml",
        "uv.lock",
        "research/early_cycle_shift/CURRENT_STATUS.md",
        "research/early_cycle_shift/q1_protocol_v2/PROTOCOL_CURRENT_POINTER.json",
        "research/early_cycle_shift/q1_protocol_v2/"
        "PROTOCOL_V2_1_AMENDMENT_A35R1_RECEIPT.json",
        "research/early_cycle_shift/q1_protocol_v2/"
        "PROTOCOL_V2_1_A35R1_EFFECTIVE_MANIFEST.json",
        _normalise(IMPLEMENTATION_LOCK_PATH),
        "research/early_cycle_shift/q1_v2_outputs/"
        "CURRENT_STATE_TRANSACTION_POINTER.json",
        "research/early_cycle_shift/q1_v2_outputs/"
        "A35R1_EFFECTIVE_PREEXECUTION_CURRENT_STATE_TRANSACTION_20260825.json",
        "research/early_cycle_shift/q1_v2_outputs/"
        "A35R1_EFFECTIVE_PREEXECUTION_PREIMAGE_JOURNAL_20260825.json",
        "research/early_cycle_shift/q1_v2_outputs/"
        "CURRENT_RESEARCH_STATE_POINTER.json",
        "research/early_cycle_shift/q1_v2_outputs/"
        "EXECUTION_STATUS_CURRENT_POINTER.json",
        "research/early_cycle_shift/q1_v2_outputs/"
        "ENDPOINT_RECERTIFICATION_CURRENT_POINTER.json",
        "research/early_cycle_shift/q1_v2_outputs/"
        "SOURCE_GATE_CURRENT_POINTER.json",
        "src/lifetwin/experiments/reproducibility_checkpoint.py",
        "scripts/audit_reproducibility_checkpoint.py",
        "tests/test_reproducibility_checkpoint.py",
        *MICHIGAN_PUBLIC_CANDIDATE_PATHS,
    }

    lock_path = workspace_root / IMPLEMENTATION_LOCK_PATH
    if lock_path.is_file():
        lock = _load_json(lock_path)
        for key in (
            "authenticated_activation_tooling_files",
            "authenticated_method_and_test_files",
            "authenticated_protocol_ancestry_planning_and_receipt_files",
        ):
            paths.update(_normalise(path) for path in lock.get(key, {}))

    michigan_lock_path = workspace_root / MICHIGAN_SOURCE_LOCK_PATH
    if michigan_lock_path.is_file():
        michigan_lock = _load_json(michigan_lock_path)
        for item in michigan_lock.get("implementation_files", []):
            paths.add(_normalise(item.get("path", "")))
        for item in michigan_lock.get("test_files", []):
            paths.add(_normalise(item.get("path", "")))
        producer = michigan_lock.get("capacity_reason_taxonomy", {}).get(
            "producer_evidence_path"
        )
        if producer:
            paths.add(_normalise(producer))

    michigan_receipt_path = workspace_root / MICHIGAN_SOURCE_RECEIPT_PATH
    if michigan_receipt_path.is_file():
        michigan_receipt = _load_json(michigan_receipt_path)
        for item in michigan_receipt.get("receipt_tooling_files", []):
            paths.add(_normalise(item.get("path", "")))

    outputs = workspace_root / "research/early_cycle_shift/q1_v2_outputs"
    protocol = workspace_root / "research/early_cycle_shift/q1_protocol_v2"
    pointer_specs = (
        (
            protocol / "PROTOCOL_CURRENT_POINTER.json",
            protocol,
            ("effective_manifest", "implementation_lock", "receipt"),
        ),
        (
            outputs / "CURRENT_RESEARCH_STATE_POINTER.json",
            outputs,
            (
                "current_state_json",
                "current_state_markdown",
                "execution_pointer",
                "source_gate_pointer",
                "protocol_pointer",
            ),
        ),
        (
            outputs / "EXECUTION_STATUS_CURRENT_POINTER.json",
            outputs,
            ("current_status_json", "current_status_markdown"),
        ),
        (
            outputs / "ENDPOINT_RECERTIFICATION_CURRENT_POINTER.json",
            outputs,
            ("current_status_json", "current_status_markdown"),
        ),
        (
            outputs / "SOURCE_GATE_CURRENT_POINTER.json",
            outputs,
            ("current_status_json", "current_status_markdown"),
        ),
        (
            outputs / "CURRENT_STATE_TRANSACTION_POINTER.json",
            outputs,
            ("transaction_manifest",),
        ),
    )
    for pointer_path, base, fields in pointer_specs:
        if not pointer_path.is_file():
            continue
        payload = _load_json(pointer_path)
        for field in fields:
            _add_relative(paths, base.relative_to(workspace_root), payload.get(field))
    paths.discard(".")
    return sorted(paths)


def _file_record(workspace_root: Path, relative: str) -> dict[str, Any]:
    path = workspace_root / relative
    if not path.is_file():
        return {"path": relative, "exists": False}
    return {
        "path": relative,
        "exists": True,
        "size_bytes": path.stat().st_size,
        "sha256": _sha256(path),
    }


def _michigan_terminal_summary(workspace_root: Path) -> dict[str, Any]:
    required = sorted(MICHIGAN_PUBLIC_CANDIDATE_PATHS)
    missing = [path for path in required if not (workspace_root / path).is_file()]
    if missing:
        return {
            "terminal_available": False,
            "missing_required_aggregate_or_lifecycle_files": missing,
            "individual_artifact_content_read_by_inventory": False,
            "source_count_increment": 0,
        }

    source_lock = _load_json(workspace_root / MICHIGAN_SOURCE_LOCK_PATH)
    receipt = _load_json(workspace_root / MICHIGAN_SOURCE_RECEIPT_PATH)
    started = _load_json(workspace_root / MICHIGAN_RESERVATION_ROOT / "RUN_STARTED.json")
    aggregate = _load_json(workspace_root / MICHIGAN_RUN_ROOT / "aggregate_recertification.json")
    recertification_manifest = _load_json(
        workspace_root / MICHIGAN_RUN_ROOT / "recertification_manifest.json"
    )
    payload_manifest = _load_json(
        workspace_root / MICHIGAN_RUN_ROOT / "PAYLOAD_MANIFEST.json"
    )
    complete = _load_json(workspace_root / MICHIGAN_RUN_ROOT / "COMPLETE.json")

    payload_entries = {
        item["relative_path"]: item
        for item in payload_manifest.get("payload_entries", [])
    }
    run_started_hash_record = (
        workspace_root / MICHIGAN_RESERVATION_ROOT / "RUN_STARTED.sha256"
    ).read_text(encoding="ascii").strip()
    aggregate_path = workspace_root / MICHIGAN_RUN_ROOT / "aggregate_recertification.json"
    recert_manifest_path = (
        workspace_root / MICHIGAN_RUN_ROOT / "recertification_manifest.json"
    )
    payload_manifest_path = workspace_root / MICHIGAN_RUN_ROOT / "PAYLOAD_MANIFEST.json"
    run_started_path = workspace_root / MICHIGAN_RESERVATION_ROOT / "RUN_STARTED.json"

    pointer_paths = (
        "research/early_cycle_shift/CURRENT_STATUS.md",
        "research/early_cycle_shift/q1_v2_outputs/"
        "CURRENT_RESEARCH_STATE_POINTER.json",
        "research/early_cycle_shift/q1_v2_outputs/"
        "EXECUTION_STATUS_CURRENT_POINTER.json",
        "research/early_cycle_shift/q1_v2_outputs/"
        "ENDPOINT_RECERTIFICATION_CURRENT_POINTER.json",
        "research/early_cycle_shift/q1_v2_outputs/SOURCE_GATE_CURRENT_POINTER.json",
    )
    run_id = complete.get("run_id")
    pointer_mentions = {}
    for relative in pointer_paths:
        path = workspace_root / relative
        pointer_mentions[relative] = (
            path.is_file() and run_id in path.read_text(encoding="utf-8")
        )

    primary = aggregate.get("primary_support_gate", {})
    inspection = aggregate.get("inspection_process_diagnostics", {})
    source_lock_actual = _sha256(workspace_root / MICHIGAN_SOURCE_LOCK_PATH)
    payload_manifest_actual = _sha256(payload_manifest_path)
    aggregate_entry = payload_entries.get("aggregate_recertification.json", {})
    recertification_entry = payload_entries.get("recertification_manifest.json", {})
    chain_checks = {
        "source_receipt_binds_actual_source_lock": (
            receipt.get("source_implementation_lock", {}).get("sha256")
            == source_lock_actual
        ),
        "run_started_hash_record_matches": (
            run_started_hash_record == _sha256(run_started_path)
        ),
        "COMPLETE_binds_payload_manifest": (
            complete.get("payload_manifest_sha256") == payload_manifest_actual
        ),
        "payload_manifest_binds_aggregate": (
            aggregate_entry.get("sha256") == _sha256(aggregate_path)
        ),
        "payload_manifest_binds_recertification_manifest": (
            recertification_entry.get("sha256") == _sha256(recert_manifest_path)
        ),
        "run_id_consistent_across_allowed_records": len(
            {
                run_id,
                started.get("run_id"),
                aggregate.get("run_id"),
                recertification_manifest.get("run_id"),
                payload_manifest.get("run_id"),
                source_lock.get("run_id"),
                receipt.get("run_id"),
            }
        )
        == 1,
    }

    return {
        "terminal_available": True,
        "run_id": run_id,
        "run_basename": complete.get("run_basename"),
        "finalized_at_local": complete.get("finalized_at_local"),
        "computation_status": complete.get("details", {}).get("computation_status"),
        "terminal_scope": complete.get("terminal_status_scope"),
        "scientific_support_gate_status": primary.get(
            "scientific_support_gate_status"
        ),
        "ITT_cell_count": complete.get("details", {}).get("ITT_cell_count"),
        "primary_at_risk": primary.get("observed_at_risk"),
        "primary_interval_events": primary.get("observed_interval_events"),
        "analysis_eligible_comparable_family_increment": aggregate.get(
            "analysis_eligible_comparable_family_increment"
        ),
        "model_ready_family_increment": aggregate.get("model_ready_family_increment"),
        "source_count_increment": 0,
        "planned_inspection_schedule_provenance": inspection.get(
            "planned_schedule_provenance"
        ),
        "common_schedule_sensitivity_executed": inspection.get(
            "capacity_row_reason_and_position_audit", {}
        ).get("common_schedule_sensitivity_executed"),
        "training_authorized": aggregate.get("training_authorized"),
        "holdout_scoring_authorized": aggregate.get("holdout_scoring_authorized"),
        "terminal_chain_checks_without_individual_payload_read": chain_checks,
        "all_terminal_chain_checks_passed": all(chain_checks.values()),
        "current_pointer_mentions_run_id": pointer_mentions,
        "current_pointer_set_fully_reflects_terminal": all(pointer_mentions.values()),
        "current_pointer_interpretation": (
            "A dated recovery snapshot may include the immutable terminal chain even "
            "when the authoritative current-state transaction has not yet advanced; "
            "the snapshot does not itself update those pointers."
        ),
        "public_or_internal_aggregate_candidate_records": [
            _file_record(workspace_root, path) for path in required
        ],
        "public_release_forbidden_individual_records": [
            {
                "path": path,
                "exists": (workspace_root / path).is_file(),
                "content_read_by_inventory": False,
                "hash_included_in_public_candidate": False,
            }
            for path in sorted(MICHIGAN_PUBLIC_FORBIDDEN_PATHS)
        ],
        "individual_artifact_content_read_by_inventory": False,
        "raw_D_drive_data_read_by_inventory": False,
        "scientific_interpretation": (
            "Michigan passed the frozen numeric support gate (40 at risk, 40 "
            "interval events), but planned inspection provenance and common-schedule "
            "sensitivity remain unresolved; comparable/model-ready increment stays 0."
        ),
    }


def _release_manifest_drift(
    workspace_root: Path,
    current_untracked_count: int,
    minimum_paths: list[str],
) -> dict[str, Any]:
    policy_path = workspace_root / RELEASE_POLICY_PATH
    manifest_path = workspace_root / RELEASE_MANIFEST_PATH
    if not policy_path.is_file() or not manifest_path.is_file():
        return {
            "available": False,
            "policy_path": _normalise(RELEASE_POLICY_PATH),
            "manifest_path": _normalise(RELEASE_MANIFEST_PATH),
        }

    manifest = _load_json(manifest_path)
    inventory_path = manifest_path.parent / manifest["inventory_file"]
    rows = list(csv.DictReader(inventory_path.open(encoding="utf-8", newline="")))
    mismatches: list[dict[str, str]] = []
    inventory_paths: set[str] = set()
    for row in rows:
        relative = row["path"]
        inventory_paths.add(relative)
        candidate = workspace_root / relative
        if not candidate.is_file():
            mismatches.append({"kind": "missing", "path": relative})
        elif _sha256(candidate).upper() != row["sha256"].upper():
            mismatches.append({"kind": "hash_mismatch", "path": relative})

    recorded_untracked = manifest.get("source_revision_binding", {}).get(
        "untracked_file_count"
    )
    missing_current = sorted(set(minimum_paths) - inventory_paths)
    return {
        "available": True,
        "policy_path": _normalise(RELEASE_POLICY_PATH),
        "manifest_path": _normalise(RELEASE_MANIFEST_PATH),
        "manifest_schema_version": manifest.get("schema_version"),
        "manifest_file_count": manifest.get("file_count"),
        "manifest_action": manifest.get("action_performed"),
        "public_release_authorized": False,
        "policy_sha256_matches": (
            _sha256(policy_path).upper() == manifest.get("policy_sha256", "").upper()
        ),
        "inventory_sha256_matches": (
            inventory_path.is_file()
            and _sha256(inventory_path).upper()
            == manifest.get("inventory_sha256", "").upper()
        ),
        "inventory_member_mismatches": mismatches,
        "recorded_untracked_file_count": recorded_untracked,
        "current_untracked_file_count": current_untracked_count,
        "minimum_current_checkpoint_paths_absent_from_A6_inventory": missing_current,
        "current_for_A35R1": False,
        "interpretation": (
            "A6 remains an internally self-bound historical V1 paper inventory, "
            "but it predates the A35R1 current protocol/state and cannot serve as "
            "the current recovery or publication manifest."
        ),
    }


def _scratch_rule_status(workspace_root: Path) -> dict[str, Any]:
    ignore_text = (workspace_root / ".gitignore").read_text(encoding="utf-8")
    exact_rules = {
        line.strip()
        for line in ignore_text.splitlines()
        if line.strip() and not line.lstrip().startswith("#")
    }
    expected = {
        ".tmp_pytest_*/",
        ".pytest_*/",
        ".review_tmp_*/",
        ".tmp_submission_builder_*/",
        ".tmp_v*_supervisor_review/",
        ".tmp_uv_cache_*/",
    }
    present_directories: list[str] = []
    for child in workspace_root.iterdir():
        if not child.is_dir():
            continue
        if any(
            fnmatch.fnmatchcase(child.name, pattern)
            for pattern in SCRATCH_ROOT_PATTERNS
        ):
            present_directories.append(child.name)
    return {
        "required_rules_present": sorted(expected & exact_rules),
        "required_rules_missing": sorted(expected - exact_rules),
        "present_root_scratch_directory_count": len(present_directories),
        "present_root_scratch_directories": sorted(present_directories),
        "directories_enumerated_recursively": False,
        "scientific_inprogress_directories_ignored": False,
    }


def build_inventory(
    workspace_root: Path,
    *,
    external_data_root: Path | None = None,
    snapshot_time: str | None = None,
) -> dict[str, Any]:
    workspace_root = workspace_root.resolve()
    tracked = set(
        _nul_paths(_git(workspace_root, "ls-files", "-z").stdout)
    )
    untracked = set(
        _nul_paths(
            _git(
                workspace_root,
                "ls-files",
                "--others",
                "--exclude-standard",
                "-z",
            ).stdout
        )
    )
    untracked.difference_update(SNAPSHOT_REPORT_PATHS)

    status_all = _git(
        workspace_root,
        "status",
        "--porcelain=v1",
        "--untracked-files=all",
    )
    status_normal = _git(
        workspace_root,
        "status",
        "--porcelain=v1",
        "--untracked-files=normal",
    )
    status_all_lines = _lines(status_all.stdout)
    status_normal_lines = _lines(status_normal.stdout)
    tracked_changes = sorted(
        line[3:]
        for line in status_all_lines
        if len(line) >= 4 and not line.startswith("?? ")
    )
    warnings = sorted(
        set(_lines(status_all.stderr) + _lines(status_normal.stderr))
    )
    warnings = [warning for warning in warnings if warning]

    minimum_paths = minimum_a35r1_checkpoint_paths(workspace_root)
    minimum_status = []
    for relative in minimum_paths:
        absolute = workspace_root / relative
        if relative in tracked:
            git_role = "tracked"
        elif relative in untracked or relative in SNAPSHOT_REPORT_PATHS:
            git_role = "untracked"
        else:
            git_role = "absent_or_ignored"
        exists = absolute.is_file()
        item: dict[str, Any] = {
            "path": relative,
            "exists": exists,
            "git_role": git_role,
            "release_role": (
                "aggregate_or_lifecycle_candidate_requires_license_and_content_review"
                if relative in MICHIGAN_PUBLIC_CANDIDATE_PATHS
                else "internal_recovery_candidate"
            ),
        }
        if exists:
            item["size_bytes"] = absolute.stat().st_size
            item["sha256"] = _sha256(absolute)
        minimum_status.append(item)

    external: dict[str, Any] = {
        "configured": external_data_root is not None,
        "recursive_enumeration_performed_by_inventory_script": False,
        "top_level_enumeration_performed_by_inventory_script": False,
        "eligible_for_git_or_public_release": False,
        "classification": "large_raw_or_private_local_data_excluded",
    }
    if external_data_root is not None:
        external_resolved = external_data_root.resolve()
        external.update(
            {
                "path": str(external_resolved),
                "exists": external_resolved.exists(),
                "inside_workspace": (
                    external_resolved == workspace_root
                    or workspace_root in external_resolved.parents
                ),
            }
        )

    head = _git(workspace_root, "rev-parse", "HEAD").stdout.decode().strip()
    branch = _git(workspace_root, "branch", "--show-current").stdout.decode().strip()
    timestamp = snapshot_time or datetime.now(timezone.utc).astimezone().isoformat()
    michigan_summary = _michigan_terminal_summary(workspace_root)
    return {
        "schema_version": "lifetwin.worktree_recovery_inventory.v1.r1",
        "snapshot_time": timestamp,
        "snapshot_time_source": (
            "explicit_test_or_replay_value"
            if snapshot_time is not None
            else "program_clock_after_read_only_inventory_before_exclusive_write"
        ),
        "classification": "read_only_inventory_not_release_not_git_checkpoint",
        "forward_snapshot_lineage": {
            "supersedes_without_overwriting": sorted(LEGACY_SNAPSHOT_REPORT_PATHS),
            "reason": (
                "The legacy 02:43 snapshot postdated its file write time and omitted "
                "the already-sealed Michigan terminal. It remains immutable history."
            ),
        },
        "workspace_root": str(workspace_root),
        "git": {
            "branch": branch,
            "head": head,
            "tracked_file_count": len(tracked),
            "tracked_changed_count": len(tracked_changes),
            "tracked_changed_paths": tracked_changes,
            "untracked_file_count_excluding_this_snapshot_pair": len(untracked),
            "collapsed_status_entry_count": len(status_normal_lines),
            "permission_or_status_warnings": warnings,
            "untracked_categories": _path_stats(workspace_root, sorted(untracked)),
        },
        "scratch_hygiene": _scratch_rule_status(workspace_root),
        "minimum_A35R1_recovery_checkpoint": {
            "scope": (
                "minimum A35R1 current protocol/state/method chain plus immutable "
                "Michigan aggregate terminal; not a model-run or public release package"
            ),
            "path_count": len(minimum_status),
            "paths": minimum_status,
            "blanket_q1_output_directory_add_forbidden": True,
        },
        "michigan_A35R1_terminal": michigan_summary,
        "release_manifest_drift": _release_manifest_drift(
            workspace_root,
            len(untracked),
            minimum_paths,
        ),
        "external_data_boundary": external,
        "actions_performed_by_inventory_script": {
            "files_deleted": False,
            "files_moved": False,
            "git_staged": False,
            "git_committed": False,
            "git_pushed": False,
            "external_data_recursively_enumerated": False,
        },
    }


def write_inventory_exclusive(
    output_path: Path,
    workspace_root: Path,
    *,
    external_data_root: Path | None = None,
) -> dict[str, Any]:
    output_path = output_path.resolve()
    if output_path.exists():
        raise FileExistsError(f"refusing to overwrite snapshot: {output_path}")
    payload = build_inventory(
        workspace_root,
        external_data_root=external_data_root,
    )
    encoded = (json.dumps(payload, ensure_ascii=False, indent=2) + "\n").encode("utf-8")
    descriptor = os.open(output_path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o644)
    try:
        with os.fdopen(descriptor, "wb") as handle:
            handle.write(encoded)
            handle.flush()
            os.fsync(handle.fileno())
    except BaseException:
        # Do not unlink a partial output: a failed attempt is evidence and the
        # exclusive name must never be silently reused.
        raise
    return payload


__all__ = [
    "SNAPSHOT_REPORT_PATHS",
    "build_inventory",
    "classify_untracked_path",
    "minimum_a35r1_checkpoint_paths",
    "write_inventory_exclusive",
]
