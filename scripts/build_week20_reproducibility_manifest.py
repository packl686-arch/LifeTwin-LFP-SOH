from __future__ import annotations

import argparse
import csv
import hashlib
import json
import subprocess
from pathlib import Path
from typing import Any


class ReproducibilityManifestError(ValueError):
    """Raised when a release membership or content contract is violated."""


def sha256_bytes(payload: bytes) -> str:
    return hashlib.sha256(payload).hexdigest().upper()


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest().upper()


def path_set_sha256(paths: list[str]) -> str:
    return sha256_bytes(("\n".join(sorted(paths)) + "\n").encode("utf-8"))


def _safe_relative(workspace: Path, path: Path) -> str:
    try:
        relative = path.resolve().relative_to(workspace.resolve())
    except ValueError as exc:
        raise ReproducibilityManifestError(
            f"allowlisted path escapes workspace: {path}"
        ) from exc
    return relative.as_posix()


def load_policy(path: Path) -> dict[str, Any]:
    policy = json.loads(path.read_text(encoding="utf-8"))
    if policy.get("schema_version") != "lifetwin.paper_release_policy.v2":
        raise ReproducibilityManifestError("release policy schema must be v2")
    if policy.get("default_action") != "exclude_unless_explicitly_allowlisted":
        raise ReproducibilityManifestError("release policy must be fail-closed")
    if not policy.get("groups") or not policy.get("forbidden_path_markers"):
        raise ReproducibilityManifestError("release policy is incomplete")
    return policy


def expand_policy(
    workspace: Path, policy: dict[str, Any]
) -> tuple[list[dict[str, object]], list[dict[str, object]]]:
    forbidden = tuple(str(item).lower() for item in policy["forbidden_path_markers"])
    records: list[dict[str, object]] = []
    lock_checks: list[dict[str, object]] = []
    seen: dict[str, str] = {}
    for group in policy["groups"]:
        group_id = str(group["group_id"])
        evidence_role = str(group["evidence_role"])
        canonicality = str(group["canonicality"])
        for rule in group["rules"]:
            rule_id = str(rule["rule_id"])
            rule_type = str(rule["rule_type"])
            if rule_type == "exact":
                raw_paths = [str(rule["path"])]
            elif rule_type == "glob_locked":
                pattern = str(rule["pattern"])
                raw_paths = sorted(
                    _safe_relative(workspace, path)
                    for path in workspace.glob(pattern)
                    if path.is_file()
                )
                observed_hash = path_set_sha256(raw_paths)
                expected_count = int(rule["expected_match_count"])
                expected_hash = str(rule["expected_path_set_sha256"]).upper()
                passed = len(raw_paths) == expected_count and observed_hash == expected_hash
                lock_checks.append(
                    {
                        "rule_id": rule_id,
                        "pattern": pattern,
                        "expected_count": expected_count,
                        "observed_count": len(raw_paths),
                        "expected_path_set_sha256": expected_hash,
                        "observed_path_set_sha256": observed_hash,
                        "passed": passed,
                    }
                )
                if not passed:
                    raise ReproducibilityManifestError(
                        f"locked glob membership changed for {rule_id}: "
                        f"count={len(raw_paths)}, path_set_sha256={observed_hash}"
                    )
            else:
                raise ReproducibilityManifestError(
                    f"unsupported rule type {rule_type!r}: {rule_id}"
                )

            if not raw_paths:
                raise ReproducibilityManifestError(f"rule matched no files: {rule_id}")
            for raw_path in raw_paths:
                path = workspace / raw_path
                if not path.is_file():
                    raise ReproducibilityManifestError(
                        f"exact allowlist member absent: {raw_path}"
                    )
                relative = _safe_relative(workspace, path)
                violation = next(
                    (item for item in forbidden if item in relative.lower()), None
                )
                if violation is not None:
                    raise ReproducibilityManifestError(
                        f"forbidden marker {violation!r} in allowlisted path {relative}"
                    )
                if relative in seen:
                    raise ReproducibilityManifestError(
                        f"file assigned by both {seen[relative]} and {rule_id}: {relative}"
                    )
                seen[relative] = rule_id
                profiles = rule.get("content_profile_by_suffix", {})
                content_profile = str(
                    profiles.get(path.suffix.lower(), rule.get("content_profile", "binary"))
                )
                stat = path.stat()
                records.append(
                    {
                        "path": relative,
                        "group_id": group_id,
                        "rule_id": rule_id,
                        "evidence_role": evidence_role,
                        "canonicality": canonicality,
                        "content_profile": content_profile,
                        "bytes": stat.st_size,
                        "sha256": sha256_file(path),
                        "suffix": path.suffix.lower(),
                    }
                )
    return sorted(records, key=lambda item: str(item["path"])), lock_checks


def read_csv(path: Path) -> tuple[list[str], list[dict[str, str]]]:
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle)
        return list(reader.fieldnames or []), list(reader)


