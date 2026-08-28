"""Run A59R3 with complete-prefix exclusions made explicit."""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
from pathlib import Path
from typing import Any

from lifetwin.experiments import a59r2_trajectory_source_within_efficacy as a59
from lifetwin.experiments.run_reservation import finalize_run, reserve_run, verify_finalized_run


ROOT = Path(__file__).resolve().parents[1]
PROTOCOL_REL = Path("research/early_cycle_shift/q1_protocol_v2/PROTOCOL_V2_1_AMENDMENT_A59R3_TRAJECTORY_SOURCE_WITHIN_EFFICACY_20260827.json")
LOCK_REL = Path("research/early_cycle_shift/q1_protocol_v2/A59R3_TRAJECTORY_SOURCE_WITHIN_EFFICACY_IMPLEMENTATION_LOCK_20260827.json")
RUN_ID = "A59R3_TRAJECTORY_SOURCE_WITHIN_EFFICACY_A1_20260827"
RUN_BASENAME = "a59r3_trajectory_source_within_efficacy_a1"


def _sha(path: Path) -> str:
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
        raise ValueError("non-finite A59R3 payload value")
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


def _bundle_hash(bindings: dict[str, Any], exact: dict[str, Any]) -> str:
    data = (json.dumps({"bindings": bindings, "exact_inputs": exact}, ensure_ascii=False, indent=2, sort_keys=True) + "\n").encode("utf-8")
    return hashlib.sha256(data).hexdigest()


def _validate(root: Path, protocol: dict[str, Any], lock: dict[str, Any]) -> dict[str, Any]:
    if protocol.get("protocol_id") != "LIFETWIN_Q1_V2_1_A59R3_TRAJECTORY_SOURCE_WITHIN_EFFICACY_20260827":
        raise RuntimeError("A59R3 protocol id drift")
    if protocol.get("scientific_scope", {}).get("execution_authorized") is not True:
        raise RuntimeError("A59R3 is not development-authorized")
    if lock.get("protocol_id") != protocol["protocol_id"] or lock.get("protocol_sha256") != _sha(root / PROTOCOL_REL):
        raise RuntimeError("A59R3 protocol binding drift")
    bindings = lock.get("bindings")
    exact = lock.get("exact_input_bindings")
    if not isinstance(bindings, dict) or not isinstance(exact, dict) or _bundle_hash(bindings, exact) != lock.get("implementation_bundle_sha256"):
        raise RuntimeError("A59R3 implementation bundle drift")
    for role, item in bindings.items():
        path = root / item["path"]
        if not path.is_file() or _sha(path) != item["sha256"]:
            raise RuntimeError(f"A59R3 binding drift: {role}")
    for source, item in exact.items():
        protocol_item = protocol["exact_input_bindings"][source]
        for path_key, hash_key in (("prefix_path", "prefix_sha256"), ("endpoint_path", "endpoint_sha256")):
            if item[path_key] != str(protocol_item[path_key]).replace("\\", "/") or item[hash_key] != protocol_item[hash_key]:
                raise RuntimeError(f"A59R3 input contract drift: {source}/{path_key}")
            path = root / item[path_key]
            if not path.is_file() or _sha(path) != item[hash_key]:
                raise RuntimeError(f"A59R3 input hash drift: {source}/{path_key}")
    return exact


