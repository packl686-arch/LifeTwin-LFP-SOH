"""A59R1 full-prefix trajectory efficacy diagnostic.

This module compares a fixed five-feature trajectory-shape representation built
from positions 1--100 with the already frozen first-ten-position representation
and an intercept-only interval model.  It is deliberately source-within-family:
the A44R2 comparability gate remains closed, so this run cannot create pooled,
LODO, holdout, or current model-ready evidence.

The implementation reads only the two previously released development JSONL
artifacts per source.  Endpoint rows are interval/right-censored and are scored
with the delayed-entry interval likelihood.  All fold assignment and penalty
selection are deterministic and row-pooled inside the inner folds.
"""

from __future__ import annotations

from dataclasses import dataclass
import hashlib
import json
import math
from pathlib import Path
from typing import Any, Iterable

import numpy as np
from scipy.special import log_ndtr

from lifetwin.models.survival_baselines_v2 import (
    IntervalLogNormalAFTBaseline,
    _log_probability_difference,
)


PROJECT_ROOT = Path(__file__).resolve().parents[3]
PROTOCOL_PATH = PROJECT_ROOT / (
    "research/early_cycle_shift/q1_protocol_v2/"
    "PROTOCOL_V2_1_AMENDMENT_A59R1_TRAJECTORY_SOURCE_WITHIN_EFFICACY_20260827.json"
)
LOCK_PATH = PROJECT_ROOT / (
    "research/early_cycle_shift/q1_protocol_v2/"
    "A59R1_TRAJECTORY_SOURCE_WITHIN_EFFICACY_IMPLEMENTATION_LOCK_20260827.json"
)
PROTOCOL_ID = "LIFETWIN_Q1_V2_1_A59R1_TRAJECTORY_SOURCE_WITHIN_EFFICACY_20260827"
RUN_ID = "A59R1_TRAJECTORY_SOURCE_WITHIN_EFFICACY_A1_20260827"
LANDMARK = 100.0
FOLD_COUNT = 5
PENALTIES = (0.0, 0.01, 0.1, 1.0)
TIE_TOLERANCE = 1e-12

EARLY_FEATURE_NAMES = (
    "early10_capacity_norm_pos_10",
    "early10_capacity_norm_delta_01_to_10",
    "early10_capacity_norm_slope_01_to_10",
    "early10_capacity_norm_mean_01_to_10",
    "early10_valid_count_01_to_10",
)
TRAJECTORY_FEATURE_NAMES = (
    "trajectory_capacity_norm_pos_10",
    "trajectory_capacity_norm_pos_50",
    "trajectory_capacity_norm_pos_100",
    "trajectory_capacity_norm_slope_01_to_100",
    "trajectory_capacity_norm_curvature_early_late",
)


class A59ContractError(ValueError):
    """Raised when a frozen A59R1 input or result contract is violated."""


class A59ModelError(RuntimeError):
    """Raised when a predeclared source/model fit is not estimable."""


@dataclass(frozen=True)
class Row:
    source: str
    cell: str
    early_features: tuple[float, ...]
    trajectory_features: tuple[float, ...]
    entry: float
    left: float | None
    right: float | None
    censor: float | None
    event: bool


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def iter_json_objects(path: Path) -> Iterable[dict[str, Any]]:
    """Parse concatenated or line-delimited JSON objects without coercion."""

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
            raise A59ContractError(f"{path} contains a non-object record")
        yield value


def _finite(value: Any, *, name: str) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise A59ContractError(f"{name} must be a JSON number")
    result = float(value)
    if not math.isfinite(result):
        raise A59ContractError(f"{name} must be finite")
    return result


def _capacity(item: dict[str, Any], *, position: int) -> float:
    for key in ("capacity_Ah", "discharge_capacity_Ah"):
        if key in item:
            value = _finite(item[key], name=f"capacity[{position}]")
            if value <= 0.0:
                raise A59ContractError(f"capacity[{position}] must be positive")
            return value
    raise A59ContractError(f"capacity[{position}] is missing")


