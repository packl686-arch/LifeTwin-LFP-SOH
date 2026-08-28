"""Dry-run or explicitly apply the Michigan A35R1 source implementation lock."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from lifetwin.experiments.michigan_a35r1_source_lock import (
    apply_michigan_a35r1_source_lock_plan,
    build_michigan_a35r1_source_lock_plan,
)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--workspace-root", type=Path, required=True)
    parser.add_argument("--passed-count", type=int, required=True)
    parser.add_argument("--verification-time", required=True)
    parser.add_argument("--ruff-passed", action="store_true", required=True)
    parser.add_argument("--apply", action="store_true")
    parser.add_argument("--reviewed-plan-digest")
    args = parser.parse_args()

    if args.apply:
        if args.reviewed_plan_digest is None:
            parser.error("--apply requires --reviewed-plan-digest")
        plan = apply_michigan_a35r1_source_lock_plan(
            args.workspace_root,
            passed_count=args.passed_count,
            verification_time=args.verification_time,
            ruff_passed=args.ruff_passed,
            reviewed_plan_digest=args.reviewed_plan_digest,
        )
        mode = "applied"
    else:
        if args.reviewed_plan_digest is not None:
            parser.error("--reviewed-plan-digest is only valid with --apply")
        plan = build_michigan_a35r1_source_lock_plan(
            args.workspace_root,
            passed_count=args.passed_count,
            verification_time=args.verification_time,
            ruff_passed=args.ruff_passed,
        )
        mode = "dry_run_no_write"

    print(
        json.dumps(
            {
                "mode": mode,
                "reviewed_plan_digest": plan.reviewed_plan_digest,
                "implementation_lock_path": str(plan.implementation_lock_path),
                "implementation_lock_sha256": plan.implementation_lock_sha256,
                "receipt_path": str(plan.receipt_path),
                "receipt_sha256": plan.receipt_sha256,
                "real_Michigan_CSV_bytes_read_by_builder": False,
                "CURRENT_files_modified_by_builder": False,
                "scientific_evidence_increased": False,
            },
            ensure_ascii=False,
            indent=2,
            sort_keys=True,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

