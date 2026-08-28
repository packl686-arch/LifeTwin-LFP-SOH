from __future__ import annotations

import argparse
from datetime import datetime
import json
from pathlib import Path

from lifetwin.experiments.stanford_a34_closeout import (
    apply_a34_closeout_plan,
    build_a34_closeout_plan,
    validate_a34_closeout_commit,
)


def main() -> int:
    parser = argparse.ArgumentParser(
        description=(
            "Verify Stanford A34 formal terminal output and dry-run its state closeout"
        )
    )
    parser.add_argument("--workspace-root", type=Path, default=Path("."))
    parser.add_argument(
        "--apply",
        action="store_true",
        help="apply the reviewed plan; dry-run is the default",
    )
    parser.add_argument(
        "--validate-committed",
        action="store_true",
        help="read-only validation of an already committed closeout",
    )
    parser.add_argument(
        "--expected-plan-sha256",
        help="required with --apply; copy from a prior dry-run",
    )
    parser.add_argument(
        "--status-time",
        help=(
            "timezone-aware ISO timestamp used to build the plan; pass the exact "
            "same value to dry-run and --apply"
        ),
    )
    args = parser.parse_args()
    if args.apply and args.validate_committed:
        parser.error("--apply and --validate-committed are mutually exclusive")
    if args.validate_committed:
        result = validate_a34_closeout_commit(args.workspace_root)
        print(json.dumps(result, indent=2, sort_keys=True))
        return 0
    if not args.status_time:
        parser.error(
            "--status-time is required so dry-run and --apply build identical bytes"
        )
    try:
        status_time = datetime.fromisoformat(args.status_time)
    except ValueError as exc:
        parser.error(f"--status-time is not valid ISO-8601: {exc}")
    if status_time.tzinfo is None:
        parser.error("--status-time must include a UTC offset")
    plan = build_a34_closeout_plan(args.workspace_root, status_time=status_time)
    if not args.apply:
        print(json.dumps(plan.summary(), indent=2, sort_keys=True))
        return 0
    if not args.expected_plan_sha256:
        parser.error("--expected-plan-sha256 is required with --apply")
    result = apply_a34_closeout_plan(
        args.workspace_root,
        plan,
        expected_plan_sha256=args.expected_plan_sha256,
    )
    print(json.dumps(result, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
