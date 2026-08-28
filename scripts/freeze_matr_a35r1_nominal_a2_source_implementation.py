from __future__ import annotations

import argparse
import hashlib
from pathlib import Path

from lifetwin.experiments.matr_a35r1_nominal_a2_source_lock import apply_plan, build_plan


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--workspace-root", type=Path, required=True)
    parser.add_argument("--verification-time", required=True)
    parser.add_argument("--passed-count", type=int, required=True)
    parser.add_argument("--apply", action="store_true")
    parser.add_argument("--reviewed-digest")
    args = parser.parse_args()
    plan = build_plan(args.workspace_root.resolve(), verification_time=args.verification_time, passed_count=args.passed_count)
    print(f"reviewed_digest={plan.reviewed_digest}")
    print(f"lock_sha256={hashlib.sha256(plan.lock_bytes).hexdigest()}")
    print(f"receipt_sha256={hashlib.sha256(plan.receipt_bytes).hexdigest()}")
    if args.apply:
        if not args.reviewed_digest:
            parser.error("--reviewed-digest required with --apply")
        apply_plan(args.workspace_root.resolve(), plan, reviewed_digest=args.reviewed_digest)
        print("APPLIED")
    else:
        print("DRY_RUN_ONLY")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

