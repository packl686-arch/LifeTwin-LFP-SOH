"""Censor-aware pairwise source-family LODO ranking benchmark.

The task is deliberately relative: within each source, a cell pair is usable
only when interval/right-censor bounds prove one threshold crossing occurs
later than the other.  Models train on pairwise feature differences from two
families and are scored on the third family.  This avoids comparing absolute
NLL values across incompatible time units while retaining censoring logic.
"""

from __future__ import annotations

from dataclasses import dataclass
import hashlib
from typing import Any, Iterable

import numpy as np
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, log_loss, roc_auc_score

from lifetwin.experiments.a59_trajectory_source_within_efficacy import Row
from lifetwin.experiments.a59r2_trajectory_source_within_efficacy import (
    feature_records,
    load_rows,
    sha256,
)


LOGISTIC_C_GRID = (0.01, 0.1, 1.0, 10.0)
RANDOM_STATE = 20260827
MIN_IDENTIFIABLE_PAIRS = 25


class A61ContractError(ValueError):
    """Raised when pair construction or model evaluation violates the lock."""


@dataclass(frozen=True)
class Scaler:
    mean: tuple[float, ...]
    scale: tuple[float, ...]

    def transform(self, values: np.ndarray) -> np.ndarray:
        return (values - np.asarray(self.mean)) / np.asarray(self.scale)


@dataclass(frozen=True)
class Pair:
    source: str
    first_cell: str
    second_cell: str
    label_first_later: int
    first_index: int
    second_index: int
    relation: str


def feature_matrix(rows: list[Row], kind: str) -> np.ndarray:
    if kind == "trajectory":
        return np.asarray([row.trajectory_features for row in rows], dtype=float)
    if kind == "early10":
        return np.asarray([row.early_features for row in rows], dtype=float)
    if kind == "pos100":
        return np.asarray([[row.trajectory_features[2]] for row in rows], dtype=float)
    raise A61ContractError(f"unknown feature kind: {kind}")


def fit_scaler(matrices: Iterable[np.ndarray]) -> Scaler:
    values = np.vstack(list(matrices))
    if values.ndim != 2 or len(values) == 0 or not np.isfinite(values).all():
        raise A61ContractError("training feature matrix is empty or non-finite")
    mean = values.mean(axis=0)
    scale = values.std(axis=0, ddof=0)
    scale = np.where(scale > 1e-12, scale, 1.0)
    return Scaler(tuple(float(value) for value in mean), tuple(float(value) for value in scale))


def _earlier_relation(first: Row, second: Row) -> str | None:
    """Return a proof that first crosses earlier, or None if unidentified."""

    if first.event:
        assert first.right is not None
        if second.event:
            assert second.left is not None
            if first.right <= second.left:
                return "nonoverlapping_event_intervals"
        else:
            assert second.censor is not None
            if first.right <= second.censor:
                return "event_before_other_censor_bound"
    return None


def comparable_pairs(rows: list[Row]) -> list[Pair]:
    pairs: list[Pair] = []
    seen_cells = {row.cell for row in rows}
    if len(seen_cells) != len(rows):
        raise A61ContractError("duplicate cell identity in pair source")
    for first_index in range(len(rows)):
        for second_index in range(first_index + 1, len(rows)):
            first = rows[first_index]
            second = rows[second_index]
            first_earlier = _earlier_relation(first, second)
            second_earlier = _earlier_relation(second, first)
            if bool(first_earlier) == bool(second_earlier):
                continue
            digest = hashlib.sha256(
                f"A61|{first.source}|{first.cell}|{second.cell}".encode("utf-8")
            ).digest()
            if digest[0] & 1:
                left_index, right_index = second_index, first_index
                left, right = second, first
                label = 1 if first_earlier else 0
            else:
                left_index, right_index = first_index, second_index
                left, right = first, second
                label = 1 if second_earlier else 0
            relation = first_earlier or second_earlier
            assert relation is not None
            pairs.append(
                Pair(
                    source=first.source,
                    first_cell=left.cell,
                    second_cell=right.cell,
                    label_first_later=label,
                    first_index=left_index,
                    second_index=right_index,
                    relation=relation,
                )
            )
    if not pairs:
        raise A61ContractError("source has no identifiable comparable cell pairs")
    return pairs


def pair_matrix(matrix: np.ndarray, pairs: list[Pair]) -> tuple[np.ndarray, np.ndarray]:
    differences = np.asarray(
        [matrix[pair.first_index] - matrix[pair.second_index] for pair in pairs],
        dtype=float,
    )
    labels = np.asarray([pair.label_first_later for pair in pairs], dtype=int)
    if not np.isfinite(differences).all() or set(np.unique(labels)) != {0, 1}:
        raise A61ContractError("pair matrix must be finite and contain both labels")
    return differences, labels


