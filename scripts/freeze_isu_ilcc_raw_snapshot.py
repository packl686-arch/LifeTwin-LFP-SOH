from __future__ import annotations

import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path

from lifetwin.data.integrity import canonical_json_sha256
from lifetwin.data.isu_ilcc_archive_inventory import build_archive_snapshot


def _sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def main() -> int:
    parser = argparse.ArgumentParser(
        description=(
            "Freeze verified ISU-ILCC raw archive byte identities without "
            "opening ZIP central directories or member payloads"
        )
    )
    parser.add_argument("root", type=Path)
    parser.add_argument("transport_plan", type=Path)
    parser.add_argument("--upstream-document-snapshot-id", required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if args.output.exists():
        raise FileExistsError(f"refusing to overwrite existing artifact: {args.output}")
    transport_plan = json.loads(args.transport_plan.read_text(encoding="utf-8"))
    payload = build_archive_snapshot(
        args.root,
        transport_plan,
        generated_at_utc=datetime.now(timezone.utc).isoformat(
            timespec="milliseconds"
        ).replace("+00:00", "Z"),
        transport_plan_file_sha256=_sha256_file(args.transport_plan),
        upstream_document_snapshot_id=args.upstream_document_snapshot_id,
    )
    report = {**payload, "snapshot_content_sha256": canonical_json_sha256(payload)}
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(
        json.dumps(report, indent=2, ensure_ascii=False, allow_nan=False) + "\n",
        encoding="utf-8",
    )
    print(json.dumps(report, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
