from __future__ import annotations

import argparse
import json
from pathlib import Path

from lifetwin.evaluation.interval_endpoint_shift_a5 import (
    audit_endpoint_shifts,
    read_endpoint_records,
)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if args.output.exists():
        raise FileExistsError("refusing to overwrite endpoint-shift audit")
    records = read_endpoint_records(args.input)
    result = audit_endpoint_shifts(records, source_path=args.input)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(
        json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    print(json.dumps(result, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
