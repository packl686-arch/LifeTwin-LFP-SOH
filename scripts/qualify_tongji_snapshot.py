from __future__ import annotations

import argparse
import csv
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
from typing import Any

from lifetwin.data.integrity import canonical_json_sha256
from lifetwin.data.tongji_archive_inventory import (
    load_tongji_raw_snapshot,
    verify_tongji_raw_snapshot,
)
from lifetwin.data.tongji_qualification import (
    TONGJI_CAMPAIGN_ID,
    TONGJI_L80_RULE_ID,
    TONGJI_QREF_RULE_ID,
    TONGJI_SNAPSHOT_ID,
    TONGJI_SOURCE_FAMILY_ID,
)
from lifetwin.data.tongji_qualification_run import (
    TongjiLandmarkPassResult,
    run_tongji_landmark_pass,
)
from scripts.validate_early_cycle_qualification import (
    EXPECTED_COLUMNS,
    MINIMUM_SAMPLE_GATE_ID,
    MINIMUM_SCOREABLE_CELLS,
    SCHEMA_VERSION,
    validate_qualification_summary,
)


GATE_EXECUTOR_ID = "lifetwin.tongji_csv_streaming_guardian.v0.1"
RUN_PLAN_SCHEMA_VERSION = "lifetwin.tongji_qualification_run_plan.v0.1"


def _sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(8 * 1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _load_hashed_json(path: Path, *, content_hash_field: str) -> dict[str, Any]:
    payload = json.loads(path.read_text(encoding="utf-8"))
    stored_hash = payload.get(content_hash_field)
    content = {
        key: value for key, value in payload.items() if key != content_hash_field
    }
    if not isinstance(stored_hash, str) or canonical_json_sha256(content) != stored_hash:
        raise ValueError(f"JSON content hash mismatch: {path.name}")
    return payload


def build_summary_rows(
    passes: dict[int, TongjiLandmarkPassResult],
    *,
    common_observed_count: int,
    qualification_pass: bool,
    manifest_sha256: str,
    generated_at_utc: str,
) -> list[dict[str, str]]:
    rows: list[dict[str, str]] = []
    for landmark in (50, 100):
        result = passes[landmark]
        excluded = {
            "not_at_risk_at_landmark": result.not_at_risk_count,
            "other_excluded_after_prefix": (
                result.other_excluded_after_prefix_count
            ),
            "outcome_missing": result.outcome_missing_count,
            "prefix_incomplete": result.prefix_incomplete_count,
        }
        rows.append(
            {
                "qualification_schema_version": SCHEMA_VERSION,
                "campaign_id": TONGJI_CAMPAIGN_ID,
                "source_family_id": TONGJI_SOURCE_FAMILY_ID,
                "snapshot_id": TONGJI_SNAPSHOT_ID,
                "intended_role": "development",
                "prefix_p": str(landmark),
                "physical_cells_total": str(result.physical_cells_total),
                "prefix_complete_count": str(result.prefix_complete_count),
                "prefix_incomplete_count": str(result.prefix_incomplete_count),
                "at_risk_at_landmark_count": str(result.at_risk_count),
                "not_at_risk_at_landmark_count": str(result.not_at_risk_count),
                "observed_l80_after_landmark_count": str(
                    result.observed_l80_count
                ),
                "right_censored_count": str(result.right_censored_count),
                "outcome_missing_count": str(result.outcome_missing_count),
                "other_excluded_after_prefix_count": str(
                    result.other_excluded_after_prefix_count
                ),
                "common_p50_p100_observed_l80_count": str(
                    common_observed_count
                ),
                "excluded_count_by_reason_json": json.dumps(
                    excluded, sort_keys=True, separators=(",", ":")
                ),
                "q_ref_rule_id": TONGJI_QREF_RULE_ID,
                "l80_rule_id": TONGJI_L80_RULE_ID,
                "minimum_sample_gate_id": MINIMUM_SAMPLE_GATE_ID,
                "qualification_pass": str(qualification_pass).lower(),
                "manifest_sha256": manifest_sha256,
                "generated_at_utc": generated_at_utc,
                "gate_executor_id": GATE_EXECUTOR_ID,
            }
        )
    return rows


def _write_summary(path: Path, rows: list[dict[str, str]]) -> None:
    if path.exists():
        raise FileExistsError(f"refusing to overwrite existing artifact: {path}")
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=EXPECTED_COLUMNS)
        writer.writeheader()
        writer.writerows(rows)


