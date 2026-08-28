from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
from typing import Any


ROOT = Path("research/early_cycle_shift")
OUT = ROOT / "q1_v2_outputs"
RUN_ID = "SOURCE_COMPARABILITY_AUDIT_A44R1_V2_1_A1"
RUN_BASENAME = "a44r1a1"
PROTOCOL_RELATIVE = "research/early_cycle_shift/q1_protocol_v2/PROTOCOL_V2_1_AMENDMENT_A44R1_SOURCE_COMPARABILITY_AUDIT_20260826.json"
INPUTS = {
    "MATR_A123_FASTCHARGE": OUT / "matr35r1a2/aggregate_recertification.json",
    "UCONN_ISU_ILCC_AGING": OUT / "isu35r1a2r1/aggregate_recertification.json",
    "MICHIGAN_BATTERY_LAB_NMC": OUT / "m35r1a1/aggregate_recertification.json",
}


def _sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _dump(value: object) -> bytes:
    return (json.dumps(value, ensure_ascii=False, indent=2, sort_keys=True) + "\n").encode("utf-8")


def _atomic(path: Path, payload: bytes) -> None:
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_bytes(payload)
    os.replace(tmp, path)


def _row(source_family_id: str, data: dict[str, Any]) -> dict[str, Any]:
    primary = data["primary_support_gate"]
    inspection = data.get("inspection_process_diagnostics", {})
    # Michigan's frozen support artifact predates the common comparability
    # schema.  Do not turn absent fields into nulls that look like measured
    # comparability; record the source-specific fallback and its provenance.
    if source_family_id == "MICHIGAN_BATTERY_LAB_NMC":
        measurement_class = "processed_capacity_rows_source_specific_class_not_declared"
        coordinate_class = (
            "processed_observation_coordinate_source_specific;"
            " landmark_mode=dense_exact_p100"
        )
        right_censored = primary.get("observed_right_censored", 0)
        width = inspection.get("event_interval_width_distribution_by_variant", {}).get("primary_80", {})
        interval_median = width.get("median")
        interval_q90 = width.get("q90")
        interval_max = width.get("maximum")
    else:
        measurement_class = data.get("measurement_class")
        coordinate_class = data.get("coordinate_class")
        right_censored = primary.get("observed_right_censored")
        width = inspection.get("post_p100_gap_distribution", {})
        interval_median = inspection.get("interval_width_median", width.get("median"))
        interval_q90 = inspection.get("interval_width_q90", width.get("q90"))
        interval_max = inspection.get("interval_width_max", width.get("max"))
    return {
        "source_family_id": source_family_id,
        "run_id": data.get("run_id"),
        "ITT_physical_cell_count": data.get("ITT_physical_cell_count"),
        "measurement_class": measurement_class,
        "coordinate_class": coordinate_class,
        "at_risk": primary.get("observed_at_risk"),
        "interval_events": primary.get("observed_interval_events"),
        "right_censored": right_censored,
        "planned_inspection_schedule_provenance": inspection.get("planned_schedule_provenance"),
        "CAR_or_noninformative_inspection_established": inspection.get("coarsening_at_random_assumption_empirically_proven"),
        "common_schedule_sensitivity_executed": inspection.get("common_schedule_sensitivity_executed"),
        "interval_width_median": interval_median,
        "interval_width_q90": interval_q90,
        "interval_width_max": interval_max,
        "measurement_comparability_increment": data.get("analysis_eligible_comparable_family_increment", 0),
        "model_ready_increment": data.get("model_ready_family_increment", 0),
        "comparability_status": "blocked_schedule_or_measurement_construct",
    }


def run(*, workspace_root: Path, output_root: Path = OUT) -> Path:
    protocol_path = workspace_root / PROTOCOL_RELATIVE
    protocol = json.loads(protocol_path.read_text(encoding="utf-8"))
    if protocol.get("protocol_id") != "LIFETWIN_Q1_V2_1_A44R1_20260826":
        raise ValueError("A44R1 protocol identity invalid")
    values: dict[str, dict[str, Any]] = {}
    for family, relative in INPUTS.items():
        path = workspace_root / relative
        values[family] = json.loads(path.read_text(encoding="utf-8"))
    rows = [_row(family, values[family]) for family in INPUTS]
    if any(row["measurement_comparability_increment"] != 0 or row["model_ready_increment"] != 0 for row in rows):
        raise RuntimeError("A44 cannot consume a source artifact with a scientific increment")
    final = output_root / RUN_BASENAME
    if final.exists():
        raise FileExistsError(f"A44 output already exists: {final}")
    inprogress = output_root / f"{RUN_BASENAME}.inprogress-{os.getpid()}"
    inprogress.mkdir(parents=True, exist_ok=False)
    try:
        aggregate = {
            "schema_version": "lifetwin.a44r1.source_comparability.aggregate.v0.1",
            "run_id": RUN_ID,
            "protocol_path": PROTOCOL_RELATIVE,
            "protocol_sha256": _sha(protocol_path),
            "source_rows": rows,
            "unique_source_family_count": len(rows),
            "analysis_eligible_comparable_family_increment": 0,
            "model_ready_family_increment": 0,
            "holdout_family_increment": 0,
            "training_authorized": False,
            "interpretation": "MATR, ISU, and Michigan support artifacts remain source-specific; schedule/CAR and measurement/coordinate constructs are not established as interchangeable.",
            "scientific_evidence_increased": False,
        }
        _atomic(inprogress / "comparability_aggregate.json", _dump(aggregate))
        _atomic(inprogress / "comparability_rows.json", _dump({"schema_version": "lifetwin.a44r1.source_comparability.rows.v0.1", "rows": rows}))
        report = "# A44 source comparability audit\n\n| family | measurement class | coordinate class | at-risk/events/censored | planned schedule | CAR established | common schedule sensitivity |\n|---|---|---|---:|---|---|---|\n"
        for row in rows:
            report += f"| {row['source_family_id']} | {row['measurement_class']} | {row['coordinate_class']} | {row['at_risk']}/{row['interval_events']}/{row['right_censored']} | {row['planned_inspection_schedule_provenance']} | {row['CAR_or_noninformative_inspection_established']} | {row['common_schedule_sensitivity_executed']} |\n"
        report += "\nThis is a post-result comparability audit. It does not authorize training, pooling, LODO, or holdout scoring; all scientific increments remain 0.\n"
        _atomic(inprogress / "comparability_report.md", report.encode("utf-8"))
        payloads = sorted(p for p in inprogress.iterdir() if p.is_file())
        manifest = {"schema_version": "lifetwin.payload_manifest.v1.a44r1", "run_id": RUN_ID, "files": [{"relative_path": p.name, "size_bytes": p.stat().st_size, "sha256": _sha(p)} for p in payloads]}
        _atomic(inprogress / "PAYLOAD_MANIFEST.json", _dump(manifest))
        complete = {"schema_version": "lifetwin.run_complete.v1.a44r1", "run_id": RUN_ID, "protocol_sha256": aggregate["protocol_sha256"], "scientific_gate_status": "post_result_source_comparability_audit_complete_no_scientific_increment", "payload_manifest_sha256": _sha(inprogress / "PAYLOAD_MANIFEST.json"), "completion_marker_written_last": True}
        _atomic(inprogress / "COMPLETE.json", _dump(complete))
        os.replace(inprogress, final)
        return final
    except Exception:
        import shutil
        shutil.rmtree(inprogress, ignore_errors=True)
        raise
