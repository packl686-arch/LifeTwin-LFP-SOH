from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

from lifetwin.data.integrity import canonical_json_sha256
from lifetwin.data.tongji_archive_inventory import (
    inventory_tongji_archives,
    load_tongji_inventory_rule,
    load_tongji_raw_snapshot,
)


def _sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def main() -> int:
    parser = argparse.ArgumentParser(
        description=(
            "Verify Tongji raw archive hashes and inventory ZIP central "
            "directories without opening member payloads"
        )
    )
    parser.add_argument("root", type=Path)
    parser.add_argument("snapshot", type=Path)
    parser.add_argument("inventory_rule", type=Path)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if args.output.exists():
        raise FileExistsError(f"refusing to overwrite existing artifact: {args.output}")

    snapshot = load_tongji_raw_snapshot(args.snapshot)
    inventory_rule = load_tongji_inventory_rule(args.inventory_rule)
    payload = inventory_tongji_archives(
        args.root,
        snapshot,
        inventory_rule,
        snapshot_file_sha256=_sha256_file(args.snapshot),
        inventory_rule_file_sha256=_sha256_file(args.inventory_rule),
    )
    report = {**payload, "inventory_content_sha256": canonical_json_sha256(payload)}
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(
        json.dumps(report, indent=2, ensure_ascii=False, allow_nan=False) + "\n",
        encoding="utf-8",
    )
    print(
        json.dumps(
            {
                "identity_gate_passed": report["identity_conservation"][
                    "identity_gate_passed"
                ],
                "identity_count_by_archive": report["identity_conservation"][
                    "identity_count_by_archive"
                ],
                "total_composite_identity_count": report["identity_conservation"][
                    "total_composite_identity_count"
                ],
                "training_authorized": report["assertions"]["training_authorized"],
            },
            ensure_ascii=False,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

