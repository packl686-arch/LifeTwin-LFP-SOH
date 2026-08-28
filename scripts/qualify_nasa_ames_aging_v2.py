from __future__ import annotations

import argparse
from pathlib import Path

from lifetwin.data.nasa_ames_aging_qualification_v2 import (
    write_nasa_ames_aging_qualification,
)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--source-dir", type=Path, required=True)
    parser.add_argument("--protocol-dir", type=Path, required=True)
    parser.add_argument("--output-dir", type=Path, required=True)
    args = parser.parse_args()
    result = write_nasa_ames_aging_qualification(
        args.source_dir,
        args.protocol_dir,
        args.output_dir,
    )
    print(result["summary"]["source_snapshot_sha256"])
    print(result["summary"]["gate"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
