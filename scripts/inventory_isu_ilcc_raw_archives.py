from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

from lifetwin.data.integrity import canonical_json_sha256
from lifetwin.data.isu_ilcc_archive_inventory import (
    inventory_isu_ilcc_archives,
    load_archive_snapshot,
    load_docs_probe,
    load_identity_commitment,
    load_inventory_rule,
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
            "Verify ISU-ILCC raw archive hashes and inventory ZIP central "
            "directories without opening any member payload"
        )
    )
    parser.add_argument("root", type=Path)
    parser.add_argument("manifest", type=Path)
    parser.add_argument("docs_probe", type=Path)
    parser.add_argument("identity_commitment", type=Path)
    parser.add_argument("inventory_rule", type=Path)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if args.output.exists():
        raise FileExistsError(f"refusing to overwrite existing artifact: {args.output}")
    manifest = load_archive_snapshot(args.manifest)
    docs_probe = load_docs_probe(args.docs_probe)
    identity_commitment = load_identity_commitment(args.identity_commitment)
    inventory_rule = load_inventory_rule(args.inventory_rule)
    payload = inventory_isu_ilcc_archives(
        args.root,
        manifest,
        docs_probe,
        identity_commitment,
        inventory_rule,
        inventory_rule_file_sha256=_sha256_file(args.inventory_rule),
    )
    report = {**payload, "inventory_content_sha256": canonical_json_sha256(payload)}
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(
        json.dumps(report, indent=2, ensure_ascii=False, allow_nan=False) + "\n",
        encoding="utf-8",
    )
    print(json.dumps(report, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
