"""A46 source-within-family interval-censored diagnostic runner.

This runner is deliberately not wired to the current source-gate pointers.  It
uses development-only endpoint releases, fits one model per source family, and
never produces pooled/LODO/holdout claims.  Its output is a diagnostic result,
not a model-ready status transition.
"""

from __future__ import annotations

import hashlib
import json
import math
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Iterable

import numpy as np
from scipy.optimize import minimize
from scipy.special import log_ndtr


PROJECT_ROOT = Path(__file__).resolve().parents[3]
PROTOCOL_ID = "LIFETWIN_Q1_V2_1_A46_20260826"
LANDMARK = 100.0
PENALTIES = (0.0, 0.01, 0.1, 1.0)
SALT = "LIFETWIN_Q1_V2_1_A46"


class A46DiagnosticError(ValueError):
    pass


@dataclass(frozen=True)
class Row:
    source: str
    cell: str
    x: tuple[float, ...]
    entry: float
    left: float | None
    right: float | None
    censor: float | None
    event: bool


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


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
            raise A46DiagnosticError(f"{path} contains a non-object record")
        yield value


def _prefix_values(record: dict[str, Any]) -> tuple[float, ...] | None:
    observations = record.get("prefix_observations")
    if not isinstance(observations, list) or len(observations) < 10:
        return None
    values: list[float] = []
    for item in observations[:10]:
        if not isinstance(item, dict):
            return None
        raw = item.get("capacity_Ah", item.get("discharge_capacity_Ah"))
        if isinstance(raw, bool) or not isinstance(raw, (int, float)) or not math.isfinite(float(raw)) or float(raw) <= 0:
            return None
        values.append(float(raw))
    reference = record.get("reference_capacity_Ah")
    if isinstance(reference, bool) or not isinstance(reference, (int, float)) or not math.isfinite(float(reference)) or float(reference) <= 0:
        return None
    normalized = np.asarray(values, dtype=float) / float(reference)
    coordinates = np.arange(1.0, 11.0)
    slope = float(np.polyfit(coordinates, normalized, 1)[0])
    features = (
        float(normalized[-1]),
        float(normalized[-1] - normalized[0]),
        slope,
        float(np.mean(normalized)),
        10.0,
    )
    if not all(math.isfinite(value) for value in features):
        return None
    return features


def _load_rows(prefix_path: Path, endpoint_path: Path, source: str) -> tuple[list[Row], dict[str, int]]:
    prefixes: dict[str, tuple[float, ...]] = {}
    prefix_invalid = 0
    for record in _iter_json_objects(prefix_path):
        cell = record.get("anonymous_cell_key")
        if not isinstance(cell, str):
            prefix_invalid += 1
            continue
        features = _prefix_values(record)
        if features is None:
            prefix_invalid += 1
            continue
        prefixes[cell] = features

    rows: list[Row] = []
    endpoint_invalid = 0
    for record in _iter_json_objects(endpoint_path):
        if record.get("endpoint_variant_id") != "primary_80" or not record.get("at_risk"):
            continue
        cell = record.get("anonymous_cell_key")
        entry = record.get("entry_remaining_coordinate")
        if not isinstance(cell, str) or isinstance(entry, bool) or not isinstance(entry, (int, float)):
            endpoint_invalid += 1
            continue
        entry = float(entry)
        features = prefixes.get(cell)
        if features is None or not math.isfinite(entry) or entry < 0:
            endpoint_invalid += 1
            continue
        event = bool(record.get("event_observed"))
        if event:
            left = record.get("left_bound_coordinate")
            right = record.get("right_bound_coordinate")
            if not all(isinstance(value, (int, float)) and not isinstance(value, bool) for value in (left, right)):
                endpoint_invalid += 1
                continue
            left = float(left) - LANDMARK
            right = float(right) - LANDMARK
            if not (entry <= left < right and left > 0):
                endpoint_invalid += 1
                continue
            rows.append(Row(source, cell, features, entry, left, right, None, True))
        else:
            censor = record.get("right_censor_bound")
            if not isinstance(censor, (int, float)) or isinstance(censor, bool):
                endpoint_invalid += 1
                continue
            censor = float(censor) - LANDMARK
            if not (entry <= censor and censor > 0):
                endpoint_invalid += 1
                continue
            rows.append(Row(source, cell, features, entry, None, None, censor, False))
    if not rows:
        raise A46DiagnosticError(f"{source} produced no at-risk rows")
    return rows, {"prefix_invalid": prefix_invalid, "endpoint_invalid": endpoint_invalid}


