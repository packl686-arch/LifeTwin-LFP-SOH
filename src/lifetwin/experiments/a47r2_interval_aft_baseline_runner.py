"""A47R2 source-within-family interval-AFT runner.

The runner is intentionally bounded by A44R2/A49: it cannot pool sources,
touch holdouts, or modify current source-gate pointers.  It exists to produce
row-level OOF diagnostics after the A47 implementation-boundary corrections.
"""

from __future__ import annotations

import hashlib
import json
import math
import platform
from pathlib import Path
from typing import Any

import numpy as np
from scipy.optimize import minimize

from lifetwin.experiments.a46_source_within_family_interval_diagnostic import (
    PENALTIES,
    PROJECT_ROOT,
    Row,
    _folds,
    _load_rows,
    _sha256,
)
from lifetwin.experiments.a47_interval_aft_baseline_comparison import _log_probabilities
from lifetwin.experiments.a47r2_interval_aft_lock import (
    choose_penalty_with_tolerance,
    verify_input_binding,
    validate_run_identity,
)


PROTOCOL_ID = "LIFETWIN_Q1_V2_1_A47R2_20260826"
RUN_ID = "A47R2_INTERVAL_AFT_BASELINE_COMPARISON_20260826"
MODEL_KINDS = ("lognormal", "weibull")
INITIAL_SCALE_VALUES = (0.5, 1.0, 2.0)


class A47R2RunnerError(ValueError):
    pass


def _fit_multi(kind: str, rows: list[Row], indices: list[int], penalty: float, columns: int, initial_scale: float) -> tuple[np.ndarray, np.ndarray, np.ndarray, dict[str, Any]]:
    if not indices:
        raise A47R2RunnerError("empty training set")
    if columns:
        X = np.asarray([rows[i].x[:columns] for i in indices], dtype=float)
        mean = X.mean(axis=0)
        scale = X.std(axis=0)
        scale[scale < 1e-12] = 1.0
    else:
        mean = np.empty(0)
        scale = np.empty(0)
    endpoint_times = [rows[i].right or rows[i].censor for i in indices]
    x0 = np.zeros(columns + 2, dtype=float)
    x0[0] = float(np.log(np.median(endpoint_times)))
    x0[-1] = math.log(initial_scale)

    def objective(params: np.ndarray) -> float:
        values = _log_probabilities(kind, params, rows, indices, mean, scale)
        if not np.all(np.isfinite(values)):
            return 1e12
        return float(-np.mean(values) + 0.5 * penalty * np.sum(params[1:-1] ** 2))

    fit = minimize(objective, x0, method="L-BFGS-B", bounds=[(None, None)] * (columns + 1) + [(-5.0, 5.0)])
    gradient = getattr(fit, "jac", None)
    gradient_norm = float(np.linalg.norm(gradient)) if gradient is not None and np.all(np.isfinite(gradient)) else None
    diagnostics = {
        "initial_scale": initial_scale,
        "success": bool(fit.success),
        "objective": float(fit.fun) if np.isfinite(fit.fun) else None,
        "iterations": int(getattr(fit, "nit", -1)),
        "gradient_norm": gradient_norm,
        "scale_boundary_hit": bool(abs(float(fit.x[-1])) >= 4.999),
        "message": str(fit.message),
    }
    return fit.x, mean, scale, diagnostics


def _best_fit(kind: str, rows: list[Row], indices: list[int], penalty: float, columns: int) -> tuple[np.ndarray, np.ndarray, np.ndarray, dict[str, Any], bool]:
    fits = [_fit_multi(kind, rows, indices, penalty, columns, initial_scale) for initial_scale in INITIAL_SCALE_VALUES]
    valid = [fit for fit in fits if fit[3]["success"] and fit[3]["objective"] is not None and math.isfinite(float(fit[3]["objective"]))]
    if not valid:
        return fits[0][0], fits[0][1], fits[0][2], {"initializations": [fit[3] for fit in fits], "selected_initial_scale": None, "fit_ok": False}, False
    selected = min(valid, key=lambda fit: float(fit[3]["objective"]))
    return selected[0], selected[1], selected[2], {"initializations": [fit[3] for fit in fits], "selected_initial_scale": selected[3]["initial_scale"], "fit_ok": True}, True


