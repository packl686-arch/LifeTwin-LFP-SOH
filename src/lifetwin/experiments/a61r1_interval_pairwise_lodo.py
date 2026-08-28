"""A61R1 numerical forward correction for pairwise family LODO.

A61 failed closed because scikit-learn can return numerically saturated 0/1
probabilities for a finite logistic decision score.  A61R1 validates finiteness,
clips probabilities to the prospectively fixed [1e-12, 1-1e-12] interval before
log loss, and reports every clipped count.  Pair construction, features, folds,
comparators, and the advance gate are inherited unchanged from A61.
"""

from __future__ import annotations

from typing import Any

import numpy as np

from lifetwin.experiments import a61_interval_pairwise_lodo as a61


PROBABILITY_EPSILON = 1e-12


def bounded_probability(values: np.ndarray, *, stage: str) -> tuple[np.ndarray, int]:
    probability = np.asarray(values, dtype=float)
    if probability.ndim != 1 or not np.isfinite(probability).all():
        raise a61.A61ContractError(f"{stage} probabilities are malformed or non-finite")
    clipped = np.clip(probability, PROBABILITY_EPSILON, 1.0 - PROBABILITY_EPSILON)
    clipped_count = int(np.count_nonzero(clipped != probability))
    return clipped, clipped_count


def _inner_select_c(
    train_sources: list[str],
    rows_by_source: dict[str, list[a61.Row]],
    pairs_by_source: dict[str, list[a61.Pair]],
    kind: str,
) -> tuple[float, dict[str, float], dict[str, int]]:
    scores: dict[str, float] = {}
    clipped_counts: dict[str, int] = {}
    for c_value in a61.LOGISTIC_C_GRID:
        fold_losses = []
        clipped_count = 0
        for validation_source in train_sources:
            fitting_sources = [
                source for source in train_sources if source != validation_source
            ]
            scaler = a61.fit_scaler(
                a61.feature_matrix(rows_by_source[source], kind)
                for source in fitting_sources
            )
            train_differences = []
            train_labels = []
            train_pairs: dict[str, list[a61.Pair]] = {}
            for source in fitting_sources:
                matrix = scaler.transform(a61.feature_matrix(rows_by_source[source], kind))
                differences, labels = a61.pair_matrix(
                    matrix, pairs_by_source[source]
                )
                train_differences.append(differences)
                train_labels.append(labels)
                train_pairs[source] = pairs_by_source[source]
            model = a61._fit_logistic(
                np.vstack(train_differences),
                np.concatenate(train_labels),
                a61._family_equal_weights(train_pairs),
                c_value,
            )
            validation_matrix = scaler.transform(
                a61.feature_matrix(rows_by_source[validation_source], kind)
            )
            validation_differences, validation_labels = a61.pair_matrix(
                validation_matrix, pairs_by_source[validation_source]
            )
            probability, clipped = bounded_probability(
                model.predict_proba(validation_differences)[:, 1],
                stage=f"inner/{kind}/{c_value}/{validation_source}",
            )
            clipped_count += clipped
            fold_losses.append(
                a61._metrics(validation_labels, probability)["pair_log_loss"]
            )
        scores[str(c_value)] = float(np.mean(fold_losses))
        clipped_counts[str(c_value)] = clipped_count
    best = min(scores.values())
    candidates = [
        float(key) for key, value in scores.items() if abs(value - best) <= 1e-12
    ]
    return min(candidates), scores, clipped_counts


def _evaluate_logistic(
    train_sources: list[str],
    test_source: str,
    rows_by_source: dict[str, list[a61.Row]],
    pairs_by_source: dict[str, list[a61.Pair]],
    kind: str,
) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    selected_c, inner_scores, inner_clipped = _inner_select_c(
        train_sources, rows_by_source, pairs_by_source, kind
    )
    scaler = a61.fit_scaler(
        a61.feature_matrix(rows_by_source[source], kind) for source in train_sources
    )
    differences, labels, weights = a61._stack_training(
        train_sources, rows_by_source, pairs_by_source, scaler, kind
    )
    model = a61._fit_logistic(differences, labels, weights, selected_c)
    test_matrix = scaler.transform(a61.feature_matrix(rows_by_source[test_source], kind))
    test_differences, test_labels = a61.pair_matrix(
        test_matrix, pairs_by_source[test_source]
    )
    probability, outer_clipped = bounded_probability(
        model.predict_proba(test_differences)[:, 1],
        stage=f"outer/{kind}/{test_source}",
    )
    metrics = a61._metrics(test_labels, probability)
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
        for pair, label, score in zip(
            pairs_by_source[test_source], test_labels, probability, strict=True
        )
    ]
    return {
        "model_id": f"pairwise_logistic_{kind}",
        "feature_kind": kind,
        "selected_c": selected_c,
        "inner_family_lodo_log_loss_by_c": inner_scores,
        "inner_probability_clipped_count_by_c": inner_clipped,
        "outer_probability_clipped_count": outer_clipped,
        "probability_clip_epsilon": PROBABILITY_EPSILON,
        "train_pair_count": len(labels),
        "test_pair_count": len(test_labels),
        "scaler": {"mean": list(scaler.mean), "scale": list(scaler.scale)},
        "coef": model.coef_[0].tolist(),
        **metrics,
    }, predictions


