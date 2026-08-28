from __future__ import annotations

import argparse
import csv
import hashlib
import json
from pathlib import Path
import sys
from typing import Mapping

from lifetwin.data.integrity import canonical_json_sha256
from lifetwin.data.tongji_prefix_package import (
    TongjiPrefixPackageError,
    build_tongji_confirmation_prefix_package,
    verify_tongji_snapshot,
)
from scripts.validate_confirmation_prefix_package import (
    validate_confirmation_prefix_package,
)


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _write_json_new(path: Path, value: object) -> None:
    if path.exists():
        raise FileExistsError(f"refusing to overwrite existing artifact: {path}")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(value, indent=2, ensure_ascii=False, allow_nan=False) + "\n",
        encoding="utf-8",
    )


def _load_run_plan(path: Path) -> dict[str, object]:
    plan = json.loads(path.read_text(encoding="utf-8"))
    payload = dict(plan)
    expected_content_hash = payload.pop("run_plan_content_sha256", None)
    if canonical_json_sha256(payload) != expected_content_hash:
        raise TongjiPrefixPackageError("run-plan canonical hash changed")
    if plan.get("authorization", {}).get("training_authorized") is not False:
        raise TongjiPrefixPackageError("run plan cannot authorize training")
    return plan


def _verify_frozen_artifacts(
    plan: Mapping[str, object],
    *,
    workspace_root: Path,
) -> None:
    artifacts = plan.get("frozen_artifacts")
    if not isinstance(artifacts, Mapping):
        raise TongjiPrefixPackageError("run plan frozen artifacts are missing")
    for relative_path, expected_sha256 in artifacts.items():
        path = workspace_root / str(relative_path)
        if not path.is_file() or _sha256(path) != expected_sha256:
            raise TongjiPrefixPackageError(
                f"frozen artifact hash changed: {relative_path}"
            )


def _qualification_at_risk_counts(path: Path) -> dict[int, int]:
    with path.open("r", encoding="utf-8-sig", newline="") as stream:
        rows = list(csv.DictReader(stream))
    if len(rows) != 2 or {row["prefix_p"] for row in rows} != {"50", "100"}:
        raise TongjiPrefixPackageError("Tongji qualification summary changed shape")
    if any(row["qualification_pass"] != "true" for row in rows):
        raise TongjiPrefixPackageError("Tongji qualification gate is not passed")
    return {
        int(row["prefix_p"]): int(row["at_risk_at_landmark_count"])
        for row in rows
    }


