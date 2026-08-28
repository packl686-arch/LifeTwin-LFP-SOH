"""A47R5 forward source-within-family interval-AFT candidate.

A47R5 is non-current and intentionally execution-disabled.  Unlike A47R4,
its prefix loader retains cells with partial first-ten-position missingness,
derives nullable features before imputation, pools inner validation rows by
row count, isolates source-by-model failures, and verifies an external
implementation receipt before any input JSONL is opened.
"""

from __future__ import annotations

import hashlib
import json
import math
import platform
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Mapping, Sequence

import numpy as np

from lifetwin.experiments.a45r4_grid_imputation import fit_outer_train_median_imputer, transform_with_outer_train_imputer
from lifetwin.experiments.a46_source_within_family_interval_diagnostic import (
    PENALTIES,
    PROJECT_ROOT,
    Row,
    _folds,
    _iter_json_objects,
    _sha256,
)
from lifetwin.experiments.a47_interval_aft_baseline_comparison import _log_probabilities
from lifetwin.experiments.a47r4_source_within_aft_runner import _fit_with_starts


PROTOCOL_ID = "LIFETWIN_Q1_V2_1_A47R5_SOURCE_WITHIN_AFT_LOCK_20260826"
RUN_ID = "A47R5_SOURCE_WITHIN_AFT_BASELINE_DIAGNOSTIC_20260826"
FEATURE_COLUMNS = tuple(f"feature_{index}" for index in range(5))
PENALTY_TOLERANCE = 1e-12


class A47R5ContractError(ValueError):
    pass


@dataclass(frozen=True)
class PartialRow:
    source: str
    cell: str
    x: tuple[float | None, ...]
    entry: float
    left: float | None
    right: float | None
    censor: float | None
    event: bool


def _derive_partial_features(record: Mapping[str, Any]) -> tuple[float | None, ...]:
    observations = record.get("prefix_observations")
    reference = record.get("reference_capacity_Ah")
    if not isinstance(observations, list) or len(observations) < 10 or isinstance(reference, bool) or not isinstance(reference, (int, float)) or not math.isfinite(float(reference)) or float(reference) <= 0:
        raise A47R5ContractError("prefix structure/reference invalid")
    coordinates: list[float] = []
    normalized: list[float | None] = []
    for position, item in enumerate(observations[:10], start=1):
        if not isinstance(item, Mapping):
            raise A47R5ContractError("prefix observation is not a mapping")
        raw = item.get("capacity_Ah", item.get("discharge_capacity_Ah"))
        coordinates.append(float(position))
        if raw is None or isinstance(raw, bool):
            normalized.append(None)
            continue
        try:
            value = float(raw)
        except (TypeError, ValueError):
            normalized.append(None)
            continue
        normalized.append(value / float(reference) if math.isfinite(value) and value > 0 else None)
    valid = [(coordinate, value) for coordinate, value in zip(coordinates, normalized) if value is not None and math.isfinite(value)]
    first = normalized[0]
    last = normalized[9]
    feature_0 = last
    feature_1 = (last - first) if first is not None and last is not None else None
    if len(valid) >= 2:
        feature_2 = float(np.polyfit(np.asarray([item[0] for item in valid]), np.asarray([item[1] for item in valid]), 1)[0])
    else:
        feature_2 = None
    feature_3 = float(np.mean([item[1] for item in valid])) if valid else None
    feature_4 = float(len(valid))
    return (feature_0, feature_1, feature_2, feature_3, feature_4)