def _linear_slope(values: np.ndarray, start: int, stop: int) -> float:
    x = np.arange(start, stop + 1, dtype=float)
    y = values[start - 1 : stop]
    slope = float(np.polyfit(x, y, 1)[0])
    if not math.isfinite(slope):
        raise A59ContractError("trajectory slope is not finite")
    return slope


def _prefix_features(record: dict[str, Any], *, source: str) -> tuple[tuple[float, ...], tuple[float, ...]]:
    if record.get("source_family_id") != source:
        raise A59ContractError("prefix source_family_id does not equal bound source")
    cell = record.get("anonymous_cell_key")
    if not isinstance(cell, str) or not cell:
        raise A59ContractError("prefix anonymous_cell_key is missing")
    observations = record.get("prefix_observations")
    if not isinstance(observations, list) or len(observations) != 100:
        raise A59ContractError("prefix must contain exactly positions 1 through 100")
    values = np.asarray(
        [
            _capacity(item, position=position)
            for position, item in enumerate(observations, start=1)
            if isinstance(item, dict)
        ],
        dtype=float,
    )
    if len(values) != 100:
        raise A59ContractError("every prefix observation must be a mapping")
    coordinates = []
    for position, item in enumerate(observations, start=1):
        if not isinstance(item, dict):
            raise A59ContractError("every prefix observation must be a mapping")
        coordinate = item.get("coordinate")
        if isinstance(coordinate, bool) or not isinstance(coordinate, int) or coordinate != position:
            raise A59ContractError("prefix coordinates must be exact 1..100")
        coordinates.append(coordinate)
    if coordinates != list(range(1, 101)):
        raise A59ContractError("prefix coordinate sequence is not exact")
    reference = _finite(record.get("reference_capacity_Ah"), name="reference_capacity_Ah")
    if reference <= 0.0:
        raise A59ContractError("reference_capacity_Ah must be positive")
    normalized = values / reference
    if not np.isfinite(normalized).all():
        raise A59ContractError("normalized prefix is not finite")
    early = (
        float(normalized[9]),
        float(normalized[9] - normalized[0]),
        _linear_slope(normalized, 1, 10),
        float(np.mean(normalized[:10])),
        10.0,
    )
    trajectory = (
        float(normalized[9]),
        float(normalized[49]),
        float(normalized[99]),
        _linear_slope(normalized, 1, 100),
        _linear_slope(normalized, 51, 100) - _linear_slope(normalized, 1, 50),
    )
    if not all(math.isfinite(value) for value in (*early, *trajectory)):
        raise A59ContractError("prefix feature vector is not finite")
    return early, trajectory


