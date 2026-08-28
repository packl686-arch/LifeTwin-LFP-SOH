"""A47R7 source-within-family, delayed-entry interval-AFT diagnostic.

This is a forward, post-result development diagnostic.  It deliberately does
not update source-gate pointers, train a pooled model, open a holdout, or read
Tongji.  Compared with the retired A47R4/A47R6 candidates it keeps partial
prefix rows until fold-local imputation, uses row-pooled inner NLL, binds all
declared dependencies, and writes paired per-cell OOF rows.
"""

from __future__ import annotations

import hashlib
import json
import math
import platform
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Mapping, Sequence

import numpy as np
from scipy.optimize import minimize

from lifetwin.experiments.a45r4_grid_imputation import (
    fit_outer_train_median_imputer,
    transform_with_outer_train_imputer,
)
from lifetwin.experiments.a46_source_within_family_interval_diagnostic import (
    PROJECT_ROOT,
    Row,
    _iter_json_objects,
    _log_probs,
)


PROTOCOL_PATH = PROJECT_ROOT / "research/early_cycle_shift/q1_protocol_v2/PROTOCOL_V2_1_AMENDMENT_A47R7_SOURCE_WITHIN_CENSOR_AWARE_DIAGNOSTIC_20260826.json"
PROTOCOL_ID = "LIFETWIN_Q1_V2_1_A47R7_20260826"
RUN_ID = "A47R7_SOURCE_WITHIN_CENSOR_AWARE_DIAGNOSTIC_A1_20260826"
LANDMARK = 100.0
PENALTIES = (0.0, 0.01, 0.1, 1.0)
FEATURE_COLUMNS = ("feature_0", "feature_1", "feature_2", "feature_3", "feature_4")
MODEL_COLUMNS = FEATURE_COLUMNS + tuple(f"{column}__missing" for column in FEATURE_COLUMNS)
MODEL_KINDS = ("lognormal", "weibull")
PENALTY_TOLERANCE = 1e-12
GRADIENT_NORM_MAX = 1e-3
SCALE_LOG_BOUNDS = (-5.0, 5.0)


class A47R7ContractError(ValueError):
    """Raised when the A47R7 contract cannot be evaluated safely."""


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _sha256_json(value: object) -> str:
    payload = json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def _finite_number(value: object, *, name: str, positive: bool = False) -> float:
    if isinstance(value, bool):
        raise A47R7ContractError(f"{name} cannot be Boolean")
    try:
        number = float(value)
    except (TypeError, ValueError) as exc:
        raise A47R7ContractError(f"{name} must be numeric") from exc
    if not math.isfinite(number) or (positive and number <= 0.0):
        raise A47R7ContractError(f"{name} must be finite and {'positive' if positive else 'valid'}")
    return number


def _optional_capacity(item: object) -> float | None:
    if item is None:
        return None
    if not isinstance(item, Mapping):
        raise A47R7ContractError("prefix observation must be a mapping")
    raw = item.get("capacity_Ah", item.get("discharge_capacity_Ah"))
    if raw is None or isinstance(raw, bool):
        return None
    try:
        value = float(raw)
    except (TypeError, ValueError):
        return None
    return value if math.isfinite(value) and value > 0.0 else None


def _iqr(values: Sequence[float]) -> float:
    if not values:
        return 0.0
    return float(np.percentile(np.asarray(values, dtype=float), 75.0, method="linear") - np.percentile(np.asarray(values, dtype=float), 25.0, method="linear"))


