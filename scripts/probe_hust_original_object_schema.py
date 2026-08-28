from __future__ import annotations

import argparse
import json
from pathlib import Path

from lifetwin.data.hust_original_schema_probe import (
    probe_hust_mendeley_original_object_schema,
)


def main() -> int:
    parser = argparse.ArgumentParser(
        description=(
            "Reconstruct the frozen HUST Mendeley v2 Pickles under the exact "
            "static allowlist and export aggregate schema facts only."
        )
    )
    parser.add_argument("archive", type=Path)
    parser.add_argument("--static-probe", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    output = args.output.resolve()
    if output.exists():
        raise FileExistsError(f"Object schema probe output already exists: {output}")

    result = probe_hust_mendeley_original_object_schema(
        args.archive.resolve(),
        static_probe_path=args.static_probe.resolve(),
    )
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open("x", encoding="utf-8", newline="\n") as stream:
        json.dump(result, stream, indent=2, ensure_ascii=False, sort_keys=True)
        stream.write("\n")
    print(
        json.dumps(
            {
                "status": result["status"],
                "filename_outer_key_match_count": result["identity"][
                    "filename_outer_key_match_count"
                ],
                "p50_exact_key_prefix_available_count": result[
                    "prefix_presence_before_capacity_screen"
                ]["p50_exact_key_prefix_available_count"],
                "p100_exact_key_prefix_available_count": result[
                    "prefix_presence_before_capacity_screen"
                ]["p100_exact_key_prefix_available_count"],
                "capacity_values_inspected": result[
                    "prefix_presence_before_capacity_screen"
                ]["capacity_values_inspected"],
                "training_authorized": result["access_assertions"][
                    "training_authorized"
                ],
            },
            indent=2,
            ensure_ascii=False,
            sort_keys=True,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
