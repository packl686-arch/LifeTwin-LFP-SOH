from __future__ import annotations

import argparse
import json
from pathlib import Path

from lifetwin.data.hust_schema_probe import probe_frozen_hust_archive_schema


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Run the restricted aggregate-only HUST schema and identity probe."
    )
    parser.add_argument("archive", type=Path)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    output = args.output.resolve()
    if output.exists():
        raise FileExistsError(f"Probe output already exists: {output}")

    result = probe_frozen_hust_archive_schema(args.archive.resolve())
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open("x", encoding="utf-8", newline="\n") as stream:
        json.dump(result, stream, indent=2, ensure_ascii=False, sort_keys=True)
        stream.write("\n")
    print(
        json.dumps(
            {
                "status": result["status"],
                "physical_cell_count": result["physical_cell_count"],
                "filename_internal_id_match_count": result["identity"][
                    "filename_internal_id_match_count"
                ],
                "p50_sequence_available_count": result[
                    "prefix_presence_before_soh_and_l80_screen"
                ]["p50_sequence_available_count"],
                "p100_sequence_available_count": result[
                    "prefix_presence_before_soh_and_l80_screen"
                ]["p100_sequence_available_count"],
                "individual_curve_or_l80_exported": result["access_assertions"][
                    "individual_curve_or_l80_exported"
                ],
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
