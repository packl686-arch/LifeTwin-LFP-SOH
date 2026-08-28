from __future__ import annotations

import argparse
import json
from pathlib import Path

from lifetwin.experiments.a35r1_effective_builder import (
    apply_freeze_plan,
    build_freeze_plan,
    run_engineering_checks,
)


ROOT = Path(__file__).resolve().parents[1]


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Dry-run or reviewed-digest activation of LifeTwin A35R1."
    )
    parser.add_argument(
        "--apply",
        action="store_true",
        help="Apply the exact plan; default is read-only dry-run.",
    )
    parser.add_argument(
        "--reviewed-digest",
        help="Exact digest printed by the reviewed dry-run; mandatory with --apply.",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    args = _parser().parse_args(argv)
    if args.apply and not args.reviewed_digest:
        raise SystemExit("--apply requires --reviewed-digest")
    if not args.apply and args.reviewed_digest:
        raise SystemExit("--reviewed-digest is accepted only with --apply")

    checks = run_engineering_checks(ROOT)
    plan = build_freeze_plan(ROOT, checks)
    if args.apply:
        result = apply_freeze_plan(
            ROOT,
            plan,
            reviewed_digest=args.reviewed_digest,
        )
    else:
        result = dict(plan.summary)
    print(json.dumps(result, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