def _write_json(path: Path, payload: dict[str, Any]) -> None:
    if path.exists():
        raise FileExistsError(f"refusing to overwrite existing artifact: {path}")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(payload, indent=2, ensure_ascii=False, allow_nan=False) + "\n",
        encoding="utf-8",
    )


def _progress(landmark: int):
    def report(ordinal: int, total: int) -> None:
        if ordinal == 1 or ordinal % 10 == 0 or ordinal == total:
            print(
                f"landmark={landmark} completed_csv_members={ordinal}/{total}",
                flush=True,
            )

    return report


def _verify_frozen_inputs(
    *,
    run_plan: dict[str, Any],
    snapshot_path: Path,
    inventory_path: Path,
    qualification_rule_path: Path,
) -> None:
    project_root = Path(__file__).resolve().parents[1]
    implementation = run_plan["implementation_freeze"]
    frozen_files = {
        "qualification_logic_file_sha256": (
            project_root / "src/lifetwin/data/tongji_qualification.py"
        ),
        "qualification_run_file_sha256": (
            project_root / "src/lifetwin/data/tongji_qualification_run.py"
        ),
        "qualification_script_file_sha256": Path(__file__).resolve(),
        "qualification_logic_test_file_sha256": (
            project_root / "tests/test_tongji_qualification.py"
        ),
        "qualification_run_test_file_sha256": (
            project_root / "tests/test_tongji_qualification_run.py"
        ),
        "qualification_validator_file_sha256": (
            project_root / "scripts/validate_early_cycle_qualification.py"
        ),
        "dependency_lock_file_sha256": project_root / "uv.lock",
    }
    for field_name, path in frozen_files.items():
        if _sha256_file(path) != implementation[field_name]:
            raise ValueError(f"implementation freeze mismatch: {field_name}")

    upstream = run_plan["upstream_artifacts"]
    observed_upstream = {
        "raw_snapshot_file_sha256": _sha256_file(snapshot_path),
        "archive_inventory_file_sha256": _sha256_file(inventory_path),
        "qualification_rule_file_sha256": _sha256_file(
            qualification_rule_path
        ),
    }
    for field_name, observed in observed_upstream.items():
        if observed != upstream[field_name]:
            raise ValueError(f"upstream freeze mismatch: {field_name}")


