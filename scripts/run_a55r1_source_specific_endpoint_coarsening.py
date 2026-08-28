"""Run the post-A55 A55R1 source-specific coarsening correction."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

from lifetwin.evaluation.inspection_schedule_sensitivity import InspectionSchedule
from lifetwin.evaluation.source_specific_endpoint_coarsening import iter_json_objects
from lifetwin.evaluation.source_specific_endpoint_coarsening_a55r1 import (
    coarsen_source_endpoints_r1,
)
from scripts.run_a55_source_specific_endpoint_coarsening import (
    PROJECT_ROOT,
    _sha256,
    _write_json,
)


DEFAULT_PROTOCOL = (
    PROJECT_ROOT
    / "research/early_cycle_shift/q1_protocol_v2/"
    "PROTOCOL_V2_1_AMENDMENT_A55R1_SOURCE_SPECIFIC_ENDPOINT_COARSENING_20260827.json"
)
DEFAULT_OUTPUT = (
    PROJECT_ROOT
    / "research/early_cycle_shift/q1_v2_outputs/"
    "a55r1_source_specific_endpoint_coarsening_a1"
)
PROTOCOL_ID = "LIFETWIN_Q1_V2_1_A55R1_SOURCE_SPECIFIC_ENDPOINT_COARSENING_20260827"
RUN_ID = "A55R1_SOURCE_SPECIFIC_ENDPOINT_COARSENING_A1"


class A55R1RunnerError(RuntimeError):
    pass


def _load_protocol(path: Path) -> dict[str, Any]:
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise A55R1RunnerError("A55R1 protocol is unreadable") from exc
    if not isinstance(payload, dict):
        raise A55R1RunnerError("A55R1 protocol must be an object")
    expected_top = {
        "schema_version",
        "protocol_id",
        "status",
        "supersedes",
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
        raise A55R1RunnerError("A55R1 protocol top-level keys changed")
    if payload.get("protocol_id") != PROTOCOL_ID:
        raise A55R1RunnerError("A55R1 protocol_id changed")
    if payload.get("status") != "execution_authorized_development_endpoints_only":
        raise A55R1RunnerError("A55R1 endpoint audit is not authorized")
    if payload.get("supersedes") != {
        "protocol_id": "LIFETWIN_Q1_V2_1_A55_SOURCE_SPECIFIC_ENDPOINT_COARSENING_20260827",
        "run_id": "A55_SOURCE_SPECIFIC_ENDPOINT_COARSENING_A1",
        "terminal_status": "failed_closed_execution_contract",
        "reason": "step-100 censor floor can precede delayed entry",
    }:
        raise A55R1RunnerError("A55R1 supersession lineage changed")
    if payload.get("current_pointer_effect") != "non_current; A44R2 remains current":
        raise A55R1RunnerError("A55R1 current-pointer boundary changed")
    contract = payload.get("coarsening_contract")
    if contract != {
        "schedule_id": "A55R1_source_specific_numeric_remaining_step_100",
        "coordinate_origin": "remaining_coordinate_zero_at_source_landmark",
        "start": 0,
        "stop": 10000,
        "step": 100,
        "event_rule": "floor_L_and_ceiling_R_on_fixed_grid_preserving_E_less_than_R",
        "right_censor_rule": "floor_C_on_fixed_grid",
        "no_post_entry_grid_visit_rule": "retain_in_raw_ITT_and_report_coarsening_nonevaluable_no_post_entry_visit",
        "delayed_entry_rule": "retain_source_entry_coordinate_and_report_L_less_than_E_less_than_R",
        "cross_source_physical_schedule_claim": False,
        "common_schedule_sensitivity_executed": False,
    }:
        raise A55R1RunnerError("A55R1 coarsening contract changed")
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
        raise A55R1RunnerError("A55R1 scientific scope changed")
    inputs = payload.get("input_contract")
    if not isinstance(inputs, list) or len(inputs) != 3:
        raise A55R1RunnerError("A55R1 must bind exactly three inputs")
    seen: set[str] = set()
    for item in inputs:
        if not isinstance(item, dict) or set(item) != {
            "source_family_id",
            "path",
            "bytes",
            "sha256",
        }:
            raise A55R1RunnerError("A55R1 input binding changed")
        source = item.get("source_family_id")
        if not isinstance(source, str) or not source or source in seen:
            raise A55R1RunnerError("A55R1 source binding changed")
        seen.add(source)
        input_path = PROJECT_ROOT / str(item["path"])
        if not input_path.is_file():
            raise A55R1RunnerError(f"A55R1 input missing: {source}")
        if input_path.stat().st_size != item["bytes"] or _sha256(input_path) != item["sha256"]:
            raise A55R1RunnerError(f"A55R1 input bytes changed: {source}")
    bindings = payload.get("implementation_binding")
    expected_bindings = {
        "r1_module",
        "base_module",
        "inspection_dependency",
        "interval_kernel_dependency",
        "base_runner_dependency",
        "runner",
        "r1_module_test",
        "runner_test",
        "environment_lock",
    }
    if not isinstance(bindings, dict) or set(bindings) != expected_bindings:
        raise A55R1RunnerError("A55R1 implementation bindings changed")
    for name, item in bindings.items():
        if not isinstance(item, dict) or set(item) != {"path", "sha256"}:
            raise A55R1RunnerError(f"A55R1 {name} binding changed")
        bound_path = PROJECT_ROOT / str(item["path"])
        if not bound_path.is_file() or _sha256(bound_path) != item["sha256"]:
            raise A55R1RunnerError(f"A55R1 {name} bytes changed")
    return payload


def run(
    *,
    protocol_path: Path = DEFAULT_PROTOCOL,
    output_dir: Path = DEFAULT_OUTPUT,
) -> dict[str, Any]:
    if output_dir.exists():
        raise A55R1RunnerError(f"refusing to reuse output directory: {output_dir}")
    protocol = _load_protocol(protocol_path)
    output_dir.mkdir(parents=True, exist_ok=False)
    inputs = protocol["input_contract"]
    started_path = output_dir / "RUN_STARTED.json"
    _write_json(
        started_path,
        {
            "schema_version": "lifetwin.a55r1.run_started.v0.1",
            "protocol_id": PROTOCOL_ID,
            "run_id": RUN_ID,
            "protocol_path": protocol_path.relative_to(PROJECT_ROOT).as_posix(),
            "protocol_sha256": _sha256(protocol_path),
            "input_bindings": inputs,
            "released_endpoint_semantic_read_started": False,
            "raw_capacity_access": False,
            "prefix_feature_access": False,
            "tongji_access": False,
            "model_training": False,
        },
    )
    schedule = InspectionSchedule(
        "A55R1_source_specific_numeric_remaining_step_100",
        tuple(float(value) for value in range(0, 10001, 100)),
    )
    results: list[dict[str, object]] = []
    for item in inputs:
        path = PROJECT_ROOT / item["path"]
        results.append(
            coarsen_source_endpoints_r1(
                iter_json_objects(path.read_text(encoding="utf-8")),
                source_family_id=item["source_family_id"],
                target_schedule=schedule,
            )
        )
    aggregate: dict[str, Any] = {
        "schema_version": "lifetwin.a55r1.source_specific_coarsening.v0.1",
        "protocol_id": PROTOCOL_ID,
        "run_id": RUN_ID,
        "terminal_status": "completed_source_specific_coordinate_diagnostic",
        "sources": results,
        "source_count": len(results),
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
            "Within-source numeric-coordinate sensitivity only. Rows lacking a target-grid "
            "visit after delayed entry are explicit coarsening-nonevaluable rows."
        ),
    }
    aggregate_path = output_dir / "aggregate_source_specific_coarsening.json"
    _write_json(aggregate_path, aggregate)
    report = [
        "# A55R1 source-specific endpoint-coordinate coarsening",
        "",
        "Post-A55 forward correction; development endpoints only; no common physical schedule.",
        "",
        "| Source | Raw at risk | Events | Censors | Coarsened evaluable | No post-entry grid visit | Raw width median | Coarsened width median |",
        "|---|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for item in results:
        report.append(
            "| {source_family_id} | {raw_at_risk} | {raw_interval_events} | "
            "{raw_right_censored} | {coarsened_evaluable_rows} | "
            "{coarsening_nonevaluable_no_post_entry_visit} | {raw} | {coarse} |".format(
                **item,
                raw=item["raw_event_interval_width"]["median"],
                coarse=item["coarsened_event_interval_width"]["median"],
            )
        )
    report.extend(
        [
            "",
            "The numeric grid is source-specific. It does not establish CAR, measurement "
            "comparability, common physical time, cross-source NLL comparability, or performance.",
            "",
            "A44R2 remains current; all evidence/readiness increments are zero.",
        ]
    )
    report_path = output_dir / "source_specific_coarsening_report.md"
    report_path.write_text("\n".join(report) + "\n", encoding="utf-8")
    manifest_path = output_dir / "PAYLOAD_MANIFEST.json"
    _write_json(
        manifest_path,
        {
            "schema_version": "lifetwin.a55r1.payload_manifest.v0.1",
            "protocol_id": PROTOCOL_ID,
            "run_id": RUN_ID,
            "protocol_sha256": _sha256(protocol_path),
            "input_bindings": inputs,
            "payloads": {
                path.name: {"bytes": path.stat().st_size, "sha256": _sha256(path)}
                for path in (started_path, aggregate_path, report_path)
            },
            "scientific_evidence_increment": 0,
        },
    )
    _write_json(
        output_dir / "COMPLETE.json",
        {
            "schema_version": "lifetwin.a55r1.complete.v0.1",
            "protocol_id": PROTOCOL_ID,
            "run_id": RUN_ID,
            "terminal_status": "completed_source_specific_coordinate_diagnostic",
            "payload_manifest_sha256": _sha256(manifest_path),
            "source_specific_numeric_coarsening_executed": True,
            "common_physical_schedule_sensitivity_executed": False,
            "tongji_access": False,
            "model_training": False,
            "scientific_evidence_increment": 0,
        },
    )
    return aggregate


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--protocol", type=Path, default=DEFAULT_PROTOCOL)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    arguments = parser.parse_args()
    result = run(protocol_path=arguments.protocol, output_dir=arguments.output)
    print(json.dumps(result, indent=2, allow_nan=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
