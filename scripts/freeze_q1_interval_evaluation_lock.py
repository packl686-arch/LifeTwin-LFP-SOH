from __future__ import annotations

import argparse
from pathlib import Path

from lifetwin.experiments.q1_interval_evaluation_lock import (
    write_interval_evaluation_lock_receipt,
)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--workspace-root", type=Path, required=True)
    args = parser.parse_args()
    receipt = write_interval_evaluation_lock_receipt(args.workspace_root)
    print(receipt["bundle_sha256"])
    print(receipt["decision"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
