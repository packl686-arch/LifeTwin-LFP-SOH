from __future__ import annotations

import argparse
import json
from pathlib import Path

from lifetwin.experiments.reproducibility_checkpoint import (
    build_inventory,
    write_inventory_exclusive,
)


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Read-only LifeTwin worktree/recovery checkpoint inventory."
    )
    parser.add_argument("--workspace-root", type=Path, default=Path("."))
    parser.add_argument("--external-data-root", type=Path)
    parser.add_argument("--snapshot-time")
    parser.add_argument(
        "--write-json-exclusive",
        type=Path,
        help=(
            "Create a new snapshot exactly once using the program clock. "
            "Existing targets are never overwritten."
        ),
    )
    args = parser.parse_args()
    if args.write_json_exclusive is not None:
        if args.snapshot_time is not None:
            parser.error("--snapshot-time is not allowed with exclusive final write")
        payload = write_inventory_exclusive(
            args.write_json_exclusive,
            args.workspace_root,
            external_data_root=args.external_data_root,
        )
        print(
            json.dumps(
                {
                    "output": str(args.write_json_exclusive),
                    "snapshot_time": payload["snapshot_time"],
                    "status": "written_exclusively",
                },
                ensure_ascii=False,
                indent=2,
            )
        )
        return 0
    payload = build_inventory(
        args.workspace_root,
        external_data_root=args.external_data_root,
        snapshot_time=args.snapshot_time,
    )
    print(json.dumps(payload, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
