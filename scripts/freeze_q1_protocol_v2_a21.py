from __future__ import annotations

import argparse
from pathlib import Path

from lifetwin.experiments.q1_protocol_v2_a21 import write_protocol_a21_receipts


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--workspace-root", type=Path, required=True)
    args = parser.parse_args()
    result = write_protocol_a21_receipts(args.workspace_root)
    print(result["amendment_a21_bundle_sha256"])
    print(result["effective_protocol_chain_sha256"])
    print(result["decision"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