def load_rows(prefix_path: Path, endpoint_path: Path, source: str) -> tuple[list[Row], dict[str, int]]:
    prefixes: dict[str, tuple[tuple[float, ...], tuple[float, ...]]] = {}
    for record in iter_json_objects(prefix_path):
        cell = record.get("anonymous_cell_key")
        if not isinstance(cell, str) or not cell or cell in prefixes:
            raise A59ContractError("prefix identity missing, invalid, or duplicated")
        prefixes[cell] = _prefix_features(record, source=source)

    endpoints: dict[str, dict[str, Any]] = {}
    non_primary = 0
    for record in iter_json_objects(endpoint_path):
        if record.get("source_family_id") != source:
            raise A59ContractError("endpoint source_family_id does not equal bound source")
        if record.get("endpoint_variant_id") != "primary_80":
            non_primary += 1
            continue
        cell = record.get("anonymous_cell_key")
        if not isinstance(cell, str) or not cell or cell in endpoints:
            raise A59ContractError("primary endpoint identity missing, invalid, or duplicated")
        if not isinstance(record.get("at_risk"), bool) or not isinstance(record.get("event_observed"), bool):
            raise A59ContractError("endpoint booleans must be strict JSON booleans")
        endpoints[cell] = record
    if set(prefixes) != set(endpoints):
        raise A59ContractError("prefix and primary endpoint identity sets differ")

    rows: list[Row] = []
    excluded_not_risk = 0
    for cell, endpoint in endpoints.items():
        if endpoint["at_risk"] is not True:
            excluded_not_risk += 1
            continue
        entry = _finite(endpoint.get("entry_remaining_coordinate"), name="entry_remaining_coordinate")
        if entry < 0.0:
            raise A59ContractError("entry coordinate must be non-negative")
        event = endpoint["event_observed"]
        if event:
            left_abs = _finite(endpoint.get("left_bound_coordinate"), name="left_bound_coordinate")
            right_abs = _finite(endpoint.get("right_bound_coordinate"), name="right_bound_coordinate")
            left = max(entry, left_abs - LANDMARK)
            right = right_abs - LANDMARK
            if not (right > left and right > 0.0):
                raise A59ContractError("event interval is not identifiable after entry")
            rows.append(Row(source, cell, *prefixes[cell], entry, left, right, None, True))
        else:
            censor_abs = _finite(endpoint.get("right_censor_bound"), name="right_censor_bound")
            censor = censor_abs - LANDMARK
            if not (censor >= entry and censor > 0.0):
                raise A59ContractError("right-censor bound is not after entry")
            rows.append(Row(source, cell, *prefixes[cell], entry, None, None, censor, False))
    if not rows:
        raise A59ContractError(f"{source} produced no at-risk rows")
    return rows, {"prefix_count": len(prefixes), "primary_endpoint_count": len(endpoints), "non_primary_endpoint_count": non_primary, "not_at_risk_count": excluded_not_risk}


def _fold_digest(key: str, purpose: str, source: str) -> bytes:
    return hashlib.sha256(f"A59R1|{purpose}|{source}|{key}".encode("utf-8")).digest()


def _assign(keys: Iterable[str], *, purpose: str, source: str, count: int) -> dict[str, int]:
    unique = sorted(set(keys))
    if len(unique) < count:
        raise A59ModelError("not enough unique cells for requested folds")
    ordered = sorted(unique, key=lambda key: _fold_digest(key, purpose, source))
    return {key: index % count for index, key in enumerate(ordered)}


def nested_folds(rows: list[Row]) -> list[dict[str, Any]]:
    keys = [row.cell for row in rows]
    source = rows[0].source
    outer_map = _assign(keys, purpose="outer", source=source, count=FOLD_COUNT)
    folds: list[dict[str, Any]] = []
    for outer in range(FOLD_COUNT):
        test = [index for index, key in enumerate(keys) if outer_map[key] == outer]
        train = [index for index in range(len(rows)) if index not in set(test)]
        inner_map = _assign((keys[index] for index in train), purpose=f"inner:{outer}", source=source, count=FOLD_COUNT)
        inner: list[dict[str, list[int]]] = []
        for inner_fold in range(FOLD_COUNT):
            valid = [index for index in train if inner_map[keys[index]] == inner_fold]
            inner_train = [index for index in train if index not in set(valid)]
            if not valid or not inner_train:
                raise A59ModelError("inner fold is empty")
            inner.append({"train": inner_train, "valid": valid})
        folds.append({"outer": outer, "train": train, "test": test, "inner": inner})
    return folds


def _matrix(rows: list[Row], indices: list[int], kind: str) -> np.ndarray:
    if kind == "trajectory":
        values = [rows[index].trajectory_features for index in indices]
    elif kind == "early10":
        values = [rows[index].early_features for index in indices]
    elif kind == "intercept":
        values = [(0.0,) for _ in indices]
    else:
        raise A59ModelError(f"unknown feature kind: {kind}")
    return np.asarray(values, dtype=float)


