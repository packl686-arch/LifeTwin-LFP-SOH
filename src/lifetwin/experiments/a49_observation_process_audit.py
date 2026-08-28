"""A49 descriptive audit of released source-specific observation processes."""

from __future__ import annotations

import json
import math
import statistics
from collections import Counter
from pathlib import Path
from typing import Any, Iterable


PROJECT_ROOT = Path(__file__).resolve().parents[3]
SPECS = {
    "MATR_A123_FASTCHARGE": ("matr35r1a2", "prefix_inputs_development_only.jsonl", "cell_interval_endpoints_development_only.jsonl"),
    "UCONN_ISU_ILCC_AGING": ("isu35r1a2r1", "prefix_inputs_development_only.jsonl", "cell_interval_endpoints_development_only.jsonl"),
    "MICHIGAN_BATTERY_LAB_NMC": ("m35r1a1", "prefix_inputs_development_only.jsonl", "cell_interval_endpoints_development_only.jsonl"),
}
RUN_ID = "A49_OBSERVATION_PROCESS_AUDIT_20260826"


class A49AuditError(ValueError):
    pass


def _iter_json_objects(path: Path) -> Iterable[dict[str, Any]]:
    text = path.read_text(encoding="utf-8")
    decoder = json.JSONDecoder()
    index = 0
    while index < len(text):
        while index < len(text) and text[index].isspace():
            index += 1
        if index >= len(text):
            break
        value, index = decoder.raw_decode(text, index)
        if not isinstance(value, dict):
            raise A49AuditError(f"non-object record in {path}")
        yield value


def _quantiles(values: list[float]) -> dict[str, float | None]:
    if not values:
        return {"median": None, "q90": None, "max": None}
    ordered = sorted(values)
    return {"median": float(statistics.median(ordered)), "q90": float(ordered[min(len(ordered) - 1, math.ceil(0.9 * len(ordered)) - 1)]), "max": float(max(ordered))}


def _source_audit(source: str, prefix_path: Path, endpoint_path: Path) -> dict[str, Any]:
    prefixes = list(_iter_json_objects(prefix_path))
    by_cell = {row.get("anonymous_cell_key"): row for row in prefixes if isinstance(row.get("anonymous_cell_key"), str)}
    endpoints = [row for row in _iter_json_objects(endpoint_path) if row.get("endpoint_variant_id") == "primary_80"]
    risk = [row for row in endpoints if row.get("at_risk") is True]
    events = [row for row in risk if row.get("event_observed") is True]
    censored = [row for row in risk if row.get("event_observed") is False]
    widths = [float(row["event_interval_width"]) for row in events if isinstance(row.get("event_interval_width"), (int, float)) and not isinstance(row.get("event_interval_width"), bool)]
    post_counts = [float(row["post_landmark_observation_count"]) for row in risk if isinstance(row.get("post_landmark_observation_count"), (int, float)) and not isinstance(row.get("post_landmark_observation_count"), bool)]
    source_prefixes = [row for row in prefixes if row.get("source_family_id") == source]
    measurement = Counter(str(row.get("measurement_class")) for row in source_prefixes)
    coordinate = Counter(str(row.get("coordinate_class")) for row in source_prefixes)
    landmark_modes = Counter(str(row.get("landmark_mode")) for row in endpoints)
    entry_modes = Counter(str(row.get("entry_mode")) for row in risk)
    terminal_reasons = Counter(str(row.get("terminal_reason")) for row in endpoints)
    high_level_fields = sorted({key for row in prefixes + endpoints for key in row if key in {"campaign_id", "protocol_id", "batch_id", "test_id", "condition_id"}})
    return {
        "source_family_id": source,
        "prefix_rows": len(prefixes),
        "endpoint_rows_primary_80": len(endpoints),
        "unique_cells_in_prefix": len(by_cell),
        "at_risk": len(risk),
        "interval_events": len(events),
        "right_censored": len(censored),
        "measurement_class_counts": dict(sorted(measurement.items())),
        "coordinate_class_counts": dict(sorted(coordinate.items())),
        "landmark_mode_counts": dict(sorted(landmark_modes.items())),
        "entry_mode_counts": dict(sorted(entry_modes.items())),
        "terminal_reason_counts": dict(sorted(terminal_reasons.items())),
        "interval_width": _quantiles(widths),
        "post_landmark_observation_count": _quantiles(post_counts),
        "high_level_group_fields_present": high_level_fields,
        "planned_schedule_provenance": "not_established",
        "CAR_assumption_supported": False,
        "common_schedule_sensitivity_executed": False,
        "measurement_comparability_status": "blocked",
    }