def _derive_partial_features(record: Mapping[str, Any]) -> dict[str, object]:
    """Derive the frozen five-feature schema while retaining missing positions."""

    observations = record.get("prefix_observations")
    if not isinstance(observations, list) or len(observations) < 10:
        raise A47R7ContractError("prefix observations must contain at least ten positions")
    reference = _finite_number(record.get("reference_capacity_Ah"), name="reference_capacity_Ah", positive=True)
    capacities = [_optional_capacity(item) for item in observations[:10]]
    normalized = [None if value is None else value / reference for value in capacities]
    valid = [float(value) for value in normalized if value is not None and math.isfinite(value)]
    if not valid:
        feature_3: float | None = None
    else:
        feature_3 = float(np.mean(valid))
    if normalized[0] is None or normalized[9] is None:
        feature_0: float | None = None
        feature_1: float | None = None
    else:
        feature_0 = float(normalized[9])
        feature_1 = float(normalized[9] - normalized[0])
    if len(valid) >= 5:
        coordinates = np.asarray([index + 1 for index, value in enumerate(normalized) if value is not None], dtype=float)
        feature_2 = float(np.polyfit(coordinates, np.asarray(valid, dtype=float), 1)[0])
    else:
        feature_2 = None
    feature_4 = float(len(valid))
    values = (feature_0, feature_1, feature_2, feature_3, feature_4)
    return {column: value for column, value in zip(FEATURE_COLUMNS, values)}


def _feature_record(record: Mapping[str, Any], source: str) -> tuple[str, dict[str, object]]:
    cell = record.get("anonymous_cell_key")
    if not isinstance(cell, str) or not cell:
        raise A47R7ContractError("prefix identity is missing or invalid")
    record_source = record.get("source_family_id")
    if record_source is not None and record_source != source:
        raise A47R7ContractError("prefix source family identity does not match binding")
    return cell, _derive_partial_features(record)


def _load_rows(prefix_path: Path, endpoint_path: Path, source: str) -> tuple[list[Row], dict[str, int]]:
    prefixes: dict[str, dict[str, object]] = {}
    for record in _iter_json_objects(prefix_path):
        cell, features = _feature_record(record, source)
        if cell in prefixes:
            raise A47R7ContractError("duplicate prefix cell key")
        prefixes[cell] = features

    endpoint_keys: set[str] = set()
    rows: list[Row] = []
    exclusions = {"non_primary_variant": 0, "not_at_risk": 0, "retained_partial_feature_rows": 0}
    for record in _iter_json_objects(endpoint_path):
        if record.get("endpoint_variant_id") != "primary_80":
            exclusions["non_primary_variant"] += 1
            continue
        if record.get("at_risk") is not True:
            exclusions["not_at_risk"] += 1
            continue
        cell = record.get("anonymous_cell_key")
        if not isinstance(cell, str) or not cell:
            raise A47R7ContractError("endpoint identity is missing or invalid")
        if cell in endpoint_keys:
            raise A47R7ContractError("duplicate endpoint cell key")
        endpoint_keys.add(cell)
        if cell not in prefixes:
            raise A47R7ContractError("endpoint has no prefix identity")
        entry = _finite_number(record.get("entry_remaining_coordinate"), name="entry_remaining_coordinate")
        if entry < 0.0:
            raise A47R7ContractError("entry coordinate cannot be negative")
        if any(value is None for value in prefixes[cell].values()):
            exclusions["retained_partial_feature_rows"] += 1
        event = bool(record.get("event_observed"))
        if event:
            left = _finite_number(record.get("left_bound_coordinate"), name="left_bound_coordinate") - LANDMARK
            right = _finite_number(record.get("right_bound_coordinate"), name="right_bound_coordinate") - LANDMARK
            if not entry <= left < right or left <= 0.0:
                raise A47R7ContractError("event endpoint ordering is invalid")
            rows.append(Row(source, cell, tuple(float("nan") if value is None else float(value) for value in prefixes[cell].values()), entry, left, right, None, True))
        else:
            censor = _finite_number(record.get("right_censor_bound"), name="right_censor_bound") - LANDMARK
            if censor <= 0.0 or censor < entry:
                raise A47R7ContractError("right-censor endpoint ordering is invalid")
            rows.append(Row(source, cell, tuple(float("nan") if value is None else float(value) for value in prefixes[cell].values()), entry, None, None, censor, False))
    if not rows:
        raise A47R7ContractError(f"{source} produced no retained primary at-risk rows")
    return rows, exclusions


