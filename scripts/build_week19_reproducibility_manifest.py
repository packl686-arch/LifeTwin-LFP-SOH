from __future__ import annotations

import argparse
import csv
import hashlib
import json
from pathlib import Path
from typing import Any


class ReproducibilityManifestError(ValueError):
    """Raised when a candidate paper-release inventory is unsafe or incomplete."""


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest().upper()


def load_policy(path: Path) -> dict[str, Any]:
    policy = json.loads(path.read_text(encoding="utf-8"))
    if policy.get("default_action") != "exclude_unless_explicitly_allowlisted":
        raise ReproducibilityManifestError("release policy must be fail-closed")
    if not policy.get("groups") or not policy.get("forbidden_path_markers"):
        raise ReproducibilityManifestError("release policy is incomplete")
    return policy


def _safe_relative(workspace: Path, path: Path) -> str:
    try:
        relative = path.resolve().relative_to(workspace.resolve())
    except ValueError as exc:
        raise ReproducibilityManifestError(
            f"allowlisted path escapes workspace: {path}"
        ) from exc
    return relative.as_posix()


def build_inventory(
    workspace: Path, policy: dict[str, Any]
) -> list[dict[str, object]]:
    forbidden = tuple(str(item).lower() for item in policy["forbidden_path_markers"])
    records: list[dict[str, object]] = []
    seen: dict[str, str] = {}
    for group in policy["groups"]:
        group_id = str(group["group_id"])
        evidence_role = str(group["evidence_role"])
        for pattern in group["patterns"]:
            matches = sorted(path for path in workspace.glob(str(pattern)) if path.is_file())
            if not matches:
                raise ReproducibilityManifestError(
                    f"allowlist pattern matched no files: {pattern}"
                )
            for path in matches:
                relative = _safe_relative(workspace, path)
                lowered = relative.lower()
                violation = next((item for item in forbidden if item in lowered), None)
                if violation is not None:
                    raise ReproducibilityManifestError(
                        f"forbidden marker {violation!r} in allowlisted path {relative}"
                    )
                previous = seen.get(relative)
                if previous is not None:
                    if previous != group_id:
                        raise ReproducibilityManifestError(
                            f"file assigned to multiple groups: {relative}"
                        )
                    continue
                seen[relative] = group_id
                stat = path.stat()
                records.append(
                    {
                        "path": relative,
                        "group_id": group_id,
                        "evidence_role": evidence_role,
                        "bytes": stat.st_size,
                        "sha256": sha256_file(path),
                        "suffix": path.suffix.lower(),
                    }
                )
    return sorted(records, key=lambda item: str(item["path"]))


def write_outputs(
    workspace: Path,
    output_dir: Path,
    policy_path: Path,
    policy: dict[str, Any],
    records: list[dict[str, object]],
) -> None:
    output_dir.mkdir(parents=True, exist_ok=True)
    inventory_path = output_dir / "paper_release_candidate_inventory.csv"
    with inventory_path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(
            handle,
            fieldnames=(
                "path",
                "group_id",
                "evidence_role",
                "bytes",
                "sha256",
                "suffix",
            ),
        )
        writer.writeheader()
        writer.writerows(records)

    group_counts: dict[str, int] = {}
    suffix_counts: dict[str, int] = {}
    for record in records:
        group = str(record["group_id"])
        suffix = str(record["suffix"] or "[none]")
        group_counts[group] = group_counts.get(group, 0) + 1
        suffix_counts[suffix] = suffix_counts.get(suffix, 0) + 1
    payload: dict[str, object] = {
        "schema_version": "lifetwin.paper_release_candidate_manifest.v1",
        "policy_id": policy["policy_id"],
        "policy_path": _safe_relative(workspace, policy_path),
        "policy_sha256": sha256_file(policy_path),
        "action_performed": "hash_only_inventory_no_copy_no_publish_no_git_stage",
        "file_count": len(records),
        "total_bytes": sum(int(item["bytes"]) for item in records),
        "group_counts": dict(sorted(group_counts.items())),
        "suffix_counts": dict(sorted(suffix_counts.items())),
        "inventory_file": inventory_path.name,
        "inventory_sha256": sha256_file(inventory_path),
        "explicit_exclusions": policy["explicit_exclusions"],
        "assertions": {
            "default_exclusion_policy": True,
            "all_paths_within_workspace": True,
            "forbidden_markers_absent": True,
            "sealed_holdout_included": False,
            "individual_prefix_or_outcome_rows_included": False,
            "large_model_or_robustness_prediction_files_included": False,
            "competition_or_temporary_content_included": False,
            "files_copied": False,
            "files_published": False,
            "git_staging_performed": False,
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
        description="Create a fail-closed hash-only LifeTwin paper inventory."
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
    records = build_inventory(workspace, policy)
    write_outputs(workspace, args.output_dir.resolve(), policy_path, policy, records)
    print(f"candidate_file_count={len(records)}")
    print(f"candidate_total_bytes={sum(int(item['bytes']) for item in records)}")
    print("action=hash_only_inventory_no_copy_no_publish_no_git_stage")


if __name__ == "__main__":
    main()
