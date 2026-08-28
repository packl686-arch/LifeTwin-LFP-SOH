"""A47 interval-censored Lognormal/Weibull AFT baseline comparison.

The experiment is source-within-family only.  It exists to test fair interval
likelihood baselines on the already released development rows; it does not
change the A44R2 current state or authorize pooled/LODO/holdout claims.
"""

from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Any

import numpy as np
from scipy.optimize import minimize
from scipy.special import log_ndtr

from lifetwin.experiments.a46_source_within_family_interval_diagnostic import (
    PENALTIES,
    PROJECT_ROOT,
    Row,
    _folds,
    _load_rows,
    _sha256,
)


PROTOCOL_ID = "LIFETWIN_Q1_V2_1_A47_20260826"
MODEL_KINDS = ("lognormal", "weibull")


class A47DiagnosticError(ValueError):
    pass


def _logdiffexp(a: np.ndarray, b: np.ndarray) -> np.ndarray:
    if np.any(b > a):
        raise A47DiagnosticError("interval probability became negative")
    gap = np.clip(b - a, -745.0, -1e-12)
    return a + np.log1p(-np.exp(gap))


def _log_survival(kind: str, t: float, mu: float, scale: float) -> float:
    if t <= 0 or not math.isfinite(t) or scale <= 0 or not math.isfinite(scale):
        raise A47DiagnosticError("survival coordinate must be positive and finite")
    z = (math.log(t) - mu) / scale
    if kind == "lognormal":
        return float(log_ndtr(-z))
    if kind == "weibull":
        log_hazard = np.clip(scale * (math.log(t) - mu), -50.0, 50.0)
        return float(-math.exp(float(log_hazard)))
    raise A47DiagnosticError(f"unknown AFT distribution: {kind}")


def _row_log_probability(kind: str, params: np.ndarray, row: Row) -> float:
    mu = float(params[0])
    scale = float(math.exp(params[-1]))
    if row.event:
        assert row.left is not None and row.right is not None
        log_s_left = _log_survival(kind, row.left, mu, scale)
        log_s_right = _log_survival(kind, row.right, mu, scale)
        log_mass = float(_logdiffexp(np.asarray([log_s_left]), np.asarray([log_s_right]))[0])
        log_s_entry = 0.0 if row.entry == 0 else _log_survival(kind, row.entry, mu, scale)
        return log_mass - log_s_entry
    assert row.censor is not None
    log_s_censor = _log_survival(kind, row.censor, mu, scale)
    log_s_entry = 0.0 if row.entry == 0 else _log_survival(kind, row.entry, mu, scale)
    return log_s_censor - log_s_entry


def _log_probabilities(kind: str, params: np.ndarray, rows: list[Row], indices: list[int], mean: np.ndarray, scale: np.ndarray) -> np.ndarray:
    columns = len(params) - 2
    if columns:
        x = np.asarray([rows[i].x[:columns] for i in indices], dtype=float)
        x = (x - mean) / scale
        mus = params[0] + x @ params[1:-1]
    else:
        mus = np.full(len(indices), params[0])
    values = []
    for mu, index in zip(mus, indices):
        local = np.concatenate(([float(mu)], np.asarray([params[-1]])))
        values.append(_row_log_probability(kind, local, rows[index]))
    return np.asarray(values, dtype=float)


def _fit(kind: str, rows: list[Row], indices: list[int], penalty: float, columns: int) -> tuple[np.ndarray, np.ndarray, np.ndarray, bool]:
    if columns:
        X = np.asarray([rows[i].x[:columns] for i in indices], dtype=float)
        mean = X.mean(axis=0)
        scale = X.std(axis=0)
        scale[scale < 1e-12] = 1.0
    else:
        mean = np.empty(0)
        scale = np.empty(0)
    event_times = [rows[i].right or rows[i].censor for i in indices]
    x0 = np.zeros(columns + 2, dtype=float)
    x0[0] = float(np.log(np.median(event_times)))
    x0[-1] = math.log(1.0)

    def objective(params: np.ndarray) -> float:
        logp = _log_probabilities(kind, params, rows, indices, mean, scale)
        if not np.all(np.isfinite(logp)):
            return 1e12
        return float(-np.mean(logp) + 0.5 * penalty * np.sum(params[1:-1] ** 2))

    fit = minimize(
        objective,
        x0,
        method="L-BFGS-B",
        bounds=[(None, None)] * (columns + 1) + [(-5.0, 5.0)],
    )
    return fit.x, mean, scale, bool(fit.success and np.isfinite(fit.fun))