def _digest_key(key: str, purpose: str) -> bytes:
    return hashlib.sha256(f"{SALT}|{purpose}|{key}".encode("utf-8")).digest()


def _assign(keys: list[str], purpose: str, count: int) -> dict[str, int]:
    return {key: index % count for index, key in enumerate(sorted(keys, key=lambda value: _digest_key(value, purpose)))}


def _folds(rows: list[Row], outer_count: int = 5, inner_count: int = 5) -> list[tuple[list[int], list[int], list[tuple[list[int], list[int]]]]]:
    keys = [f"{row.source}|{row.cell}" for row in rows]
    outer_map = _assign(keys, "outer", outer_count)
    result = []
    for outer in range(outer_count):
        test = [i for i, key in enumerate(keys) if outer_map[key] == outer]
        train = [i for i in range(len(rows)) if i not in set(test)]
        train_keys = sorted({keys[i] for i in train})
        inner_map = _assign(train_keys, f"inner:{outer}", inner_count)
        inner = []
        for inner_fold in range(inner_count):
            valid = [i for i in train if inner_map[keys[i]] == inner_fold]
            inner_train = [i for i in train if i not in set(valid)]
            if not valid or not inner_train:
                raise A46DiagnosticError("inner fold is empty")
            inner.append((inner_train, valid))
        result.append((train, test, inner))
    return result


def _logdiffexp(a: np.ndarray, b: np.ndarray) -> np.ndarray:
    if np.any(b > a):
        raise A46DiagnosticError("interval probability became negative")
    gap = np.clip(b - a, -745.0, -1e-12)
    return a + np.log1p(-np.exp(gap))


def _log_probs(params: np.ndarray, rows: list[Row], indices: list[int], X_mean: np.ndarray, X_scale: np.ndarray) -> np.ndarray:
    intercept = float(params[0])
    beta = params[1:-1]
    sigma = float(np.exp(params[-1]))
    if not math.isfinite(sigma) or sigma <= 0:
        return np.full(len(indices), -np.inf)
    if len(beta):
        x = np.asarray([rows[i].x[: len(beta)] for i in indices], dtype=float)
        x = (x - X_mean) / X_scale
        mu = intercept + x @ beta
    else:
        mu = np.full(len(indices), intercept, dtype=float)
    out: list[float] = []
    for value, index in zip(mu, indices):
        row = rows[index]
        z_entry = (math.log(row.entry) - value) / sigma if row.entry > 0 else -np.inf
        log_surv_entry = float(log_ndtr(-z_entry)) if math.isfinite(z_entry) else 0.0
        if row.event:
            assert row.left is not None and row.right is not None
            z_l = (math.log(row.left) - value) / sigma
            z_r = (math.log(row.right) - value) / sigma
            log_mass = float(_logdiffexp(np.asarray([log_ndtr(z_r)]), np.asarray([log_ndtr(z_l)]))[0])
            out.append(log_mass - log_surv_entry)
        else:
            assert row.censor is not None
            z_c = (math.log(row.censor) - value) / sigma
            out.append(float(log_ndtr(-z_c)) - log_surv_entry)
    return np.asarray(out, dtype=float)


def _fit(rows: list[Row], train: list[int], penalty: float, columns: int) -> tuple[np.ndarray, np.ndarray, np.ndarray, bool]:
    X = np.asarray([rows[i].x[:columns] for i in train], dtype=float)
    mean = X.mean(axis=0)
    scale = X.std(axis=0)
    scale[scale < 1e-12] = 1.0
    x0 = np.zeros(columns + 2, dtype=float)
    event_times = [rows[i].right or rows[i].censor for i in train]
    x0[0] = float(np.log(np.median(event_times)))
    x0[-1] = math.log(1.0)

    def objective(params: np.ndarray) -> float:
        logp = _log_probs(params, rows, train, mean, scale)
        if not np.all(np.isfinite(logp)):
            return 1e12
        return float(-np.mean(logp) + 0.5 * penalty * np.sum(params[1:-1] ** 2))

    fit = minimize(objective, x0, method="L-BFGS-B", bounds=[(None, None)] * (columns + 1) + [(-5.0, 5.0)])
    return fit.x, mean, scale, bool(fit.success and np.isfinite(fit.fun))