def _load_partial_rows(prefix_path: Path, endpoint_path: Path, source: str) -> tuple[list[PartialRow], dict[str, int]]:
    prefixes: dict[str, tuple[float | None, ...]] = {}
    excluded: dict[str, int] = {"prefix_hard_invalid": 0, "endpoint_invalid": 0, "endpoint_without_prefix": 0, "retained_partial_feature_rows": 0}
    for record in _iter_json_objects(prefix_path):
        cell = record.get("anonymous_cell_key")
        if not isinstance(cell, str):
            excluded["prefix_hard_invalid"] += 1
            continue
        try:
            features = _derive_partial_features(record)
        except A47R5ContractError:
            excluded["prefix_hard_invalid"] += 1
            continue
        prefixes[cell] = features
        if any(value is None for value in features):
            excluded["retained_partial_feature_rows"] += 1
    rows: list[PartialRow] = []
    for record in _iter_json_objects(endpoint_path):
        if record.get("endpoint_variant_id") != "primary_80" or not record.get("at_risk"):
            continue
        cell = record.get("anonymous_cell_key")
        entry = record.get("entry_remaining_coordinate")
        if not isinstance(cell, str) or cell not in prefixes or isinstance(entry, bool) or not isinstance(entry, (int, float)) or not math.isfinite(float(entry)) or float(entry) < 0:
            excluded["endpoint_without_prefix" if isinstance(cell, str) and cell not in prefixes else "endpoint_invalid"] += 1
            continue
        entry = float(entry)
        event = bool(record.get("event_observed"))
        if event:
            left = record.get("left_bound_coordinate")
            right = record.get("right_bound_coordinate")
            if not all(isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(float(value)) for value in (left, right)):
                excluded["endpoint_invalid"] += 1
                continue
            left = float(left) - 100.0
            right = float(right) - 100.0
            if not entry <= left < right or left <= 0:
                excluded["endpoint_invalid"] += 1
                continue
            rows.append(PartialRow(source, cell, prefixes[cell], entry, left, right, None, True))
        else:
            censor = record.get("right_censor_bound")
            if isinstance(censor, bool) or not isinstance(censor, (int, float)) or not math.isfinite(float(censor)):
                excluded["endpoint_invalid"] += 1
                continue
            censor = float(censor) - 100.0
            if censor <= 0 or censor < entry:
                excluded["endpoint_invalid"] += 1
                continue
            rows.append(PartialRow(source, cell, prefixes[cell], entry, None, None, censor, False))
    if not rows:
        raise A47R5ContractError(f"{source} produced no retained at-risk rows")
    return rows, excluded


def _partial_record(row: PartialRow) -> dict[str, object]:
    return {"source_family_id": row.source, "anonymous_cell_key": row.cell, **{column: value for column, value in zip(FEATURE_COLUMNS, row.x)}}


def _transform_partial_rows(rows: Sequence[PartialRow], imputer: Mapping[str, object]) -> list[Row]:
    transformed = transform_with_outer_train_imputer((_partial_record(row) for row in rows), imputer)
    output: list[Row] = []
    for original, record in zip(rows, transformed):
        values = tuple(float(record[column]) for column in FEATURE_COLUMNS)
        indicators = tuple(float(record[f"{column}__missing"]) for column in FEATURE_COLUMNS)
        output.append(Row(original.source, original.cell, values + indicators, original.entry, original.left, original.right, original.censor, original.event))
    return output


def _select_penalty(stats: Mapping[float, Mapping[str, float]]) -> float:
    finite = [(float(value["nll"]), float(penalty)) for penalty, value in stats.items() if math.isfinite(float(value["nll"])) and float(value["n"]) > 0]
    if not finite:
        raise A47R5ContractError("no finite inner row-pooled NLL")
    best = min(score for score, _ in finite)
    return min(penalty for score, penalty in finite if abs(score - best) <= PENALTY_TOLERANCE)


def _row_pooled_nll(log_probability_sum: float, n: int) -> float:
    if n <= 0 or not math.isfinite(float(log_probability_sum)):
        raise A47R5ContractError("row-pooled NLL requires a positive finite row count")
    return -float(log_probability_sum) / n


def _matrix_digest(rows: Sequence[Row], imputer: Mapping[str, object]) -> str:
    payload = [{"source": row.source, "cell": row.cell, "x": list(row.x)} for row in sorted(rows, key=lambda item: (item.source, item.cell))]
    return hashlib.sha256(json.dumps({"rows": payload, "imputer": imputer}, sort_keys=True, separators=(",", ":")).encode("utf-8")).hexdigest()


def _paired_oof_nll(rows: Sequence[Mapping[str, Any]]) -> tuple[float, float, float]:
    if not rows or len({(row.get("source_family_id"), row.get("anonymous_cell_key")) for row in rows}) != len(rows):
        raise A47R5ContractError("OOF rows must contain one unique row per cell")
    model = [float(row["model_log_probability"]) for row in rows]
    baseline = [float(row["intercept_log_probability"]) for row in rows]
    if not all(math.isfinite(value) for value in model + baseline):
        raise A47R5ContractError("paired OOF rows must be finite")
    model_nll = -sum(model) / len(model)
    baseline_nll = -sum(baseline) / len(baseline)
    return model_nll, baseline_nll, model_nll - baseline_nll


