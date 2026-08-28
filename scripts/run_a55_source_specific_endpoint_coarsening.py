"""Run the A55 source-specific endpoint-coordinate coarsening audit."""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
from typing import Any

from lifetwin.evaluation.inspection_schedule_sensitivity import InspectionSchedule
from lifetwin.evaluation.source_specific_endpoint_coarsening import (
    coarsen_source_endpoints,
    iter_json_objects,
)


PROJECT_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_PROTOCOL = (
    PROJECT_ROOT
    / "research/early_cycle_shift/q1_protocol_v2/"
    "PROTOCOL_V2_1_AMENDMENT_A55_SOURCE_SPECIFIC_ENDPOINT_COARSENING_20260827.json"
)
DEFAULT_OUTPUT = (
    PROJECT_ROOT
    / "research/early_cycle_shift/q1_v2_outputs/"
    "a55_source_specific_endpoint_coarsening_a1"
)
PROTOCOL_ID = "LIFETWIN_Q1_V2_1_A55_SOURCE_SPECIFIC_ENDPOINT_COARSENING_20260827"
RUN_ID = "A55_SOURCE_SPECIFIC_ENDPOINT_COARSENING_A1"


class A55RunnerError(RuntimeError):
    pass


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def _json_bytes(value: object) -> bytes:
    return json.dumps(
        value,
        ensure_ascii=False,
        sort_keys=True,
        separators=(",", ":"),
        allow_nan=False,
    ).encode("utf-8")


def _write_json(path: Path, value: object) -> None:
    path.write_bytes(_json_bytes(value) + b"\n")


def _load_protocol(path: Path) -> dict[str, Any]:
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise A55RunnerError("A55 protocol is unreadable") from exc
    if not isinstance(payload, dict):
        raise A55RunnerError("A55 protocol must be an object")
    expected_top = {
        "schema_version",
        "protocol_id",
        "status",
        "current_pointer_effect",
        "post_result_disclosure",
        "input_contract",
        "coarsening_contract",
        "implementation_binding",
        "output_contract",
        "scientific_scope",
        "interpretation_boundary",
    }
    if set(payload) != expected_top:
        raise A55RunnerError("A55 protocol top-level keys changed")
    if payload.get("protocol_id") != PROTOCOL_ID:
        raise A55RunnerError("A55 protocol_id changed")
    if payload.get("status") != "execution_authorized_development_endpoints_only":
        raise A55RunnerError("A55 endpoint audit is not authorized")
    if payload.get("current_pointer_effect") != "non_current; A44R2 remains current":
        raise A55RunnerError("A55 current-pointer boundary changed")

    schedule = payload.get("coarsening_contract")
    if schedule != {
        "schedule_id": "A55_source_specific_numeric_remaining_step_100",
        "coordinate_origin": "remaining_coordinate_zero_at_source_landmark",
        "start": 0,
        "stop": 10000,
        "step": 100,
        "event_rule": "floor_L_and_ceiling_R_on_fixed_grid_preserving_E_less_than_R",
        "right_censor_rule": "floor_C_on_fixed_grid_and_fail_if_before_entry",
        "delayed_entry_rule": "retain_source_entry_coordinate_and_report_L_less_than_E_less_than_R",
        "cross_source_physical_schedule_claim": False,
        "common_schedule_sensitivity_executed": False,
    }:
        raise A55RunnerError("A55 coarsening contract changed")

    scope = payload.get("scientific_scope")
    if scope != {
        "released_development_endpoint_access": True,
        "raw_capacity_access": False,
        "prefix_feature_access": False,
        "tongji_access": False,
        "model_training": False,
        "prediction_or_scoring": False,
        "source_gate_increment": 0,
        "current_comparable_increment": 0,
        "model_ready_increment": 0,
        "interval_holdout_increment": 0,
        "scientific_evidence_increment": 0,
    }:
        raise A55RunnerError("A55 scientific scope changed")

    inputs = payload.get("input_contract")
    if not isinstance(inputs, list) or len(inputs) != 3:
        raise A55RunnerError("A55 input contract must bind exactly three sources")
    required_input_keys = {"source_family_id", "path", "bytes", "sha256"}
    sources: set[str] = set()
    for item in inputs:
        if not isinstance(item, dict) or set(item) != required_input_keys:
            raise A55RunnerError("A55 input binding changed")
        source = item.get("source_family_id")
        if not isinstance(source, str) or not source or source in sources:
            raise A55RunnerError("A55 source family binding changed")
        sources.add(source)
        input_path = PROJECT_ROOT / str(item["path"])
        if not input_path.is_file():
            raise A55RunnerError(f"A55 input is missing: {source}")
        if input_path.stat().st_size != item["bytes"] or _sha256(input_path) != item["sha256"]:
            raise A55RunnerError(f"A55 input bytes changed: {source}")

    bindings = payload.get("implementation_binding")
    if not isinstance(bindings, dict) or set(bindings) != {
        "source_module",
        "inspection_dependency",
        "interval_kernel_dependency",
        "runner",
        "source_module_test",
        "runner_test",
        "environment_lock",
    }:
        raise A55RunnerError("A55 implementation bindings changed")
    for name, item in bindings.items():
        if not isinstance(item, dict) or set(item) != {"path", "sha256"}:
            raise A55RunnerError(f"A55 {name} binding changed")
        bound_path = PROJECT_ROOT / str(item["path"])
        if not bound_path.is_file() or _sha256(bound_path) != item["sha256"]:
            raise A55RunnerError(f"A55 {name} bytes changed")
    return payload


