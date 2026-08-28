from __future__ import annotations

import argparse
from datetime import datetime, timezone
import json
from pathlib import Path

from lifetwin.data.integrity import canonical_json_sha256
from lifetwin.data.isu_ilcc_docs_probe import (
    build_identity_commitment,
    load_document_snapshot,
)


def main() -> int:
    parser = argparse.ArgumentParser(
        description=(
            "Freeze a non-identifying commitment to the official ISU-ILCC "
            "Valid_cells identity set before raw ZIP member access"
        )
    )
    parser.add_argument("root", type=Path)
    parser.add_argument("manifest", type=Path)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if args.output.exists():
        raise FileExistsError(f"refusing to overwrite existing artifact: {args.output}")
    manifest = load_document_snapshot(args.manifest)
    payload = build_identity_commitment(
        args.root,
        manifest,
        generated_at_utc=datetime.now(timezone.utc).isoformat(
            timespec="milliseconds"
        ).replace("+00:00", "Z"),
    )
    report = {
        **payload,
        "commitment_content_sha256": canonical_json_sha256(payload),
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(
        json.dumps(report, indent=2, ensure_ascii=False, allow_nan=False) + "\n",
        encoding="utf-8",
    )
    print(json.dumps(report, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