def _run_source_model(source: str, rows: list[PartialRow], kind: str) -> dict[str, Any]:
    complete_rows = [Row(row.source, row.cell, tuple(0.0 if value is None else float(value) for value in row.x), row.entry, row.left, row.right, row.censor, row.event) for row in rows]
    folds = _folds(complete_rows)
    fold_results: list[dict[str, Any]] = []
    oof_rows: list[dict[str, Any]] = []
    for outer, (train, test, inner_folds) in enumerate(folds):
        outer_imputer = fit_outer_train_median_imputer((_partial_record(rows[index]) for index in train), FEATURE_COLUMNS)
        transformed_train = _transform_partial_rows([rows[index] for index in train], outer_imputer)
        transformed_test = _transform_partial_rows([rows[index] for index in test], outer_imputer)
        combined = transformed_train + transformed_test
        train_local = list(range(len(transformed_train)))
        test_local = list(range(len(transformed_train), len(combined)))
        inner_stats: dict[float, dict[str, float]] = {}
        for penalty in PENALTIES:
            log_sum = 0.0
            n = 0
            for inner_train, valid in inner_folds:
                inner_imputer = fit_outer_train_median_imputer((_partial_record(rows[index]) for index in inner_train), FEATURE_COLUMNS)
                inner_train_rows = _transform_partial_rows([rows[index] for index in inner_train], inner_imputer)
                valid_rows = _transform_partial_rows([rows[index] for index in valid], inner_imputer)
                inner_combined = inner_train_rows + valid_rows
                params, mean, scale, _diagnostics, ok = _fit_with_starts(kind, inner_combined, list(range(len(inner_train_rows))), penalty, 10)
                if not ok:
                    raise A47R5ContractError(f"inner_fit_failure:outer={outer}:penalty={penalty}")
                values = _log_probabilities(kind, params, inner_combined, list(range(len(inner_train_rows), len(inner_combined))), mean, scale)
                if not np.all(np.isfinite(values)):
                    raise A47R5ContractError(f"inner_nonfinite_score:outer={outer}:penalty={penalty}")
                log_sum += float(np.sum(values))
                n += len(values)
            inner_stats[float(penalty)] = {"log_probability_sum": log_sum, "n": float(n), "nll": _row_pooled_nll(log_sum, n) if n else float("inf")}
        selected_penalty = _select_penalty(inner_stats)
        model_params, mean, scale, model_diag, model_ok = _fit_with_starts(kind, combined, train_local, selected_penalty, 10)
        base_params, base_mean, base_scale, base_diag, base_ok = _fit_with_starts(kind, combined, train_local, selected_penalty, 0)
        if not model_ok or not base_ok:
            raise A47R5ContractError(f"outer_fit_failure:outer={outer}")
        model_values = _log_probabilities(kind, model_params, combined, test_local, mean, scale)
        base_values = _log_probabilities(kind, base_params, combined, test_local, base_mean, base_scale)
        if not np.all(np.isfinite(model_values)) or not np.all(np.isfinite(base_values)):
            raise A47R5ContractError(f"outer_nonfinite_score:outer={outer}")
        for local_index, model_value, base_value in zip(test_local, model_values, base_values):
            row = combined[local_index]
            oof_rows.append({"source_family_id": source, "anonymous_cell_key": row.cell, "outer_fold": outer, "model_log_probability": float(model_value), "intercept_log_probability": float(base_value), "outer_imputer_sha256": str(outer_imputer["parameter_sha256"]), "outer_matrix_digest": _matrix_digest(combined, outer_imputer)})
        fold_results.append({"outer_fold": outer, "train_n": len(train), "test_n": len(test), "selected_penalty": selected_penalty, "inner_stats": {str(key): value for key, value in inner_stats.items()}, "outer_imputer_sha256": str(outer_imputer["parameter_sha256"]), "outer_matrix_digest": _matrix_digest(combined, outer_imputer), "model_fit": model_diag, "intercept_fit": base_diag, "failure_reason": None})
    model_nll, baseline_nll, delta = _paired_oof_nll(oof_rows)
    return {"status": "estimand_complete", "failure_reason": None, "outer_folds": fold_results, "oof_rows": oof_rows, "oof_row_count": len(oof_rows), "oof_model_nll": model_nll, "oof_intercept_only_nll": baseline_nll, "oof_delta_nll_model_minus_intercept": delta}


def _run_source(source: str, prefix_path: Path, endpoint_path: Path) -> dict[str, Any]:
    rows, qc = _load_partial_rows(prefix_path, endpoint_path, source)
    models: dict[str, Any] = {}
    for kind in ("lognormal", "weibull"):
        try:
            models[kind] = _run_source_model(source, rows, kind)
        except Exception as exc:  # isolate source×distribution as predeclared NA
            models[kind] = {"status": "estimand_NA", "failure_reason": f"{type(exc).__name__}: {exc}", "oof_row_count": 0, "oof_model_nll": None, "oof_intercept_only_nll": None, "oof_delta_nll_model_minus_intercept": None}
    return {"source_family_id": source, "n_at_risk": len(rows), "n_interval_events": sum(row.event for row in rows), "n_right_censored": sum(not row.event for row in rows), "qc": qc, "models": models, "interpretation": "source-within-family diagnostic only"}