def main() -> int:
    parser = argparse.ArgumentParser(
        description=(
            "Build the frozen Tongji outcome-free process-sealed p50/p100 package"
        )
    )
    parser.add_argument("source_root", type=Path)
    parser.add_argument("package_directory", type=Path)
    parser.add_argument("custody_directory", type=Path)
    parser.add_argument("--run-plan", type=Path, required=True)
    parser.add_argument("--audit-output", type=Path, required=True)
    parser.add_argument("--validation-output", type=Path, required=True)
    args = parser.parse_args()

    try:
        workspace_root = Path(__file__).resolve().parents[1]
        plan = _load_run_plan(args.run_plan)
        _verify_frozen_artifacts(plan, workspace_root=workspace_root)
        paths = plan["paths"]
        if not isinstance(paths, Mapping):
            raise TongjiPrefixPackageError("run plan paths are missing")
        expected_paths = {
            "source_root": args.source_root,
            "package_directory": args.package_directory,
            "custody_directory": args.custody_directory,
            "audit_output": args.audit_output,
            "validation_output": args.validation_output,
        }
        for name, requested in expected_paths.items():
            frozen = Path(str(paths[name])).resolve()
            if requested.resolve() != frozen:
                raise TongjiPrefixPackageError(f"requested {name} differs from run plan")

        snapshot_path = workspace_root / str(paths["snapshot_artifact"])
        rule_path = workspace_root / str(paths["qualification_rule_artifact"])
        summary_path = workspace_root / str(paths["qualification_summary_artifact"])
        rule = json.loads(rule_path.read_text(encoding="utf-8"))
        raw_strata = rule.get("archive_strata")
        if not isinstance(raw_strata, Mapping):
            raise TongjiPrefixPackageError("Tongji qualification strata are missing")
        domain_ids = plan.get("chemistry_domain_ids_by_archive")
        if not isinstance(domain_ids, Mapping):
            raise TongjiPrefixPackageError("chemistry-domain mapping is missing")
        stratum_rules = {
            archive_name: {
                **dict(stratum),
                "chemistry_domain": domain_ids[archive_name],
            }
            for archive_name, stratum in raw_strata.items()
            if isinstance(stratum, Mapping)
        }
        expected_counts = plan.get("expected_identity_count_by_archive")
        if not isinstance(expected_counts, Mapping):
            raise TongjiPrefixPackageError("expected identity counts are missing")
        archive_paths = {
            name: args.source_root / name for name in expected_counts
        }

        def verify_before_pass(prefix: int) -> None:
            print(
                json.dumps(
                    {
                        "stage": "full_snapshot_verification_before_prefix_pass",
                        "prefix_p": prefix,
                    },
                    ensure_ascii=False,
                ),
                flush=True,
            )
            verify_tongji_snapshot(args.source_root, snapshot_path)

        def progress(prefix: int, current: int, total: int) -> None:
            if current == 1 or current % 10 == 0 or current == total:
                print(
                    json.dumps(
                        {
                            "stage": "direct_prefix_read",
                            "prefix_p": prefix,
                            "completed_members": current,
                            "total_members": total,
                        },
                        ensure_ascii=False,
                    ),
                    flush=True,
                )

        result = build_tongji_confirmation_prefix_package(
            archive_paths,
            stratum_rules,
            expected_identity_counts={
                str(name): int(count) for name, count in expected_counts.items()
            },
            expected_at_risk_counts=_qualification_at_risk_counts(summary_path),
            package_directory=args.package_directory,
            custody_directory=args.custody_directory,
            package_metadata=plan["package_metadata"],
            before_landmark_pass=verify_before_pass,
            progress=progress,
        )
        validation = validate_confirmation_prefix_package(args.package_directory)
        if validation["machine_package_valid"] is not True:
            raise TongjiPrefixPackageError("generated package failed machine validation")
        audit_payload = {
            **result,
            "run_plan_file_sha256": _sha256(args.run_plan),
            "run_plan_content_sha256": plan["run_plan_content_sha256"],
            "machine_validation_status": validation["status"],
            "machine_package_valid": validation["machine_package_valid"],
            "confirmation_prefix_release_authorized": False,
            "training_authorized": False,
            "confirmation_scoring_authorized": False,
        }
        audit = {
            **audit_payload,
            "audit_content_sha256": canonical_json_sha256(audit_payload),
        }
        _write_json_new(args.audit_output, audit)
        _write_json_new(args.validation_output, validation)
    except (
        OSError,
        UnicodeError,
        csv.Error,
        json.JSONDecodeError,
        KeyError,
        TypeError,
        ValueError,
        FileExistsError,
    ) as exc:
        print(
            json.dumps(
                {
                    "status": "failed_closed",
                    "error": str(exc),
                    "individual_outcomes_exported": False,
                    "model_training_performed": False,
                    "training_authorized": False,
                    "confirmation_scoring_authorized": False,
                },
                ensure_ascii=False,
            ),
            file=sys.stderr,
        )
        return 1

    print(
        json.dumps(
            {
                "status": audit["status"],
                "package_id": audit["package_id"],
                "machine_validation_status": audit["machine_validation_status"],
                "common_opaque_cell_count": audit["common_opaque_cell_count"],
                "individual_outcomes_exported": False,
                "training_authorized": False,
                "confirmation_scoring_authorized": False,
            },
            ensure_ascii=False,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