def _score(rows: list[Row], indices: list[int], params: np.ndarray, mean: np.ndarray, scale: np.ndarray) -> float:
    logp = _log_probs(params, rows, indices, mean, scale)
    if not np.all(np.isfinite(logp)):
        return float("nan")
    return float(-np.mean(logp))


def run_source(source: str, prefix_path: Path, endpoint_path: Path) -> dict[str, Any]:
    rows, qc = _load_rows(prefix_path, endpoint_path, source)
    folds = _folds(rows)
    fold_results = []
    selected_penalties = []
    for outer, (train, test, inner_folds) in enumerate(folds):
        candidates: dict[float, float] = {}
        for penalty in PENALTIES:
            inner_scores = []
            for inner_train, valid in inner_folds:
                params, mean, scale, ok = _fit(rows, inner_train, penalty, 5)
                if not ok:
                    inner_scores = []
                    break
                score = _score(rows, valid, params, mean, scale)
                if not math.isfinite(score):
                    inner_scores = []
                    break
                inner_scores.append(score)
            candidates[penalty] = float(np.mean(inner_scores)) if inner_scores else float("inf")
        best = min(PENALTIES, key=lambda p: (candidates[p], p))
        selected_penalties.append(best)
        params, mean, scale, ok = _fit(rows, train, best, 5)
        model_score = _score(rows, test, params, mean, scale) if ok else float("nan")
        baseline_params, baseline_mean, baseline_scale, baseline_ok = _fit(rows, train, best, 0)
        baseline_score = _score(rows, test, baseline_params, baseline_mean, baseline_scale) if baseline_ok else float("nan")
        fold_results.append({"outer_fold": outer, "train_n": len(train), "test_n": len(test), "selected_penalty": best, "inner_nll_by_penalty": candidates, "model_nll": model_score, "intercept_only_nll": baseline_score, "fit_ok": ok and baseline_ok})
    model_scores = [r["model_nll"] for r in fold_results if math.isfinite(r["model_nll"])]
    baseline_scores = [r["intercept_only_nll"] for r in fold_results if math.isfinite(r["intercept_only_nll"])]
    events = sum(row.event for row in rows)
    return {
        "source_family_id": source,
        "n_at_risk": len(rows),
        "n_interval_events": events,
        "n_right_censored": len(rows) - events,
        "entry_delayed_n": sum(row.entry > 0 for row in rows),
        "interval_width_median": float(np.median([row.right - row.left for row in rows if row.event])),
        "qc": qc,
        "selected_penalties": selected_penalties,
        "outer_folds": fold_results,
        "mean_model_nll": float(np.mean(model_scores)) if model_scores else None,
        "mean_intercept_only_nll": float(np.mean(baseline_scores)) if baseline_scores else None,
        "mean_delta_nll_model_minus_intercept": float(np.mean(model_scores) - np.mean(baseline_scores)) if model_scores and baseline_scores else None,
        "interpretation": "source-within-family diagnostic only; not pooled, LODO, model-ready, holdout, or external validation evidence"
    }


