"""Run the A59R1 post-result, source-within-family efficacy diagnostic."""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
from pathlib import Path
from typing import Any

from lifetwin.experiments import a59_trajectory_source_within_efficacy as a59
from lifetwin.experiments.run_reservation import (
    finalize_run,
    reserve_run,
    verify_finalized_run,
)


ROOT = Path(__file__).resolve().parents[1]
PROTOCOL_REL = Path(
    "research/early_cycle_shift/q1_protocol_v2/"
    "PROTOCOL_V2_1_AMENDMENT_A59R1_TRAJECTORY_SOURCE_WITHIN_EFFICACY_20260827.json"
)
LOCK_REL = Path(
    "research/early_cycle_shift/q1_protocol_v2/"
    "A59R1_TRAJECTORY_SOURCE_WITHIN_EFFICACY_IMPLEMENTATION_LOCK_20260827.json"
)
RUN_ID = "A59R1_TRAJECTORY_SOURCE_WITHIN_EFFICACY_A1_20260827"
RUN_BASENAME = "a59r1_trajectory_source_within_efficacy_a1"


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _jsonable(value: Any) -> Any:
    if isinstance(value, dict):
        return {str(key): _jsonable(item) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [_jsonable(item) for item in value]
    if hasattr(value, "item"):
        return _jsonable(value.item())
    if isinstance(value, float) and not math.isfinite(value):
        raise ValueError("non-finite value cannot be written to A59R1 payload")
    return value


def _write_json(path: Path, payload: Any) -> None:
    data = (json.dumps(_jsonable(payload), ensure_ascii=False, indent=2, sort_keys=True) + "\n").encode("utf-8")
    with path.open("xb") as stream:
        stream.write(data)
        stream.flush()
        os.fsync(stream.fileno())


def _write_jsonl(path: Path, rows: list[dict[str, Any]]) -> None:
    with path.open("xb") as stream:
        for row in rows:
            stream.write((json.dumps(_jsonable(row), ensure_ascii=False, sort_keys=True) + "\n").encode("utf-8"))
        stream.flush()
        os.fsync(stream.fileno())


def _canonical_bundle_hash(bindings: dict[str, Any], exact_inputs: dict[str, Any]) -> str:
    payload = (json.dumps({"bindings": bindings, "exact_inputs": exact_inputs}, ensure_ascii=False, indent=2, sort_keys=True) + "\n").encode("utf-8")
    return hashlib.sha256(payload).hexdigest()


def _validate_bindings(root: Path, protocol: dict[str, Any], lock: dict[str, Any]) -> dict[str, Any]:
    if protocol.get("protocol_id") != a59.PROTOCOL_ID:
        raise RuntimeError("A59R1 protocol id drift")
    if protocol.get("scientific_scope", {}).get("execution_authorized") is not True:
        raise RuntimeError("A59R1 execution is not development-authorized")
    if lock.get("protocol_id") != protocol["protocol_id"]:
        raise RuntimeError("A59R1 lock protocol id drift")
    protocol_path = root / PROTOCOL_REL
    if lock.get("protocol_sha256") != _sha256(protocol_path):
        raise RuntimeError("A59R1 protocol hash drift")
    bindings = lock.get("bindings")
    if not isinstance(bindings, dict) or _canonical_bundle_hash(bindings, lock.get("exact_input_bindings", {})) != lock.get("implementation_bundle_sha256"):
        raise RuntimeError("A59R1 implementation bundle hash drift")
    for role, item in bindings.items():
        path = root / str(item["path"])
        if not path.is_file() or _sha256(path) != item.get("sha256"):
            raise RuntimeError(f"A59R1 {role} binding drift: {path}")
    exact = lock.get("exact_input_bindings")
    if not isinstance(exact, dict) or set(exact) != set(protocol.get("exact_input_bindings", {})):
        raise RuntimeError("A59R1 exact input source set drift")
    for source, item in exact.items():
        protocol_item = protocol["exact_input_bindings"][source]
        for path_key, hash_key in (("prefix_path", "prefix_sha256"), ("endpoint_path", "endpoint_sha256")):
            if item.get(path_key) != str(protocol_item[path_key]).replace("\\", "/"):
                raise RuntimeError(f"A59R1 {source} path drift: {path_key}")
            path = root / str(item[path_key])
            if not path.is_file() or _sha256(path) != item.get(hash_key) or item.get(hash_key) != protocol_item[hash_key]:
                raise RuntimeError(f"A59R1 input drift: {source}/{path_key}")
    return exact


def _source_report(results: list[dict[str, Any]]) -> str:
    lines = [
        "# A59R1 trajectory-vs-early10 source-within diagnostic",
        "",
        "This is a post-result development-only diagnostic. It is not pooled, LODO, holdout, external validation, or current model-ready evidence.",
        "",
        "| Source | At risk | Interval events | Right censored | Trajectory NLL | Early10 NLL | Intercept NLL | Trajectory−Early10 | Trajectory−Intercept |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for result in results:
        lines.append(
            f"| {result['source_family_id']} | {result['n_at_risk']} | {result['n_interval_events']} | {result['n_right_censored']} | {result['trajectory']['oof_nll']:.12g} | {result['early10']['oof_nll']:.12g} | {result['intercept']['oof_nll']:.12g} | {result['trajectory_minus_early10_delta_nll']:.12g} | {result['trajectory_minus_intercept_delta_nll']:.12g} |"
        )
    lines.extend(
        [
            "",
            "Interpretation: negative paired delta NLL favours the first model within the same source and endpoint release. Absolute NLL values must not be ranked across sources because inspection schedules and measurement constructions differ.",
            "",
            "Scientific increments: source=0, comparable=0, model-ready=0, holdout=0. Current scientific pointer remains A44R2.",
        ]
    )
    return "\n".join(lines) + "\n"


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--workspace-root", type=Path, default=ROOT)
    parser.add_argument("--output-root", type=Path, default=ROOT / "research/early_cycle_shift/q1_v2_outputs")
    parser.add_argument("--stdout-path", type=Path, default=ROOT / "research/early_cycle_shift/q1_v2_outputs/a59r1_stdout.log")
    parser.add_argument("--stderr-path", type=Path, default=ROOT / "research/early_cycle_shift/q1_v2_outputs/a59r1_stderr.log")
    args = parser.parse_args()
    root = args.workspace_root.resolve()
    protocol_path = root / PROTOCOL_REL
    lock_path = root / LOCK_REL
    protocol = json.loads(protocol_path.read_text(encoding="utf-8"))
    lock = json.loads(lock_path.read_text(encoding="utf-8"))
    exact_inputs = _validate_bindings(root, protocol, lock)
    reservation = reserve_run(
        args.output_root.resolve(),
        basename=RUN_BASENAME,
        run_id=RUN_ID,
        implementation_sha256=lock["implementation_bundle_sha256"],
        protocol_sha256=lock["protocol_sha256"],
        stdout_path=args.stdout_path,
        stderr_path=args.stderr_path,
        cwd=root,
    )
    try:
        source_results: list[dict[str, Any]] = []
        all_oof: list[dict[str, Any]] = []
        all_features: list[dict[str, Any]] = []
        for source, item in exact_inputs.items():
            prefix_path = root / item["prefix_path"]
            endpoint_path = root / item["endpoint_path"]
            rows, qc = a59.load_rows(prefix_path, endpoint_path, source)
            result = a59.run_source(rows, qc)
            source_results.append(result)
            all_oof.extend(result["oof_rows"])
            all_features.extend(a59.feature_records(rows))
        aggregate = {
            "schema_version": 1,
            "protocol_id": protocol["protocol_id"],
            "run_id": RUN_ID,
            "computation_status": "completed_post_result_source_within_trajectory_diagnostic",
            "source_results": source_results,
            "source_count": len(source_results),
            "total_at_risk_rows": sum(item["n_at_risk"] for item in source_results),
            "total_oof_rows": len(all_oof),
            "scientific_evidence_increment": 0,
            "source_gate_increment": 0,
            "analysis_eligible_comparable_increment": 0,
            "model_ready_increment": 0,
            "interval_holdout_increment": 0,
            "current_state_unchanged": True,
            "current_scientific_pointer": "A44R2",
            "training_performed": False,
            "tongji_accessed": False,
        }
        _write_json(reservation.inprogress_directory / "aggregate_trajectory_efficacy.json", aggregate)
        _write_jsonl(reservation.inprogress_directory / "source_specific_oof_rows.jsonl", all_oof)
        _write_jsonl(reservation.inprogress_directory / "feature_records.jsonl", all_features)
        report_path = reservation.inprogress_directory / "trajectory_efficacy_report.md"
        report_path.write_text(_source_report(source_results), encoding="utf-8", newline="\n")
        terminal = finalize_run(
            reservation,
            status="COMPLETE",
            details={
                "computation_status": "completed_post_result_source_within_trajectory_diagnostic",
                "scientific_evidence_increment": 0,
                "current_state_unchanged": True,
                "source_gate_increment": 0,
                "analysis_eligible_comparable_increment": 0,
                "model_ready_increment": 0,
                "interval_holdout_increment": 0,
                "training_performed": False,
                "tongji_accessed": False,
            },
        )
        verify_finalized_run(terminal.parent)
        print(terminal)
        return 0
    except Exception as error:
        if not reservation.final_directory.exists():
            _write_json(
                reservation.inprogress_directory / "failure_report.json",
                {
                    "schema_version": 1,
                    "run_id": RUN_ID,
                    "computation_status": "failed_closed",
                    "exception_type": type(error).__name__,
                    "exception_message": str(error),
                    "scientific_evidence_increment": 0,
                    "current_state_unchanged": True,
                },
            )
            finalize_run(
                reservation,
                status="FAILED",
                details={
                    "computation_status": "failed_closed",
                    "scientific_evidence_increment": 0,
                    "current_state_unchanged": True,
                },
            )
        raise


if __name__ == "__main__":
    raise SystemExit(main())
