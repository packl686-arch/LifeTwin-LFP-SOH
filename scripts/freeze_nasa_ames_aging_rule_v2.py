from __future__ import annotations

import argparse
from pathlib import Path

from lifetwin.data.nasa_ames_aging_qualification_v2 import (
    write_nasa_ames_aging_rule_receipt,
)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--protocol-dir", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    receipt = write_nasa_ames_aging_rule_receipt(args.protocol_dir, args.output)
    print(receipt["rule_bundle_sha256"])
    print(receipt["decision"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
