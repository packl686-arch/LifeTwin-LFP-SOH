"""A47R4 forward source-within-family interval-AFT diagnostic runner.

This module is a non-current candidate.  It is intentionally not wired to
current pointers or holdout data.  The implementation closes the A47R2
engineering gaps: fold-local imputation with indicators, paired row-level
OOF scores, exact runtime bindings, and explicit multi-start diagnostics.
It does not turn source-within-family evidence into LODO or model-ready
evidence.
"""

from __future__ import annotations

import hashlib
import json
import math
import platform
from pathlib import Path
from typing import Any, Mapping, Sequence

import numpy as np
from scipy.optimize import minimize

from lifetwin.experiments.a45r4_grid_imputation import fit_outer_train_median_imputer, transform_with_outer_train_imputer
from lifetwin.experiments.a46_source_within_family_interval_diagnostic import (
    PENALTIES,
    PROJECT_ROOT,
    Row,
    _folds,
    _load_rows,
    _sha256,
)
from lifetwin.experiments.a47_interval_aft_baseline_comparison import _log_probabilities


PROTOCOL_ID = "LIFETWIN_Q1_V2_1_A47R4_SOURCE_WITHIN_AFT_LOCK_20260826"
RUN_ID = "A47R4_SOURCE_WITHIN_AFT_BASELINE_DIAGNOSTIC_20260826"
FEATURE_COLUMNS = tuple(f"feature_{index}" for index in range(5))
PENALTY_TOLERANCE = 1e-12
GRADIENT_NORM_MAX = 1e-3
SCALE_LOG_BOUNDS = (-5.0, 5.0)
MODEL_KINDS = ("lognormal", "weibull")


class A47R4ContractError(ValueError):
    pass


def _sha256_json(value: object) -> str:
    payload = json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def _runtime_bindings(protocol: Mapping[str, Any], *, protocol_path: Path, runner_path: Path, environment_path: Path) -> None:
    execution = protocol.get("execution")
    if not isinstance(execution, Mapping) or execution.get("execution_authorized") is not True:
        raise A47R4ContractError("A47R4 is a non-current candidate and cannot be executed")
    expected = protocol.get("implementation_bindings")
    if not isinstance(expected, Mapping):
        raise A47R4ContractError("missing implementation bindings")
    for path in (protocol_path, runner_path, environment_path):
        if not path.is_file():
            raise A47R4ContractError(f"missing runtime binding: {path}")
    for path, key in ((runner_path, "runner_sha256"), (environment_path, "environment_sha256")):
        expected_hash = expected.get(key)
        if not isinstance(expected_hash, str) or _sha256(path) != expected_hash:
            raise A47R4ContractError(f"runtime hash drift: {path}")
    for source, item in protocol.get("exact_input_bindings", {}).items():
        if not isinstance(item, Mapping):
            raise A47R4ContractError(f"invalid input binding: {source}")
        for path_key, hash_key in (("prefix_path", "prefix_sha256"), ("endpoint_path", "endpoint_sha256")):
            path = Path(str(item.get(path_key, "")))
            if not path.is_file() or _sha256(path) != item.get(hash_key):
                raise A47R4ContractError(f"input drift: {source}.{path_key}")


def _feature_dict(row: Row) -> dict[str, object]:
    if len(row.x) != 5:
        raise A47R4ContractError("A47R4 expects exactly five prefix features")
    return {
        "source_family_id": row.source,
        "anonymous_cell_key": row.cell,
        **{column: value for column, value in zip(FEATURE_COLUMNS, row.x)},
    }


def _transform_rows(rows: list[Row], indices: Sequence[int], imputer: Mapping[str, object]) -> list[Row]:
    records = [_feature_dict(rows[index]) for index in indices]
    transformed = transform_with_outer_train_imputer(records, imputer)
    output: list[Row] = []
    for original, record in zip((rows[index] for index in indices), transformed):
        features = tuple(float(record[column]) for column in FEATURE_COLUMNS)
        indicators = tuple(float(record[f"{column}__missing"]) for column in FEATURE_COLUMNS)
        output.append(Row(original.source, original.cell, features + indicators, original.entry, original.left, original.right, original.censor, original.event))
    return output


