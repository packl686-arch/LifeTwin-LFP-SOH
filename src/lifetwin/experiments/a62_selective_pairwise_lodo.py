"""Outcome-free expert-agreement rejection for interval-identifiable LODO pairs.

A62 is explicitly post-A61R1 development.  Each training family supplies one
fixed early-10 pairwise logistic expert.  On a held-out family, a pair is issued
only when both experts agree and both are at least the frozen distance from
0.5.  No held-out outcome is used to fit experts, scalers, or the selector.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import numpy as np
from sklearn.metrics import accuracy_score, log_loss, roc_auc_score

from lifetwin.experiments import a61_interval_pairwise_lodo as a61
from lifetwin.experiments import a61r1_interval_pairwise_lodo as a61r1


FIXED_C = 0.01
PRIMARY_MARGIN = 0.10
COVERAGE_GRID = (0.00, 0.05, 0.10, 0.20, 0.30, 0.40)
MIN_FAMILY_COVERAGE_TO_ISSUE = 0.20


@dataclass(frozen=True)
class Expert:
    source: str
    scaler: a61.Scaler
    coefficient: tuple[float, ...]
    training_pair_count: int


def _fit_expert(
    source: str,
    rows: list[a61.Row],
    pairs: list[a61.Pair],
) -> tuple[Expert, Any]:
    scaler = a61.fit_scaler([a61.feature_matrix(rows, "early10")])
    differences, labels = a61.pair_matrix(
        scaler.transform(a61.feature_matrix(rows, "early10")), pairs
    )
    model = a61._fit_logistic(
        differences, labels, np.ones(len(labels), dtype=float), FIXED_C
    )
    expert = Expert(
        source=source,
        scaler=scaler,
        coefficient=tuple(float(value) for value in model.coef_[0]),
        training_pair_count=len(labels),
    )
    return expert, model


def _predict_expert(
    model: Any,
    expert: Expert,
    target_rows: list[a61.Row],
    target_pairs: list[a61.Pair],
) -> tuple[np.ndarray, np.ndarray, int]:
    differences, labels = a61.pair_matrix(
        expert.scaler.transform(a61.feature_matrix(target_rows, "early10")),
        target_pairs,
    )
    probability, clipped = a61r1.bounded_probability(
        model.predict_proba(differences)[:, 1],
        stage=f"A62/{expert.source}",
    )
    return probability, labels, clipped


def _logit(probability: np.ndarray) -> np.ndarray:
    bounded, _ = a61r1.bounded_probability(probability, stage="A62/logit")
    return np.log(bounded) - np.log1p(-bounded)


def _mask_metrics(
    labels: np.ndarray, probability: np.ndarray, accepted: np.ndarray
) -> dict[str, Any]:
    count = int(np.count_nonzero(accepted))
    coverage = float(count / len(labels))
    if count == 0:
        return {
            "status": "no_predictions",
            "accepted_pair_count": 0,
            "coverage": 0.0,
            "pair_accuracy": None,
            "pair_auc": None,
            "pair_log_loss": None,
            "selective_risk": None,
        }
    accepted_labels = labels[accepted]
    accepted_probability = probability[accepted]
    accuracy = float(
        accuracy_score(accepted_labels, accepted_probability >= 0.5)
    )
    auc = (
        float(roc_auc_score(accepted_labels, accepted_probability))
        if len(np.unique(accepted_labels)) == 2
        else None
    )
    return {
        "status": "scored" if auc is not None else "one_label_auc_na",
        "accepted_pair_count": count,
        "coverage": coverage,
        "pair_accuracy": accuracy,
        "pair_auc": auc,
        "pair_log_loss": float(
            log_loss(accepted_labels, accepted_probability, labels=[0, 1])
        ),
        "selective_risk": 1.0 - accuracy,
    }


def run_selective_lodo(
    rows_by_source: dict[str, list[a61.Row]], qc_by_source: dict[str, Any]
) -> dict[str, Any]:
    if len(rows_by_source) != 3 or set(rows_by_source) != set(qc_by_source):
        raise a61.A61ContractError("A62 requires exactly three bound source families")
    rows_by_source = {
        source: sorted(rows, key=lambda row: row.cell)
        for source, rows in rows_by_source.items()
    }
    for source, rows in rows_by_source.items():
        if not rows or any(row.source != source for row in rows):
            raise a61.A61ContractError("A62 source identity mismatch")
    pairs_by_source = {
        source: a61.comparable_pairs(rows) for source, rows in rows_by_source.items()
    }
    if any(
        len(pairs) < a61.MIN_IDENTIFIABLE_PAIRS
        for pairs in pairs_by_source.values()
    ):
        raise a61.A61ContractError("A62 source has fewer than 25 identifiable pairs")

    folds = []
    predictions: list[dict[str, Any]] = []
    for target_source in sorted(rows_by_source):
        training_sources = sorted(
            source for source in rows_by_source if source != target_source
        )
        expert_probabilities = []
        expert_records = []
        labels: np.ndarray | None = None
        for training_source in training_sources:
            expert, model = _fit_expert(
                training_source,
                rows_by_source[training_source],
                pairs_by_source[training_source],
            )
            probability, current_labels, clipped = _predict_expert(
                model,
                expert,
                rows_by_source[target_source],
                pairs_by_source[target_source],
            )
            if labels is not None and not np.array_equal(labels, current_labels):
                raise a61.A61ContractError("A62 expert target labels differ")
            labels = current_labels
            expert_probabilities.append(probability)
            expert_records.append(
                {
                    "source_family_id": expert.source,
                    "fixed_c": FIXED_C,
                    "training_pair_count": expert.training_pair_count,
                    "scaler": {
                        "mean": list(expert.scaler.mean),
                        "scale": list(expert.scaler.scale),
                    },
                    "coefficient": list(expert.coefficient),
                    "target_probability_clipped_count": clipped,
                }
            )
        assert labels is not None
        first_probability, second_probability = expert_probabilities
        agreement = (first_probability >= 0.5) == (second_probability >= 0.5)
        minimum_margin = np.minimum(
            np.abs(first_probability - 0.5), np.abs(second_probability - 0.5)
        )
        ensemble_probability = a61._sigmoid(
            0.5 * (_logit(first_probability) + _logit(second_probability))
        )
        ensemble_probability, ensemble_clipped = a61r1.bounded_probability(
            ensemble_probability, stage=f"A62/ensemble/{target_source}"
        )
        unselective = _mask_metrics(
            labels, ensemble_probability, np.ones(len(labels), dtype=bool)
        )
        curve = {}
        for threshold in COVERAGE_GRID:
            accepted = agreement & (minimum_margin >= threshold)
            curve[f"{threshold:.2f}"] = _mask_metrics(
                labels, ensemble_probability, accepted
            )
        primary = curve[f"{PRIMARY_MARGIN:.2f}"]
        family_decision = (
            "issue_selected_pairs"
            if primary["coverage"] >= MIN_FAMILY_COVERAGE_TO_ISSUE
            else "reject_entire_source_family"
        )
        primary_accepted = agreement & (minimum_margin >= PRIMARY_MARGIN)
        for index, pair in enumerate(pairs_by_source[target_source]):
            predictions.append(
                {
                    "held_out_source": target_source,
                    "first_cell": pair.first_cell,
                    "second_cell": pair.second_cell,
                    "label_first_later": int(labels[index]),
                    "relation": pair.relation,
                    "expert_sources": training_sources,
                    "expert_probability_first_later": [
                        float(first_probability[index]),
                        float(second_probability[index]),
                    ],
                    "ensemble_probability_first_later": float(
                        ensemble_probability[index]
                    ),
                    "expert_agreement": bool(agreement[index]),
                    "minimum_expert_margin": float(minimum_margin[index]),
                    "accepted_at_primary_margin": bool(primary_accepted[index]),
                    "source_family_decision": family_decision,
                }
            )
        folds.append(
            {
                "held_out_source": target_source,
                "training_sources": training_sources,
                "identifiable_pair_count": len(labels),
                "qc": qc_by_source[target_source],
                "experts": expert_records,
                "ensemble_probability_clipped_count": ensemble_clipped,
                "unselective_metrics": unselective,
                "risk_coverage_by_minimum_margin": curve,
                "primary_margin": PRIMARY_MARGIN,
                "primary_selective_metrics": primary,
                "source_family_decision": family_decision,
            }
        )

    issued = [
        fold for fold in folds if fold["source_family_decision"] == "issue_selected_pairs"
    ]
    rejected = [
        fold
        for fold in folds
        if fold["source_family_decision"] == "reject_entire_source_family"
    ]
    advance_checks = {
        "at_least_two_held_out_families_issue_selected_pairs": len(issued) >= 2,
        "at_least_one_incompatible_family_rejected": len(rejected) >= 1,
        "issued_family_coverage_at_least_0p20": all(
            fold["primary_selective_metrics"]["coverage"]
            >= MIN_FAMILY_COVERAGE_TO_ISSUE
            for fold in issued
        ),
        "issued_family_accuracy_at_least_0p80": bool(issued)
        and all(
            fold["primary_selective_metrics"]["pair_accuracy"] >= 0.80
            for fold in issued
        ),
        "issued_family_auc_at_least_0p90": bool(issued)
        and all(
            fold["primary_selective_metrics"]["pair_auc"] is not None
            and fold["primary_selective_metrics"]["pair_auc"] >= 0.90
            for fold in issued
        ),
        "input_numerical_identity_contracts_passed": True,
    }
    return {
        "folds": folds,
        "pair_predictions": predictions,
        "primary_margin": PRIMARY_MARGIN,
        "minimum_family_coverage_to_issue": MIN_FAMILY_COVERAGE_TO_ISSUE,
        "issued_source_families": [fold["held_out_source"] for fold in issued],
        "rejected_source_families": [fold["held_out_source"] for fold in rejected],
        "advance_gate": {
            "checks": advance_checks,
            "passed": all(advance_checks.values()),
            "passing_only_authorizes_a_separate_final_model_and_prefix_commitment_protocol": True,
            "passing_does_not_authorize_tongji_truth_access": True,
        },
        "scientific_evidence_increment": 0,
        "interpretation": "post-A61R1 result-informed selective source-within-pair LODO development benchmark; requires sealed holdout confirmation",
    }


load_rows = a61.load_rows
feature_records = a61.feature_records
sha256 = a61.sha256


__all__ = [
    "COVERAGE_GRID",
    "FIXED_C",
    "MIN_FAMILY_COVERAGE_TO_ISSUE",
    "PRIMARY_MARGIN",
    "feature_records",
    "load_rows",
    "run_selective_lodo",
    "sha256",
]