def _fit(rows: list[Row], indices: list[int], kind: str, penalty: float) -> IntervalLogNormalAFTBaseline:
    matrix = _matrix(rows, indices, kind)
    left: list[float] = []
    right: list[float | None] = []
    censor_type: list[str] = []
    entry: list[float] = []
    for index in indices:
        row = rows[index]
        entry.append(row.entry)
        if row.event:
            assert row.left is not None and row.right is not None
            left.append(row.left)
            right.append(row.right)
            censor_type.append("interval")
        else:
            assert row.censor is not None
            left.append(row.censor)
            right.append(None)
            censor_type.append("right")
    model = IntervalLogNormalAFTBaseline(l2_penalty=penalty, n_starts=3)
    return model.fit(matrix, left, right_bound_coordinate=right, censor_type=censor_type, entry_bound_coordinate=entry)


def _log_survival(model: IntervalLogNormalAFTBaseline, x: np.ndarray, time: float) -> float:
    location = float(model.intercept_ + np.dot(x, model.coef_))
    sigma = float(model.sigma_)
    if not math.isfinite(location) or not math.isfinite(sigma) or sigma <= 0.0:
        return float("-inf")
    if time <= 0.0:
        return 0.0
    z = (math.log(time) - location) / sigma
    return float(log_ndtr(-z))


def _log_probability(model: IntervalLogNormalAFTBaseline, row: Row, kind: str) -> float:
    x = _matrix([row], [0], kind)[0]
    entry_log = _log_survival(model, x, row.entry)
    if not math.isfinite(entry_log):
        return float("-inf")
    if row.event:
        assert row.left is not None and row.right is not None
        lower = max(row.entry, row.left)
        larger = _log_survival(model, x, lower)
        smaller = _log_survival(model, x, row.right)
        if not math.isfinite(larger) or not math.isfinite(smaller):
            return float("-inf")
        try:
            return float(_log_probability_difference(np.asarray([larger]), np.asarray([smaller]))[0] - entry_log)
        except FloatingPointError:
            return float("-inf")
    assert row.censor is not None
    censor_log = _log_survival(model, x, row.censor)
    return float(censor_log - entry_log) if math.isfinite(censor_log) else float("-inf")


def _score(model: IntervalLogNormalAFTBaseline, rows: list[Row], indices: list[int], kind: str) -> tuple[float, list[float]]:
    logp = [_log_probability(model, rows[index], kind) for index in indices]
    if not logp or not np.isfinite(logp).all():
        raise A59ModelError("non-finite row log probability")
    return float(-sum(logp) / len(logp)), logp


def _select_penalty(rows: list[Row], inner: list[dict[str, list[int]]], kind: str) -> tuple[float, dict[str, float]]:
    scores: dict[str, float] = {}
    for penalty in PENALTIES:
        total = 0.0
        n = 0
        try:
            for split in inner:
                fitted = _fit(rows, split["train"], kind, penalty)
                _score_value, logp = _score(fitted, rows, split["valid"], kind)
                total += -sum(logp)
                n += len(logp)
            score = total / n if n else float("inf")
        except (A59ModelError, ValueError, FloatingPointError, RuntimeError):
            score = float("inf")
        scores[str(penalty)] = score
    finite = [(float(key), value) for key, value in scores.items() if math.isfinite(value)]
    if not finite:
        raise A59ModelError(f"no finite inner NLL for {kind}")
    best = min(value for _penalty, value in finite)
    candidates = [penalty for penalty, value in finite if abs(value - best) <= TIE_TOLERANCE]
    return min(candidates), scores


