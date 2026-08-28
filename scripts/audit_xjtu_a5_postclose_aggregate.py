from __future__ import annotations

import argparse
import json
from pathlib import Path

from lifetwin.data.xjtu_a5_postclose_aggregate import (
    aggregate_xjtu_postclose,
    load_restricted_xjtu_records,
)


RULE_BUNDLE = "4049934097eace533854e236736a6578bc1269e2038722a11f1d591cdbd278b6"


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--custody-directory", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if args.output.exists():
        raise FileExistsError("refusing to overwrite XJTU post-close aggregate")
    records, evidence = load_restricted_xjtu_records(
        args.custody_directory,
        expected_rule_bundle_sha256=RULE_BUNDLE,
    )
    result = aggregate_xjtu_postclose(records, custody_evidence=evidence)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(
        json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    print(
        json.dumps(
            {
                "computation_status": result["computation_status"],
                "scientific_gate_status": result["scientific_gate_status"],
                "holdout_family_count_increment": 0,
                "individual_rows_or_ids_exported": False,
            },
            sort_keys=True,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
