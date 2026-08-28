"""Run A55R2 after the A55R1 direct-CLI pre-start failure."""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
from typing import Any

from lifetwin.evaluation.inspection_schedule_sensitivity import InspectionSchedule
from lifetwin.evaluation.source_specific_endpoint_coarsening import iter_json_objects
from lifetwin.evaluation.source_specific_endpoint_coarsening_a55r1 import (
    coarsen_source_endpoints_r1,
)


PROJECT_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_PROTOCOL = (
    PROJECT_ROOT
    / "research/early_cycle_shift/q1_protocol_v2/"
    "PROTOCOL_V2_1_AMENDMENT_A55R2_SOURCE_SPECIFIC_ENDPOINT_COARSENING_20260827.json"
)
DEFAULT_OUTPUT = (
    PROJECT_ROOT
    / "research/early_cycle_shift/q1_v2_outputs/"
    "a55r2_source_specific_endpoint_coarsening_a1"
)
PROTOCOL_ID = "LIFETWIN_Q1_V2_1_A55R2_SOURCE_SPECIFIC_ENDPOINT_COARSENING_20260827"
RUN_ID = "A55R2_SOURCE_SPECIFIC_ENDPOINT_COARSENING_A1"


class A55R2RunnerError(RuntimeError):
    pass


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def _write_json(path: Path, value: object) -> None:
    path.write_text(
        json.dumps(
            value,
            ensure_ascii=False,
            sort_keys=True,
            separators=(",", ":"),
            allow_nan=False,
        )
        + "\n",
        encoding="utf-8",
    )


def _load_protocol(path: Path) -> tuple[dict[str, Any], dict[str, Any]]:
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise A55R2RunnerError("A55R2 protocol is unreadable") from exc
    if not isinstance(payload, dict):
        raise A55R2RunnerError("A55R2 protocol must be an object")
    if set(payload) != {
        "schema_version",
        "protocol_id",
        "status",
        "supersedes",
        "current_pointer_effect",
        "incorporated_scientific_contract",
        "implementation_binding",
        "scientific_scope",
        "interpretation_boundary",
    }:
        raise A55R2RunnerError("A55R2 protocol top-level keys changed")
    if payload.get("protocol_id") != PROTOCOL_ID:
        raise A55R2RunnerError("A55R2 protocol_id changed")
    if payload.get("status") != "execution_authorized_development_endpoints_only":
        raise A55R2RunnerError("A55R2 execution is not authorized")
    if payload.get("supersedes") != {
        "protocol_id": "LIFETWIN_Q1_V2_1_A55R1_SOURCE_SPECIFIC_ENDPOINT_COARSENING_20260827",
        "run_id": "A55R1_SOURCE_SPECIFIC_ENDPOINT_COARSENING_A1",
        "terminal_status": "failed_before_run_started",
        "reason": "direct CLI could not import scripts namespace",
    }:
        raise A55R2RunnerError("A55R2 supersession lineage changed")
    if payload.get("current_pointer_effect") != "non_current; A44R2 remains current":
        raise A55R2RunnerError("A55R2 current-pointer boundary changed")
    contract = payload.get("incorporated_scientific_contract")
    if not isinstance(contract, dict) or set(contract) != {"path", "sha256"}:
        raise A55R2RunnerError("A55R2 scientific contract binding changed")
    contract_path = PROJECT_ROOT / str(contract["path"])
    if not contract_path.is_file() or _sha256(contract_path) != contract["sha256"]:
        raise A55R2RunnerError("A55R1 scientific contract bytes changed")
    base = json.loads(contract_path.read_text(encoding="utf-8"))
    if base.get("protocol_id") != (
        "LIFETWIN_Q1_V2_1_A55R1_SOURCE_SPECIFIC_ENDPOINT_COARSENING_20260827"
    ):
        raise A55R2RunnerError("incorporated A55R1 protocol_id changed")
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
        raise A55R2RunnerError("A55R2 scientific scope changed")
    bindings = payload.get("implementation_binding")
    if not isinstance(bindings, dict) or set(bindings) != {
        "runner",
        "runner_test",
        "r1_module",
        "base_module",
        "inspection_dependency",
        "interval_kernel_dependency",
        "environment_lock",
    }:
        raise A55R2RunnerError("A55R2 implementation bindings changed")
    for name, item in bindings.items():
        if not isinstance(item, dict) or set(item) != {"path", "sha256"}:
            raise A55R2RunnerError(f"A55R2 {name} binding changed")
        bound_path = PROJECT_ROOT / str(item["path"])
        if not bound_path.is_file() or _sha256(bound_path) != item["sha256"]:
            raise A55R2RunnerError(f"A55R2 {name} bytes changed")
    inputs = base.get("input_contract")
    if not isinstance(inputs, list) or len(inputs) != 3:
        raise A55R2RunnerError("incorporated A55R1 inputs changed")
    for item in inputs:
        input_path = PROJECT_ROOT / str(item["path"])
        if (
            not input_path.is_file()
            or input_path.stat().st_size != item["bytes"]
            or _sha256(input_path) != item["sha256"]
        ):
            raise A55R2RunnerError(
                f"A55R2 input bytes changed: {item.get('source_family_id')}"
            )
    return payload, base


