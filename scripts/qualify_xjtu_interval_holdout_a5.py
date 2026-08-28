from __future__ import annotations

import argparse
import hashlib
import hmac
import json
import os
from pathlib import Path
import secrets
from typing import Any, Sequence

from lifetwin.data.xjtu_interval_qualification_a5 import (
    XJTUA5CellRecord,
    qualify_xjtu_a5_archive,
)
from lifetwin.experiments.q1_xjtu_a5_rule import validate_xjtu_a5_rule


RUN_ID = "XJTU_INTERVAL_QUALIFICATION_V2_1_A5_A2"
A4_A1_RELATIVE = Path(
    "research/early_cycle_shift/q1_v2_outputs/"
    "xjtu_interval_qualification_v2_1_a4_a1"
)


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


def _require_a4_a1_closed(root: Path) -> dict[str, object]:
    directory = root / A4_A1_RELATIVE
    if not directory.is_dir():
        raise RuntimeError("XJTU A4/A1 must close before A5/A2")
    aggregate_path = directory / "aggregate_qualification.json"
    failure_path = directory / "failed_attempt.json"
    if aggregate_path.is_file() == failure_path.is_file():
        raise RuntimeError("XJTU A4/A1 closure is ambiguous")
    closure = aggregate_path if aggregate_path.is_file() else failure_path
    return {
        "a4_a1_closure_file": closure.relative_to(root).as_posix(),
        "a4_a1_closure_sha256": _sha256(closure),
        "a4_a1_values_used_to_change_A5_rule": False,
    }


def _write_custody(
    temporary: Path,
    records: Sequence[XJTUA5CellRecord],
    *,
    rule_receipt: dict[str, Any],
) -> dict[str, object]:
    temporary.mkdir(parents=True)
    salt = secrets.token_bytes(32)
    salt_path = temporary / "opaque_id_salt.bin"
    salt_path.write_bytes(salt)
    truth_path = temporary / "restricted_interval_truth_vault.jsonl"
    with truth_path.open("w", encoding="utf-8") as stream:
        for record in records:
            opaque = hmac.new(
                salt, record.member_name.encode(), hashlib.sha256
            ).hexdigest()[:24]
            value = record.to_dict()
            value["opaque_cell_id"] = f"XJTU-{opaque}"
            stream.write(json.dumps(value, sort_keys=True) + "\n")
    manifest = {
        "run_id": RUN_ID,
        "classification": "restricted_same_project_confirmation_custody",
        "row_count": len(records),
        "proxy_exposure_flagged_row_count": sum(
            record.proxy_exposure_flag is not None for record in records
        ),
        "source_rule_bundle_sha256": rule_receipt["rule_bundle_sha256"],
        "files": {
            path.name: {"sha256": _sha256(path), "size_bytes": path.stat().st_size}
            for path in (salt_path, truth_path)
        },
        "individual_truth_release_to_modeling_path_allowed": False,
        "manual_opening_by_primary_analysis_path_allowed": False,
        "one_time_scoring_before_prediction_commitment_allowed": False,
    }
    _write_json(temporary / "custody_manifest.json", manifest)
    return manifest


def _write_repository(
    temporary: Path,
    aggregate: dict[str, object],
    *,
    custody: dict[str, object],
    closure: dict[str, object],
    rule_receipt: dict[str, Any],
) -> None:
    aggregate_path = temporary / "aggregate_qualification.json"
    _write_json(aggregate_path, aggregate)
    primary = aggregate["primary_55"]["primary_80"]
    sensitivity = aggregate["exclusion_sensitivity_54"]["primary_80"]
    report = [
        "# XJTU A5 55-cell ITT aggregate qualification",
        "",
        f"- Execution: `{aggregate['execution_status']}`",
        f"- Scientific gate: `{aggregate['scientific_gate_status']}`",
        f"- Primary cohort: `{aggregate['primary_cohort']}`",
        f"- Primary p100 at risk/events: {primary['p100_at_risk_count']} / "
        f"{primary['p100_interval_event_count']}",
        f"- 54-cell sensitivity p100 at risk/events: "
        f"{sensitivity['p100_at_risk_count']} / "
        f"{sensitivity['p100_interval_event_count']}",
        "",
        "The proxy-exposed cell is retained in the original 55-cell primary cohort",
        "and flagged. The 54-cell exclusion is sensitivity-only. Persistence and",
        "79/81% endpoint variants were frozen before the A4/A1 aggregate result was",
        "seen. This is process-sealed same-project qualification, not external or",
        "blinded validation, and it does not authorize training or scoring.",
        "",
    ]
    report_path = temporary / "qualification_report.md"
    report_path.write_text("\n".join(report), encoding="utf-8")
    manifest = {
        "run_id": RUN_ID,
        "execution_status": "completed",
        "computation_status": "completed",
        "scientific_gate_status": aggregate["scientific_gate_status"],
        "support_status": aggregate["support_status"],
        "source_rule_bundle_sha256": rule_receipt["rule_bundle_sha256"],
        "A4_A1_closure": closure,
        "repository_files": {
            path.name: {"sha256": _sha256(path), "size_bytes": path.stat().st_size}
            for path in (aggregate_path, report_path)
        },
        "restricted_custody_files": custody["files"],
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
    if output.exists() or custody_output.exists():
        raise FileExistsError("XJTU A5/A2 output already exists")
    repository_temporary = output.with_name(f"{output.name}.inprogress-{os.getpid()}")
    custody_temporary = custody_output.with_name(
        f"{custody_output.name}.inprogress-{os.getpid()}"
    )
    if repository_temporary.exists() or custody_temporary.exists():
        raise FileExistsError("XJTU A5/A2 in-progress output exists")
    repository_temporary.mkdir(parents=True)
    receipt = validate_xjtu_a5_rule(root)
    closure = _require_a4_a1_closed(root)
    print("XJTU_A5_RULE_VALIDATED", flush=True)
    try:
        records, aggregate = qualify_xjtu_a5_archive(
            args.archive.resolve(),
            progress=lambda current, total: print(
                f"XJTU_A5_MEMBER_DONE {current}/{total}", flush=True
            ),
        )
        custody = _write_custody(
            custody_temporary,
            records,
            rule_receipt=receipt,
        )
        _write_repository(
            repository_temporary,
            aggregate,
            custody=custody,
            closure=closure,
            rule_receipt=receipt,
        )
    except Exception as exc:
        _write_json(
            repository_temporary / "failed_attempt.json",
            {
                "run_id": RUN_ID,
                "execution_status": "failed",
                "computation_status": "failed",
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
