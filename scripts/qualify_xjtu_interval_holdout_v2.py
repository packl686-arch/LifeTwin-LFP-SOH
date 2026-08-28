from __future__ import annotations

import argparse
import csv
import hashlib
import hmac
import json
import os
from pathlib import Path
import secrets
from typing import Any, Sequence

from lifetwin.data.xjtu_interval_qualification_v2 import (
    XJTUCellQualification,
    custody_truth_rows,
    qualify_xjtu_archive,
)
from lifetwin.experiments.q1_xjtu_interval_rule import validate_xjtu_interval_rule


RUN_ID = "XJTU_INTERVAL_QUALIFICATION_V2_1_A4_A1"


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def _write_json(path: Path, value: object) -> None:
    path.write_text(
        json.dumps(value, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )


def _opaque_id_factory(salt: bytes):
    def opaque_id(member_name: str) -> str:
        digest = hmac.new(salt, member_name.encode(), hashlib.sha256).hexdigest()
        return f"XJTU-{digest[:24]}"

    return opaque_id


def _write_custody_package(
    temporary: Path,
    qualifications: Sequence[XJTUCellQualification],
    *,
    rule_receipt: dict[str, Any],
) -> dict[str, object]:
    temporary.mkdir(parents=True)
    salt = secrets.token_bytes(32)
    salt_path = temporary / "opaque_id_salt.bin"
    salt_path.write_bytes(salt)
    rows = custody_truth_rows(qualifications, opaque_id=_opaque_id_factory(salt))
    truth_path = temporary / "restricted_interval_truth_vault.csv"
    with truth_path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    manifest = {
        "run_id": RUN_ID,
        "classification": "restricted_same_project_confirmation_custody",
        "source_family_id": "XJTU_NMC",
        "row_count": len(rows),
        "source_rule_bundle_sha256": rule_receipt["rule_bundle_sha256"],
        "files": {
            salt_path.name: {
                "sha256": _sha256(salt_path),
                "size_bytes": salt_path.stat().st_size,
            },
            truth_path.name: {
                "sha256": _sha256(truth_path),
                "size_bytes": truth_path.stat().st_size,
            },
        },
        "individual_truth_release_to_modeling_path_allowed": False,
        "manual_opening_by_primary_analysis_path_allowed": False,
        "one_time_scoring_before_prediction_commitment_allowed": False,
    }
    _write_json(temporary / "custody_manifest.json", manifest)
    manifest["files"]["custody_manifest.json"] = {
        "sha256": _sha256(temporary / "custody_manifest.json"),
        "size_bytes": (temporary / "custody_manifest.json").stat().st_size,
    }
    return manifest


def _write_repository_outputs(
    temporary: Path,
    aggregate: dict[str, object],
    *,
    custody_manifest: dict[str, object],
    rule_receipt: dict[str, Any],
) -> None:
    aggregate_path = temporary / "aggregate_qualification.json"
    _write_json(aggregate_path, aggregate)
    report = [
        "# XJTU A4 interval-L80 aggregate qualification",
        "",
        f"- Execution status: `{aggregate['execution_status']}`",
        f"- Scientific gate status: `{aggregate['scientific_gate_status']}`",
        f"- Physical cell files: {aggregate['physical_cell_file_count']}",
        f"- Custody-excluded cells: {aggregate['custody_excluded_cell_count']}",
        f"- Numerically qualified cells: {aggregate['numerically_qualified_cell_count']}",
        f"- Exact-p100 at risk: {aggregate['p100_at_risk_count']}",
        f"- Post-p100 interval events: {aggregate['p100_interval_event_count']}",
        f"- Post-p100 right censored: {aggregate['p100_right_censor_count']}",
        "- Event interval width median/q90/max: "
        f"{aggregate['interval_width_median']} / {aggregate['interval_width_q90']} / "
        f"{aggregate['interval_width_max']}",
        "",
        "This result is an aggregate eligibility computation for a process-sealed",
        "same-project internal holdout. It is not an external or blinded validation,",
        "does not expose individual truth to the modeling path, and does not authorize",
        "training or scoring.",
        "",
    ]
    report_path = temporary / "qualification_report.md"
    report_path.write_text("\n".join(report), encoding="utf-8")
    manifest = {
        "run_id": RUN_ID,
        "execution_status": "completed",
        "scientific_gate_status": aggregate["scientific_gate_status"],
        "source_rule_bundle_sha256": rule_receipt["rule_bundle_sha256"],
        "repository_files": {
            path.name: {"sha256": _sha256(path), "size_bytes": path.stat().st_size}
            for path in (aggregate_path, report_path)
        },
        "restricted_custody_files": custody_manifest["files"],
        "restricted_custody_row_count": custody_manifest["row_count"],
        "individual_truth_in_repository_output": False,
        "training_authorized": False,
        "holdout_scoring_authorized": False,
    }
    _write_json(temporary / "qualification_manifest.json", manifest)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--workspace-root", type=Path, required=True)
    parser.add_argument("--archive", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--custody-output", type=Path, required=True)
    args = parser.parse_args()

    root = args.workspace_root.resolve()
    output = args.output.resolve()
    custody_output = args.custody_output.resolve()
    if output.exists():
        raise FileExistsError(f"same run ID repository output exists: {output}")
    if custody_output.exists():
        raise FileExistsError(f"same run ID custody output exists: {custody_output}")
    repository_temporary = output.with_name(f"{output.name}.inprogress-{os.getpid()}")
    custody_temporary = custody_output.with_name(
        f"{custody_output.name}.inprogress-{os.getpid()}"
    )
    if repository_temporary.exists() or custody_temporary.exists():
        raise FileExistsError("in-progress output already exists")
    repository_temporary.mkdir(parents=True)

    receipt = validate_xjtu_interval_rule(root)
    print("XJTU_RULE_VALIDATED", flush=True)
    try:
        qualifications, aggregate = qualify_xjtu_archive(
            args.archive.resolve(),
            source_rule_sha256=str(receipt["rule_bundle_sha256"]),
            progress=lambda current, total: print(
                f"XJTU_MEMBER_DONE {current}/{total}", flush=True
            ),
        )
        custody_manifest = _write_custody_package(
            custody_temporary,
            qualifications,
            rule_receipt=receipt,
        )
        _write_repository_outputs(
            repository_temporary,
            aggregate,
            custody_manifest=custody_manifest,
            rule_receipt=receipt,
        )
    except Exception as exc:
        _write_json(
            repository_temporary / "failed_attempt.json",
            {
                "run_id": RUN_ID,
                "execution_status": "failed",
                "scientific_gate_status": "not_evaluable_due_execution_failure",
                "exception_type": type(exc).__name__,
                "exception_message": str(exc),
                "source_rule_bundle_sha256": receipt["rule_bundle_sha256"],
                "same_run_id_retry_allowed": False,
                "training_authorized": False,
                "holdout_scoring_authorized": False,
            },
        )
        repository_temporary.replace(output)
        raise

    custody_temporary.replace(custody_output)
    repository_temporary.replace(output)
    print(json.dumps(aggregate, sort_keys=True), flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