def _score(kind: str, rows: list[Row], indices: list[int], params: np.ndarray, mean: np.ndarray, scale: np.ndarray) -> float:
    values = _log_probabilities(kind, params, rows, indices, mean, scale)
    if not np.all(np.isfinite(values)):
        return float("nan")
    return float(-np.mean(values))


def _run_source(source: str, prefix: Path, endpoint: Path) -> dict[str, Any]:
    rows, qc = _load_rows(prefix, endpoint, source)
    folds = _folds(rows)
    model_summaries: dict[str, Any] = {}
    for kind in MODEL_KINDS:
        fold_results = []
        selected = []
        for outer, (train, test, inner_folds) in enumerate(folds):
            candidate_scores = {}
            for penalty in PENALTIES:
                scores = []
                for inner_train, valid in inner_folds:
                    params, mean, scale, ok = _fit(kind, rows, inner_train, penalty, 5)
                    if not ok:
                        scores = []
                        break
                    score = _score(kind, rows, valid, params, mean, scale)
                    if not math.isfinite(score):
                        scores = []
                        break
                    scores.append(score)
                candidate_scores[penalty] = float(np.mean(scores)) if scores else float("inf")
            best = min(PENALTIES, key=lambda penalty: (candidate_scores[penalty], penalty))
            selected.append(best)
            params, mean, scale, ok = _fit(kind, rows, train, best, 5)
            baseline, bmean, bscale, baseline_ok = _fit(kind, rows, train, best, 0)
            fold_results.append({
                "outer_fold": outer,
                "train_n": len(train),
                "test_n": len(test),
                "selected_penalty": best,
                "inner_nll_by_penalty": candidate_scores,
                "model_nll": _score(kind, rows, test, params, mean, scale) if ok else None,
                "intercept_only_nll": _score(kind, rows, test, baseline, bmean, bscale) if baseline_ok else None,
                "fit_ok": ok and baseline_ok,
            })
        model_scores = [r["model_nll"] for r in fold_results if r["model_nll"] is not None]
        baseline_scores = [r["intercept_only_nll"] for r in fold_results if r["intercept_only_nll"] is not None]
        model_summaries[kind] = {
            "selected_penalties": selected,
            "outer_folds": fold_results,
            "mean_model_nll": float(np.mean(model_scores)),
            "mean_intercept_only_nll": float(np.mean(baseline_scores)),
            "mean_delta_nll_model_minus_intercept": float(np.mean(model_scores) - np.mean(baseline_scores)),
        }
    return {
        "source_family_id": source,
        "n_at_risk": len(rows),
        "n_interval_events": sum(row.event for row in rows),
        "n_right_censored": sum(not row.event for row in rows),
        "qc": qc,
        "models": model_summaries,
        "interpretation": "source-within-family AFT baseline diagnostic only; no pooled, LODO, holdout, model-ready, or external-validation claim",
    }