def _fold_map(rows: Sequence[Row], *, purpose: str, count: int) -> dict[str, int]:
    keys = sorted({f"{row.source}|{row.cell}" for row in rows}, key=lambda key: hashlib.sha256(f"LIFETWIN_Q1_V2_1_A47R7|{purpose}|{key}".encode("utf-8")).digest())
    return {key: index % count for index, key in enumerate(keys)}


def _folds(rows: Sequence[Row], count: int = 5) -> list[tuple[list[int], list[int], list[tuple[list[int], list[int]]]]]:
    keys = [f"{row.source}|{row.cell}" for row in rows]
    outer = _fold_map(rows, purpose="outer", count=count)
    result: list[tuple[list[int], list[int], list[tuple[list[int], list[int]]]]] = []
    for fold in range(count):
        test = [index for index, key in enumerate(keys) if outer[key] == fold]
        train = [index for index in range(len(rows)) if index not in set(test)]
        inner = _fold_map([rows[index] for index in train], purpose=f"inner:{fold}", count=count)
        inner_rows: list[tuple[list[int], list[int]]] = []
        for inner_fold in range(count):
            valid = [index for index in train if inner[f"{rows[index].source}|{rows[index].cell}"] == inner_fold]
            inner_train = [index for index in train if index not in set(valid)]
            if not valid or not inner_train:
                raise A47R7ContractError("inner fold is empty")
            inner_rows.append((inner_train, valid))
        result.append((train, test, inner_rows))
    return result


def _transform(rows: Sequence[Row], indices: Sequence[int], imputer: Mapping[str, object]) -> list[Row]:
    records = [{"source_family_id": rows[index].source, "anonymous_cell_key": rows[index].cell, **{column: rows[index].x[offset] if math.isfinite(rows[index].x[offset]) else None for offset, column in enumerate(FEATURE_COLUMNS)}} for index in indices]
    transformed = transform_with_outer_train_imputer(records, imputer)
    output: list[Row] = []
    for original, item in zip((rows[index] for index in indices), transformed):
        values = tuple(float(item[column]) for column in FEATURE_COLUMNS)
        indicators = tuple(float(item[f"{column}__missing"]) for column in FEATURE_COLUMNS)
        output.append(Row(original.source, original.cell, values + indicators, original.entry, original.left, original.right, original.censor, original.event))
    return output