def main() -> int:
    parser = argparse.ArgumentParser(
        description=(
            "Run two independent bounded-memory Tongji p50/p100 qualification "
            "passes and export aggregate counts only"
        )
    )
    parser.add_argument("root", type=Path)
    parser.add_argument("snapshot", type=Path)
    parser.add_argument("inventory", type=Path)
    parser.add_argument("qualification_rule", type=Path)
    parser.add_argument("run_plan", type=Path)
    parser.add_argument("--summary-output", type=Path, required=True)
    parser.add_argument("--audit-output", type=Path, required=True)
    parser.add_argument("--validation-output", type=Path, required=True)
    parser.add_argument("--p50-checkpoint-output", type=Path, required=True)
    args = parser.parse_args()
    outputs = (
        args.summary_output,
        args.audit_output,
        args.validation_output,
        args.p50_checkpoint_output,
    )
    for output in outputs:
        if output.exists():
            raise FileExistsError(f"refusing to overwrite existing artifact: {output}")

    run_plan = _load_hashed_json(
        args.run_plan, content_hash_field="run_plan_content_sha256"
    )
    if run_plan.get("schema_version") != RUN_PLAN_SCHEMA_VERSION:
        raise ValueError("unsupported qualification run plan")
    _verify_frozen_inputs(
        run_plan=run_plan,
        snapshot_path=args.snapshot,
        inventory_path=args.inventory,
        qualification_rule_path=args.qualification_rule,
    )

    inventory = _load_hashed_json(
        args.inventory, content_hash_field="inventory_content_sha256"
    )
    rule = _load_hashed_json(
        args.qualification_rule, content_hash_field="rule_content_sha256"
    )
    snapshot = load_tongji_raw_snapshot(args.snapshot)
    if inventory["identity_conservation"]["identity_gate_passed"] is not True:
        raise ValueError("archive identity gate did not pass")
    if rule["qualification_gates"]["minimum_gate_id"] != MINIMUM_SAMPLE_GATE_ID:
        raise ValueError("qualification rule minimum gate changed")
    if any(
        payload.get("campaign_id") != TONGJI_CAMPAIGN_ID
        or payload.get("source_family_id") != TONGJI_SOURCE_FAMILY_ID
        or payload.get("snapshot_id") != TONGJI_SNAPSHOT_ID
        for payload in (inventory, rule, snapshot)
    ):
        raise ValueError("Tongji campaign, family, or snapshot identity mismatch")
    if rule["snapshot_file_sha256"] != _sha256_file(args.snapshot):
        raise ValueError("qualification rule points to a different snapshot")
    if rule["archive_inventory_file_sha256"] != _sha256_file(args.inventory):
        raise ValueError("qualification rule points to a different inventory")
    upstream = run_plan["upstream_artifacts"]
    if (
        snapshot["snapshot_content_sha256"]
        != upstream["raw_snapshot_content_sha256"]
        or inventory["inventory_content_sha256"]
        != upstream["archive_inventory_content_sha256"]
        or rule["rule_content_sha256"]
        != upstream["qualification_rule_content_sha256"]
        or rule["header_probe_file_sha256"]
        != upstream["header_probe_file_sha256"]
    ):
        raise ValueError("upstream content freeze mismatch")
    if (
        rule["execution_and_custody"]["independent_full_archive_reread_per_prefix"]
        is not True
        or rule["execution_and_custody"][
            "full_snapshot_rehash_between_prefix_passes"
        ]
        is not True
        or rule["execution_and_custody"]["aggregate_summary_only"] is not True
    ):
        raise ValueError("frozen execution or custody rule is not enforceable")

    expected_counts = {
        str(name): int(count)
        for name, count in inventory["identity_conservation"][
            "identity_count_by_archive"
        ].items()
    }
    stratum_rules = rule["archive_strata"]
    if set(expected_counts) != set(stratum_rules):
        raise ValueError("archive strata differ between inventory and rule")

    passes: dict[int, TongjiLandmarkPassResult] = {}
    print("landmark=50 stage=full_snapshot_reverification", flush=True)
    verified = verify_tongji_raw_snapshot(args.root, snapshot)
    passes[50] = run_tongji_landmark_pass(
        verified,
        stratum_rules,
        landmark_cycle=50,
        expected_identity_counts=expected_counts,
        progress=_progress(50),
    )
    checkpoint_payload = {
        "schema_version": "lifetwin.tongji_landmark_checkpoint.v0.1",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(
            timespec="milliseconds"
        ).replace("+00:00", "Z"),
        "campaign_id": TONGJI_CAMPAIGN_ID,
        "snapshot_id": snapshot["snapshot_id"],
        "landmark_pass": passes[50].aggregate_dict(),
        "observed_identity_set_retained_in_memory_only": True,
        "individual_identities_or_outcomes_exported": False,
        "training_authorized": False,
    }
    checkpoint = {
        **checkpoint_payload,
        "checkpoint_content_sha256": canonical_json_sha256(checkpoint_payload),
    }
    _write_json(args.p50_checkpoint_output, checkpoint)

    print("landmark=100 stage=independent_full_snapshot_reverification", flush=True)
    verified = verify_tongji_raw_snapshot(args.root, snapshot)
    passes[100] = run_tongji_landmark_pass(
        verified,
        stratum_rules,
        landmark_cycle=100,
        expected_identity_counts=expected_counts,
        progress=_progress(100),
    )

    common_observed_count = len(
        passes[50].observed_l80_identities
        & passes[100].observed_l80_identities
    )
    qualification_pass = all(
        result.at_risk_count >= MINIMUM_SCOREABLE_CELLS
        and result.observed_l80_count >= MINIMUM_SCOREABLE_CELLS
        for result in passes.values()
    ) and common_observed_count >= MINIMUM_SCOREABLE_CELLS
    generated_at_utc = datetime.now(timezone.utc).isoformat(
        timespec="milliseconds"
    ).replace("+00:00", "Z")
    rows = build_summary_rows(
        passes,
        common_observed_count=common_observed_count,
        qualification_pass=qualification_pass,
        manifest_sha256=_sha256_file(args.snapshot),
        generated_at_utc=generated_at_utc,
    )
    _write_summary(args.summary_output, rows)
    validation = validate_qualification_summary(args.summary_output)
    _write_json(args.validation_output, validation)
    if validation["issues"]:
        raise ValueError("aggregate qualification validator found issues")

    audit_payload = {
        "schema_version": "lifetwin.tongji_qualification_audit.v0.1",
        "generated_at_utc": generated_at_utc,
        "campaign_id": TONGJI_CAMPAIGN_ID,
        "source_family_id": TONGJI_SOURCE_FAMILY_ID,
        "snapshot_id": snapshot["snapshot_id"],
        "qualification_rule_file_sha256": _sha256_file(
            args.qualification_rule
        ),
        "run_plan_file_sha256": _sha256_file(args.run_plan),
        "archive_inventory_content_sha256": inventory[
            "inventory_content_sha256"
        ],
        "execution": {
            "full_snapshot_hash_verification_passes": 2,
            "independent_landmark_archive_rereads": 2,
            "landmark_passes": [
                passes[50].aggregate_dict(),
                passes[100].aggregate_dict(),
            ],
            "common_p50_p100_observed_l80_count": common_observed_count,
            "minimum_scoreable_cells": MINIMUM_SCOREABLE_CELLS,
            "count_gate_pass": qualification_pass,
        },
        "outputs": {
            "summary_file_sha256": _sha256_file(args.summary_output),
            "validation_file_sha256": _sha256_file(args.validation_output),
            "p50_checkpoint_file_sha256": _sha256_file(
                args.p50_checkpoint_output
            ),
            "individual_prefix_package_written": False,
            "individual_identity_or_outcome_file_written": False,
        },
        "access_assertions": {
            "all_130_csv_members_opened_per_landmark": True,
            "all_opened_members_drained_to_eof": all(
                result.stream_audit["all_members_drained_to_eof"]
                for result in passes.values()
            ),
            "only_cycle_number_and_q_discharge_parsed_as_numeric": True,
            "interpolation_or_extrapolation_performed": False,
            "precomputed_or_wrapper_life_label_opened": False,
            "downloaded_code_executed": False,
            "individual_l80_materialized_inside_guardian": True,
            "individual_l80_or_followup_exported": False,
            "individual_identity_exported": False,
            "model_training_performed": False,
            "training_authorized": False,
        },
        "status": (
            "count_gate_passed_pending_project_training_policy"
            if qualification_pass
            else "blocked_by_frozen_count_gate"
        ),
        "training_authorized": False,
    }
    audit = {
        **audit_payload,
        "audit_content_sha256": canonical_json_sha256(audit_payload),
    }
    _write_json(args.audit_output, audit)
    print(
        json.dumps(
            {
                "status": audit["status"],
                "p50_observed_l80_count": passes[50].observed_l80_count,
                "p100_observed_l80_count": passes[100].observed_l80_count,
                "common_observed_l80_count": common_observed_count,
                "training_authorized": False,
            },
            ensure_ascii=False,
        ),
        flush=True,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