def _fit_kind(rows: list[Row], folds: list[dict[str, Any]], kind: str) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    fold_results: list[dict[str, Any]] = []
    oof: list[dict[str, Any]] = []
    for fold in folds:
        if kind == "intercept":
            selected = 0.0
            inner_scores = {str(value): 0.0 for value in PENALTIES}
        else:
            selected, inner_scores = _select_penalty(rows, fold["inner"], kind)
        fitted = _fit(rows, fold["train"], kind, selected)
        score, logp = _score(fitted, rows, fold["test"], kind)
        for index, probability in zip(fold["test"], logp, strict=True):
            oof.append({"source_family_id": rows[index].source, "anonymous_cell_key": rows[index].cell, "outer_fold": fold["outer"], "model_kind": kind, "log_probability": float(probability)})
        diagnostics = dict(fitted.fit_summary_.details)
        fold_results.append({"outer_fold": fold["outer"], "train_n": len(fold["train"]), "test_n": len(fold["test"]), "selected_penalty": selected, "inner_nll_by_penalty": inner_scores, "test_nll": score, "fit_diagnostics": diagnostics})
    nll = -sum(row["log_probability"] for row in oof) / len(oof)
    return {"status": "complete", "feature_kind": kind, "row_count": len(oof), "oof_nll": float(nll), "folds": fold_results}, oof


def run_source(rows: list[Row], qc: dict[str, int]) -> dict[str, Any]:
    folds = nested_folds(rows)
    trajectory, trajectory_oof = _fit_kind(rows, folds, "trajectory")
    early, early_oof = _fit_kind(rows, folds, "early10")
    intercept, intercept_oof = _fit_kind(rows, folds, "intercept")
    by_cell: dict[str, dict[str, float]] = {}
    for record in (*trajectory_oof, *early_oof, *intercept_oof):
        by_cell.setdefault(record["anonymous_cell_key"], {})[record["model_kind"]] = record["log_probability"]
    paired = []
    for cell, values in sorted(by_cell.items()):
        if set(values) != {"trajectory", "early10", "intercept"}:
            raise A59ModelError("OOF comparison is not paired by cell")
        paired.append({"anonymous_cell_key": cell, "trajectory_minus_early10_logp": values["trajectory"] - values["early10"], "trajectory_minus_intercept_logp": values["trajectory"] - values["intercept"], "early10_minus_intercept_logp": values["early10"] - values["intercept"]})
    all_oof = sorted(
        (*trajectory_oof, *early_oof, *intercept_oof),
        key=lambda item: (item["anonymous_cell_key"], item["model_kind"]),
    )
    return {"source_family_id": rows[0].source, "n_at_risk": len(rows), "n_interval_events": sum(row.event for row in rows), "n_right_censored": sum(not row.event for row in rows), "delayed_entry_n": sum(row.entry > 0 for row in rows), "interval_width_median": float(np.median([row.right - row.left for row in rows if row.event and row.left is not None and row.right is not None])), "qc": qc, "trajectory": trajectory, "early10": early, "intercept": intercept, "paired_oof": paired, "oof_rows": all_oof, "trajectory_minus_early10_delta_nll": float(trajectory["oof_nll"] - early["oof_nll"]), "trajectory_minus_intercept_delta_nll": float(trajectory["oof_nll"] - intercept["oof_nll"]), "early10_minus_intercept_delta_nll": float(early["oof_nll"] - intercept["oof_nll"]), "interpretation": "source-within-family development-only trajectory-shape diagnostic; not pooled, LODO, holdout, external validation, or current model-ready evidence"}


def feature_records(rows: list[Row]) -> list[dict[str, Any]]:
    records = []
    for row in sorted(rows, key=lambda item: item.cell):
        records.append({"source_family_id": row.source, "anonymous_cell_key": row.cell, "early10_feature_names": list(EARLY_FEATURE_NAMES), "early10_features": list(row.early_features), "trajectory_feature_names": list(TRAJECTORY_FEATURE_NAMES), "trajectory_features": list(row.trajectory_features), "prefix_positions_used": [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 50, 100], "endpoint_or_suffix_values_exported": False})
    return records


__all__ = ["A59ContractError", "A59ModelError", "EARLY_FEATURE_NAMES", "TRAJECTORY_FEATURE_NAMES", "Row", "feature_records", "iter_json_objects", "load_rows", "run_source", "sha256"]
