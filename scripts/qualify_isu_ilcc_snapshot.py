from __future__ import annotations

import argparse
import csv
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
from typing import Any

import ijson

from lifetwin.data.integrity import canonical_json_sha256
from lifetwin.data.isu_ilcc_archive_inventory import (
    load_archive_snapshot,
    verify_archive_snapshot,
)
from lifetwin.data.isu_ilcc_member_probe import (
    ISU_ILCC_STREAMING_ACCESS_RULE_FILE_SHA256,
)
from lifetwin.data.isu_ilcc_qualification import (
    ISU_ILCC_CAMPAIGN_ID,
    ISU_ILCC_L80_RULE_ID,
    ISU_ILCC_QREF_RULE_ID,
    ISU_ILCC_RULE_FILE_SHA256,
    ISU_ILCC_SOURCE_FAMILY_ID,
)
from lifetwin.data.isu_ilcc_qualification_run import (
    ISUILLCLandmarkPassResult,
    run_isu_ilcc_landmark_pass,
)
from scripts.validate_early_cycle_qualification import (
    EXPECTED_COLUMNS,
    MINIMUM_SAMPLE_GATE_ID,
    MINIMUM_SCOREABLE_CELLS,
    SCHEMA_VERSION,
    validate_qualification_summary,
)


GATE_EXECUTOR_ID = "lifetwin.isu_ilcc_streaming_guardian.v0.1"


def _sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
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
    passes: dict[int, ISUILLCLandmarkPassResult],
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
                "campaign_id": ISU_ILCC_CAMPAIGN_ID,
                "source_family_id": ISU_ILCC_SOURCE_FAMILY_ID,
                "snapshot_id": "ISU_ILCC_FIGSHARE_V2_RAW_20260823",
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
                "q_ref_rule_id": ISU_ILCC_QREF_RULE_ID,
                "l80_rule_id": ISU_ILCC_L80_RULE_ID,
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
                f"landmark={landmark} completed_pairs={ordinal}/{total}",
                flush=True,
            )

    return report


