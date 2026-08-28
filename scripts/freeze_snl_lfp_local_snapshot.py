from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

from lifetwin.data.integrity import canonical_json_sha256
from lifetwin.data.snl_local_snapshot import (
    SNL_EXPECTED_PAIR_COUNT,
    build_snl_lfp_local_snapshot_manifest,
    inventory_snl_lfp_pairs,
)


def _write_json(path: Path, payload: dict[str, object], *, overwrite: bool) -> None:
    if path.exists() and not overwrite:
        raise FileExistsError(f"refusing to overwrite existing artifact: {path}")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(payload, indent=2, ensure_ascii=False, allow_nan=False) + "\n",
        encoding="utf-8",
    )


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Freeze the exact local SNL LFP CSV representation without parsing CSVs"
    )
    parser.add_argument("root", type=Path)
    parser.add_argument("--manifest-output", type=Path, required=True)
    parser.add_argument("--identity-output", type=Path, required=True)
    parser.add_argument("--overwrite", action="store_true")
    args = parser.parse_args()

    identities = inventory_snl_lfp_pairs(args.root)
    manifest = build_snl_lfp_local_snapshot_manifest(args.root)
    _write_json(args.manifest_output, manifest, overwrite=args.overwrite)
    manifest_file_sha256 = hashlib.sha256(
        args.manifest_output.read_bytes()
    ).hexdigest()

    physical_cell_ids = sorted({item.physical_cell_id for item in identities})
    payload: dict[str, object] = {
        "schema_version": "lifetwin.snl_lfp_local_identity_audit.v0.1",
        "snapshot_id": manifest["snapshot_id"],
        "campaign_id": manifest["campaign_id"],
        "source_family_id": manifest["source_family_id"],
        "physical_cell_count": len(physical_cell_ids),
        "expected_physical_cell_count": SNL_EXPECTED_PAIR_COUNT,
        "file_count": len(identities),
        "cycle_data_file_count": sum(
            item.file_kind == "cycle_data" for item in identities
        ),
        "timeseries_file_count": sum(
            item.file_kind == "timeseries" for item in identities
        ),
        "physical_cell_ids": physical_cell_ids,
        "snapshot_manifest_content_sha256": manifest["manifest_content_sha256"],
        "snapshot_manifest_file_sha256": manifest_file_sha256,
        "assertions": {
            "filename_only_identity_parse": True,
            "all_pairs_complete": True,
            "csv_header_open_count": 0,
            "csv_numeric_value_open_count": 0,
            "individual_outcomes_materialized": False,
            "confirmation_eligible": False,
            "training_authorized": False,
        },
    }
    identity_audit = {
        **payload,
        "audit_content_sha256": canonical_json_sha256(payload),
    }
    _write_json(args.identity_output, identity_audit, overwrite=args.overwrite)
    print(json.dumps(identity_audit, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
