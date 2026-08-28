"""A60 source-within strong survival-baseline comparison.

This forward, post-result diagnostic reuses the complete-prefix eligibility and
feature definitions from A59R2, then compares log-normal and Weibull interval
AFT fits under the same delayed-entry likelihood and nested cell-wise folds.
It is deliberately not a pooled/LODO/model-ready experiment.
"""

from __future__ import annotations

import math
from typing import Any

import numpy as np
from scipy.special import log_ndtr

from lifetwin.experiments.a59_trajectory_source_within_efficacy import (
    A59ModelError,
    Row,
    _log_probability_difference,
    _matrix,
    nested_folds,
)
from lifetwin.experiments.a59r2_trajectory_source_within_efficacy import (
    EARLY_FEATURE_NAMES,
    TRAJECTORY_FEATURE_NAMES,
    feature_records,
    iter_json_objects,
    load_rows,
    sha256,
)
from lifetwin.models.survival_baselines_v2 import (
    IntervalLogNormalAFTBaseline,
    IntervalWeibullAFTBaseline,
)


PENALTIES = (0.0, 0.01, 0.1, 1.0)
TIE_TOLERANCE = 1e-12
DISTRIBUTIONS = ("lognormal", "weibull")
KINDS = ("trajectory", "early10", "intercept")


def _fit(rows: list[Row], indices: list[int], kind: str, distribution: str, penalty: float) -> Any:
    matrix = _matrix(rows, indices, kind)
    left: list[float] = []
    right: list[float | None] = []
    censor: list[str] = []
    entry: list[float] = []
    for index in indices:
        row = rows[index]
        entry.append(row.entry)
        if row.event:
            assert row.left is not None and row.right is not None
            left.append(row.left)
            right.append(row.right)
            censor.append("interval")
        else:
            assert row.censor is not None
            left.append(row.censor)
            right.append(None)
            censor.append("right")
    klass = IntervalLogNormalAFTBaseline if distribution == "lognormal" else IntervalWeibullAFTBaseline
    return klass(l2_penalty=penalty, n_starts=3).fit(
        matrix,
        left,
        right_bound_coordinate=right,
        censor_type=censor,
        entry_bound_coordinate=entry,
    )


def _log_survival(model: Any, x: np.ndarray, time: float, distribution: str) -> float:
    if time <= 0.0:
        return 0.0
    location = float(model.intercept_ + np.dot(x, model.coef_))
    if distribution == "lognormal":
        sigma = float(model.sigma_)
        if not math.isfinite(location) or not math.isfinite(sigma) or sigma <= 0.0:
            return float("-inf")
        return float(log_ndtr(-((math.log(time) - location) / sigma)))
    shape = float(model.shape_)
    if not math.isfinite(location) or not math.isfinite(shape) or shape <= 0.0:
        return float("-inf")
    exponent = shape * (math.log(time) - location)
    if exponent > 700.0:
        return float("-inf")
    return float(-math.exp(exponent))


def _lognormal_survival(model: Any, x: np.ndarray, time: float) -> float:
    if time <= 0.0:
        return 0.0
    location = float(model.intercept_ + np.dot(x, model.coef_))
    sigma = float(model.sigma_)
    if not math.isfinite(location) or not math.isfinite(sigma) or sigma <= 0.0:
        return float("-inf")
    z = (math.log(time) - location) / sigma
    return float(log_ndtr(-z))


def _log_probability(model: Any, row: Row, kind: str, distribution: str) -> float:
    x = _matrix([row], [0], kind)[0]
    survival = _lognormal_survival if distribution == "lognormal" else lambda m, z, t: _log_survival(m, z, t, distribution)
    entry_log = survival(model, x, row.entry)
    if not math.isfinite(entry_log):
        return float("-inf")
    if row.event:
        assert row.left is not None and row.right is not None
        lower = max(row.entry, row.left)
        larger = survival(model, x, lower)
        smaller = survival(model, x, row.right)
        if not math.isfinite(larger) or not math.isfinite(smaller):
            return float("-inf")
        try:
            return float(_log_probability_difference(np.asarray([larger]), np.asarray([smaller]))[0] - entry_log)
        except FloatingPointError:
            return float("-inf")
    assert row.censor is not None
    censor_log = survival(model, x, row.censor)
    return float(censor_log - entry_log) if math.isfinite(censor_log) else float("-inf")


