from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import sys

from lifetwin.data.snl_prefix_release_v1 import build_snl_prefix_releases_v1


def _write_text_new(path: Path, content: str) -> None:
    if path.exists():
        raise FileExistsError(f"refusing to overwrite existing artifact: {path}")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")


def _public_audit(result: dict[str, object]) -> dict[str, object]:
    summary = result["qualification_summary"]
    rows = summary.to_dict(orient="records")
    return {
        key: value
        for key, value in result.items()
        if key != "qualification_summary"
    } | {
        "qualification_summary_rows": rows,
        "release_location_exported": False,
        "individual_cell_ids_exported": False,
        "individual_outcomes_exported": False,
    }


def main() -> int:
    parser = argparse.ArgumentParser(
        description=(
            "Build SNL V1 p50/p100 development releases using raw cycle "
            "identity without missing-cycle imputation"
        )
    )
    parser.add_argument("source_directory", type=Path)
    parser.add_argument("--release-root", type=Path, required=True)
    parser.add_argument("--rule-artifact", type=Path, required=True)
    parser.add_argument("--snapshot-manifest", type=Path, required=True)
    parser.add_argument("--header-schema", type=Path, required=True)
    parser.add_argument("--qualification-output", type=Path, required=True)
    parser.add_argument("--audit-output", type=Path, required=True)
    args = parser.parse_args()
    try:
        result = build_snl_prefix_releases_v1(
            args.source_directory,
            args.release_root,
            rule_artifact=args.rule_artifact,
            snapshot_manifest_artifact=args.snapshot_manifest,
            header_schema_artifact=args.header_schema,
        )
        summary = result["qualification_summary"]
        if args.qualification_output.exists():
            raise FileExistsError(
                "refusing to overwrite qualification summary: "
                f"{args.qualification_output}"
            )
        args.qualification_output.parent.mkdir(parents=True, exist_ok=True)
        summary.to_csv(args.qualification_output, index=False, lineterminator="\n")
        qualification_sha256 = hashlib.sha256(
            args.qualification_output.read_bytes()
        ).hexdigest()
        audit = _public_audit(result)
        audit["qualification_summary_file_sha256"] = qualification_sha256
        _write_text_new(
            args.audit_output,
            json.dumps(audit, indent=2, ensure_ascii=False, allow_nan=False) + "\n",
        )
    except (OSError, ValueError, KeyError, TypeError) as exc:
        print(
            json.dumps(
                {
                    "status": "failed_closed",
                    "error": str(exc),
                    "timeseries_numeric_values_inspected": False,
                    "missing_cycle_imputation_performed": False,
                    "model_training_performed": False,
                    "training_authorized": False,
                },
                ensure_ascii=False,
            ),
            file=sys.stderr,
        )
        return 1
    print(
        json.dumps(
            {
                "status": audit["status"],
                "qualification_summary_sha256": qualification_sha256,
                "count_gate_pass": audit["qualification_bundle"][
                    "count_gate_pass"
                ],
                "release_location_exported": False,
                "timeseries_numeric_values_inspected": False,
                "missing_cycle_imputation_performed": False,
                "training_authorized": False,
            },
            ensure_ascii=False,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