def _fit(kind: str, rows: Sequence[Row], indices: Sequence[int], penalty: float, columns: int | None = None) -> tuple[np.ndarray, np.ndarray, np.ndarray, dict[str, Any], bool]:
    if not indices:
        raise A47R7ContractError("empty training set")
    columns = len(rows[indices[0]].x) if columns is None else int(columns)
    if columns < 0 or columns > len(rows[indices[0]].x):
        raise A47R7ContractError("requested model columns are outside transformed row width")
    matrix = np.asarray([rows[index].x for index in indices], dtype=float)
    mean = matrix.mean(axis=0) if columns else np.empty(0)
    scale = matrix.std(axis=0) if columns else np.empty(0)
    scale[scale < 1e-12] = 1.0
    endpoints = np.asarray([rows[index].right if rows[index].event else rows[index].censor for index in indices], dtype=float)
    if not np.all(np.isfinite(endpoints)) or np.any(endpoints <= 0):
        raise A47R7ContractError("training endpoint values are invalid")
    q25, q50, q75 = np.quantile(endpoints, [0.25, 0.5, 0.75])
    fits: list[tuple[np.ndarray, dict[str, Any]]] = []
    for label, location in (("lower_quartile", q25), ("median", q50), ("upper_quartile", q75)):
        x0 = np.zeros(columns + 2, dtype=float)
        x0[0] = math.log(float(location))
        x0[-1] = 0.0

        def objective(params: np.ndarray) -> float:
            logp = _log_probs(kind, params, list(rows), list(indices), mean, scale)
            if not np.all(np.isfinite(logp)):
                return 1e12
            return float(-np.sum(logp) / len(indices) + 0.5 * penalty * np.sum(params[1:-1] ** 2))

        fit = minimize(objective, x0, method="L-BFGS-B", bounds=[(None, None)] * (columns + 1) + [SCALE_LOG_BOUNDS])
        gradient = getattr(fit, "jac", None)
        gradient_norm = float(np.linalg.norm(gradient)) if gradient is not None and np.all(np.isfinite(gradient)) else None
        diagnostics = {"start_label": label, "start_intercept": float(x0[0]), "start_log_scale": 0.0, "success": bool(fit.success), "objective": float(fit.fun) if np.isfinite(fit.fun) else None, "iterations": int(getattr(fit, "nit", -1)), "gradient_norm": gradient_norm, "scale_boundary_hit": bool(abs(float(fit.x[-1])) >= SCALE_LOG_BOUNDS[1] - 1e-9), "failure_reason": None if fit.success else str(fit.message)}
        fits.append((fit.x, diagnostics))
    valid = [item for item in fits if item[1]["success"] and item[1]["objective"] is not None and math.isfinite(float(item[1]["objective"])) and item[1]["gradient_norm"] is not None and float(item[1]["gradient_norm"]) <= GRADIENT_NORM_MAX and not item[1]["scale_boundary_hit"]]
    if not valid:
        return fits[0][0], mean, scale, {"initializations": [item[1] for item in fits], "selected_start_label": None, "fit_ok": False, "failure_reason": "no_start_met_acceptance"}, False
    best_score = min(float(item[1]["objective"]) for item in valid)
    selected = min((item for item in valid if abs(float(item[1]["objective"]) - best_score) <= PENALTY_TOLERANCE), key=lambda item: item[1]["start_label"])
    return selected[0], mean, scale, {"initializations": [item[1] for item in fits], "selected_start_label": selected[1]["start_label"], "fit_ok": True, "failure_reason": None}, True


def _select_penalty(scores: Mapping[float, float]) -> float:
    finite = [(float(penalty), float(score)) for penalty, score in scores.items() if math.isfinite(float(score))]
    if not finite:
        raise A47R7ContractError("no finite inner NLL")
    best = min(score for _, score in finite)
    return min(penalty for penalty, score in finite if abs(score - best) <= PENALTY_TOLERANCE)


def _row_digest(rows: Sequence[Row], indices: Sequence[int]) -> str:
    payload = [{"source_family_id": rows[index].source, "anonymous_cell_key": rows[index].cell, "x": [None if not math.isfinite(value) else value for value in rows[index].x]} for index in indices]
    return _sha256_json(payload)