def _digest_feature_rows(rows: list[Row]) -> str:
    payload = [
        {"source_family_id": row.source, "anonymous_cell_key": row.cell, "features": [float(value) for value in row.x]}
        for row in sorted(rows, key=lambda item: (item.source, item.cell))
    ]
    return hashlib.sha256(json.dumps(payload, sort_keys=True, separators=(",", ":")).encode("utf-8")).hexdigest()


def _run_source(source: str, prefix: Path, endpoint: Path) -> dict[str, Any]:
    rows, qc = _load_rows(prefix, endpoint, source)
    folds = _folds(rows)
    summaries: dict[str, Any] = {}
    for kind in MODEL_KINDS:
        fold_results: list[dict[str, Any]] = []
        oof_rows: list[dict[str, Any]] = []
        for outer, (train, test, inner_folds) in enumerate(folds):
            candidate_scores: dict[float, float] = {}
            for penalty in PENALTIES:
                inner_values: list[float] = []
                for inner_train, valid in inner_folds:
                    params, mean, scale, fit_diag, ok = _best_fit(kind, rows, inner_train, penalty, 5)
                    if not ok:
                        inner_values = []
                        break
                    scores = _log_probabilities(kind, params, rows, valid, mean, scale)
                    if not np.all(np.isfinite(scores)):
                        inner_values = []
                        break
                    inner_values.append(float(-np.mean(scores)))
                candidate_scores[float(penalty)] = float(np.mean(inner_values)) if inner_values else float("inf")
            selected_penalty = choose_penalty_with_tolerance(candidate_scores)
            params, mean, scale, fit_diag, fit_ok = _best_fit(kind, rows, train, selected_penalty, 5)
            baseline, bmean, bscale, baseline_diag, baseline_ok = _best_fit(kind, rows, train, selected_penalty, 0)
            model_scores = _log_probabilities(kind, params, rows, test, mean, scale) if fit_ok else np.full(len(test), np.nan)
            baseline_scores = _log_probabilities(kind, baseline, rows, test, bmean, bscale) if baseline_ok else np.full(len(test), np.nan)
            for row_index, score, baseline_score in zip(test, model_scores, baseline_scores):
                oof_rows.append({"source_family_id": source, "anonymous_cell_key": rows[row_index].cell, "outer_fold": outer, "model_log_probability": float(score), "intercept_log_probability": float(baseline_score)})
            fold_results.append({"outer_fold": outer, "train_n": len(train), "test_n": len(test), "selected_penalty": selected_penalty, "inner_nll_by_penalty": {str(k): v for k, v in candidate_scores.items()}, "model_nll_row_pooled": float(-np.mean(model_scores)) if np.all(np.isfinite(model_scores)) else None, "intercept_only_nll_row_pooled": float(-np.mean(baseline_scores)) if np.all(np.isfinite(baseline_scores)) else None, "model_fit": fit_diag, "intercept_fit": baseline_diag, "fit_ok": bool(fit_ok and baseline_ok)})
        valid_model = [row["model_log_probability"] for row in oof_rows if row["model_log_probability"] == row["model_log_probability"]]
        valid_base = [row["intercept_log_probability"] for row in oof_rows if row["intercept_log_probability"] == row["intercept_log_probability"]]
        summaries[kind] = {"outer_folds": fold_results, "oof_rows": oof_rows, "oof_row_count": len(oof_rows), "oof_model_nll": float(-np.mean(valid_model)) if valid_model else None, "oof_intercept_only_nll": float(-np.mean(valid_base)) if valid_base else None, "oof_delta_nll_model_minus_intercept": float(-np.mean(valid_model) + np.mean(valid_base)) if valid_model and valid_base else None, "optimizer_initial_scales": list(INITIAL_SCALE_VALUES)}
    return {"source_family_id": source, "n_at_risk": len(rows), "n_interval_events": sum(row.event for row in rows), "n_right_censored": sum(not row.event for row in rows), "qc": qc, "feature_matrix_digest": _digest_feature_rows(rows), "grouping_status": "cell-wise only; no campaign/protocol/batch fields in release", "models": summaries, "interpretation": "A47R2 source-within-family row-level OOF diagnostic only; no pooled, LODO, holdout, model-ready, or external-validation claim"}