def run(
    *,
    protocol_path: Path = DEFAULT_PROTOCOL,
    output_dir: Path = DEFAULT_OUTPUT,
) -> dict[str, Any]:
    if output_dir.exists():
        raise A55R2RunnerError(f"refusing to reuse output directory: {output_dir}")
    protocol, base = _load_protocol(protocol_path)
    output_dir.mkdir(parents=True, exist_ok=False)
    inputs = base["input_contract"]
    started_path = output_dir / "RUN_STARTED.json"
    _write_json(
        started_path,
        {
            "schema_version": "lifetwin.a55r2.run_started.v0.1",
            "protocol_id": PROTOCOL_ID,
            "run_id": RUN_ID,
            "protocol_path": protocol_path.relative_to(PROJECT_ROOT).as_posix(),
            "protocol_sha256": _sha256(protocol_path),
            "incorporated_scientific_contract": protocol[
                "incorporated_scientific_contract"
            ],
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
        endpoint_path = PROJECT_ROOT / item["path"]
        results.append(
            coarsen_source_endpoints_r1(
                iter_json_objects(endpoint_path.read_text(encoding="utf-8")),
                source_family_id=item["source_family_id"],
                target_schedule=schedule,
            )
        )
    aggregate: dict[str, Any] = {
        "schema_version": "lifetwin.a55r2.source_specific_coarsening.v0.1",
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
            "Within-source numeric-coordinate sensitivity only; no common physical "
            "inspection schedule or cross-source score comparison is established."
        ),
    }
    aggregate_path = output_dir / "aggregate_source_specific_coarsening.json"
    _write_json(aggregate_path, aggregate)
    report = [
        "# A55R2 source-specific endpoint-coordinate coarsening",
        "",
        "A55R1 scientific contract with a direct-CLI execution fix; development endpoints only.",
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
            "The step-100 grid is a source-specific numeric sensitivity, not a shared physical schedule.",
            "A44R2 remains current; all scientific and readiness increments are zero.",
        ]
    )
    report_path = output_dir / "source_specific_coarsening_report.md"
    report_path.write_text("\n".join(report) + "\n", encoding="utf-8")
    manifest_path = output_dir / "PAYLOAD_MANIFEST.json"
    _write_json(
        manifest_path,
        {
            "schema_version": "lifetwin.a55r2.payload_manifest.v0.1",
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
            "schema_version": "lifetwin.a55r2.complete.v0.1",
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
    args = parser.parse_args()
    result = run(protocol_path=args.protocol, output_dir=args.output)
    print(json.dumps(result, indent=2, allow_nan=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
