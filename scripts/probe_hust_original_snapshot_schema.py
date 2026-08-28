from __future__ import annotations

import argparse
import json
from pathlib import Path

from lifetwin.data.hust_original_schema_probe import (
    probe_hust_mendeley_original_pickle_opcodes,
)


def main() -> int:
    parser = argparse.ArgumentParser(
        description=(
            "Run the static aggregate-only Pickle opcode probe on the frozen "
            "HUST Mendeley v2 archive."
        )
    )
    parser.add_argument("archive", type=Path)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    output = args.output.resolve()
    if output.exists():
        raise FileExistsError(f"Static probe output already exists: {output}")

    result = probe_hust_mendeley_original_pickle_opcodes(args.archive.resolve())
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open("x", encoding="utf-8", newline="\n") as stream:
        json.dump(result, stream, indent=2, ensure_ascii=False, sort_keys=True)
        stream.write("\n")
    print(
        json.dumps(
            {
                "status": result["status"],
                "pkl_entry_count": result["coverage"]["pkl_entry_count"],
                "global_reference_count": len(
                    result["static_global_inventory"]
                ),
                "pickle_object_reconstruction_performed": result[
                    "access_assertions"
                ]["pickle_object_reconstruction_performed"],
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
