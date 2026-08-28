"""Conditional physical-cell cluster bootstrap for the sealed A72R2 score."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import numpy as np
from sklearn.metrics import roc_auc_score


MODEL_FIELDS = {
    "primary": "primary_probability",
    "random_forest": "random_forest_probability",
    "direct_pos5": "direct_pos5_probability",
}


def _finite_float(value: Any, *, field: str) -> float:
    if isinstance(value, bool):
        raise ValueError(f"{field} must be numeric, not bool")
    result = float(value)
    if not np.isfinite(result):
        raise ValueError(f"{field} must be finite")
    return result


def load_identifiable_pairs(path: Path) -> tuple[list[str], list[dict[str, Any]]]:
    rows: list[dict[str, Any]] = []
    cells: set[str] = set()
    for raw in path.read_text(encoding="utf-8").splitlines():
        if not raw.strip():
            continue
        row = json.loads(raw)
        if row.get("truth_identifiable") is not True:
            continue
        first = row.get("first_cell")
        second = row.get("second_cell")
        if not isinstance(first, str) or not isinstance(second, str) or first == second:
            raise ValueError("pair identity is invalid")
        label = row.get("truth_label_first_cell_later")
        if label not in (0, 1):
            raise ValueError("truth label must be 0 or 1")
        parsed = {
            "first_cell": first,
            "second_cell": second,
            "label": int(label),
        }
        for model, field in MODEL_FIELDS.items():
            probability = _finite_float(row.get(field), field=field)
            if not 0.0 <= probability <= 1.0:
                raise ValueError(f"{field} outside [0,1]")
            parsed[model] = probability
        rows.append(parsed)
        cells.update((first, second))
    if not rows or len(cells) < 2:
        raise ValueError("no identifiable pairs")
    return sorted(cells), rows


def _weighted_metrics(labels: np.ndarray, probabilities: np.ndarray, weights: np.ndarray) -> tuple[float, float] | None:
    active = weights > 0
    if not active.any():
        return None
    y = labels[active]
    p = probabilities[active]
    w = weights[active]
    total = float(w.sum())
    if total <= 0 or np.unique(y).size < 2:
        return None
    accuracy = float(np.sum(w * ((p >= 0.5) == y)) / total)
    auc = float(roc_auc_score(y, p, sample_weight=w))
    if not np.isfinite(accuracy) or not np.isfinite(auc):
        return None
    return accuracy, auc


def run_bootstrap(
    cells: list[str],
    pairs: list[dict[str, Any]],
    *,
    replicates: int = 5000,
    seed: int = 20260828,
) -> dict[str, Any]:
    index = {cell: i for i, cell in enumerate(cells)}
    first = np.asarray([index[row["first_cell"]] for row in pairs], dtype=int)
    second = np.asarray([index[row["second_cell"]] for row in pairs], dtype=int)
    labels = np.asarray([row["label"] for row in pairs], dtype=int)
    probability = {
        model: np.asarray([row[model] for row in pairs], dtype=float)
        for model in MODEL_FIELDS
    }
    rng = np.random.default_rng(seed)
    values: dict[str, list[float]] = {f"{model}_{metric}": [] for model in MODEL_FIELDS for metric in ("accuracy", "auc")}
    values.update({"primary_minus_direct_auc": [], "primary_minus_rf_auc": []})
    degenerate = 0
    for _ in range(replicates):
        multiplicity = np.bincount(rng.integers(0, len(cells), size=len(cells)), minlength=len(cells))
        weights = multiplicity[first] * multiplicity[second]
        metrics: dict[str, tuple[float, float]] = {}
        for model, p in probability.items():
            result = _weighted_metrics(labels, p, weights)
            if result is None:
                break
            metrics[model] = result
        if len(metrics) != len(MODEL_FIELDS):
            degenerate += 1
            continue
        for model, (accuracy, auc) in metrics.items():
            values[f"{model}_accuracy"].append(accuracy)
            values[f"{model}_auc"].append(auc)
        values["primary_minus_direct_auc"].append(metrics["primary"][1] - metrics["direct_pos5"][1])
        values["primary_minus_rf_auc"].append(metrics["primary"][1] - metrics["random_forest"][1])

    summary = {}
    for key, samples in values.items():
        if not samples:
            summary[key] = {"estimate": None, "lower_2p5": None, "upper_97p5": None, "n": 0}
            continue
        array = np.asarray(samples, dtype=float)
        summary[key] = {
            "estimate": float(np.median(array)),
            "lower_2p5": float(np.quantile(array, 0.025)),
            "upper_97p5": float(np.quantile(array, 0.975)),
            "n": int(array.size),
        }
    return {
        "schema_version": "lifetwin.a73.rwth_cell_cluster_bootstrap.result.v1",
        "protocol_id": "LIFETWIN_Q1_V2_1_A73_RWTH_CELL_CLUSTER_BOOTSTRAP_20260828",
        "interpretation": "conditional fixed-prediction physical-cell cluster bootstrap; supplementary only",
        "cell_count": len(cells),
        "identifiable_pair_count": len(pairs),
        "replicates_requested": replicates,
        "replicates_non_degenerate": replicates - degenerate,
        "degenerate_replicates": degenerate,
        "seed": seed,
        "summary": summary,
    }

