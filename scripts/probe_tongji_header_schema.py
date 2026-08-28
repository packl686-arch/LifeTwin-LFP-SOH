from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

from lifetwin.data.integrity import canonical_json_sha256
from lifetwin.data.tongji_archive_inventory import load_tongji_raw_snapshot
from lifetwin.data.tongji_header_probe import (
    load_tongji_archive_inventory,
    load_tongji_header_probe_rule,
    probe_tongji_headers,
)


def _sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Read one bounded CSV header per Tongji archive without data rows"
    )
    parser.add_argument("root", type=Path)
    parser.add_argument("snapshot", type=Path)
    parser.add_argument("inventory", type=Path)
    parser.add_argument("probe_rule", type=Path)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if args.output.exists():
        raise FileExistsError(f"refusing to overwrite existing artifact: {args.output}")

    snapshot = load_tongji_raw_snapshot(args.snapshot)
    inventory = load_tongji_archive_inventory(args.inventory)
    probe_rule = load_tongji_header_probe_rule(args.probe_rule)
    payload = probe_tongji_headers(
        args.root,
        snapshot,
        inventory,
        probe_rule,
        inventory_file_sha256=_sha256_file(args.inventory),
        probe_rule_file_sha256=_sha256_file(args.probe_rule),
    )
    report = {**payload, "probe_content_sha256": canonical_json_sha256(payload)}
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(
        json.dumps(report, indent=2, ensure_ascii=False, allow_nan=False) + "\n",
        encoding="utf-8",
    )
    print(
        json.dumps(
            {
                "status": report["status"],
                "schema_gate_passed": report["schema_gate_passed"],
                "shared_header": report["shared_header"],
                "issues": report["issues"],
                "training_authorized": report["assertions"]["training_authorized"],
            },
            ensure_ascii=False,
        )
    )
    return 0 if report["schema_gate_passed"] else 2


if __name__ == "__main__":
    raise SystemExit(main())

