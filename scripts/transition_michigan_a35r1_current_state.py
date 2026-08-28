"""Dry-run or apply the reviewed Michigan A35R1 current-state transition."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from lifetwin.experiments.michigan_a35r1_state_transition import (
    apply_michigan_state_transition_plan,
    build_michigan_state_transition_plan,
)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--workspace-root", type=Path, default=Path("."))
    parser.add_argument("--status-time", required=True)
    parser.add_argument("--apply", action="store_true")
    parser.add_argument("--reviewed-digest")
    args = parser.parse_args()

    plan = build_michigan_state_transition_plan(
        args.workspace_root,
        status_time=args.status_time,
    )
    if not args.apply:
        print(json.dumps(plan.summary, indent=2, sort_keys=True))
        return 0
    if not args.reviewed_digest:
        parser.error("--apply requires --reviewed-digest")
    result = apply_michigan_state_transition_plan(
        args.workspace_root,
        plan,
        reviewed_digest=args.reviewed_digest,
    )
    print(json.dumps(result, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
