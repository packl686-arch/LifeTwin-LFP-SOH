"""A47R9 corrected AFT likelihood adapter after the A47R8 interface failure."""

from __future__ import annotations

import json
import math
import platform
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import numpy as np
from scipy.optimize import minimize

from lifetwin.experiments import a47r7_source_within_censor_aware_runner as base
from lifetwin.experiments.a47_interval_aft_baseline_comparison import _log_probabilities
from lifetwin.experiments.a47r8_source_within_censor_aware_runner import _load_rows_short_prefix_exclusion
from lifetwin.experiments.a45r4_grid_imputation import fit_outer_train_median_imputer


PROJECT_ROOT = base.PROJECT_ROOT
PROTOCOL_PATH = PROJECT_ROOT / "research/early_cycle_shift/q1_protocol_v2/PROTOCOL_V2_1_AMENDMENT_A47R9_SOURCE_WITHIN_CENSOR_AWARE_DIAGNOSTIC_20260826.json"
PROTOCOL_ID = "LIFETWIN_Q1_V2_1_A47R9_20260826"
RUN_ID = "A47R9_SOURCE_WITHIN_CENSOR_AWARE_DIAGNOSTIC_A1_20260826"
PENALTIES = base.PENALTIES
MODEL_KINDS = base.MODEL_KINDS
MODEL_COLUMNS = base.MODEL_COLUMNS
PENALTY_TOLERANCE = base.PENALTY_TOLERANCE
GRADIENT_NORM_MAX = base.GRADIENT_NORM_MAX
SCALE_LOG_BOUNDS = base.SCALE_LOG_BOUNDS


class A47R9ContractError(ValueError):
    pass


def _fit(kind: str, rows: list[base.Row], indices: list[int], penalty: float, columns: int) -> tuple[np.ndarray, np.ndarray, np.ndarray, dict[str, Any], bool]:
    if not indices or columns < 0 or columns > len(rows[indices[0]].x):
        raise A47R9ContractError("invalid training indices or model dimension")
    matrix = np.asarray([rows[index].x[:columns] for index in indices], dtype=float)
    mean = matrix.mean(axis=0) if columns else np.empty(0)
    scale = matrix.std(axis=0) if columns else np.empty(0)
    scale[scale < 1e-12] = 1.0
    endpoint = np.asarray([rows[index].right if rows[index].event else rows[index].censor for index in indices], dtype=float)
    if not np.all(np.isfinite(endpoint)) or np.any(endpoint <= 0):
        raise A47R9ContractError("invalid training endpoint")
    q25, q50, q75 = np.quantile(endpoint, [0.25, 0.5, 0.75])
    fits: list[tuple[np.ndarray, dict[str, Any]]] = []
    for label, location in (("lower_quartile", q25), ("median", q50), ("upper_quartile", q75)):
        x0 = np.zeros(columns + 2, dtype=float)
        x0[0] = math.log(float(location))

        def objective(params: np.ndarray) -> float:
            values = _log_probabilities(kind, params, rows, indices, mean, scale)
            if not np.all(np.isfinite(values)):
                return 1e12
            return float(-np.sum(values) / len(indices) + 0.5 * penalty * np.sum(params[1:-1] ** 2))

        fit = minimize(objective, x0, method="L-BFGS-B", bounds=[(None, None)] * (columns + 1) + [SCALE_LOG_BOUNDS])
        gradient = getattr(fit, "jac", None)
        gradient_norm = float(np.linalg.norm(gradient)) if gradient is not None and np.all(np.isfinite(gradient)) else None
        diagnostic = {"start_label": label, "start_intercept": float(x0[0]), "start_log_scale": 0.0, "success": bool(fit.success), "objective": float(fit.fun) if np.isfinite(fit.fun) else None, "iterations": int(getattr(fit, "nit", -1)), "gradient_norm": gradient_norm, "scale_boundary_hit": bool(abs(float(fit.x[-1])) >= SCALE_LOG_BOUNDS[1] - 1e-9), "failure_reason": None if fit.success else str(fit.message)}
        fits.append((fit.x, diagnostic))
    valid = [item for item in fits if item[1]["success"] and item[1]["objective"] is not None and math.isfinite(float(item[1]["objective"])) and item[1]["gradient_norm"] is not None and float(item[1]["gradient_norm"]) <= GRADIENT_NORM_MAX and not item[1]["scale_boundary_hit"]]
    if not valid:
        return fits[0][0], mean, scale, {"initializations": [item[1] for item in fits], "selected_start_label": None, "fit_ok": False, "failure_reason": "no_start_met_acceptance"}, False
    best = min(float(item[1]["objective"]) for item in valid)
    selected = min((item for item in valid if abs(float(item[1]["objective"]) - best) <= PENALTY_TOLERANCE), key=lambda item: item[1]["start_label"])
    return selected[0], mean, scale, {"initializations": [item[1] for item in fits], "selected_start_label": selected[1]["start_label"], "fit_ok": True, "failure_reason": None}, True