def _family_equal_weights(pairs_by_source: dict[str, list[Pair]]) -> np.ndarray:
    weights: list[float] = []
    for source in sorted(pairs_by_source):
        count = len(pairs_by_source[source])
        weights.extend([1.0 / count] * count)
    values = np.asarray(weights, dtype=float)
    return values / values.mean()


def _metrics(labels: np.ndarray, probability: np.ndarray) -> dict[str, float]:
    if not np.isfinite(probability).all() or ((probability <= 0) | (probability >= 1)).any():
        raise A61ContractError("pair probabilities must be finite and strictly inside (0,1)")
    prediction = (probability >= 0.5).astype(int)
    return {
        "pair_accuracy": float(accuracy_score(labels, prediction)),
        "pair_auc": float(roc_auc_score(labels, probability)),
        "pair_log_loss": float(log_loss(labels, probability, labels=[0, 1])),
    }


def _sigmoid(values: np.ndarray) -> np.ndarray:
    probability = np.empty_like(values, dtype=float)
    nonnegative = values >= 0.0
    probability[nonnegative] = 1.0 / (1.0 + np.exp(-values[nonnegative]))
    exponential = np.exp(values[~nonnegative])
    probability[~nonnegative] = exponential / (1.0 + exponential)
    return probability


def _fit_logistic(
    differences: np.ndarray,
    labels: np.ndarray,
    weights: np.ndarray,
    c_value: float,
) -> LogisticRegression:
    model = LogisticRegression(
        C=c_value,
        l1_ratio=0.0,
        solver="lbfgs",
        fit_intercept=False,
        max_iter=5000,
        random_state=RANDOM_STATE,
    )
    return model.fit(differences, labels, sample_weight=weights)


def _inner_select_c(
    train_sources: list[str],
    rows_by_source: dict[str, list[Row]],
    pairs_by_source: dict[str, list[Pair]],
    kind: str,
) -> tuple[float, dict[str, float]]:
    scores: dict[str, float] = {}
    for c_value in LOGISTIC_C_GRID:
        fold_losses = []
        for validation_source in train_sources:
            fitting_sources = [source for source in train_sources if source != validation_source]
            scaler = fit_scaler(feature_matrix(rows_by_source[source], kind) for source in fitting_sources)
            train_differences = []
            train_labels = []
            train_pairs: dict[str, list[Pair]] = {}
            for source in fitting_sources:
                matrix = scaler.transform(feature_matrix(rows_by_source[source], kind))
                differences, labels = pair_matrix(matrix, pairs_by_source[source])
                train_differences.append(differences)
                train_labels.append(labels)
                train_pairs[source] = pairs_by_source[source]
            model = _fit_logistic(np.vstack(train_differences), np.concatenate(train_labels), _family_equal_weights(train_pairs), c_value)
            validation_matrix = scaler.transform(feature_matrix(rows_by_source[validation_source], kind))
            validation_differences, validation_labels = pair_matrix(validation_matrix, pairs_by_source[validation_source])
            probability = model.predict_proba(validation_differences)[:, 1]
            fold_losses.append(_metrics(validation_labels, probability)["pair_log_loss"])
        scores[str(c_value)] = float(np.mean(fold_losses))
    best = min(scores.values())
    candidates = [float(key) for key, value in scores.items() if abs(value - best) <= 1e-12]
    return min(candidates), scores