def _fit_and_score(kind: str, rows: list[Row], train: list[int], test: list[int], inner_folds: list[tuple[list[int], list[int]]], *, columns: int) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    candidates: dict[float, float] = {}
    for penalty in PENALTIES:
        values: list[float] = []
        for inner_train, valid in inner_folds:
            imputer = fit_outer_train_median_imputer([{**{"source_family_id": rows[index].source, "anonymous_cell_key": rows[index].cell}, **{column: (rows[index].x[offset] if math.isfinite(rows[index].x[offset]) else None) for offset, column in enumerate(FEATURE_COLUMNS)}} for index in inner_train], FEATURE_COLUMNS)
            transformed_train = _transform(rows, inner_train, imputer)
            transformed_valid = _transform(rows, valid, imputer)
            combined = transformed_train + transformed_valid
            params, mean, scale, diagnostic, ok = _fit(kind, combined, list(range(len(transformed_train))), penalty, columns)
            if not ok:
                values = []
                break
            logp = _log_probs(kind, params, combined, list(range(len(transformed_train), len(combined))), mean, scale)
            if not np.all(np.isfinite(logp)):
                values = []
                break
            values.extend(float(value) for value in logp)
        candidates[penalty] = float(-sum(values) / len(values)) if values else float("inf")
    selected_penalty = _select_penalty(candidates)
    imputer = fit_outer_train_median_imputer([{**{"source_family_id": rows[index].source, "anonymous_cell_key": rows[index].cell}, **{column: (rows[index].x[offset] if math.isfinite(rows[index].x[offset]) else None) for offset, column in enumerate(FEATURE_COLUMNS)}} for index in train], FEATURE_COLUMNS)
    transformed_train = _transform(rows, train, imputer)
    transformed_test = _transform(rows, test, imputer)
    combined = transformed_train + transformed_test
    params, mean, scale, diagnostic, ok = _fit(kind, combined, list(range(len(transformed_train))), selected_penalty, columns)
    if not ok:
        return {"selected_penalty": selected_penalty, "inner_nll_by_penalty": {str(key): value for key, value in candidates.items()}, "fit_ok": False, "failure_reason": diagnostic["failure_reason"], "matrix_digest": _row_digest(combined, list(range(len(transformed_train))))}, []
    logp = _log_probs(kind, params, combined, list(range(len(transformed_train), len(combined))), mean, scale)
    if not np.all(np.isfinite(logp)):
        return {"selected_penalty": selected_penalty, "inner_nll_by_penalty": {str(key): value for key, value in candidates.items()}, "fit_ok": False, "failure_reason": "nonfinite_outer_oof_log_probability", "matrix_digest": _row_digest(combined, list(range(len(transformed_train))))}, []
    oof = [{"source_family_id": row.source, "anonymous_cell_key": row.cell, "outer_test": True, "model_log_probability": float(value), "imputer_parameter_sha256": str(imputer["parameter_sha256"])} for row, value in zip(transformed_test, logp)]
    summary = {"selected_penalty": selected_penalty, "inner_nll_by_penalty": {str(key): value for key, value in candidates.items()}, "fit_ok": True, "failure_reason": None, "fit_diagnostics": diagnostic, "model_columns": columns, "matrix_digest": _row_digest(combined, list(range(len(transformed_train)))), "imputer_parameter_sha256": str(imputer["parameter_sha256"]), "outer_oof_row_count": len(oof)}
    return summary, oof


def _run_source_model(source: str, kind: str, rows: list[Row]) -> dict[str, Any]:
    folds = _folds(rows)
    oof: list[dict[str, Any]] = []
    fold_summaries: list[dict[str, Any]] = []
    for outer, (train, test, inner) in enumerate(folds):
        model_summary, model_oof = _fit_and_score(kind, rows, train, test, inner, columns=len(MODEL_COLUMNS))
        base_summary, base_oof = _fit_and_score(kind, rows, train, test, inner, columns=0)
        if not model_summary["fit_ok"] or not base_summary["fit_ok"]:
            fold_summaries.append({"outer_fold": outer, "model": model_summary, "baseline": base_summary, "failure_reason": "paired_model_or_baseline_failure"})
            continue
        for model_row, base_row in zip(model_oof, base_oof):
            if model_row["anonymous_cell_key"] != base_row["anonymous_cell_key"]:
                raise A47R7ContractError("model and baseline OOF keys are not paired")
            oof.append({**model_row, "outer_fold": outer, "baseline_log_probability": base_row["model_log_probability"], "model": kind})
        fold_summaries.append({"outer_fold": outer, "model": model_summary, "baseline": base_summary, "failure_reason": None})
    if not oof or any(item["failure_reason"] is not None for item in fold_summaries):
        return {"status": "NA", "failure_reason": "one_or_more_outer_folds_failed", "oof_rows": oof, "folds": fold_summaries}
    model_nll = -sum(item["model_log_probability"] for item in oof) / len(oof)
    baseline_nll = -sum(item["baseline_log_probability"] for item in oof) / len(oof)
    return {"status": "complete", "oof_rows": oof, "folds": fold_summaries, "oof_row_count": len(oof), "model_nll": model_nll, "baseline_nll": baseline_nll, "delta_nll_model_minus_baseline": model_nll - baseline_nll, "interpretation": "source-within-family paired OOF diagnostic only"}