def run(
    *,
    protocol_path: Path = DEFAULT_PROTOCOL,
    output_dir: Path = DEFAULT_OUTPUT,
) -> dict[str, Any]:
    if output_dir.exists():
        raise A55RunnerError(f"refusing to reuse output directory: {output_dir}")
    protocol = _load_protocol(protocol_path)
    output_dir.mkdir(parents=True, exist_ok=False)

    input_bindings = protocol["input_contract"]
    started = {
        "schema_version": "lifetwin.a55.run_started.v0.1",
        "protocol_id": PROTOCOL_ID,
        "run_id": RUN_ID,
        "protocol_path": protocol_path.relative_to(PROJECT_ROOT).as_posix(),
        "protocol_sha256": _sha256(protocol_path),
        "input_bindings": input_bindings,
        "released_endpoint_semantic_read_started": False,
        "raw_capacity_access": False,
        "prefix_feature_access": False,
        "tongji_access": False,
        "model_training": False,
    }
    started_path = output_dir / "RUN_STARTED.json"
    _write_json(started_path, started)

    schedule = InspectionSchedule(
        "A55_source_specific_numeric_remaining_step_100",
        tuple(float(value) for value in range(0, 10001, 100)),
    )
    source_results: list[dict[str, object]] = []
    for item in input_bindings:
        input_path = PROJECT_ROOT / item["path"]
        records = iter_json_objects(input_path.read_text(encoding="utf-8"))
        source_results.append(
            coarsen_source_endpoints(
                records,
                source_family_id=item["source_family_id"],
                target_schedule=schedule,
            )
        )

    aggregate: dict[str, Any] = {
        "schema_version": "lifetwin.a55.source_specific_endpoint_coarsening.v0.1",
        "protocol_id": PROTOCOL_ID,
        "run_id": RUN_ID,
        "terminal_status": "completed_source_specific_coordinate_diagnostic",
        "sources": source_results,
        "source_count": len(source_results),
        "source_specific_numeric_coarsening_executed": True,
        "common_physical_schedule_sensitivity_executed": False,
        "raw_capacity_access": False,
        "prefix_feature_access": False,
        "tongji_access": False,
        "model_training": False,
        "prediction_or_scoring": False,
        "source_gate_increment": 0,
        "current_comparable_increment": 0,
        "model_ready_increment": 0,
        "interval_holdout_increment": 0,
        "scientific_evidence_increment": 0,
        "interpretation": (
            "Each source was coarsened only on its own numeric remaining-coordinate "
            "scale. The result does not establish a common physical inspection schedule, "
            "CAR, measurement comparability, or cross-source NLL comparability."
        ),
    }
    aggregate_path = output_dir / "aggregate_source_specific_coarsening.json"
    _write_json(aggregate_path, aggregate)

    report_lines = [
        "# A55 source-specific endpoint-coordinate coarsening",
        "",
        "This development-endpoint-only audit does not define a common physical schedule.",
        "",
        "| Source family | ITT | At risk | Events | Censors | Raw width median | Coarsened width median |",
        "|---|---:|---:|---:|---:|---:|---:|",
    ]
    for result in source_results:
        report_lines.append(
            "| {source_family_id} | {primary_endpoint_rows} | {at_risk} | "
            "{interval_events} | {right_censored} | {raw} | {coarse} |".format(
                **result,
                raw=result["raw_event_interval_width"]["median"],
                coarse=result["coarsened_event_interval_width"]["median"],
            )
        )
    report_lines.extend(
        [
            "",
            "The fixed numeric grid is a within-source sensitivity only. A step of 100 "
            "is not assumed to have the same physical meaning across MATR, ISU, and Michigan.",
            "",
            "A44R2 remains current; all scientific and readiness increments are zero.",
        ]
    )
    report_path = output_dir / "source_specific_coarsening_report.md"
    report_path.write_text("\n".join(report_lines) + "\n", encoding="utf-8")

    payloads = {
        path.name: {"bytes": path.stat().st_size, "sha256": _sha256(path)}
        for path in (started_path, aggregate_path, report_path)
    }
    manifest = {
        "schema_version": "lifetwin.a55.payload_manifest.v0.1",
        "protocol_id": PROTOCOL_ID,
        "run_id": RUN_ID,
        "protocol_sha256": _sha256(protocol_path),
        "input_bindings": input_bindings,
        "payloads": payloads,
        "scientific_evidence_increment": 0,
    }
    manifest_path = output_dir / "PAYLOAD_MANIFEST.json"
    _write_json(manifest_path, manifest)
    complete = {
        "schema_version": "lifetwin.a55.complete.v0.1",
        "protocol_id": PROTOCOL_ID,
        "run_id": RUN_ID,
        "terminal_status": "completed_source_specific_coordinate_diagnostic",
        "payload_manifest_sha256": _sha256(manifest_path),
        "source_specific_numeric_coarsening_executed": True,
        "common_physical_schedule_sensitivity_executed": False,
        "tongji_access": False,
        "model_training": False,
        "scientific_evidence_increment": 0,
    }
    _write_json(output_dir / "COMPLETE.json", complete)
    return aggregate


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--protocol", type=Path, default=DEFAULT_PROTOCOL)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    args = parser.parse_args()
    result = run(protocol_path=args.protocol, output_dir=args.output)
    print(json.dumps(result, indent=2, allow_nan=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
