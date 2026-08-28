"""Train the immutable four-development-family model before RWTH access."""

from __future__ import annotations

import hashlib
import json
from typing import Any

import numpy as np
from sklearn.ensemble import RandomForestClassifier

from lifetwin.experiments import a61_interval_pairwise_lodo as a61
from lifetwin.experiments.a59_trajectory_source_within_efficacy import Row
from lifetwin.experiments.a65_four_source_pairwise_ood_lodo import (
    COMMON_FEATURE_NAMES,
    RANDOM_STATE,
    _training_stack,
    feature_matrix,
)


FINAL_C = 0.001
FINAL_MARGIN = 0.10
EXPECTED_SOURCE_COUNT = 4


class A67ContractError(ValueError):
    """Raised when the final pre-RWTH model contract is violated."""


def _model_digest(payload: dict[str, Any]) -> str:
    return hashlib.sha256(
        json.dumps(payload, sort_keys=True, separators=(",", ":"), allow_nan=False).encode(
            "utf-8"
        )
    ).hexdigest()


def train_final_models(
    rows_by_source: dict[str, list[Row]],
) -> tuple[dict[str, Any], RandomForestClassifier, a61.Scaler]:
    if len(rows_by_source) != EXPECTED_SOURCE_COUNT:
        raise A67ContractError("A67 requires exactly four development families")
    rows_by_source = {
        source: sorted(rows, key=lambda row: row.cell) for source, rows in rows_by_source.items()
    }
    for source, rows in rows_by_source.items():
        if not rows or any(row.source != source for row in rows):
            raise A67ContractError("A67 source identity mismatch")
        feature_matrix(rows)
    pairs_by_source = {
        source: a61.comparable_pairs(rows) for source, rows in rows_by_source.items()
    }
    if any(len(pairs) < 25 for pairs in pairs_by_source.values()):
        raise A67ContractError("A67 source has fewer than 25 identifiable pairs")
    sources = sorted(rows_by_source)
    scaler = a61.fit_scaler(feature_matrix(rows_by_source[source]) for source in sources)
    differences, labels, weights = _training_stack(
        sources, rows_by_source, pairs_by_source, scaler
    )
    logistic = a61._fit_logistic(differences, labels, weights, FINAL_C)
    coefficient = tuple(float(value) for value in logistic.coef_[0])
    if len(coefficient) != len(COMMON_FEATURE_NAMES) or not np.isfinite(coefficient).all():
        raise A67ContractError("final logistic coefficient is malformed")
    random_forest = RandomForestClassifier(
        n_estimators=500,
        max_depth=4,
        min_samples_leaf=5,
        max_features="sqrt",
        random_state=RANDOM_STATE,
        n_jobs=1,
    ).fit(differences, labels, sample_weight=weights)
    logistic_payload = {
        "schema_version": "lifetwin.a67.final_pairwise_logistic.v1",
        "model_id": "A67_FINAL_FAMILY_EQUAL_POOLED_LOGISTIC_FIRST5",
        "feature_names": list(COMMON_FEATURE_NAMES),
        "feature_count": len(COMMON_FEATURE_NAMES),
        "scaler_mean": list(scaler.mean),
        "scaler_scale": list(scaler.scale),
        "coefficient": list(coefficient),
        "intercept": 0.0,
        "C": FINAL_C,
        "probability_rule": "sigmoid((x_first-x_second) dot coefficient)",
        "acceptance_rule": f"abs(probability-0.5)>={FINAL_MARGIN}",
        "acceptance_margin": FINAL_MARGIN,
        "training_source_families": sources,
        "training_row_count_by_source": {
            source: len(rows_by_source[source]) for source in sources
        },
        "training_pair_count_by_source": {
            source: len(pairs_by_source[source]) for source in sources
        },
        "training_pair_count_total": len(labels),
        "family_equal_pair_weights": True,
        "tongji_used": False,
        "rwth_used": False,
    }
    logistic_payload["model_digest"] = _model_digest(logistic_payload)
    summary = {
        "logistic_model": logistic_payload,
        "random_forest_model": {
            "model_id": "A67_FINAL_FAMILY_EQUAL_RANDOM_FOREST_FIRST5",
            "feature_names": list(COMMON_FEATURE_NAMES),
            "scaler_mean": list(scaler.mean),
            "scaler_scale": list(scaler.scale),
            "n_estimators": 500,
            "max_depth": 4,
            "min_samples_leaf": 5,
            "max_features": "sqrt",
            "random_state": RANDOM_STATE,
            "family_equal_pair_weights": True,
        },
        "direct_baseline": {
            "model_id": "DIRECT_NORMALIZED_POS5_CAPACITY_RANK",
            "feature_index": 4,
            "training_population_scale": float(
                np.std(
                    np.concatenate(
                        [feature_matrix(rows_by_source[source])[:, 4] for source in sources]
                    ),
                    ddof=0,
                )
            ),
        },
        "training_label_balance": {
            "label_0": int(np.count_nonzero(labels == 0)),
            "label_1": int(np.count_nonzero(labels == 1)),
        },
    }
    return summary, random_forest, scaler


def predict_logistic_pair(
    model_payload: dict[str, Any], first: np.ndarray, second: np.ndarray
) -> float:
    first = np.asarray(first, dtype=float)
    second = np.asarray(second, dtype=float)
    mean = np.asarray(model_payload["scaler_mean"], dtype=float)
    scale = np.asarray(model_payload["scaler_scale"], dtype=float)
    coefficient = np.asarray(model_payload["coefficient"], dtype=float)
    if first.shape != coefficient.shape or second.shape != coefficient.shape:
        raise A67ContractError("prediction feature shape drift")
    standardized_difference = (first - mean) / scale - (second - mean) / scale
    decision = float(np.dot(standardized_difference, coefficient))
    return float(a61._sigmoid(np.asarray([decision]))[0])


__all__ = [
    "A67ContractError",
    "FINAL_C",
    "FINAL_MARGIN",
    "predict_logistic_pair",
    "train_final_models",
]
