"""Run the predeclared A54 synthetic inspection-schedule sensitivity."""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
from typing import Any

from lifetwin.evaluation.inspection_schedule_sensitivity import (
    InspectionSchedule,
    deterministic_exponential_quantiles,
    summarize_common_schedule_sensitivity,
)


PROJECT_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_PROTOCOL = (
    PROJECT_ROOT
    / "research/early_cycle_shift/q1_protocol_v2/"
    "PROTOCOL_V2_1_AMENDMENT_A54_SYNTHETIC_INSPECTION_SCHEDULE_20260827.json"
)
DEFAULT_OUTPUT = (
    PROJECT_ROOT
    / "research/early_cycle_shift/q1_v2_outputs/"
    "a54_synthetic_inspection_schedule_sensitivity_a1"
)
RUN_ID = "A54_SYNTHETIC_INSPECTION_SCHEDULE_SENSITIVITY_A1"
PROTOCOL_ID = "LIFETWIN_Q1_V2_1_A54_SYNTHETIC_INSPECTION_SCHEDULE_20260827"


class A54RunnerError(RuntimeError):
    pass


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def _canonical_json_bytes(value: object) -> bytes:
    return json.dumps(
        value,
        ensure_ascii=False,
        sort_keys=True,
        separators=(",", ":"),
        allow_nan=False,
    ).encode("utf-8")


def _write_json(path: Path, payload: object) -> None:
    path.write_bytes(_canonical_json_bytes(payload) + b"\n")


def _load_protocol(path: Path) -> dict[str, Any]:
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise A54RunnerError("A54 protocol is unreadable") from exc
    if not isinstance(payload, dict):
        raise A54RunnerError("A54 protocol must be an object")
    expected_top = {
        "schema_version",
        "protocol_id",
        "status",
        "current_pointer_effect",
        "synthetic_design",
        "implementation_binding",
        "scientific_scope",
        "interpretation_boundary",
    }
    if set(payload) != expected_top:
        raise A54RunnerError("A54 protocol top-level keys changed")
    if payload.get("protocol_id") != PROTOCOL_ID:
        raise A54RunnerError("A54 protocol_id changed")
    if payload.get("status") != "execution_authorized_synthetic_only":
        raise A54RunnerError("A54 synthetic execution is not authorized")
    if payload.get("current_pointer_effect") != "non_current; A44R2 remains current":
        raise A54RunnerError("A54 current-pointer boundary changed")
    design = payload.get("synthetic_design")
    if design != {
        "latent_distribution": "exponential",
        "rate": 0.003,
        "deterministic_quantile_rule": "midpoint_(i+0.5)/1000",
        "latent_cohort_count": 1000,
        "administrative_censor_time": 1000,
        "dense_schedule": {"start": 0, "stop": 1000, "step": 1},
        "common_schedule": {"start": 0, "stop": 1000, "step": 100},
        "primary_contrast": "common_mean_true_model_interval_nll_minus_dense_mean_true_model_interval_nll",
        "coarsening_identity": "coarsened_dense_rows_must_equal_direct_common_rows",
    }:
        raise A54RunnerError("A54 synthetic design changed")
    scope = payload.get("scientific_scope")
    if scope != {
        "project_data_read": False,
        "tongji_access": False,
        "model_training": False,
        "source_gate_increment": 0,
        "current_comparable_increment": 0,
        "model_ready_increment": 0,
        "interval_holdout_increment": 0,
        "scientific_evidence_increment": 0,
    }:
        raise A54RunnerError("A54 scientific scope changed")
    binding = payload.get("implementation_binding")
    expected_binding_keys = {"module", "runner", "kernel_test", "runner_test"}
    if not isinstance(binding, dict) or set(binding) != expected_binding_keys:
        raise A54RunnerError("A54 implementation binding is missing")
    for key in sorted(expected_binding_keys):
        item = binding.get(key)
        if not isinstance(item, dict) or set(item) != {"path", "sha256"}:
            raise A54RunnerError(f"A54 {key} binding changed")
        bound_path = PROJECT_ROOT / str(item["path"])
        if not bound_path.is_file() or _sha256(bound_path) != item["sha256"]:
            raise A54RunnerError(f"A54 {key} bytes changed")
    return payload


