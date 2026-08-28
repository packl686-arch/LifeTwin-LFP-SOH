from __future__ import annotations

import argparse
import csv
import hashlib
import json
import os
from pathlib import Path
from typing import Any

from lifetwin.data.sdu_interval_qualification_v2 import qualify_sdu_archive
from lifetwin.experiments.q1_protocol_v2_a4 import validate_interval_endpoint_row
from lifetwin.experiments.q1_sdu_interval_rule import validate_sdu_interval_rule


ENDPOINT_FIELDS = (
    "source_family_id",
    "campaign_id",
    "internal_cell_key",
    "landmark_coordinate",
    "at_risk_at_landmark",
    "reference_capacity",
    "reference_observation_count",
    "threshold_capacity",
    "left_bound_coordinate",
    "right_bound_coordinate",
    "censor_type",
    "measurement_class",
    "coordinate_class",
    "inspection_schedule_class",
    "post_landmark_observation_count",
    "event_interval_width",
    "source_rule_sha256",
)


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _write_json(path: Path, payload: Any) -> None:
    path.write_text(
        json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )


def _endpoint_row(item: Any) -> dict[str, object]:
    gap = item.routine_inspection_gap_median
    schedule = (
        "raw_routine_gap_median_unavailable"
        if gap is None
        else f"raw_routine_gap_median_{gap:g}_cycles"
    )
    return {
        "source_family_id": item.source_family_id,
        "campaign_id": item.campaign_id,
        "internal_cell_key": item.internal_cell_key,
        "landmark_coordinate": 100,
        "at_risk_at_landmark": True,
        "reference_capacity": item.reference_capacity_Ah,
        "reference_observation_count": item.reference_observation_count,
        "threshold_capacity": item.threshold_capacity_Ah,
        "left_bound_coordinate": item.left_bound_coordinate,
        "right_bound_coordinate": item.right_bound_coordinate,
        "censor_type": item.censor_type,
        "measurement_class": "routine_discharge_capacity",
        "coordinate_class": "raw_routine_cycle_index",
        "inspection_schedule_class": schedule,
        "post_landmark_observation_count": item.post_p100_routine_observation_count,
        "event_interval_width": item.event_interval_width,
        "source_rule_sha256": item.source_rule_sha256,
    }


def _write_success(
    workspace_root: Path,
    temporary: Path,
    qualifications: list[Any],
    aggregate: dict[str, object],
    receipt: dict[str, object],
) -> None:
    cell_path = temporary / "cell_qualification_development_only.csv"
    rows = [item.to_dict() for item in qualifications]
    with cell_path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    endpoint_rows = [_endpoint_row(item) for item in qualifications if item.at_risk_p100]
    for row in endpoint_rows:
        validate_interval_endpoint_row(workspace_root, row)
    endpoint_path = temporary / "interval_endpoint_rows_development_only.csv"
    with endpoint_path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(ENDPOINT_FIELDS))
        writer.writeheader()
        writer.writerows(endpoint_rows)
    aggregate_path = temporary / "aggregate_qualification.json"
    _write_json(aggregate_path, aggregate)
    report = [
        "# SDU Primary-use A4 interval qualification",
        "",
        f"- Execution status: `{aggregate['execution_status']}`",
        f"- Scientific gate status: `{aggregate['scientific_gate_status']}`",
        f"- Physical cells: {aggregate['physical_cell_count']}",
        f"- p100 at risk: {aggregate['p100_at_risk_count']}",
        f"- p100 interval events: {aggregate['p100_interval_event_count']}",
        f"- p100 right censored: {aggregate['p100_right_censor_count']}",
        f"- Event interval width median/q90/max: {aggregate['interval_width_median']} / {aggregate['interval_width_q90']} / {aggregate['interval_width_max']}",
        f"- Post-event recovery cells: {aggregate['post_event_recovery_cell_count']}",
        "",
        "This is a development-only source qualification. It is not a model",
        "result and does not authorize training or any holdout score.",
        "",
    ]
    (temporary / "qualification_report.md").write_text(
        "\n".join(report), encoding="utf-8"
    )
    evidence_files = [
        cell_path,
        endpoint_path,
        aggregate_path,
        temporary / "qualification_report.md",
    ]
    manifest = {
        "run_id": "SDU_PRIMARY_INTERVAL_QUALIFICATION_V2_1_A4_A1",
        "execution_status": "completed",
        "scientific_gate_status": aggregate["scientific_gate_status"],
        "rule_bundle_sha256": receipt["rule_bundle_sha256"],
        "files": {
            path.name: {"sha256": _sha256(path), "size_bytes": path.stat().st_size}
            for path in evidence_files
        },
        "individual_endpoint_rows_public_release_allowed": False,
        "training_authorized": False,
        "holdout_scoring_authorized": False,
    }
    _write_json(temporary / "qualification_manifest.json", manifest)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--workspace-root", type=Path, required=True)
    parser.add_argument("--archive", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--chunksize", type=int, default=250_000)
    args = parser.parse_args()
    root = args.workspace_root.resolve()
    output = args.output.resolve()
    if output.exists():
        raise FileExistsError(f"output already exists; same run ID retry forbidden: {output}")
    temporary = output.with_name(f"{output.name}.inprogress-{os.getpid()}")
    if temporary.exists():
        raise FileExistsError(f"temporary output already exists: {temporary}")
    temporary.mkdir(parents=True)
    receipt = validate_sdu_interval_rule(root)
    print("SDU_RULE_VALIDATED", flush=True)
    try:
        qualifications, aggregate = qualify_sdu_archive(
            args.archive.resolve(),
            source_rule_sha256=str(receipt["rule_bundle_sha256"]),
            chunksize=args.chunksize,
        )
        _write_success(root, temporary, qualifications, aggregate, receipt)
    except Exception as exc:
        _write_json(
            temporary / "failed_attempt.json",
            {
                "run_id": "SDU_PRIMARY_INTERVAL_QUALIFICATION_V2_1_A4_A1",
                "execution_status": "failed",
                "scientific_gate_status": "not_evaluable_due_execution_failure",
                "exception_type": type(exc).__name__,
                "exception_message": str(exc),
                "rule_bundle_sha256": receipt["rule_bundle_sha256"],
                "same_run_id_retry_allowed": False,
                "training_authorized": False,
            },
        )
        temporary.replace(output)
        raise
    temporary.replace(output)
    print(json.dumps(aggregate, sort_keys=True), flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