def _stack_training(
    sources: list[str],
    rows_by_source: dict[str, list[Row]],
    pairs_by_source: dict[str, list[Pair]],
    scaler: Scaler,
    kind: str,
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    differences, labels = [], []
    source_pairs = {}
    for source in sorted(sources):
        matrix = scaler.transform(feature_matrix(rows_by_source[source], kind))
        source_difference, source_label = pair_matrix(matrix, pairs_by_source[source])
        differences.append(source_difference)
        labels.append(source_label)
        source_pairs[source] = pairs_by_source[source]
    return np.vstack(differences), np.concatenate(labels), _family_equal_weights(source_pairs)


def _evaluate_logistic(
    train_sources: list[str],
    test_source: str,
    rows_by_source: dict[str, list[Row]],
    pairs_by_source: dict[str, list[Pair]],
    kind: str,
) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    selected_c, inner_scores = _inner_select_c(train_sources, rows_by_source, pairs_by_source, kind)
    scaler = fit_scaler(feature_matrix(rows_by_source[source], kind) for source in train_sources)
    differences, labels, weights = _stack_training(train_sources, rows_by_source, pairs_by_source, scaler, kind)
    model = _fit_logistic(differences, labels, weights, selected_c)
    test_matrix = scaler.transform(feature_matrix(rows_by_source[test_source], kind))
    test_differences, test_labels = pair_matrix(test_matrix, pairs_by_source[test_source])
    probability = model.predict_proba(test_differences)[:, 1]
    metrics = _metrics(test_labels, probability)
    predictions = [
        {
            "held_out_source": test_source,
            "model_id": f"pairwise_logistic_{kind}",
            "first_cell": pair.first_cell,
            "second_cell": pair.second_cell,
            "label_first_later": int(label),
            "probability_first_later": float(score),
            "relation": pair.relation,
        }
        for pair, label, score in zip(pairs_by_source[test_source], test_labels, probability, strict=True)
    ]
    return {"model_id": f"pairwise_logistic_{kind}", "feature_kind": kind, "selected_c": selected_c, "inner_family_lodo_log_loss_by_c": inner_scores, "train_pair_count": len(labels), "test_pair_count": len(test_labels), "scaler": {"mean": list(scaler.mean), "scale": list(scaler.scale)}, "coef": model.coef_[0].tolist(), **metrics}, predictions


def _evaluate_random_forest(
    train_sources: list[str],
    test_source: str,
    rows_by_source: dict[str, list[Row]],
    pairs_by_source: dict[str, list[Pair]],
) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    kind = "trajectory"
    scaler = fit_scaler(feature_matrix(rows_by_source[source], kind) for source in train_sources)
    differences, labels, weights = _stack_training(train_sources, rows_by_source, pairs_by_source, scaler, kind)
    model = RandomForestClassifier(n_estimators=300, max_depth=4, min_samples_leaf=5, max_features="sqrt", class_weight=None, random_state=RANDOM_STATE, n_jobs=1)
    model.fit(differences, labels, sample_weight=weights)
    test_matrix = scaler.transform(feature_matrix(rows_by_source[test_source], kind))
    test_differences, test_labels = pair_matrix(test_matrix, pairs_by_source[test_source])
    forward = model.predict_proba(test_differences)[:, 1]
    reverse = model.predict_proba(-test_differences)[:, 1]
    probability = np.clip(0.5 * (forward + 1.0 - reverse), 1e-12, 1.0 - 1e-12)
    metrics = _metrics(test_labels, probability)
    predictions = [
        {"held_out_source": test_source, "model_id": "pairwise_random_forest_trajectory", "first_cell": pair.first_cell, "second_cell": pair.second_cell, "label_first_later": int(label), "probability_first_later": float(score), "relation": pair.relation}
        for pair, label, score in zip(pairs_by_source[test_source], test_labels, probability, strict=True)
    ]
    return {"model_id": "pairwise_random_forest_trajectory", "feature_kind": kind, "fixed_hyperparameters": {"n_estimators": 300, "max_depth": 4, "min_samples_leaf": 5, "max_features": "sqrt", "random_state": RANDOM_STATE}, "train_pair_count": len(labels), "test_pair_count": len(test_labels), **metrics}, predictions


def _evaluate_pos100(
    train_sources: list[str],
    test_source: str,
    rows_by_source: dict[str, list[Row]],
    pairs_by_source: dict[str, list[Pair]],
) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    scaler = fit_scaler(
        feature_matrix(rows_by_source[source], "pos100") for source in train_sources
    )
    matrix = scaler.transform(feature_matrix(rows_by_source[test_source], "pos100"))
    differences, labels = pair_matrix(matrix, pairs_by_source[test_source])
    raw = differences[:, 0]
    probability = np.clip(_sigmoid(raw), 1e-12, 1.0 - 1e-12)
    metrics = _metrics(labels, probability)
    predictions = [
        {"held_out_source": test_source, "model_id": "direct_pos100_capacity_rank", "first_cell": pair.first_cell, "second_cell": pair.second_cell, "label_first_later": int(label), "probability_first_later": float(score), "relation": pair.relation}
        for pair, label, score in zip(pairs_by_source[test_source], labels, probability, strict=True)
    ]
    return {
        "model_id": "direct_pos100_capacity_rank",
        "feature_kind": "pos100",
        "fit_role": "outcome_free_training_family_scaler_no_label_fit",
        "training_family_scaler": {
            "mean": list(scaler.mean),
            "scale": list(scaler.scale),
        },
        "test_pair_count": len(labels),
        **metrics,
    }, predictions


def run_lodo(rows_by_source: dict[str, list[Row]], qc_by_source: dict[str, Any]) -> dict[str, Any]:
    if len(rows_by_source) < 3:
        raise A61ContractError("A61 requires at least three development source families")
    if set(rows_by_source) != set(qc_by_source):
        raise A61ContractError("row and QC source-family sets differ")
    normalized_rows: dict[str, list[Row]] = {}
    for source, rows in rows_by_source.items():
        if not rows or any(row.source != source for row in rows):
            raise A61ContractError("row source identity does not equal its bound family")
        normalized_rows[source] = sorted(rows, key=lambda row: row.cell)
    rows_by_source = normalized_rows
    pairs_by_source = {source: comparable_pairs(rows) for source, rows in rows_by_source.items()}
    if any(len(pairs) < MIN_IDENTIFIABLE_PAIRS for pairs in pairs_by_source.values()):
        raise A61ContractError("a held-out source has fewer than 25 identifiable pairs")
    folds = []
    all_predictions: list[dict[str, Any]] = []
    sources = sorted(rows_by_source)
    for test_source in sources:
        train_sources = [source for source in sources if source != test_source]
        model_results = []
        for kind in ("trajectory", "early10"):
            result, predictions = _evaluate_logistic(train_sources, test_source, rows_by_source, pairs_by_source, kind)
            model_results.append(result)
            all_predictions.extend(predictions)
        result, predictions = _evaluate_random_forest(train_sources, test_source, rows_by_source, pairs_by_source)
        model_results.append(result)
        all_predictions.extend(predictions)
        result, predictions = _evaluate_pos100(train_sources, test_source, rows_by_source, pairs_by_source)
        model_results.append(result)
        all_predictions.extend(predictions)
        folds.append({"held_out_source": test_source, "training_sources": train_sources, "at_risk_rows": len(rows_by_source[test_source]), "comparable_pair_count": len(pairs_by_source[test_source]), "qc": qc_by_source[test_source], "models": model_results})
    macro: dict[str, dict[str, float]] = {}
    for model_id in sorted({model["model_id"] for fold in folds for model in fold["models"]}):
        rows = [model for fold in folds for model in fold["models"] if model["model_id"] == model_id]
        macro[model_id] = {metric: float(np.mean([row[metric] for row in rows])) for metric in ("pair_accuracy", "pair_auc", "pair_log_loss")}
    primary_id = "pairwise_logistic_trajectory"
    early_id = "pairwise_logistic_early10"
    primary_auc = macro[primary_id]["pair_auc"]
    early_auc = macro[early_id]["pair_auc"]
    source_primary_auc = {
        fold["held_out_source"]: next(
            model["pair_auc"] for model in fold["models"] if model["model_id"] == primary_id
        )
        for fold in folds
    }
    advance_checks = {
        "minimum_25_identifiable_pairs_every_source": all(
            len(pairs) >= MIN_IDENTIFIABLE_PAIRS for pairs in pairs_by_source.values()
        ),
        "trajectory_macro_auc_at_least_0p65": primary_auc >= 0.65,
        "trajectory_macro_auc_gain_over_early10_at_least_0p02": (
            primary_auc - early_auc >= 0.02
        ),
        "trajectory_auc_at_least_0p55_every_source": all(
            value >= 0.55 for value in source_primary_auc.values()
        ),
        "input_numerical_identity_contracts_passed": True,
    }
    total_possible = {
        source: len(rows) * (len(rows) - 1) // 2 for source, rows in rows_by_source.items()
    }
    return {
        "folds": folds,
        "family_macro_metrics": macro,
        "pair_predictions": all_predictions,
        "pair_count_by_source": {
            source: len(pairs) for source, pairs in pairs_by_source.items()
        },
        "total_possible_pair_count_by_source": total_possible,
        "unidentified_pair_count_by_source": {
            source: total_possible[source] - len(pairs)
            for source, pairs in pairs_by_source.items()
        },
        "advance_gate": {
            "checks": advance_checks,
            "passed": all(advance_checks.values()),
            "trajectory_macro_pair_auc": primary_auc,
            "early10_macro_pair_auc": early_auc,
            "trajectory_minus_early10_macro_pair_auc": primary_auc - early_auc,
            "trajectory_pair_auc_by_held_out_source": source_primary_auc,
            "passing_does_not_authorize_tongji_truth_access": True,
        },
        "scientific_evidence_increment": 0,
        "interpretation": "post-result forward cross-family pairwise LODO diagnostic; requires a separately frozen model and sealed target-family confirmation before efficacy claim",
    }


__all__ = [
    "A61ContractError",
    "MIN_IDENTIFIABLE_PAIRS",
    "Pair",
    "Scaler",
    "comparable_pairs",
    "feature_matrix",
    "fit_scaler",
    "load_rows",
    "pair_matrix",
    "run_lodo",
    "sha256",
    "feature_records",
]
