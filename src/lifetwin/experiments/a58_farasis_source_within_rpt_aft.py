from __future__ import annotations

import hashlib
import math
from typing import Any, Iterable

import numpy as np
from scipy.special import log_ndtr

from lifetwin.data.farasis_rpt_prefix_a58 import (
    FEATURE_NAMES,
    FarasisRPTModelRow,
)
from lifetwin.models.survival_baselines_v2 import IntervalLogNormalAFTBaseline


SOURCE_FAMILY_ID = "FARASIS_COMMERCIAL_NMC"
PENALTIES = (0.0, 0.001, 0.01)
FOLD_COUNT = 5
TIE_TOLERANCE = 1e-12


class A58ModelError(RuntimeError):
    pass


def _digest(key: str, purpose: str) -> bytes:
    return hashlib.sha256(f"A58|{purpose}|{key}".encode("utf-8")).digest()


def hash_sort_round_robin(keys: Iterable[str], *, purpose: str, fold_count: int) -> dict[str, int]:
    unique = sorted(set(keys))
    if len(unique) < fold_count:
        raise A58ModelError("not enough unique cells for requested folds")
    ordered = sorted(unique, key=lambda key: _digest(key, purpose))
    return {key: index % fold_count for index, key in enumerate(ordered)}


def nested_folds(rows: list[FarasisRPTModelRow]) -> list[dict[str, Any]]:
    keys = [row.anonymous_cell_key for row in rows]
    outer_map = hash_sort_round_robin(keys, purpose="outer", fold_count=FOLD_COUNT)
    folds: list[dict[str, Any]] = []
    for outer in range(FOLD_COUNT):
        test = [index for index, key in enumerate(keys) if outer_map[key] == outer]
        train = [index for index in range(len(rows)) if index not in set(test)]
        inner_keys = [keys[index] for index in train]
        inner_map = hash_sort_round_robin(
            inner_keys, purpose=f"inner:{outer}", fold_count=FOLD_COUNT
        )
        inner: list[dict[str, list[int]]] = []
        for inner_fold in range(FOLD_COUNT):
            valid = [index for index in train if inner_map[keys[index]] == inner_fold]
            inner_train = [index for index in train if index not in set(valid)]
            if not valid or not inner_train:
                raise A58ModelError("inner fold is empty")
            inner.append({"train": inner_train, "valid": valid})
        folds.append({"outer": outer, "train": train, "test": test, "inner": inner})
    return folds


def _arrays(rows: list[FarasisRPTModelRow], indices: list[int], use_features: bool) -> tuple[np.ndarray, list[float], list[float | None], list[str]]:
    matrix = np.asarray(
        [rows[index].features if use_features else (0.0,) for index in indices],
        dtype=float,
    )
    left = [0.0 if rows[index].event_observed and rows[index].left is None else rows[index].left for index in indices]
    right = [rows[index].right for index in indices]
    censor = [rows[index].censor for index in indices]
    types = ["interval" if rows[index].event_observed else "right" for index in indices]
    observed_left = [float(value) if value is not None else float(censor_value) for value, censor_value in zip(left, censor, strict=True)]
    if any(not math.isfinite(value) or value < 0.0 for value in observed_left):
        raise A58ModelError("endpoint left/censor bound is not finite")
    return matrix, observed_left, right if any(value is not None for value in right) else censor, types


def _fit(rows: list[FarasisRPTModelRow], indices: list[int], penalty: float, use_features: bool) -> IntervalLogNormalAFTBaseline:
    matrix, left, right_or_censor, types = _arrays(rows, indices, use_features)
    return IntervalLogNormalAFTBaseline(l2_penalty=penalty, n_starts=3).fit(
        matrix,
        left,
        right_bound_coordinate=right_or_censor,
        censor_type=types,
        entry_bound_coordinate=np.zeros(len(indices), dtype=float),
    )


def _log_diff(a: float, b: float) -> float:
    if b > a + 1e-12:
        raise A58ModelError("survival increased across event interval")
    if not math.isfinite(a) or not math.isfinite(b):
        return float("-inf")
    # Keep a deterministic probability floor when both survival values are
    # numerically indistinguishable in the extreme tail.  This mirrors the
    # survival-model module's explicit floor and prevents a serialization
    # failure from being mistaken for a scientific fit.
    ratio = min(math.exp(min(0.0, b - a)), 1.0 - 1e-15)
    return a + math.log1p(-ratio)


def _log_probability(
    model: IntervalLogNormalAFTBaseline,
    row: FarasisRPTModelRow,
    *,
    use_features: bool,
) -> float:
    values = row.features if use_features else (0.0,)
    x = np.asarray(values, dtype=float)
    location = float(model.intercept_ + np.dot(x, model.coef_))
    sigma = float(model.sigma_)
    if not math.isfinite(location) or not math.isfinite(sigma) or sigma <= 0.0:
        return float("-inf")

    def log_survival(time: float) -> float:
        if time <= 0.0:
            return 0.0
        return float(log_ndtr(-(math.log(time) - location) / sigma))

    if row.event_observed:
        if row.left is None or row.right is None:
            raise A58ModelError("event row is missing interval bounds")
        return _log_diff(log_survival(row.left), log_survival(row.right))
    if row.censor is None:
        raise A58ModelError("censored row is missing censor bound")
    return log_survival(row.censor)