def _fit_and_score(kind: str, rows: list[base.Row], train: list[int], test: list[int], inner_folds: list[tuple[list[int], list[int]]], *, columns: int) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    candidates: dict[float, float] = {}
    for penalty in PENALTIES:
        values: list[float] = []
        for inner_train, valid in inner_folds:
            records = [{"source_family_id": rows[index].source, "anonymous_cell_key": rows[index].cell, **{column: (rows[index].x[offset] if math.isfinite(rows[index].x[offset]) else None) for offset, column in enumerate(base.FEATURE_COLUMNS)}} for index in inner_train]
            imputer = fit_outer_train_median_imputer(records, base.FEATURE_COLUMNS)
            transformed_train = base._transform(rows, inner_train, imputer)
            transformed_valid = base._transform(rows, valid, imputer)
            combined = transformed_train + transformed_valid
            params, mean, scale, diagnostic, ok = _fit(kind, combined, list(range(len(transformed_train))), penalty, columns)
            if not ok:
                values = []
                break
            logp = _log_probabilities(kind, params, combined, list(range(len(transformed_train), len(combined))), mean, scale)
            if not np.all(np.isfinite(logp)):
                values = []
                break
            values.extend(float(value) for value in logp)
        candidates[penalty] = float(-sum(values) / len(values)) if values else float("inf")
    selected_penalty = base._select_penalty(candidates)
    records = [{"source_family_id": rows[index].source, "anonymous_cell_key": rows[index].cell, **{column: (rows[index].x[offset] if math.isfinite(rows[index].x[offset]) else None) for offset, column in enumerate(base.FEATURE_COLUMNS)}} for index in train]
    imputer = fit_outer_train_median_imputer(records, base.FEATURE_COLUMNS)
    transformed_train = base._transform(rows, train, imputer)
    transformed_test = base._transform(rows, test, imputer)
    combined = transformed_train + transformed_test
    params, mean, scale, diagnostic, ok = _fit(kind, combined, list(range(len(transformed_train))), selected_penalty, columns)
    summary = {"selected_penalty": selected_penalty, "inner_nll_by_penalty": {str(key): value for key, value in candidates.items()}, "model_columns": columns, "fit_diagnostics": diagnostic, "fit_ok": ok, "failure_reason": None if ok else diagnostic["failure_reason"], "imputer_parameter_sha256": str(imputer["parameter_sha256"]), "matrix_digest": base._row_digest(combined, list(range(len(transformed_train))))}
    if not ok:
        return summary, []
    logp = _log_probabilities(kind, params, combined, list(range(len(transformed_train), len(combined))), mean, scale)
    if not np.all(np.isfinite(logp)):
        summary.update({"fit_ok": False, "failure_reason": "nonfinite_outer_oof_log_probability"})
        return summary, []
    oof = [{"source_family_id": row.source, "anonymous_cell_key": row.cell, "model_log_probability": float(value), "imputer_parameter_sha256": str(imputer["parameter_sha256"])} for row, value in zip(transformed_test, logp)]
    summary["outer_oof_row_count"] = len(oof)
    return summary, oof