def run(
    *,
    protocol_path: Path = DEFAULT_PROTOCOL,
    output_dir: Path = DEFAULT_OUTPUT,
) -> dict[str, Any]:
    if output_dir.exists():
        raise A54RunnerError(f"refusing to reuse output directory: {output_dir}")
    _load_protocol(protocol_path)
    output_dir.mkdir(parents=True, exist_ok=False)

    started = {
        "schema_version": "lifetwin.a54.run_started.v0.1",
        "run_id": RUN_ID,
        "protocol_id": PROTOCOL_ID,
        "protocol_path": protocol_path.relative_to(PROJECT_ROOT).as_posix(),
        "protocol_sha256": _sha256(protocol_path),
        "project_data_read": False,
        "tongji_accessed": False,
        "synthetic_only": True,
    }
    started_path = output_dir / "RUN_STARTED.json"
    _write_json(started_path, started)

    latent = deterministic_exponential_quantiles(rate=0.003, count=1000)
    dense = InspectionSchedule(
        "A54_dense_step_1", tuple(float(value) for value in range(1001))
    )
    common = InspectionSchedule(
        "A54_common_step_100",
        tuple(float(value) for value in range(0, 1001, 100)),
    )
    aggregate = summarize_common_schedule_sensitivity(
        latent,
        dense_schedule=dense,
        common_schedule=common,
        rate=0.003,
        censor_time=1000.0,
    )
    aggregate.update(
        {
            "protocol_id": PROTOCOL_ID,
            "run_id": RUN_ID,
            "terminal_status": "completed_synthetic_mechanism_diagnostic",
            "project_data_read": False,
            "tongji_accessed": False,
            "source_gate_increment": 0,
            "current_comparable_increment": 0,
            "model_ready_increment": 0,
            "interval_holdout_increment": 0,
            "scientific_evidence_increment": 0,
        }
    )
    aggregate_path = output_dir / "aggregate_schedule_sensitivity.json"
    _write_json(aggregate_path, aggregate)

    report_path = output_dir / "schedule_sensitivity_report.md"
    report_path.write_text(
        "\n".join(
            [
                "# A54 synthetic inspection-schedule sensitivity",
                "",
                "Data-independent mechanism diagnostic; no project data or Tongji were read.",
                "",
                f"- latent cohort: {aggregate['latent_cohort_count']}",
                f"- dense events/censors: {aggregate['dense_event_count']}/{aggregate['dense_right_censor_count']}",
                f"- common events/censors: {aggregate['common_event_count']}/{aggregate['common_right_censor_count']}",
                f"- dense true-model interval NLL: {aggregate['dense_mean_true_model_interval_nll']:.12f}",
                f"- common true-model interval NLL: {aggregate['common_mean_true_model_interval_nll']:.12f}",
                f"- common minus dense NLL: {aggregate['raw_common_minus_dense_nll']:.12f}",
                f"- coarsened dense minus direct common NLL: {aggregate['coarsened_dense_nll_minus_direct_common_nll']:.12f}",
                "",
                "The lower raw NLL on the sparse schedule is mechanical probability-mass accumulation, not superior degradation prediction. Coarsening the dense labels to the same frozen common schedule reproduces the direct common-schedule labels exactly.",
                "",
                "Scientific increments remain zero; A44R2 remains current.",
            ]
        )
        + "\n",
        encoding="utf-8",
    )

    manifest_payloads = {
        path.name: {"bytes": path.stat().st_size, "sha256": _sha256(path)}
        for path in (started_path, aggregate_path, report_path)
    }
    manifest = {
        "schema_version": "lifetwin.a54.payload_manifest.v0.1",
        "run_id": RUN_ID,
        "protocol_id": PROTOCOL_ID,
        "protocol_sha256": _sha256(protocol_path),
        "payloads": manifest_payloads,
        "scientific_evidence_increment": 0,
    }
    manifest_path = output_dir / "PAYLOAD_MANIFEST.json"
    _write_json(manifest_path, manifest)
    complete = {
        "schema_version": "lifetwin.a54.complete.v0.1",
        "run_id": RUN_ID,
        "protocol_id": PROTOCOL_ID,
        "terminal_status": "completed_synthetic_mechanism_diagnostic",
        "payload_manifest_sha256": _sha256(manifest_path),
        "project_data_read": False,
        "tongji_accessed": False,
        "scientific_evidence_increment": 0,
    }
    _write_json(output_dir / "COMPLETE.json", complete)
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
