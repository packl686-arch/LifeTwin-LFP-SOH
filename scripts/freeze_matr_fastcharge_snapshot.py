from __future__ import annotations

import argparse
import json
from pathlib import Path

from lifetwin.data.asset_intake import audit_matr_json
from lifetwin.data.snapshot_manifest import build_snapshot_manifest


EXPECTED_JSON_FILE_COUNT = 140
CAMPAIGN_ID = "MATR_FASTCHARGE_UNRESOLVED_CAMPAIGN_MIXTURE"
SOURCE_FAMILY_ID = "MATR_A123_FASTCHARGE"
SNAPSHOT_ID = "MATR_FASTCHARGE_LOCAL_140_JSON_20260822"
SOURCE_URI = "https://data.matr.io/1/projects/5c48dd2bc625d700019f3204"
LICENSE_ID = "raw_terms_unverified_no_redistribution_or_training_authorization"
FILE_ROLE = "processed_beep_full_trajectory_hash_only_campaign_crosswalk_pending"


def freeze_snapshot(source_directory: Path, output_path: Path) -> dict[str, object]:
    """Freeze the current MATR family bytes without parsing trajectory content."""

    source = source_directory.resolve()
    if not source.is_dir():
        raise FileNotFoundError(f"MATR FastCharge directory is missing: {source}")
    if output_path.exists():
        raise FileExistsError(f"Snapshot manifest already exists: {output_path}")

    identity = audit_matr_json(source)
    if identity["status"] != "passed":
        raise ValueError("MATR identity-only audit did not pass")
    if identity["json_file_count"] != EXPECTED_JSON_FILE_COUNT:
        raise ValueError("MATR JSON count changed before snapshot freeze")
    if identity["outcome_value_materialized_count"] != 0:
        raise ValueError("MATR identity audit materialized outcome values")

    paths = sorted(path for path in source.rglob("*") if path.is_file())
    expected_files = {
        path.relative_to(source).as_posix(): FILE_ROLE for path in paths
    }
    if len(expected_files) != EXPECTED_JSON_FILE_COUNT:
        raise ValueError("MATR snapshot must contain exactly 140 regular files")
    if any(
        not relative_path.endswith("_structure.json")
        for relative_path in expected_files
    ):
        raise ValueError("MATR snapshot contains a non-structure JSON file")

    manifest = build_snapshot_manifest(
        source,
        campaign_id=CAMPAIGN_ID,
        source_family_id=SOURCE_FAMILY_ID,
        snapshot_id=SNAPSHOT_ID,
        source_uri=SOURCE_URI,
        license_id=LICENSE_ID,
        expected_files=expected_files,
        require_exact_inventory=True,
    )
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with output_path.open("x", encoding="utf-8", newline="\n") as stream:
        json.dump(manifest, stream, indent=2, ensure_ascii=False, sort_keys=True)
        stream.write("\n")
    return manifest


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Freeze the local MATR FastCharge family snapshot by hash only."
    )
    parser.add_argument("source_directory", type=Path)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    manifest = freeze_snapshot(args.source_directory, args.output.resolve())
    print(
        json.dumps(
            {
                "snapshot_id": manifest["snapshot_id"],
                "file_count": manifest["file_count"],
                "total_bytes": manifest["total_bytes"],
                "manifest_content_sha256": manifest["manifest_content_sha256"],
                "semantic_content_parse_performed": manifest["assertions"][
                    "semantic_content_parse_performed"
                ],
                "training_authorized_by_manifest": manifest["assertions"][
                    "training_authorized_by_manifest"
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