def _validate_runtime_bindings(protocol: Mapping[str, Any]) -> None:
    execution = protocol.get("execution")
    if not isinstance(execution, Mapping) or execution.get("execution_authorized") is not True:
        raise A47R7ContractError("A47R7 execution is not authorized by its own protocol")
    bindings = protocol.get("implementation_bindings")
    if not isinstance(bindings, Mapping):
        raise A47R7ContractError("implementation bindings are missing")
    if str(bindings.get("runner_sha256", "")).startswith("TO_BE_FILLED"):
        raise A47R7ContractError("runner hash is not frozen")
    receipt_path = PROJECT_ROOT / str(bindings.get("receipt_path", ""))
    if not receipt_path.is_file():
        raise A47R7ContractError("implementation lock receipt is missing")
    receipt = json.loads(receipt_path.read_text(encoding="utf-8"))
    if receipt.get("protocol_id") != protocol.get("protocol_id"):
        raise A47R7ContractError("receipt protocol identity does not match")
    if receipt.get("protocol_sha256") != _sha256(PROTOCOL_PATH):
        raise A47R7ContractError("receipt protocol hash does not match")
    if receipt.get("runner_sha256") != bindings.get("runner_sha256") or receipt.get("test_sha256") != bindings.get("test_sha256"):
        raise A47R7ContractError("receipt implementation hashes do not match protocol")
    paths = {"runner_sha256": PROJECT_ROOT / str(bindings["runner_path"]), "test_sha256": PROJECT_ROOT / str(bindings["test_path"]), "environment_sha256": PROJECT_ROOT / str(bindings["environment_path"])}
    for key, path in paths.items():
        if not path.is_file() or _sha256(path) != str(bindings[key]):
            raise A47R7ContractError(f"runtime binding drift: {path}")
    for relative, expected in dict(bindings.get("dependency_sha256", {})).items():
        path = PROJECT_ROOT / relative
        if not path.is_file() or _sha256(path) != str(expected):
            raise A47R7ContractError(f"dependency binding drift: {path}")
    for source, item in dict(protocol.get("exact_input_bindings", {})).items():
        for path_key, hash_key in (("prefix_path", "prefix_sha256"), ("endpoint_path", "endpoint_sha256")):
            path = PROJECT_ROOT / str(item[path_key])
            if not path.is_file() or _sha256(path) != str(item[hash_key]):
                raise A47R7ContractError(f"input binding drift: {source}/{path_key}")


