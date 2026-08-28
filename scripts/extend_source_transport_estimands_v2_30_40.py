from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path
from typing import Any

from simulate_source_transport_estimands_v2 import (
    MASTER_SEED,
    TRANSPORT_REPLICATES,
    sha256_file,
    simulate_transport,
)


EXTENSION_FAMILY_COUNTS = (30, 40)


def _write_csv(path: Path, rows: list[dict[str, Any]]) -> None:
    with path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def write_extension(
    output_dir: Path,
    *,
    replicates: int = TRANSPORT_REPLICATES,
) -> dict[str, object]:
    output_dir.mkdir(parents=True, exist_ok=False)
    rows = simulate_transport(
        replicates=replicates,
        family_counts=EXTENSION_FAMILY_COUNTS,
    )
    csv_path = output_dir / "transport_estimand_sensitivity_30_40.csv"
    _write_csv(csv_path, rows)
    summary = {
        "schema_version": "lifetwin.source_transport_planning.extension.v2_30_40",
        "analysis_role": "prospective_design_planning_not_empirical_battery_evidence",
        "relationship_to_original": (
            "forward extension of the preserved 5/8/10/20-family 128-scenario output; "
            "no original file was modified"
        ),
        "master_seed": MASTER_SEED,
        "replicates_per_scenario": replicates,
        "family_counts": list(EXTENSION_FAMILY_COUNTS),
        "scenario_count": len(rows),
        "battery_rows_read": False,
        "new_source_outcomes_read": False,
        "scientific_evidence_grade_changed": False,
    }
    summary_path = output_dir / "source_transport_planning_extension_summary.json"
    summary_path.write_text(
        json.dumps(summary, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    manifest = {
        "schema_version": "lifetwin.source_transport_planning_extension_manifest.v2",
        "analysis_role": "planning_only_not_empirical_result",
        "files": [
            {
                "name": path.name,
                "bytes": path.stat().st_size,
                "sha256": sha256_file(path),
            }
            for path in (csv_path, summary_path)
        ],
    }
    manifest_path = output_dir / "source_transport_planning_extension_manifest.json"
    manifest_path.write_text(
        json.dumps(manifest, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    return {
        "transport_scenarios": len(rows),
        "family_counts": list(EXTENSION_FAMILY_COUNTS),
        "manifest_sha256": sha256_file(manifest_path),
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output-dir", type=Path, required=True)
    args = parser.parse_args()
    print(json.dumps(write_extension(args.output_dir.resolve()), sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
