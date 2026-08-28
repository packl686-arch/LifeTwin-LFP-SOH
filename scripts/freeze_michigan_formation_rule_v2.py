from __future__ import annotations

import argparse
from pathlib import Path

from lifetwin.data.michigan_formation_qualification_v2 import (
    write_michigan_formation_rule_receipt,
)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--protocol-dir", type=Path, required=True)
    args = parser.parse_args()
    receipt = write_michigan_formation_rule_receipt(
        args.protocol_dir,
        args.protocol_dir / "MICHIGAN_FORMATION_QUALIFICATION_RULE_V2_0_RECEIPT.json",
    )
    print(receipt["rule_bundle_sha256"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