def run(output_dir: Path | None = None) -> dict[str, Any]:
    output_dir = output_dir or (PROJECT_ROOT / "research/early_cycle_shift/q1_v2_outputs/a46_source_within_family_interval_diagnostic_a1")
    if output_dir.exists() and any(output_dir.iterdir()):
        raise A46DiagnosticError(f"refusing to overwrite non-empty output: {output_dir}")
    output_dir.mkdir(parents=True, exist_ok=True)
    specs = {
        "MATR_A123_FASTCHARGE": (PROJECT_ROOT / "research/early_cycle_shift/q1_v2_outputs/matr35r1a2/prefix_inputs_development_only.jsonl", PROJECT_ROOT / "research/early_cycle_shift/q1_v2_outputs/matr35r1a2/cell_interval_endpoints_development_only.jsonl"),
        "UCONN_ISU_ILCC_AGING": (PROJECT_ROOT / "research/early_cycle_shift/q1_v2_outputs/isu35r1a2r1/prefix_inputs_development_only.jsonl", PROJECT_ROOT / "research/early_cycle_shift/q1_v2_outputs/isu35r1a2r1/cell_interval_endpoints_development_only.jsonl"),
        "MICHIGAN_BATTERY_LAB_NMC": (PROJECT_ROOT / "research/early_cycle_shift/q1_v2_outputs/m35r1a1/prefix_inputs_development_only.jsonl", PROJECT_ROOT / "research/early_cycle_shift/q1_v2_outputs/m35r1a1/cell_interval_endpoints_development_only.jsonl"),
    }
    result: dict[str, Any] = {"schema_version": "lifetwin.a46.source_within_family_interval_diagnostic.v0.1", "protocol_id": PROTOCOL_ID, "run_id": "A46_SOURCE_WITHIN_FAMILY_INTERVAL_DIAGNOSTIC_A1", "current_state_unchanged": True, "scientific_evidence_increment": 0, "inputs": {}, "sources": {}}
    for source, (prefix, endpoint) in specs.items():
        result["inputs"][source] = {"prefix_path": str(prefix), "prefix_sha256": _sha256(prefix), "endpoint_path": str(endpoint), "endpoint_sha256": _sha256(endpoint)}
        result["sources"][source] = run_source(source, prefix, endpoint)
    aggregate_path = output_dir / "aggregate_diagnostic.json"
    aggregate_path.write_text(json.dumps(result, indent=2), encoding="utf-8")
    report_lines = [
        "# A46 source-within-family interval diagnostic",
        "",
        "This is a development-only, source-within-family diagnostic. It is not pooled, LODO, holdout, external-validation, model-ready, or Q1 evidence.",
        "",
        "| source family | at risk | interval events | right censored | delayed entry | model NLL | intercept-only NLL | delta |",
        "|---|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for source, summary in result["sources"].items():
        report_lines.append(
            f"| {source} | {summary['n_at_risk']} | {summary['n_interval_events']} | {summary['n_right_censored']} | {summary['entry_delayed_n']} | {summary['mean_model_nll']:.6f} | {summary['mean_intercept_only_nll']:.6f} | {summary['mean_delta_nll_model_minus_intercept']:.6f} |"
        )
    report_lines += [
        "",
        "Interpretation: negative delta means lower (better) outer interval NLL than the intercept-only comparator within that source family. The source-specific inspection process and measurement constructs remain non-interchangeable under A44R2; no pooled claim is authorized.",
        "",
        "Feature rows use positions 1–10 only. Endpoint rows are primary_80 A35R1 development-only outputs. Every input file hash is recorded in aggregate_diagnostic.json.",
    ]
    report_path = output_dir / "diagnostic_report.md"
    report_path.write_text("\n".join(report_lines) + "\n", encoding="utf-8")
    protocol_path = PROJECT_ROOT / "research/early_cycle_shift/q1_protocol_v2/PROTOCOL_V2_1_AMENDMENT_A46_SOURCE_WITHIN_FAMILY_INTERVAL_DIAGNOSTIC_20260826.json"
    manifest = {
        "schema_version": "lifetwin.a46.diagnostic.payload_manifest.v0.1",
        "run_id": result["run_id"],
        "payloads": {
            "aggregate_diagnostic.json": _sha256(aggregate_path),
            "diagnostic_report.md": _sha256(report_path),
            "protocol.json": _sha256(protocol_path),
        },
        "scientific_evidence_increment": 0,
        "current_state_unchanged": True,
    }
    manifest_path = output_dir / "PAYLOAD_MANIFEST.json"
    manifest_path.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    complete = {
        "schema_version": "lifetwin.a46.diagnostic.complete.v0.1",
        "run_id": result["run_id"],
        "terminal_status": "completed_source_within_family_diagnostic",
        "aggregate_path": str(aggregate_path),
        "aggregate_sha256": _sha256(aggregate_path),
        "payload_manifest_path": str(manifest_path),
        "payload_manifest_sha256": _sha256(manifest_path),
        "scientific_evidence_increment": 0,
        "source_gate_or_model_ready_increment": 0,
        "training_current_pointer_changed": False,
        "holdout_accessed": False,
        "tongji_accessed": False,
    }
    (output_dir / "COMPLETE.json").write_text(json.dumps(complete, indent=2), encoding="utf-8")
    return result


if __name__ == "__main__":
    result = run()
    print(json.dumps(result, indent=2))