def run(output_dir: Path | None = None) -> dict[str, Any]:
    output_dir = output_dir or (PROJECT_ROOT / "research/early_cycle_shift/q1_v2_outputs/a47_interval_aft_baseline_comparison_a1r1")
    if output_dir.exists() and any(output_dir.iterdir()):
        raise A47DiagnosticError(f"refusing to overwrite non-empty output: {output_dir}")
    output_dir.mkdir(parents=True, exist_ok=True)
    specs = {
        "MATR_A123_FASTCHARGE": (PROJECT_ROOT / "research/early_cycle_shift/q1_v2_outputs/matr35r1a2/prefix_inputs_development_only.jsonl", PROJECT_ROOT / "research/early_cycle_shift/q1_v2_outputs/matr35r1a2/cell_interval_endpoints_development_only.jsonl"),
        "UCONN_ISU_ILCC_AGING": (PROJECT_ROOT / "research/early_cycle_shift/q1_v2_outputs/isu35r1a2r1/prefix_inputs_development_only.jsonl", PROJECT_ROOT / "research/early_cycle_shift/q1_v2_outputs/isu35r1a2r1/cell_interval_endpoints_development_only.jsonl"),
        "MICHIGAN_BATTERY_LAB_NMC": (PROJECT_ROOT / "research/early_cycle_shift/q1_v2_outputs/m35r1a1/prefix_inputs_development_only.jsonl", PROJECT_ROOT / "research/early_cycle_shift/q1_v2_outputs/m35r1a1/cell_interval_endpoints_development_only.jsonl"),
    }
    result = {
        "schema_version": "lifetwin.a47.interval_aft_baseline_comparison.v0.1",
        "protocol_id": PROTOCOL_ID,
        "run_id": "A47_INTERVAL_AFT_BASELINE_COMPARISON_A1",
        "current_state_unchanged": True,
        "scientific_evidence_increment": 0,
        "inputs": {},
        "sources": {},
    }
    for source, (prefix, endpoint) in specs.items():
        result["inputs"][source] = {
            "prefix_path": str(prefix),
            "prefix_sha256": _sha256(prefix),
            "endpoint_path": str(endpoint),
            "endpoint_sha256": _sha256(endpoint),
        }
        result["sources"][source] = _run_source(source, prefix, endpoint)
    aggregate = output_dir / "aggregate_baseline_comparison.json"
    aggregate.write_text(json.dumps(result, indent=2), encoding="utf-8")
    rows = ["# A47 interval AFT baseline comparison", "", "Development-only, source-within-family diagnostic; not pooled, LODO, holdout, model-ready, or Q1 evidence.", "", "|source|model NLL|intercept NLL|delta|", "|---|---:|---:|---:|"]
    for source, summary in result["sources"].items():
        for kind, model in summary["models"].items():
            rows.append(f"|{source}|{kind} {model['mean_model_nll']:.6f}|{model['mean_intercept_only_nll']:.6f}|{model['mean_delta_nll_model_minus_intercept']:.6f}|")
    rows += ["", "Negative delta means lower outer interval NLL within that source family. A44R2 blocks cross-source pooling because measurement and inspection constructs are not interchangeable."]
    report = output_dir / "baseline_comparison_report.md"
    report.write_text("\n".join(rows) + "\n", encoding="utf-8")
    protocol = PROJECT_ROOT / "research/early_cycle_shift/q1_protocol_v2/PROTOCOL_V2_1_AMENDMENT_A47_INTERVAL_AFT_BASELINE_COMPARISON_20260826.json"
    manifest = {
        "schema_version": "lifetwin.a47.payload_manifest.v0.1",
        "run_id": result["run_id"],
        "payloads": {"aggregate_baseline_comparison.json": _sha256(aggregate), "baseline_comparison_report.md": _sha256(report), "protocol.json": _sha256(protocol)},
        "scientific_evidence_increment": 0,
        "current_state_unchanged": True,
    }
    manifest_path = output_dir / "PAYLOAD_MANIFEST.json"
    manifest_path.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    complete = {
        "schema_version": "lifetwin.a47.complete.v0.1",
        "run_id": result["run_id"],
        "terminal_status": "completed_source_within_family_aft_baseline_diagnostic",
        "aggregate_sha256": _sha256(aggregate),
        "payload_manifest_sha256": _sha256(manifest_path),
        "scientific_evidence_increment": 0,
        "source_gate_or_model_ready_increment": 0,
        "holdout_accessed": False,
        "tongji_accessed": False,
    }
    (output_dir / "COMPLETE.json").write_text(json.dumps(complete, indent=2), encoding="utf-8")
    return result


if __name__ == "__main__":
    print(json.dumps(run(), indent=2))
