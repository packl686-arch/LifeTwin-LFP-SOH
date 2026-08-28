from __future__ import annotations

import argparse
from pathlib import Path

from lifetwin.experiments.q1_source_gate_status import (
    write_q1_source_gate_status_receipt,
)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--project-root", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    receipt = write_q1_source_gate_status_receipt(args.project_root, args.output)
    print(receipt["bundle_sha256"])
    print(receipt["counts"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