def _run_source_model(source: str, kind: str, rows: list[base.Row]) -> dict[str, Any]:
    oof: list[dict[str, Any]] = []
    folds: list[dict[str, Any]] = []
    for outer, (train, test, inner) in enumerate(base._folds(rows)):
        model_summary, model_oof = _fit_and_score(kind, rows, train, test, inner, columns=len(MODEL_COLUMNS))
        baseline_summary, baseline_oof = _fit_and_score(kind, rows, train, test, inner, columns=0)
        if not model_summary["fit_ok"] or not baseline_summary["fit_ok"]:
            folds.append({"outer_fold": outer, "model": model_summary, "baseline": baseline_summary, "failure_reason": "paired_model_or_baseline_failure"})
            continue
        for model_row, baseline_row in zip(model_oof, baseline_oof):
            if model_row["anonymous_cell_key"] != baseline_row["anonymous_cell_key"]:
                raise A47R9ContractError("model/baseline OOF key mismatch")
            oof.append({**model_row, "outer_fold": outer, "baseline_log_probability": baseline_row["model_log_probability"], "model": kind})
        folds.append({"outer_fold": outer, "model": model_summary, "baseline": baseline_summary, "failure_reason": None})
    if not oof or any(item["failure_reason"] for item in folds):
        return {"status": "NA", "failure_reason": "one_or_more_outer_folds_failed", "oof_rows": oof, "folds": folds}
    model_nll = -sum(row["model_log_probability"] for row in oof) / len(oof)
    baseline_nll = -sum(row["baseline_log_probability"] for row in oof) / len(oof)
    return {"status": "complete", "oof_rows": oof, "folds": folds, "oof_row_count": len(oof), "model_nll": model_nll, "baseline_nll": baseline_nll, "delta_nll_model_minus_baseline": model_nll - baseline_nll, "interpretation": "source-within-family paired OOF diagnostic only"}


def _validate_runtime_bindings(protocol: dict[str, Any]) -> None:
    if protocol.get("execution", {}).get("execution_authorized") is not True:
        raise A47R9ContractError("A47R9 execution is not authorized")
    bindings = protocol.get("implementation_bindings", {})
    receipt_path = PROJECT_ROOT / str(bindings.get("receipt_path", ""))
    if not receipt_path.is_file():
        raise A47R9ContractError("A47R9 receipt missing")
    receipt = json.loads(receipt_path.read_text(encoding="utf-8"))
    if receipt.get("protocol_id") != protocol.get("protocol_id") or receipt.get("protocol_sha256") != base._sha256(PROTOCOL_PATH):
        raise A47R9ContractError("A47R9 receipt protocol mismatch")
    for key, relative in (("runner_sha256", bindings.get("runner_path")), ("test_sha256", bindings.get("test_path")), ("environment_sha256", bindings.get("environment_path"))):
        path = PROJECT_ROOT / str(relative)
        if not path.is_file() or base._sha256(path) != str(bindings.get(key)):
            raise A47R9ContractError(f"A47R9 binding drift: {path}")
    for relative, expected in dict(bindings.get("dependency_sha256", {})).items():
        path = PROJECT_ROOT / relative
        if not path.is_file() or base._sha256(path) != str(expected):
            raise A47R9ContractError(f"A47R9 dependency drift: {path}")
    for source, item in dict(protocol.get("exact_input_bindings", {})).items():
        for path_key, hash_key in (("prefix_path", "prefix_sha256"), ("endpoint_path", "endpoint_sha256")):
            path = PROJECT_ROOT / str(item[path_key])
            if not path.is_file() or base._sha256(path) != str(item[hash_key]):
                raise A47R9ContractError(f"A47R9 input drift: {source}/{path_key}")


