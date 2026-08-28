from __future__ import annotations

import argparse
import json
from pathlib import Path

from lifetwin.data.hust_snapshot import audit_hust_mendeley_original_transport


def main() -> int:
    parser = argparse.ArgumentParser(
        description=(
            "Hash and inventory the official HUST Mendeley v2 object without "
            "opening any Pickle member."
        )
    )
    parser.add_argument("archive", type=Path)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    output = args.output.resolve()
    if output.exists():
        raise FileExistsError(f"Snapshot audit output already exists: {output}")

    result = audit_hust_mendeley_original_transport(args.archive.resolve())
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open("x", encoding="utf-8", newline="\n") as stream:
        json.dump(result, stream, indent=2, ensure_ascii=False, sort_keys=True)
        stream.write("\n")
    print(
        json.dumps(
            {
                "snapshot_id": result["snapshot_id"],
                "archive_size_bytes": result["archive_size_bytes"],
                "archive_sha256": result["archive_sha256"],
                "physical_cell_count": result["inventory"][
                    "physical_cell_count"
                ],
                "pkl_entry_open_count": result["assertions"][
                    "pkl_entry_open_count"
                ],
                "training_authorized": result["assertions"][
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
