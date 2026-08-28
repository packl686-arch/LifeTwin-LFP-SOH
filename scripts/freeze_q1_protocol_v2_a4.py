from __future__ import annotations

import argparse
from pathlib import Path

from lifetwin.experiments.q1_protocol_v2_a4 import write_protocol_a4_receipts


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--workspace-root", type=Path, required=True)
    args = parser.parse_args()
    receipt = write_protocol_a4_receipts(args.workspace_root)
    print(receipt["amendment_a4_bundle_sha256"])
    print(receipt["effective_protocol_chain_sha256"])
    print(receipt["decision"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