def _row_pooled_nll(
    model: IntervalLogNormalAFTBaseline,
    rows: list[FarasisRPTModelRow],
    indices: list[int],
    *,
    use_features: bool,
) -> tuple[float, list[float]]:
    logp = [_log_probability(model, rows[index], use_features=use_features) for index in indices]
    if not logp or not np.isfinite(logp).all():
        raise A58ModelError("non-finite row log probability")
    return float(-sum(logp) / len(logp)), logp


def _select_penalty(rows: list[FarasisRPTModelRow], inner: list[dict[str, list[int]]], use_features: bool) -> tuple[float, dict[str, float]]:
    scores: dict[str, float] = {}
    for penalty in PENALTIES:
        total = 0.0
        count = 0
        try:
            for split in inner:
                fitted = _fit(rows, split["train"], penalty, use_features)
                _nll, logp = _row_pooled_nll(fitted, rows, split["valid"], use_features=use_features)
                total += -sum(logp)
                count += len(logp)
            scores[str(penalty)] = total / count if count else float("inf")
        except (A58ModelError, ValueError, FloatingPointError, RuntimeError):
            scores[str(penalty)] = float("inf")
    finite = [(float(key), value) for key, value in scores.items() if math.isfinite(value)]
    if not finite:
        raise A58ModelError("no finite inner NLL")
    best_score = min(value for _penalty, value in finite)
    candidates = [penalty for penalty, value in finite if abs(value - best_score) <= TIE_TOLERANCE]
    selected = min(candidates)
    return selected, scores


def run_source(rows: list[FarasisRPTModelRow]) -> dict[str, Any]:
    folds = nested_folds(rows)
    fold_results: list[dict[str, Any]] = []
    oof: list[dict[str, Any]] = []
    for fold in folds:
        selected, model_inner = _select_penalty(rows, fold["inner"], True)
        baseline_selected, baseline_inner = _select_penalty(rows, fold["inner"], False)
        model = _fit(rows, fold["train"], selected, True)
        baseline = _fit(rows, fold["train"], baseline_selected, False)
        model_nll, _ = _row_pooled_nll(model, rows, fold["test"], use_features=True)
        baseline_nll, _ = _row_pooled_nll(baseline, rows, fold["test"], use_features=False)
        for index in fold["test"]:
            model_logp = _log_probability(model, rows[index], use_features=True)
            baseline_logp = _log_probability(baseline, rows[index], use_features=False)
            if not math.isfinite(model_logp) or not math.isfinite(baseline_logp):
                raise A58ModelError("non-finite paired OOF log probability")
            oof.append({
                "source_family_id": rows[index].source_family_id,
                "anonymous_cell_key": rows[index].anonymous_cell_key,
                "outer_fold": fold["outer"],
                "model_log_probability": model_logp,
                "baseline_log_probability": baseline_logp,
                "delta_log_probability_model_minus_baseline": model_logp - baseline_logp,
            })
        fold_results.append({
            "outer_fold": fold["outer"],
            "train_n": len(fold["train"]),
            "test_n": len(fold["test"]),
            "selected_penalty": selected,
            "baseline_selected_penalty": baseline_selected,
            "inner_model_nll_by_penalty": model_inner,
            "inner_baseline_nll_by_penalty": baseline_inner,
            "model_nll": model_nll,
            "baseline_nll": baseline_nll,
            "delta_nll_model_minus_baseline": model_nll - baseline_nll,
            "model_fit_diagnostics": dict(model.fit_summary_.details),
            "baseline_fit_diagnostics": dict(baseline.fit_summary_.details),
        })
    model_values = [row["model_log_probability"] for row in oof]
    baseline_values = [row["baseline_log_probability"] for row in oof]
    model_nll = -sum(model_values) / len(model_values)
    baseline_nll = -sum(baseline_values) / len(baseline_values)
    return {
        "status": "complete",
        "source_family_id": SOURCE_FAMILY_ID,
        "feature_names": list(FEATURE_NAMES),
        "row_count": len(rows),
        "event_count": sum(row.event_observed for row in rows),
        "right_censored_count": sum(not row.event_observed for row in rows),
        "model_nll": model_nll,
        "baseline_nll": baseline_nll,
        "delta_nll_model_minus_baseline": model_nll - baseline_nll,
        "model_better_fraction": sum(row["model_log_probability"] > row["baseline_log_probability"] for row in oof) / len(oof),
        "folds": fold_results,
        "oof_rows": oof,
        "interpretation": "post-result source-within-family diagnostic only; not pooled, LODO, holdout, external validation, or current model-ready evidence",
    }


__all__ = ["run_source", "nested_folds", "hash_sort_round_robin"]