def _verify_external_receipt(spec: Mapping[str, Any], *, protocol_path: Path, runner_path: Path, test_path: Path, environment_path: Path) -> None:
    execution = spec.get("execution")
    if not isinstance(execution, Mapping) or execution.get("execution_authorized") is not True:
        raise A47R5ContractError("A47R5 is a non-current candidate and cannot be executed")
    receipt_path = PROJECT_ROOT / str(spec["implementation_bindings"]["receipt_path"])
    receipt = json.loads(receipt_path.read_text(encoding="utf-8"))
    protocol_sha = _sha256(protocol_path)
    if receipt.get("protocol_sha256") != protocol_sha:
        raise A47R5ContractError("external receipt protocol hash mismatch")
    expected = {"runner_sha256": runner_path, "test_sha256": test_path, "environment_sha256": environment_path}
    for key, path in expected.items():
        if spec["implementation_bindings"].get(key) != _sha256(path):
            raise A47R5ContractError(f"protocol implementation hash mismatch: {key}")
        if receipt.get(key) != _sha256(path):
            raise A47R5ContractError(f"external receipt hash mismatch: {key}")
    for source, item in spec["exact_input_bindings"].items():
        receipt_item = receipt.get("input_bindings", {}).get(source)
        if receipt_item != item:
            raise A47R5ContractError(f"external receipt input mismatch: {source}")
        for path_key, hash_key in (("prefix_path", "prefix_sha256"), ("endpoint_path", "endpoint_sha256")):
            path = PROJECT_ROOT / str(item[path_key])
            if not path.is_file() or _sha256(path) != item[hash_key]:
                raise A47R5ContractError(f"input drift: {source}.{path_key}")


def run(output_dir: Path | None = None) -> dict[str, Any]:
    output_dir = output_dir or PROJECT_ROOT / "research/early_cycle_shift/q1_v2_outputs/a47r5_source_within_aft_diagnostic_20260826"
    protocol_path = PROJECT_ROOT / "research/early_cycle_shift/q1_protocol_v2/PROTOCOL_V2_1_AMENDMENT_A47R5_SOURCE_WITHIN_AFT_LOCK_20260826.json"
    test_path = PROJECT_ROOT / "tests/test_a47r5_source_within_aft_runner.py"
    _verify_external_receipt(json.loads(protocol_path.read_text(encoding="utf-8")), protocol_path=protocol_path, runner_path=Path(__file__), test_path=test_path, environment_path=PROJECT_ROOT / ".venv/pyvenv.cfg")
    if output_dir.exists() and any(output_dir.iterdir()):
        raise A47R5ContractError(f"refusing to overwrite output: {output_dir}")
    output_dir.mkdir(parents=True, exist_ok=True)
    spec = json.loads(protocol_path.read_text(encoding="utf-8"))
    sources = {source: _run_source(source, PROJECT_ROOT / item["prefix_path"], PROJECT_ROOT / item["endpoint_path"]) for source, item in spec["exact_input_bindings"].items()}
    result = {"schema_version": "lifetwin.a47r5.source_within_aft.v0.1", "protocol_id": PROTOCOL_ID, "run_id": RUN_ID, "current_state_unchanged": True, "scientific_evidence_increment": 0, "source_gate_increment": 0, "model_ready_increment": 0, "holdout_accessed": False, "tongji_accessed": False, "environment": {"python": platform.python_version(), "platform": platform.platform()}, "sources": sources}
    aggregate = output_dir / "aggregate_source_within_aft.json"
    aggregate.write_text(json.dumps(result, indent=2), encoding="utf-8")
    has_na = any(model["status"] == "estimand_NA" for source in sources.values() for model in source["models"].values())
    marker = output_dir / ("PARTIAL.json" if has_na else "COMPLETE.json")
    marker.write_text(json.dumps({"run_id": RUN_ID, "terminal_status": "partial_source_model_estimands" if has_na else "completed_source_within_family_diagnostic", "aggregate_sha256": _sha256(aggregate), "scientific_evidence_increment": 0, "model_ready_increment": 0, "holdout_accessed": False, "tongji_accessed": False}, indent=2), encoding="utf-8")
    return result


__all__ = ["A47R5ContractError", "PartialRow", "_derive_partial_features", "_load_partial_rows", "_select_penalty", "run"]
