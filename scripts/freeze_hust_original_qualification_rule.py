from __future__ import annotations

import argparse
import json
from pathlib import Path

from lifetwin.data.hust_original_prefix_release import (
    hust_original_qualification_rule,
    hust_original_qualification_rule_sha256,
)


def main() -> int:
    parser = argparse.ArgumentParser(
        description=(
            "Freeze the HUST Mendeley v2 dq/prefix/L80 rule before any numeric "
            "capacity access."
        )
    )
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    output = args.output.resolve()
    if output.exists():
        raise FileExistsError(f"HUST original rule already exists: {output}")
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(
        json.dumps(
            hust_original_qualification_rule(),
            indent=2,
            ensure_ascii=False,
            allow_nan=False,
        )
        + "\n",
        encoding="utf-8",
    )
    print(
        json.dumps(
            {
                "status": "frozen_before_numeric_capacity_access",
                "rule_sha256": hust_original_qualification_rule_sha256(),
                "training_authorized": False,
            },
            indent=2,
            ensure_ascii=False,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