def main() -> int:
    parser = argparse.ArgumentParser(
        description=(
            "Run two independent bounded-memory ISU-ILCC p50/p100 "
            "qualification passes and export aggregate counts only"
        )
    )
    parser.add_argument("root", type=Path)
    parser.add_argument("snapshot", type=Path)
    parser.add_argument("inventory", type=Path)
    parser.add_argument("qualification_rule", type=Path)
    parser.add_argument("streaming_rule", type=Path)
    parser.add_argument("run_plan", type=Path)
    parser.add_argument("--summary-output", type=Path, required=True)
    parser.add_argument("--audit-output", type=Path, required=True)
    parser.add_argument("--validation-output", type=Path, required=True)
    parser.add_argument("--p50-checkpoint-output", type=Path, required=True)
    args = parser.parse_args()
    for output in (
        args.summary_output,
        args.audit_output,
        args.validation_output,
        args.p50_checkpoint_output,
    ):
        if output.exists():
            raise FileExistsError(f"refusing to overwrite existing artifact: {output}")

    run_plan = json.loads(args.run_plan.read_text(encoding="utf-8"))
    if run_plan.get("schema_version") != "lifetwin.isu_ilcc_qualification_run_plan.v0.1":
        raise ValueError("unsupported qualification run plan")
    implementation = run_plan["implementation_freeze"]
    project_root = Path(__file__).resolve().parents[1]
    frozen_files = {
        "streaming_reader_file_sha256": (
            project_root / "src/lifetwin/data/isu_ilcc_streaming_reader.py"
        ),
        "member_probe_file_sha256": (
            project_root / "src/lifetwin/data/isu_ilcc_member_probe.py"
        ),
        "qualification_logic_file_sha256": (
            project_root / "src/lifetwin/data/isu_ilcc_qualification.py"
        ),
        "qualification_run_file_sha256": (
            project_root / "src/lifetwin/data/isu_ilcc_qualification_run.py"
        ),
        "qualification_script_file_sha256": Path(__file__).resolve(),
        "dependency_lock_file_sha256": project_root / "uv.lock",
    }
    for field_name, path in frozen_files.items():
        if _sha256_file(path) != implementation[field_name]:
            raise ValueError(f"implementation freeze mismatch: {field_name}")
    if _sha256_file(args.qualification_rule) != ISU_ILCC_RULE_FILE_SHA256:
        raise ValueError("frozen qualification rule bytes changed")
    if (
        _sha256_file(args.streaming_rule)
        != ISU_ILCC_STREAMING_ACCESS_RULE_FILE_SHA256
    ):
        raise ValueError("frozen streaming access rule bytes changed")
    if ijson.__version__ != "3.5.1":
        raise ValueError("unexpected ijson version")

    inventory = _load_hashed_json(
        args.inventory, content_hash_field="inventory_content_sha256"
    )
    if inventory["pair_conservation"]["identity_gate_passed"] is not True:
        raise ValueError("archive identity gate did not pass")
    streaming_rule = json.loads(args.streaming_rule.read_text(encoding="utf-8"))
    raw_chunk_size = int(
        streaming_rule["streaming_implementation"]["raw_chunk_size_bytes"]
    )
    max_projected_bytes = int(
        streaming_rule["streaming_implementation"][
            "maximum_selected_projection_bytes_per_member"
        ]
    )
    expected_identity_count = int(
        inventory["expected_identity_count_from_guarded_document_probe"]
    )
    snapshot = load_archive_snapshot(args.snapshot)
    snapshot_file_sha256 = _sha256_file(args.snapshot)
    if snapshot_file_sha256 != run_plan["upstream_artifacts"][
        "raw_snapshot_file_sha256"
    ]:
        raise ValueError("run plan points to a different raw snapshot")

    passes: dict[int, ISUILLCLandmarkPassResult] = {}
    print("landmark=50 stage=full_snapshot_reverification", flush=True)
    verified = verify_archive_snapshot(args.root, snapshot)
    passes[50] = run_isu_ilcc_landmark_pass(
        verified["Cycling_json.zip"],
        verified["RPT_json.zip"],
        landmark_cycle=50,
        expected_identity_count=expected_identity_count,
        raw_chunk_size=raw_chunk_size,
        max_projected_bytes=max_projected_bytes,
        progress=_progress(50),
    )
    checkpoint_payload = {
        "schema_version": "lifetwin.isu_ilcc_landmark_checkpoint.v0.1",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(
            timespec="milliseconds"
        ).replace("+00:00", "Z"),
        "campaign_id": ISU_ILCC_CAMPAIGN_ID,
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
    verified = verify_archive_snapshot(args.root, snapshot)
    passes[100] = run_isu_ilcc_landmark_pass(
        verified["Cycling_json.zip"],
        verified["RPT_json.zip"],
        landmark_cycle=100,
        expected_identity_count=expected_identity_count,
        raw_chunk_size=raw_chunk_size,
        max_projected_bytes=max_projected_bytes,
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
        manifest_sha256=snapshot_file_sha256,
        generated_at_utc=generated_at_utc,
    )
    _write_summary(args.summary_output, rows)
    validation = validate_qualification_summary(args.summary_output)
    _write_json(args.validation_output, validation)
    if validation["issues"]:
        raise ValueError("aggregate qualification validator found issues")

    audit_payload = {
        "schema_version": "lifetwin.isu_ilcc_qualification_audit.v0.1",
        "generated_at_utc": generated_at_utc,
        "campaign_id": ISU_ILCC_CAMPAIGN_ID,
        "source_family_id": ISU_ILCC_SOURCE_FAMILY_ID,
        "snapshot_id": snapshot["snapshot_id"],
        "qualification_rule_file_sha256": ISU_ILCC_RULE_FILE_SHA256,
        "streaming_access_rule_file_sha256": (
            ISU_ILCC_STREAMING_ACCESS_RULE_FILE_SHA256
        ),
        "run_plan_file_sha256": _sha256_file(args.run_plan),
        "archive_inventory_content_sha256": inventory[
            "inventory_content_sha256"
        ],
        "ijson_version": ijson.__version__,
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
            "all_251_paired_members_opened_per_landmark": True,
            "all_opened_members_drained_to_eof": True,
            "qv_or_numeric_time_series_materialized": False,
            "capacity_fade_or_q_interpolated_opened": False,
            "supplemental_m_opened": False,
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