def run_lodo(
    rows_by_source: dict[str, list[a61.Row]], qc_by_source: dict[str, Any]
) -> dict[str, Any]:
    if len(rows_by_source) < 3:
        raise a61.A61ContractError("A61R1 requires at least three source families")
    if set(rows_by_source) != set(qc_by_source):
        raise a61.A61ContractError("row and QC source-family sets differ")
    normalized_rows: dict[str, list[a61.Row]] = {}
    for source, rows in rows_by_source.items():
        if not rows or any(row.source != source for row in rows):
            raise a61.A61ContractError(
                "row source identity does not equal its bound family"
            )
        normalized_rows[source] = sorted(rows, key=lambda row: row.cell)
    rows_by_source = normalized_rows
    pairs_by_source = {
        source: a61.comparable_pairs(rows) for source, rows in rows_by_source.items()
    }
    if any(
        len(pairs) < a61.MIN_IDENTIFIABLE_PAIRS
        for pairs in pairs_by_source.values()
    ):
        raise a61.A61ContractError(
            "a held-out source has fewer than 25 identifiable pairs"
        )

    folds = []
    all_predictions: list[dict[str, Any]] = []
    sources = sorted(rows_by_source)
    for test_source in sources:
        train_sources = [source for source in sources if source != test_source]
        model_results = []
        for kind in ("trajectory", "early10"):
            result, predictions = _evaluate_logistic(
                train_sources,
                test_source,
                rows_by_source,
                pairs_by_source,
                kind,
            )
            model_results.append(result)
            all_predictions.extend(predictions)
        result, predictions = a61._evaluate_random_forest(
            train_sources, test_source, rows_by_source, pairs_by_source
        )
        model_results.append(result)
        all_predictions.extend(predictions)
        result, predictions = a61._evaluate_pos100(
            train_sources, test_source, rows_by_source, pairs_by_source
        )
        model_results.append(result)
        all_predictions.extend(predictions)
        folds.append(
            {
                "held_out_source": test_source,
                "training_sources": train_sources,
                "at_risk_rows": len(rows_by_source[test_source]),
                "comparable_pair_count": len(pairs_by_source[test_source]),
                "qc": qc_by_source[test_source],
                "models": model_results,
            }
        )

    macro: dict[str, dict[str, float]] = {}
    for model_id in sorted(
        {model["model_id"] for fold in folds for model in fold["models"]}
    ):
        models = [
            model
            for fold in folds
            for model in fold["models"]
            if model["model_id"] == model_id
        ]
        macro[model_id] = {
            metric: float(np.mean([model[metric] for model in models]))
            for metric in ("pair_accuracy", "pair_auc", "pair_log_loss")
        }

    primary_id = "pairwise_logistic_trajectory"
    early_id = "pairwise_logistic_early10"
    primary_auc = macro[primary_id]["pair_auc"]
    early_auc = macro[early_id]["pair_auc"]
    source_primary_auc = {
        fold["held_out_source"]: next(
            model["pair_auc"]
            for model in fold["models"]
            if model["model_id"] == primary_id
        )
        for fold in folds
    }
    advance_checks = {
        "minimum_25_identifiable_pairs_every_source": all(
            len(pairs) >= a61.MIN_IDENTIFIABLE_PAIRS
            for pairs in pairs_by_source.values()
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
        source: len(rows) * (len(rows) - 1) // 2
        for source, rows in rows_by_source.items()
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
        "a61_failure_retained": "numerically saturated logistic probabilities rejected before any A61 result",
        "a61r1_forward_correction": "finite probabilities clipped to the frozen epsilon with counts reported before scoring",
        "scientific_evidence_increment": 0,
        "interpretation": "post-result forward cross-family pairwise LODO diagnostic; requires a separately frozen model and sealed target-family confirmation before efficacy claim",
    }


load_rows = a61.load_rows
feature_records = a61.feature_records
sha256 = a61.sha256


__all__ = [
    "PROBABILITY_EPSILON",
    "bounded_probability",
    "feature_records",
    "load_rows",
    "run_lodo",
    "sha256",
]