def _fit_with_starts(kind: str, rows: list[Row], indices: Sequence[int], penalty: float, columns: int) -> tuple[np.ndarray, np.ndarray, np.ndarray, dict[str, Any], bool]:
    if not indices:
        raise A47R4ContractError("empty training set")
    if columns:
        X = np.asarray([rows[index].x[:columns] for index in indices], dtype=float)
        mean = X.mean(axis=0)
        scale = X.std(axis=0)
        scale[scale < 1e-12] = 1.0
    else:
        mean = np.empty(0)
        scale = np.empty(0)
    endpoint_times = np.asarray([rows[index].right or rows[index].censor for index in indices], dtype=float)
    if not np.all(np.isfinite(endpoint_times)) or np.any(endpoint_times <= 0):
        raise A47R4ContractError("training endpoints must be positive and finite")
    quantiles = np.quantile(endpoint_times, [0.25, 0.5, 0.75])
    starts = (("lower_quartile", float(quantiles[0])), ("median", float(quantiles[1])), ("upper_quartile", float(quantiles[2])))
    fits: list[tuple[np.ndarray, dict[str, Any]]] = []
    for label, location in starts:
        x0 = np.zeros(columns + 2, dtype=float)
        x0[0] = math.log(location)
        x0[-1] = 0.0

        def objective(params: np.ndarray) -> float:
            values = _log_probabilities(kind, params, rows, list(indices), mean, scale)
            if not np.all(np.isfinite(values)):
                return 1e12
            return float(-np.mean(values) + 0.5 * penalty * np.sum(params[1:-1] ** 2))

        fit = minimize(objective, x0, method="L-BFGS-B", bounds=[(None, None)] * (columns + 1) + [SCALE_LOG_BOUNDS])
        gradient = getattr(fit, "jac", None)
        gradient_norm = float(np.linalg.norm(gradient)) if gradient is not None and np.all(np.isfinite(gradient)) else None
        scale_boundary_hit = bool(abs(float(fit.x[-1])) >= SCALE_LOG_BOUNDS[1] - 1e-9)
        diagnostics = {
            "start_label": label,
            "start_intercept": math.log(location),
            "start_log_scale": 0.0,
            "success": bool(fit.success),
            "objective": float(fit.fun) if np.isfinite(fit.fun) else None,
            "iterations": int(getattr(fit, "nit", -1)),
            "gradient_norm": gradient_norm,
            "scale_boundary_hit": scale_boundary_hit,
            "failure_reason": None if fit.success else str(fit.message),
        }
        fits.append((fit.x, diagnostics))
    valid = [item for item in fits if item[1]["success"] and item[1]["objective"] is not None and math.isfinite(float(item[1]["objective"])) and item[1]["gradient_norm"] is not None and float(item[1]["gradient_norm"]) <= GRADIENT_NORM_MAX and not item[1]["scale_boundary_hit"]]
    if not valid:
        diagnostics = {"initializations": [item[1] for item in fits], "selected_start_label": None, "fit_ok": False, "failure_reason": "no_start_met_acceptance"}
        return fits[0][0], mean, scale, diagnostics, False
    selected_score = min(float(item[1]["objective"]) for item in valid)
    selected = min((item for item in valid if abs(float(item[1]["objective"]) - selected_score) <= PENALTY_TOLERANCE), key=lambda item: item[1]["start_label"])
    diagnostics = {"initializations": [item[1] for item in fits], "selected_start_label": selected[1]["start_label"], "fit_ok": True, "failure_reason": None}
    return selected[0], mean, scale, diagnostics, True


def _select_penalty(scores: Mapping[float, float]) -> float:
    finite = [(float(score), float(penalty)) for penalty, score in scores.items() if math.isfinite(float(score))]
    if not finite:
        raise A47R4ContractError("no finite inner score")
    best = min(score for score, _ in finite)
    eligible = [penalty for score, penalty in finite if abs(score - best) <= PENALTY_TOLERANCE]
    return min(eligible)