def recursive_json_keys(value: object) -> set[str]:
    keys: set[str] = set()
    if isinstance(value, dict):
        for key, child in value.items():
            keys.add(str(key))
            keys.update(recursive_json_keys(child))
    elif isinstance(value, list):
        for child in value:
            keys.update(recursive_json_keys(child))
    return keys


def validate_content(
    workspace: Path, records: list[dict[str, object]], policy: dict[str, Any]
) -> dict[str, object]:
    sensitive = {str(item).lower() for item in policy["sensitive_individual_keys"]}
    scanned: list[str] = []
    violations: list[str] = []
    profile_counts: dict[str, int] = {}
    competitor_expected = [
        "work_key",
        "year",
        "method_or_resource",
        "data_breadth",
        "chemistry",
        "target_adaptation",
        "endpoint",
        "censoring_treatment",
        "evaluation_split",
        "uncertainty_or_abstention",
        "code_and_data_status",
        "verified_evidence",
        "relation_to_lifetwin",
        "next_protocol_action",
    ]
    figure_schemas = {
        "fig1_evidence_roles.csv": "dataset,chemistry,role,p50_cells,p50_events,p100_cells,p100_events,model_access",
        "fig2_model_baselines.csv": "prefix_p,model_id,model_label,mean_seed_campaign_macro_MALE,worst_seed_campaign_MALE,selected",
        "fig3_aurc_summary.csv": "prefix_p,method_id,median_seed_campaign_macro_aurc",
        "fig3_risk_coverage.csv": "prefix_p,method_id,selective_coverage,risk_q25,risk_median,risk_q75",
        "fig4_interval_coverage_width.csv": "source_family_id,campaign_id,prefix_p,model_seed,empirical_interval_coverage,mean_log_interval_width,observed_event_count",
        "fig5_decision_stability.csv": "metric,value,analysis_role",
        "fig5_robustness_deltas.csv": "prefix_p,scenario_id,mean_absolute_log_error_delta,aurc_delta,interval_coverage_delta",
        "fig6_failure_modes.csv": "stage,diagnostic,evidence,implication",
    }
    for record in records:
        profile = str(record["content_profile"])
        profile_counts[profile] = profile_counts.get(profile, 0) + 1
        path = workspace / str(record["path"])
        if profile == "aggregate_json":
            scanned.append(str(record["path"]))
            payload = json.loads(path.read_text(encoding="utf-8"))
            bad = sorted(key for key in recursive_json_keys(payload) if key.lower() in sensitive)
            if bad:
                violations.append(f"{record['path']}: sensitive JSON keys {bad}")
        elif profile in {"aggregate_csv", "competitor_csv", "figure_csv", "simulation_csv"}:
            scanned.append(str(record["path"]))
            fields, rows = read_csv(path)
            bad = sorted(field for field in fields if field.lower() in sensitive)
            if bad:
                violations.append(f"{record['path']}: sensitive CSV columns {bad}")
            if profile == "competitor_csv":
                keys = [row.get("work_key", "") for row in rows]
                if fields != competitor_expected or len(rows) != 13 or len(set(keys)) != 13:
                    violations.append(
                        f"{record['path']}: competitor schema/count/uniqueness mismatch"
                    )
                lifetwin_rows = [
                    row for row in rows if row.get("work_key", "").startswith("LifeTwin")
                ]
                lifetwin = lifetwin_rows[0] if len(lifetwin_rows) == 1 else None
                if lifetwin is None or "ISU NMC/graphite" not in lifetwin.get("chemistry", ""):
                    violations.append(f"{record['path']}: LifeTwin chemistry is inconsistent")
            elif profile == "figure_csv":
                expected = figure_schemas.get(path.name)
                if expected is None or fields != expected.split(","):
                    violations.append(f"{record['path']}: unrecognized figure CSV schema")
            elif profile == "simulation_csv":
                required = {
                    "true_delta",
                    "between_family_sd",
                    "holdout_family_count",
                    "ci95_coverage_probability",
                }
                if not required.issubset(fields) or len(rows) != 60:
                    violations.append(f"{record['path']}: simulation schema/count mismatch")
        elif profile in {"manuscript", "supplement"}:
            scanned.append(str(record["path"]))
            text = path.read_text(encoding="utf-8")
            if profile == "manuscript":
                if "**Full manuscript:** Version 3" not in text:
                    violations.append(f"{record['path']}: not manuscript Version 3")
                if [text.count(f"![Figure {number}:") for number in range(1, 7)] != [1] * 6:
                    violations.append(f"{record['path']}: figure callout count mismatch")
            lines = text.splitlines()
            table_headers = [
                line.lower()
                for index, line in enumerate(lines[:-1])
                if line.startswith("|")
                and lines[index + 1].lstrip().startswith("|---")
                and any(key in line.lower() for key in sensitive)
            ]
            if table_headers:
                violations.append(f"{record['path']}: possible individual-data table header")

    return {
        "scanned_file_count": len(scanned),
        "scanned_files": sorted(scanned),
        "profile_counts": dict(sorted(profile_counts.items())),
        "sensitive_individual_keys_checked": sorted(sensitive),
        "violation_count": len(violations),
        "violations": violations,
        "all_content_checks_passed": not violations,
    }


