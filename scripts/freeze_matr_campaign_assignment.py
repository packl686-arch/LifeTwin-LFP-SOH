from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

from lifetwin.data.matr_campaign_assignment import (
    audit_and_build_matr_campaign_assignment,
    matr_campaign_assignment_manifest,
)


def main() -> int:
    parser = argparse.ArgumentParser(
        description=(
            "Freeze the identity-only mapping of the local MATR snapshot to the "
            "Severson campaign without reading summaries, curves, or outcomes."
        )
    )
    parser.add_argument("source_directory", type=Path)
    parser.add_argument("--crosswalk-output", type=Path, required=True)
    parser.add_argument("--manifest-output", type=Path, required=True)
    args = parser.parse_args()

    for output in (args.crosswalk_output, args.manifest_output):
        if output.exists():
            raise FileExistsError(f"refusing to overwrite assignment artifact: {output}")
        output.parent.mkdir(parents=True, exist_ok=True)

    frame, _ = audit_and_build_matr_campaign_assignment(
        args.source_directory.resolve()
    )
    frame.to_csv(args.crosswalk_output, index=False, lineterminator="\n")
    crosswalk_file_sha256 = hashlib.sha256(
        args.crosswalk_output.read_bytes()
    ).hexdigest()
    manifest = matr_campaign_assignment_manifest(
        frame,
        crosswalk_file_sha256=crosswalk_file_sha256,
    )
    args.manifest_output.write_text(
        json.dumps(manifest, indent=2, ensure_ascii=False, allow_nan=False) + "\n",
        encoding="utf-8",
    )
    print(
        json.dumps(
            {
                "status": "passed_identity_only_campaign_assignment",
                "physical_cell_count": len(frame),
                "campaign_id": manifest["campaign_id"],
                "attia_clo_membership_count": manifest["assignment"][
                    "assigned_to_attia_clo_campaign"
                ],
                "crosswalk_file_sha256": manifest["crosswalk_file_sha256"],
                "training_authorized": False,
            },
            indent=2,
            ensure_ascii=False,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