def _paired_oof_nll(oof_rows: list[dict[str, Any]]) -> tuple[float, float, float]:
    if not oof_rows:
        raise A47R4ContractError("no paired OOF rows")
    keys = {(row["source_family_id"], row["anonymous_cell_key"]) for row in oof_rows}
    if len(keys) != len(oof_rows):
        raise A47R4ContractError("duplicate OOF cell keys")
    model = [float(row["model_log_probability"]) for row in oof_rows]
    baseline = [float(row["intercept_log_probability"]) for row in oof_rows]
    if not all(math.isfinite(value) for value in model + baseline):
        raise A47R4ContractError("paired OOF values must be finite")
    model_nll = -sum(model) / len(model)
    baseline_nll = -sum(baseline) / len(baseline)
    return model_nll, baseline_nll, model_nll - baseline_nll


def _run_source(source: str, prefix_path: Path, endpoint_path: Path) -> dict[str, Any]:
    rows, qc = _load_rows(prefix_path, endpoint_path, source)
    folds = _folds(rows)
    models: dict[str, Any] = {}
    for kind in MODEL_KINDS:
        fold_results: list[dict[str, Any]] = []
        oof_rows: list[dict[str, Any]] = []
        for outer, (train, test, inner_folds) in enumerate(folds):
            train_records = [_feature_dict(rows[index]) for index in train]
            imputer = fit_outer_train_median_imputer(train_records, FEATURE_COLUMNS)
            transformed_train = _transform_rows(rows, train, imputer)
            transformed_test = _transform_rows(rows, test, imputer)
            combined = transformed_train + transformed_test
            train_local = list(range(len(transformed_train)))
            test_local = list(range(len(transformed_train), len(combined)))
            candidate_scores: dict[float, float] = {}
            for penalty in PENALTIES:
                scores: list[float] = []
                for inner_train, valid in inner_folds:
                    inner_records = [_feature_dict(rows[index]) for index in inner_train]
                    inner_imputer = fit_outer_train_median_imputer(inner_records, FEATURE_COLUMNS)
                    inner_train_rows = _transform_rows(rows, inner_train, inner_imputer)
                    valid_rows = _transform_rows(rows, valid, inner_imputer)
                    inner_combined = inner_train_rows + valid_rows
                    params, mean, scale, diag, ok = _fit_with_starts(kind, inner_combined, list(range(len(inner_train_rows))), penalty, 10)
                    if not ok:
                        scores = []
                        break
                    values = _log_probabilities(kind, params, inner_combined, list(range(len(inner_train_rows), len(inner_combined))), mean, scale)
                    if not np.all(np.isfinite(values)):
                        scores = []
                        break
                    scores.append(float(-np.mean(values)))
                candidate_scores[float(penalty)] = float(np.mean(scores)) if scores else float("inf")
            selected_penalty = _select_penalty(candidate_scores)
            model_params, mean, scale, model_diag, model_ok = _fit_with_starts(kind, combined, train_local, selected_penalty, 10)
            base_params, base_mean, base_scale, base_diag, base_ok = _fit_with_starts(kind, combined, train_local, selected_penalty, 0)
            model_values = _log_probabilities(kind, model_params, combined, test_local, mean, scale) if model_ok else np.full(len(test), np.nan)
            base_values = _log_probabilities(kind, base_params, combined, test_local, base_mean, base_scale) if base_ok else np.full(len(test), np.nan)
            if not np.all(np.isfinite(model_values)) or not np.all(np.isfinite(base_values)):
                raise A47R4ContractError(f"nonfinite paired OOF values in {source}/{kind}/outer{outer}")
            for local_index, model_value, base_value in zip(test_local, model_values, base_values):
                row = combined[local_index]
                oof_rows.append({"source_family_id": source, "anonymous_cell_key": row.cell, "outer_fold": outer, "model_log_probability": float(model_value), "intercept_log_probability": float(base_value), "imputer_parameter_sha256": str(imputer["parameter_sha256"])})
            fold_results.append({"outer_fold": outer, "train_n": len(train), "test_n": len(test), "selected_penalty": selected_penalty, "inner_nll_by_penalty": {str(key): value for key, value in candidate_scores.items()}, "model_fit": model_diag, "intercept_fit": base_diag, "fit_ok": True})
        model_nll, baseline_nll, delta = _paired_oof_nll(oof_rows)
        models[kind] = {"outer_folds": fold_results, "oof_rows": oof_rows, "oof_row_count": len(oof_rows), "oof_model_nll": model_nll, "oof_intercept_only_nll": baseline_nll, "oof_delta_nll_model_minus_intercept": delta, "interpretation": "source-within-family paired OOF diagnostic only"}
    return {"source_family_id": source, "n_at_risk": len(rows), "n_interval_events": sum(row.event for row in rows), "n_right_censored": sum(not row.event for row in rows), "qc": qc, "grouping_status": "cell-wise only; campaign/protocol/batch fields unavailable", "models": models}


