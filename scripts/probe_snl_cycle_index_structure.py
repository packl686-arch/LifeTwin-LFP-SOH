from __future__ import annotations

import argparse
import json
from pathlib import Path

from lifetwin.data.integrity import canonical_json_sha256
from lifetwin.data.snl_cycle_index_probe import probe_snl_cycle_indices


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Probe only SNL Cycle_Index structure after a failed qualification"
    )
    parser.add_argument("root", type=Path)
    parser.add_argument("manifest", type=Path)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--overwrite", action="store_true")
    args = parser.parse_args()
    if args.output.exists() and not args.overwrite:
        raise FileExistsError(f"refusing to overwrite existing artifact: {args.output}")
    manifest = json.loads(args.manifest.read_text(encoding="utf-8"))
    payload = probe_snl_cycle_indices(args.root, manifest)
    report = {**payload, "probe_content_sha256": canonical_json_sha256(payload)}
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(
        json.dumps(report, indent=2, ensure_ascii=False, allow_nan=False) + "\n",
        encoding="utf-8",
    )
    print(json.dumps(report, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
