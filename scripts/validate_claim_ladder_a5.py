from __future__ import annotations

import argparse
from pathlib import Path

from lifetwin.experiments.q1_claim_ladder_a5 import (
    write_claim_ladder_a5_receipt,
)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--workspace-root", type=Path, required=True)
    args = parser.parse_args()
    result = write_claim_ladder_a5_receipt(args.workspace_root)
    print(result["decision"])
    print(result["combined_transport_scenarios"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
