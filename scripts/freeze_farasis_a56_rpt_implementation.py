from __future__ import annotations

import argparse
import hashlib
from pathlib import Path

from lifetwin.experiments.farasis_a56_rpt_lock import apply_lock, build_lock


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--workspace-root", type=Path, required=True)
    parser.add_argument("--verification-time", required=True)
    parser.add_argument("--passed-count", type=int, required=True)
    parser.add_argument("--test-command", required=True)
    parser.add_argument("--ruff-command", required=True)
    parser.add_argument("--apply", action="store_true")
    parser.add_argument("--reviewed-digest")
    args = parser.parse_args()
    lock_bytes, receipt_bytes, digest = build_lock(
        args.workspace_root,
        passed_count=args.passed_count,
        verification_time=args.verification_time,
        test_command=args.test_command,
        ruff_command=args.ruff_command,
    )
    print(f"reviewed_digest={digest}")
    print(f"lock_sha256={hashlib.sha256(lock_bytes).hexdigest()}")
    print(f"receipt_sha256={hashlib.sha256(receipt_bytes).hexdigest()}")
    if args.apply:
        if args.reviewed_digest != digest:
            parser.error("--reviewed-digest must match reviewed_digest")
        apply_lock(args.workspace_root, lock_bytes, receipt_bytes)
        print("APPLIED")
    else:
        print("DRY_RUN_ONLY")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