def _report(results: list[dict[str, Any]]) -> str:
    lines = [
        "# A59R3 trajectory diagnostic (complete prefixes only)",
        "",
        "A59R3 is a post-result development-only source-within-family diagnostic. Incomplete prefixes are explicit outcome-free exclusions; no source, comparable, model-ready, holdout, pooled, LODO, or external-validation claim is permitted.",
        "",
        "| Source | Prefix total | Complete prefix | Incomplete excluded | Fit rows | Events | Censored | Trajectory NLL | Early10 NLL | Intercept NLL | Trajectory−Intercept |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for result in results:
        qc = result["qc"]
        lines.append(f"| {result['source_family_id']} | {qc['prefix_count_total']} | {qc['prefix_count_complete']} | {qc['prefix_incomplete_exclusion_count']} | {result['n_at_risk']} | {result['n_interval_events']} | {result['n_right_censored']} | {result['trajectory']['oof_nll']:.12g} | {result['early10']['oof_nll']:.12g} | {result['intercept']['oof_nll']:.12g} | {result['trajectory_minus_intercept_delta_nll']:.12g} |")
    lines.extend(["", "Negative delta NLL favours trajectory only within a source and endpoint release. Absolute NLL values cannot be ranked across sources because observation schedules and measurement constructions differ.", "", "Scientific increments remain source=0, comparable=0, model-ready=0, holdout=0; current pointer remains A44R2."])
    return "\n".join(lines) + "\n"


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--workspace-root", type=Path, default=ROOT)
    parser.add_argument("--output-root", type=Path, default=ROOT / "research/early_cycle_shift/q1_v2_outputs")
    parser.add_argument("--stdout-path", type=Path, default=ROOT / "research/early_cycle_shift/q1_v2_outputs/a59r3_stdout.log")
    parser.add_argument("--stderr-path", type=Path, default=ROOT / "research/early_cycle_shift/q1_v2_outputs/a59r3_stderr.log")
    args = parser.parse_args()
    root = args.workspace_root.resolve()
    protocol = json.loads((root / PROTOCOL_REL).read_text(encoding="utf-8"))
    lock = json.loads((root / LOCK_REL).read_text(encoding="utf-8"))
    exact = _validate(root, protocol, lock)
    reservation = reserve_run(args.output_root.resolve(), basename=RUN_BASENAME, run_id=RUN_ID, implementation_sha256=lock["implementation_bundle_sha256"], protocol_sha256=lock["protocol_sha256"], stdout_path=args.stdout_path, stderr_path=args.stderr_path, cwd=root)
    try:
        results = []
        all_oof: list[dict[str, Any]] = []
        all_features: list[dict[str, Any]] = []
        for source, item in exact.items():
            rows, qc = a59.load_rows(root / item["prefix_path"], root / item["endpoint_path"], source)
            result = a59.run_source(rows, qc)
            results.append(result)
            all_oof.extend(result["oof_rows"])
            all_features.extend(a59.feature_records(rows))
        aggregate = {
            "schema_version": 1,
            "protocol_id": protocol["protocol_id"],
            "run_id": RUN_ID,
            "computation_status": "completed_post_result_source_within_trajectory_diagnostic",
            "source_results": results,
            "total_prefix_records": sum(item["qc"]["prefix_count_total"] for item in results),
            "total_incomplete_prefix_exclusions": sum(item["qc"]["prefix_incomplete_exclusion_count"] for item in results),
            "total_at_risk_rows": sum(item["n_at_risk"] for item in results),
            "total_oof_rows": len(all_oof),
            "scientific_evidence_increment": 0,
            "source_gate_increment": 0,
            "analysis_eligible_comparable_increment": 0,
            "model_ready_increment": 0,
            "interval_holdout_increment": 0,
            "current_pointer_unchanged": "A44R2",
            "training_performed": False,
            "tongji_accessed": False,
        }
        _write_json(reservation.inprogress_directory / "aggregate_trajectory_efficacy.json", aggregate)
        _write_jsonl(reservation.inprogress_directory / "source_specific_oof_rows.jsonl", all_oof)
        _write_jsonl(reservation.inprogress_directory / "feature_records.jsonl", all_features)
        (reservation.inprogress_directory / "trajectory_efficacy_report.md").write_text(_report(results), encoding="utf-8", newline="\n")
        terminal = finalize_run(reservation, status="COMPLETE", details={"computation_status": "completed_post_result_source_within_trajectory_diagnostic", "scientific_evidence_increment": 0, "current_state_unchanged": True, "source_gate_increment": 0, "analysis_eligible_comparable_increment": 0, "model_ready_increment": 0, "interval_holdout_increment": 0, "training_performed": False, "tongji_accessed": False})
        verify_finalized_run(terminal.parent)
        print(terminal)
        return 0
    except Exception as error:
        if not reservation.final_directory.exists():
            _write_json(reservation.inprogress_directory / "failure_report.json", {"schema_version": 1, "run_id": RUN_ID, "computation_status": "failed_closed", "exception_type": type(error).__name__, "exception_message": str(error), "scientific_evidence_increment": 0, "current_state_unchanged": True})
            finalize_run(reservation, status="FAILED", details={"computation_status": "failed_closed", "scientific_evidence_increment": 0, "current_state_unchanged": True})
        raise


if __name__ == "__main__":
    raise SystemExit(main())