def run(output_dir: Path | None = None) -> dict[str, Any]:
    output_dir = output_dir or PROJECT_ROOT / "research/early_cycle_shift/q1_v2_outputs/a49_observation_process_audit_20260826"
    if output_dir.exists() and any(output_dir.iterdir()):
        raise A49AuditError(f"refusing to overwrite non-empty output: {output_dir}")
    output_dir.mkdir(parents=True, exist_ok=True)
    results: dict[str, Any] = {}
    for source, (folder, prefix_name, endpoint_name) in SPECS.items():
        base = PROJECT_ROOT / "research/early_cycle_shift/q1_v2_outputs" / folder
        results[source] = _source_audit(source, base / prefix_name, base / endpoint_name)
    result = {"schema_version": "lifetwin.a49.observation_process_audit.v0.1", "protocol_id": "LIFETWIN_Q1_V2_1_A49_20260826", "run_id": RUN_ID, "sources": results, "raw_payload_access": False, "holdout_access": False, "tongji_accessed": False, "support_increment": 0, "analysis_eligible_increment": 0, "model_ready_increment": 0, "scientific_evidence_increment": 0, "interpretation": "descriptive source-specific observation-process audit; no pooled or cross-source model claim"}
    aggregate = output_dir / "aggregate_observation_process_audit.json"
    aggregate.write_text(json.dumps(result, indent=2), encoding="utf-8")
    report_lines = ["# A49 observation-process audit", "", "Development-only descriptive audit. Planned inspection schedules and CAR are not established; sources are not promoted to comparable/model-ready.", "", "|source|cells|at risk|events|right censored|measurement|coordinate|interval width median/q90/max|", "|---|---:|---:|---:|---:|---|---|---|"]
    for source, row in results.items():
        width = row["interval_width"]
        report_lines.append(f"|{source}|{row['unique_cells_in_prefix']}|{row['at_risk']}|{row['interval_events']}|{row['right_censored']}|{'; '.join(row['measurement_class_counts'])}|{'; '.join(row['coordinate_class_counts'])}|{width['median']}/{width['q90']}/{width['max']}|")
    report_lines.extend(["", "These are source-specific observation summaries, not evidence that the labels share a physical L80 estimand. Support and model-ready increments remain zero."])
    report = output_dir / "observation_process_audit_report.md"
    report.write_text("\n".join(report_lines) + "\n", encoding="utf-8")
    manifest = output_dir / "PAYLOAD_MANIFEST.json"
    manifest.write_text(json.dumps({"schema_version": "lifetwin.a49.payload_manifest.v0.1", "run_id": RUN_ID, "payloads": {"aggregate_observation_process_audit.json": "generated", "observation_process_audit_report.md": "generated", "protocol.json": "research/early_cycle_shift/q1_protocol_v2/PROTOCOL_V2_1_AMENDMENT_A49_OBSERVATION_PROCESS_AUDIT_20260826.json"}, "scientific_evidence_increment": 0}, indent=2), encoding="utf-8")
    (output_dir / "COMPLETE.json").write_text(json.dumps({"schema_version": "lifetwin.a49.complete.v0.1", "run_id": RUN_ID, "terminal_status": "completed_observation_process_audit", "scientific_evidence_increment": 0, "support_increment": 0, "analysis_eligible_increment": 0, "model_ready_increment": 0, "holdout_accessed": False, "tongji_accessed": False}, indent=2), encoding="utf-8")
    return result


if __name__ == "__main__":
    print(json.dumps(run(), indent=2))