def run(output_dir: Path | None = None) -> dict[str, Any]:
    output_dir = output_dir or PROJECT_ROOT / "research/early_cycle_shift/q1_v2_outputs/a47r2_interval_aft_baseline_comparison_20260826"
    validate_run_identity(run_id=RUN_ID, output_dir=str(output_dir), expected_run_id=RUN_ID, expected_output_dir=str(PROJECT_ROOT / "research/early_cycle_shift/q1_v2_outputs/a47r2_interval_aft_baseline_comparison_20260826"))
    if output_dir.exists() and any(output_dir.iterdir()):
        raise A47R2RunnerError(f"refusing to overwrite non-empty output: {output_dir}")
    protocol = PROJECT_ROOT / "research/early_cycle_shift/q1_protocol_v2/PROTOCOL_V2_1_AMENDMENT_A47R2_INTERVAL_AFT_BASELINE_COMPARISON_20260826.json"
    spec = json.loads(protocol.read_text(encoding="utf-8"))
    verify_input_binding(spec["exact_inputs"])
    output_dir.mkdir(parents=True, exist_ok=True)
    result: dict[str, Any] = {"schema_version": "lifetwin.a47r2.interval_aft_baseline_comparison.v0.1", "protocol_id": PROTOCOL_ID, "run_id": RUN_ID, "current_state_unchanged": True, "scientific_evidence_increment": 0, "source_gate_increment": 0, "model_ready_increment": 0, "holdout_accessed": False, "tongji_accessed": False, "inputs": spec["exact_inputs"], "environment": {"python": platform.python_version(), "platform": platform.platform()}, "sources": {}}
    for source, item in spec["exact_inputs"].items():
        result["sources"][source] = _run_source(source, Path(item["prefix_path"]), Path(item["endpoint_path"]))
    aggregate = output_dir / "aggregate_baseline_comparison.json"
    aggregate.write_text(json.dumps(result, indent=2), encoding="utf-8")
    report_lines = ["# A47R2 interval AFT baseline comparison", "", "Source-within-family row-level OOF diagnostic only. A49 blocks pooled or cross-source NLL ranking.", "", "|source|distribution|OOF model NLL|OOF intercept NLL|delta|", "|---|---|---:|---:|---:|"]
    for source, summary in result["sources"].items():
        for kind, model in summary["models"].items():
            report_lines.append(f"|{source}|{kind}|{model['oof_model_nll']}|{model['oof_intercept_only_nll']}|{model['oof_delta_nll_model_minus_intercept']}|")
    report_lines.extend(["", "A47R2 is a forward implementation correction and remains non-current. It does not increase source-gate, comparable, model-ready or holdout counts."])
    report = output_dir / "baseline_comparison_report.md"
    report.write_text("\n".join(report_lines) + "\n", encoding="utf-8")
    manifest = output_dir / "PAYLOAD_MANIFEST.json"
    manifest.write_text(json.dumps({"schema_version": "lifetwin.a47r2.payload_manifest.v0.1", "run_id": RUN_ID, "payloads": {"aggregate_baseline_comparison.json": _sha256(aggregate), "baseline_comparison_report.md": _sha256(report), "protocol.json": _sha256(protocol)}, "scientific_evidence_increment": 0, "current_state_unchanged": True}, indent=2), encoding="utf-8")
    complete = output_dir / "COMPLETE.json"
    complete.write_text(json.dumps({"schema_version": "lifetwin.a47r2.complete.v0.1", "run_id": RUN_ID, "terminal_status": "completed_source_within_family_row_level_oof_diagnostic", "aggregate_sha256": _sha256(aggregate), "payload_manifest_sha256": _sha256(manifest), "scientific_evidence_increment": 0, "source_gate_increment": 0, "model_ready_increment": 0, "holdout_accessed": False, "tongji_accessed": False}, indent=2), encoding="utf-8")
    return result


if __name__ == "__main__":
    print(json.dumps(run(), indent=2))
