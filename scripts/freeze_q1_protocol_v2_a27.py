from __future__ import annotations

import argparse
import json
from pathlib import Path

from lifetwin.experiments.q1_protocol_v2_a27 import write_protocol_a27_receipts


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--workspace-root", type=Path, default=Path("."))
    args = parser.parse_args()
    result = write_protocol_a27_receipts(args.workspace_root)
    print(json.dumps(result, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