def _score(model: Any, rows: list[Row], indices: list[int], kind: str, distribution: str) -> tuple[float, list[float]]:
    values = [_log_probability(model, rows[index], kind, distribution) for index in indices]
    if not values or not np.isfinite(values).all():
        raise A59ModelError(f"non-finite {distribution} log probability")
    return float(-sum(values) / len(values)), values


def _select(rows: list[Row], inner: list[dict[str, list[int]]], kind: str, distribution: str) -> tuple[float, dict[str, float]]:
    scores: dict[str, float] = {}
    for penalty in PENALTIES:
        total = 0.0
        count = 0
        try:
            for split in inner:
                model = _fit(rows, split["train"], kind, distribution, penalty)
                _score_value, values = _score(model, rows, split["valid"], kind, distribution)
                total += -sum(values)
                count += len(values)
            scores[str(penalty)] = total / count if count else float("inf")
        except (A59ModelError, ValueError, FloatingPointError, RuntimeError, OverflowError):
            scores[str(penalty)] = float("inf")
    finite = [(float(key), value) for key, value in scores.items() if math.isfinite(value)]
    if not finite:
        raise A59ModelError(f"no finite inner NLL for {distribution}/{kind}")
    best = min(value for _penalty, value in finite)
    candidates = [penalty for penalty, value in finite if abs(value - best) <= TIE_TOLERANCE]
    return min(candidates), scores


def _fit_kind(rows: list[Row], folds: list[dict[str, Any]], kind: str, distribution: str) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    output: list[dict[str, Any]] = []
    oof: list[dict[str, Any]] = []
    for fold in folds:
        selected, inner_scores = (0.0, {str(value): 0.0 for value in PENALTIES}) if kind == "intercept" else _select(rows, fold["inner"], kind, distribution)
        model = _fit(rows, fold["train"], kind, distribution, selected)
        score, values = _score(model, rows, fold["test"], kind, distribution)
        for index, log_probability in zip(fold["test"], values, strict=True):
            oof.append({"source_family_id": rows[index].source, "anonymous_cell_key": rows[index].cell, "outer_fold": fold["outer"], "distribution": distribution, "model_kind": kind, "log_probability": float(log_probability)})
        output.append({"outer_fold": fold["outer"], "train_n": len(fold["train"]), "test_n": len(fold["test"]), "selected_penalty": selected, "inner_nll_by_penalty": inner_scores, "test_nll": score, "fit_diagnostics": model.fit_summary_.details})
    nll = -sum(item["log_probability"] for item in oof) / len(oof)
    return {"status": "complete", "distribution": distribution, "feature_kind": kind, "row_count": len(oof), "oof_nll": float(nll), "folds": output, "oof_rows": oof}, oof


def run_source(rows: list[Row], qc: dict[str, Any]) -> dict[str, Any]:
    folds = nested_folds(rows)
    models: dict[str, Any] = {}
    all_oof: list[dict[str, Any]] = []
    for distribution in DISTRIBUTIONS:
        for kind in KINDS:
            result, oof = _fit_kind(rows, folds, kind, distribution)
            models[f"{distribution}/{kind}"] = result
            all_oof.extend(oof)
    paired: list[dict[str, Any]] = []
    by_key: dict[tuple[str, str], dict[str, float]] = {}
    for item in all_oof:
        by_key.setdefault((item["distribution"], item["anonymous_cell_key"]), {})[item["model_kind"]] = item["log_probability"]
    for (distribution, cell), values in sorted(by_key.items()):
        if set(values) != set(KINDS):
            raise A59ModelError("strong-baseline OOF rows are not paired")
        paired.append({"distribution": distribution, "anonymous_cell_key": cell, "trajectory_minus_early10_logp": values["trajectory"] - values["early10"], "trajectory_minus_intercept_logp": values["trajectory"] - values["intercept"]})
    return {"source_family_id": rows[0].source, "n_at_risk": len(rows), "n_interval_events": sum(row.event for row in rows), "n_right_censored": sum(not row.event for row in rows), "qc": qc, "models": models, "paired_oof": paired, "scientific_evidence_increment": 0, "interpretation": "source-within strong survival-baseline diagnostic; not pooled, LODO, holdout, external validation, or current model-ready evidence"}


__all__ = ["DISTRIBUTIONS", "KINDS", "EARLY_FEATURE_NAMES", "TRAJECTORY_FEATURE_NAMES", "feature_records", "iter_json_objects", "load_rows", "run_source", "sha256"]