def run(output_dir: Path | None = None) -> dict[str, Any]:
    protocol = json.loads(PROTOCOL_PATH.read_text(encoding="utf-8"))
    _validate_runtime_bindings(protocol)
    output_dir = output_dir or PROJECT_ROOT / "research/early_cycle_shift/q1_v2_outputs/a47r7_source_within_censor_aware_diagnostic_a1"
    if output_dir.exists() and any(output_dir.iterdir()):
        raise A47R7ContractError(f"refusing to overwrite output: {output_dir}")
    output_dir.mkdir(parents=True, exist_ok=True)
    (output_dir / "RUN_STARTED.json").write_text(json.dumps({"run_id": RUN_ID, "protocol_id": PROTOCOL_ID, "started_at": datetime.now(timezone.utc).isoformat(), "execution_authorized": True, "current_state_unchanged": True}, indent=2), encoding="utf-8")
    result: dict[str, Any] = {"schema_version": "lifetwin.a47r7.source_within_censor_aware.v0.1", "protocol_id": PROTOCOL_ID, "run_id": RUN_ID, "current_state_unchanged": True, "scientific_evidence_increment": 0, "source_gate_increment": 0, "comparable_family_increment": 0, "model_ready_increment": 0, "holdout_accessed": False, "tongji_accessed": False, "environment": {"python": platform.python_version(), "platform": platform.platform()}, "sources": {}}
    try:
        for source in protocol["source_scope"]:
            item = protocol["exact_input_bindings"][source]
            rows, exclusions = _load_rows(PROJECT_ROOT / item["prefix_path"], PROJECT_ROOT / item["endpoint_path"], source)
            result["sources"][source] = {"source_family_id": source, "n_at_risk": len(rows), "n_interval_events": sum(row.event for row in rows), "n_right_censored": sum(not row.event for row in rows), "exclusions": exclusions, "models": {kind: _run_source_model(source, kind, rows) for kind in MODEL_KINDS}}
        aggregate = output_dir / "aggregate_source_within_censor_aware.json"
        aggregate.write_text(json.dumps(result, indent=2, allow_nan=False), encoding="utf-8")
        report = output_dir / "diagnostic_report.md"
        lines = ["# A47R7 source-within delayed-entry interval-AFT diagnostic", "", "Post-result development-only diagnostic; no pooled, LODO, holdout, external-validation, or model-ready claim.", "", "| source | at risk | events | right censored | lognormal ΔNLL | Weibull ΔNLL |", "|---|---:|---:|---:|---:|---:|"]
        for source, item in result["sources"].items():
            deltas = [item["models"][kind].get("delta_nll_model_minus_baseline") for kind in MODEL_KINDS]
            lines.append(f"| {source} | {item['n_at_risk']} | {item['n_interval_events']} | {item['n_right_censored']} | {deltas[0] if deltas[0] is not None else 'NA'} | {deltas[1] if deltas[1] is not None else 'NA'} |")
        lines += ["", "Negative ΔNLL means lower row-pooled OOF NLL than the same-source intercept baseline. Values are not ranked across source families: A44R2 still blocks measurement/inspection interchangeability."]
        report.write_text("\n".join(lines) + "\n", encoding="utf-8")
        payloads = {"aggregate_source_within_censor_aware.json": _sha256(aggregate), "diagnostic_report.md": _sha256(report), "protocol.json": _sha256(PROTOCOL_PATH)}
        manifest = output_dir / "PAYLOAD_MANIFEST.json"
        manifest.write_text(json.dumps({"schema_version": "lifetwin.a47r7.payload_manifest.v0.1", "run_id": RUN_ID, "payloads": payloads, "scientific_evidence_increment": 0, "current_state_unchanged": True}, indent=2), encoding="utf-8")
        complete = output_dir / "COMPLETE.json"
        complete.write_text(json.dumps({"schema_version": "lifetwin.a47r7.complete.v0.1", "run_id": RUN_ID, "terminal_status": "completed_source_within_censor_aware_diagnostic", "aggregate_sha256": _sha256(aggregate), "payload_manifest_sha256": _sha256(manifest), "scientific_evidence_increment": 0, "model_ready_increment": 0, "holdout_accessed": False, "tongji_accessed": False}, indent=2), encoding="utf-8")
        return result
    except Exception as exc:
        (output_dir / "FAILED.json").write_text(json.dumps({"schema_version": "lifetwin.a47r7.failed.v0.1", "run_id": RUN_ID, "terminal_status": "failed_engineering_or_diagnostic", "exception_type": type(exc).__name__, "exception_message": str(exc), "scientific_evidence_increment": 0, "current_state_unchanged": True}, indent=2), encoding="utf-8")
        raise


__all__ = ["A47R7ContractError", "_derive_partial_features", "_fold_map", "_select_penalty", "run"]


if __name__ == "__main__":
    print(json.dumps(run(), indent=2))