def run(output_dir: Path | None = None) -> dict[str, Any]:
    """Run only after a future protocol changes execution_authorized to true.

    The checked-in A47R4 candidate intentionally raises before opening any
    input because it is not a current scientific protocol.
    """
    output_dir = output_dir or PROJECT_ROOT / "research/early_cycle_shift/q1_v2_outputs/a47r4_source_within_aft_diagnostic_20260826"
    protocol_path = PROJECT_ROOT / "research/early_cycle_shift/q1_protocol_v2/PROTOCOL_V2_1_AMENDMENT_A47R4_SOURCE_WITHIN_AFT_LOCK_20260826.json"
    spec = json.loads(protocol_path.read_text(encoding="utf-8"))
    _runtime_bindings(spec, protocol_path=protocol_path, runner_path=Path(__file__), environment_path=PROJECT_ROOT / ".venv/pyvenv.cfg")
    if output_dir.exists() and any(output_dir.iterdir()):
        raise A47R4ContractError(f"refusing to overwrite output: {output_dir}")
    output_dir.mkdir(parents=True, exist_ok=True)
    result: dict[str, Any] = {"schema_version": "lifetwin.a47r4.source_within_aft.v0.1", "protocol_id": PROTOCOL_ID, "run_id": RUN_ID, "current_state_unchanged": True, "scientific_evidence_increment": 0, "source_gate_increment": 0, "model_ready_increment": 0, "holdout_accessed": False, "tongji_accessed": False, "environment": {"python": platform.python_version(), "platform": platform.platform()}, "sources": {}}
    for source, item in spec["exact_input_bindings"].items():
        result["sources"][source] = _run_source(source, Path(item["prefix_path"]), Path(item["endpoint_path"]))
    aggregate = output_dir / "aggregate_source_within_aft.json"
    aggregate.write_text(json.dumps(result, indent=2), encoding="utf-8")
    manifest = output_dir / "PAYLOAD_MANIFEST.json"
    manifest.write_text(json.dumps({"schema_version": "lifetwin.a47r4.payload_manifest.v0.1", "run_id": RUN_ID, "payloads": {"aggregate_source_within_aft.json": _sha256(aggregate), "protocol.json": _sha256(protocol_path)}, "scientific_evidence_increment": 0}, indent=2), encoding="utf-8")
    complete = output_dir / "COMPLETE.json"
    complete.write_text(json.dumps({"schema_version": "lifetwin.a47r4.complete.v0.1", "run_id": RUN_ID, "terminal_status": "completed_source_within_family_diagnostic", "aggregate_sha256": _sha256(aggregate), "payload_manifest_sha256": _sha256(manifest), "scientific_evidence_increment": 0, "model_ready_increment": 0, "holdout_accessed": False, "tongji_accessed": False}, indent=2), encoding="utf-8")
    return result


__all__ = ["A47R4ContractError", "_paired_oof_nll", "_select_penalty", "run"]