def git_binding(workspace: Path) -> dict[str, object]:
    def run(*args: str) -> subprocess.CompletedProcess[bytes]:
        return subprocess.run(
            ["git", *args],
            cwd=workspace,
            check=False,
            capture_output=True,
        )

    head = run("rev-parse", "HEAD")
    modified = run("status", "--porcelain", "--untracked-files=no")
    untracked = run("ls-files", "--others", "--exclude-standard", "-z")
    head_text = head.stdout.decode("ascii", errors="replace").strip()
    untracked_paths = [
        item.decode("utf-8", errors="replace").replace("\\", "/")
        for item in untracked.stdout.split(b"\0")
        if item
    ]
    generated_manifest_prefix = (
        "research/early_cycle_shift/week20_outputs/reproducibility_manifest_v2_"
    )
    relevant_untracked_paths = [
        path for path in untracked_paths if not path.startswith(generated_manifest_prefix)
    ]
    untracked_count = len(relevant_untracked_paths)
    tracked_clean = not modified.stdout.strip()
    publishable = head.returncode == 0 and tracked_clean and untracked_count == 0
    return {
        "git_head": head_text if head.returncode == 0 else None,
        "tracked_worktree_clean": tracked_clean,
        "untracked_file_count": untracked_count,
        "generated_manifest_outputs_excluded_from_untracked_count": True,
        "revision_state": (
            "clean_committed_revision" if publishable else "uncommitted_workspace_hash_bound_only"
        ),
        "publishable_revision": publishable,
    }


def write_outputs(
    workspace: Path,
    output_dir: Path,
    policy_path: Path,
    policy: dict[str, Any],
    records: list[dict[str, object]],
    lock_checks: list[dict[str, object]],
    content_checks: dict[str, object],
) -> None:
    output_dir.mkdir(parents=True, exist_ok=True)
    inventory_path = output_dir / "paper_release_candidate_inventory.csv"
    with inventory_path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(records[0]))
        writer.writeheader()
        writer.writerows(records)

    group_counts: dict[str, int] = {}
    for record in records:
        group = str(record["group_id"])
        group_counts[group] = group_counts.get(group, 0) + 1
    content_tree_lines = [f"{item['path']}\t{item['sha256']}" for item in records]
    content_tree_sha256 = sha256_bytes(
        ("\n".join(content_tree_lines) + "\n").encode("utf-8")
    )
    payload: dict[str, object] = {
        "schema_version": "lifetwin.paper_release_candidate_manifest.v2",
        "policy_id": policy["policy_id"],
        "policy_path": _safe_relative(workspace, policy_path),
        "policy_sha256": sha256_file(policy_path),
        "action_performed": "hash_only_inventory_no_copy_no_publish_no_git_stage",
        "source_revision_binding": git_binding(workspace),
        "file_count": len(records),
        "total_bytes": sum(int(item["bytes"]) for item in records),
        "group_counts": dict(sorted(group_counts.items())),
        "content_tree_sha256": content_tree_sha256,
        "inventory_file": inventory_path.name,
        "inventory_sha256": sha256_file(inventory_path),
        "path_based_checks": {
            "default_exclusion_policy": True,
            "all_paths_within_workspace": True,
            "forbidden_path_markers_absent": True,
            "locked_membership_checks": lock_checks,
            "all_locked_memberships_passed": all(
                bool(check["passed"]) for check in lock_checks
            ),
        },
        "content_assertions": content_checks,
        "explicit_exclusions": policy["explicit_exclusions"],
        "release_actions": {
            "files_copied": False,
            "files_published": False,
            "git_staging_performed": False,
            "doi_created": False,
        },
    }
    manifest_path = output_dir / "paper_release_candidate_manifest.json"
    manifest_path.write_text(
        json.dumps(payload, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
        newline="\n",
    )


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Create a content-checked, membership-locked paper inventory."
    )
    parser.add_argument("--workspace", required=True, type=Path)
    parser.add_argument("--policy", required=True, type=Path)
    parser.add_argument("--output-dir", required=True, type=Path)
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    workspace = args.workspace.resolve()
    policy_path = args.policy.resolve()
    policy = load_policy(policy_path)
    records, lock_checks = expand_policy(workspace, policy)
    content_checks = validate_content(workspace, records, policy)
    if not content_checks["all_content_checks_passed"]:
        raise ReproducibilityManifestError(
            f"content checks failed: {content_checks['violations']}"
        )
    write_outputs(
        workspace,
        args.output_dir.resolve(),
        policy_path,
        policy,
        records,
        lock_checks,
        content_checks,
    )
    print(f"candidate_file_count={len(records)}")
    print(f"content_scanned_file_count={content_checks['scanned_file_count']}")
    print("action=hash_only_inventory_no_copy_no_publish_no_git_stage")


if __name__ == "__main__":
    main()