def run(output_dir: Path | None = None) -> dict[str, Any]:
    protocol = json.loads(PROTOCOL_PATH.read_text(encoding="utf-8"))
    _validate_runtime_bindings(protocol)
    output_dir = output_dir or PROJECT_ROOT / "research/early_cycle_shift/q1_v2_outputs/a47r9_source_within_censor_aware_diagnostic_a1"
    if output_dir.exists() and any(output_dir.iterdir()):
        raise A47R9ContractError(f"refusing to overwrite output: {output_dir}")
    output_dir.mkdir(parents=True, exist_ok=True)
    (output_dir / "RUN_STARTED.json").write_text(json.dumps({"run_id": RUN_ID, "protocol_id": PROTOCOL_ID, "started_at": datetime.now(timezone.utc).isoformat(), "execution_authorized": True, "current_state_unchanged": True}, indent=2), encoding="utf-8")
    result: dict[str, Any] = {"schema_version": "lifetwin.a47r9.source_within_censor_aware.v0.1", "protocol_id": PROTOCOL_ID, "run_id": RUN_ID, "current_state_unchanged": True, "scientific_evidence_increment": 0, "source_gate_increment": 0, "comparable_family_increment": 0, "model_ready_increment": 0, "holdout_accessed": False, "tongji_accessed": False, "environment": {"python": platform.python_version(), "platform": platform.platform()}, "sources": {}}
    try:
        for source in protocol["source_scope"]:
            item = protocol["exact_input_bindings"][source]
            rows, exclusions = _load_rows_short_prefix_exclusion(PROJECT_ROOT / item["prefix_path"], PROJECT_ROOT / item["endpoint_path"], source)
            result["sources"][source] = {"source_family_id": source, "n_at_risk": len(rows), "n_interval_events": sum(row.event for row in rows), "n_right_censored": sum(not row.event for row in rows), "exclusions": exclusions, "models": {kind: _run_source_model(source, kind, rows) for kind in MODEL_KINDS}}
        aggregate = output_dir / "aggregate_source_within_censor_aware.json"
        aggregate.write_text(json.dumps(result, indent=2, allow_nan=False), encoding="utf-8")
        report = output_dir / "diagnostic_report.md"
        lines = ["# A47R9 source-within delayed-entry interval-AFT diagnostic", "", "A47R9 uses the corrected interval-AFT likelihood adapter. Short non-risk prefixes are predeclared exclusions; results remain development-only and source-specific.", "", "| source | retained at risk | events | right censored | short prefix exclusions | lognormal ΔNLL | Weibull ΔNLL |", "|---|---:|---:|---:|---:|---:|---:|"]
        for source, item in result["sources"].items():
            deltas = [item["models"][kind].get("delta_nll_model_minus_baseline") for kind in MODEL_KINDS]
            lines.append(f"| {source} | {item['n_at_risk']} | {item['n_interval_events']} | {item['n_right_censored']} | {item['exclusions']['prefix_short_nonrisk_candidate']} | {deltas[0] if deltas[0] is not None else 'NA'} | {deltas[1] if deltas[1] is not None else 'NA'} |")
        lines.append("\nA44R2 blocks cross-source measurement/inspection interchangeability; ΔNLL values are not ranked across families.")
        report.write_text("\n".join(lines) + "\n", encoding="utf-8")
        manifest = output_dir / "PAYLOAD_MANIFEST.json"
        manifest.write_text(json.dumps({"schema_version": "lifetwin.a47r9.payload_manifest.v0.1", "run_id": RUN_ID, "payloads": {"aggregate_source_within_censor_aware.json": base._sha256(aggregate), "diagnostic_report.md": base._sha256(report), "protocol.json": base._sha256(PROTOCOL_PATH)}, "scientific_evidence_increment": 0, "current_state_unchanged": True}, indent=2), encoding="utf-8")
        complete = output_dir / "COMPLETE.json"
        complete.write_text(json.dumps({"schema_version": "lifetwin.a47r9.complete.v0.1", "run_id": RUN_ID, "terminal_status": "completed_source_within_censor_aware_diagnostic", "aggregate_sha256": base._sha256(aggregate), "payload_manifest_sha256": base._sha256(manifest), "scientific_evidence_increment": 0, "model_ready_increment": 0, "holdout_accessed": False, "tongji_accessed": False}, indent=2), encoding="utf-8")
        return result
    except Exception as exc:
        (output_dir / "FAILED.json").write_text(json.dumps({"schema_version": "lifetwin.a47r9.failed.v0.1", "run_id": RUN_ID, "terminal_status": "failed_engineering_or_diagnostic", "exception_type": type(exc).__name__, "exception_message": str(exc), "scientific_evidence_increment": 0, "current_state_unchanged": True}, indent=2), encoding="utf-8")
        raise


if __name__ == "__main__":
    print(json.dumps(run(), indent=2))
