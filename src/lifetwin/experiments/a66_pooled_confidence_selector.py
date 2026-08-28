"""A66 fixed confidence selector on immutable A65 pooled-LODO predictions.

This is a deliberately small post-result development step.  It reads only the
strict finite pair-prediction payload from A65; the A65 aggregate is excluded
because its exploratory candidate audit contains non-finite one-class AUC
values.  A pair is accepted exactly when the family-equal pooled-logistic
probability has ``abs(p - 0.5) >= 0.10``.  A held-out family is issued only if
at least 25 pairs and 10 percent of identifiable pairs remain.
"""

from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Any, Iterable

import numpy as np

from lifetwin.experiments import a61_interval_pairwise_lodo as a61


MARGIN = 0.10
MIN_ACCEPTED_PAIRS = 25
MIN_FAMILY_COVERAGE = 0.10
EXPECTED_SOURCES = {
    "FARASIS_COMMERCIAL_NMC",
    "MATR_A123_FASTCHARGE",
    "MICHIGAN_BATTERY_LAB_NMC",
    "UCONN_ISU_ILCC_AGING",
}
PROBABILITY_FIELDS = {
    "pooled_logistic": "pooled_logistic_probability_first_later",
    "random_forest": "random_forest_probability_first_later",
    "direct_pos5": "direct_pos5_probability_first_later",
}


class A66ContractError(ValueError):
    """Raised when immutable A65 pair rows violate the A66 lock."""


def _reject_constant(value: str) -> None:
    raise A66ContractError(f"non-standard/non-finite JSON constant: {value}")


def _strict_int_label(value: Any) -> int:
    if isinstance(value, bool) or not isinstance(value, int) or value not in (0, 1):
        raise A66ContractError("pair label must be integer 0 or 1")
    return value


def _probability(value: Any, *, field: str) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise A66ContractError(f"{field} must be numeric")
    result = float(value)
    if not math.isfinite(result) or not 0.0 < result < 1.0:
        raise A66ContractError(f"{field} must be finite and strictly inside (0,1)")
    return result


def load_pair_rows(path: Path) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    identities: set[tuple[str, str, str]] = set()
    for line_number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
        if not line.strip():
            continue
        try:
            record = json.loads(line, parse_constant=_reject_constant)
        except (json.JSONDecodeError, TypeError) as error:
            raise A66ContractError(f"malformed pair row at line {line_number}") from error
        if not isinstance(record, dict):
            raise A66ContractError("pair row must be a JSON object")
        source = record.get("held_out_source")
        first = record.get("first_cell")
        second = record.get("second_cell")
        if source not in EXPECTED_SOURCES:
            raise A66ContractError("held-out source identity is missing or unexpected")
        if not isinstance(first, str) or not first or not isinstance(second, str) or not second:
            raise A66ContractError("pair cell identity is missing")
        if first == second:
            raise A66ContractError("a pair contains the same cell twice")
        identity = (source, first, second)
        if identity in identities:
            raise A66ContractError("duplicate pair identity")
        identities.add(identity)
        label = _strict_int_label(record.get("label_first_later"))
        probabilities = {
            model: _probability(record.get(field), field=field)
            for model, field in PROBABILITY_FIELDS.items()
        }
        rows.append(
            {
                "held_out_source": source,
                "first_cell": first,
                "second_cell": second,
                "label_first_later": label,
                "relation": record.get("relation"),
                **{f"{model}_probability": value for model, value in probabilities.items()},
            }
        )
    if not rows or {row["held_out_source"] for row in rows} != EXPECTED_SOURCES:
        raise A66ContractError("pair payload does not contain exactly four source families")
    return rows


def _metrics(
    labels: np.ndarray, probability: np.ndarray, mask: np.ndarray
) -> dict[str, Any]:
    count = int(np.count_nonzero(mask))
    if count == 0:
        return {
            "status": "no_predictions",
            "pair_count": 0,
            "pair_accuracy": None,
            "pair_auc": None,
            "pair_log_loss": None,
            "risk": None,
        }
    selected_labels = labels[mask]
    selected_probability = probability[mask]
    if len(np.unique(selected_labels)) != 2:
        raise A66ContractError("a scored A66 subset must contain both labels")
    values = a61._metrics(selected_labels, selected_probability)
    return {
        "status": "scored",
        "pair_count": count,
        **values,
        "risk": 1.0 - values["pair_accuracy"],
    }


def evaluate_fixed_selector(rows: Iterable[dict[str, Any]]) -> dict[str, Any]:
    records = list(rows)
    if not records:
        raise A66ContractError("A66 requires non-empty pair rows")
    folds = []
    decisions = []
    for source in sorted(EXPECTED_SOURCES):
        source_rows = [row for row in records if row["held_out_source"] == source]
        labels = np.asarray([row["label_first_later"] for row in source_rows], dtype=int)
        pooled = np.asarray([row["pooled_logistic_probability"] for row in source_rows], dtype=float)
        accepted = np.abs(pooled - 0.5) >= MARGIN
        coverage = float(np.mean(accepted))
        primary = _metrics(labels, pooled, accepted)
        unselective = _metrics(labels, pooled, np.ones(len(labels), dtype=bool))
        baselines = {}
        for model in ("random_forest", "direct_pos5"):
            probability = np.asarray(
                [row[f"{model}_probability"] for row in source_rows], dtype=float
            )
            baselines[model] = _metrics(labels, probability, accepted)
        decision = (
            "issue_selected_pairs"
            if primary["pair_count"] >= MIN_ACCEPTED_PAIRS
            and coverage >= MIN_FAMILY_COVERAGE
            else "reject_entire_source_family"
        )
        folds.append(
            {
                "held_out_source": source,
                "identifiable_pair_count": len(source_rows),
                "family_decision": decision,
                "accepted_pair_count": primary["pair_count"],
                "coverage": coverage,
                "primary_pooled_logistic": primary,
                "unselective_pooled_logistic": unselective,
                "same_accepted_pairs_strong_baselines": baselines,
            }
        )
        for index, row in enumerate(source_rows):
            decisions.append(
                {
                    **row,
                    "absolute_pooled_margin": float(abs(pooled[index] - 0.5)),
                    "accepted": bool(accepted[index]),
                    "family_decision": decision,
                }
            )

    issued = [fold for fold in folds if fold["family_decision"] == "issue_selected_pairs"]
    rejected = [fold for fold in folds if fold["family_decision"] != "issue_selected_pairs"]
    macro = {}
    for model, path in (
        ("pooled_logistic", ("primary_pooled_logistic",)),
        ("random_forest", ("same_accepted_pairs_strong_baselines", "random_forest")),
        ("direct_pos5", ("same_accepted_pairs_strong_baselines", "direct_pos5")),
    ):
        model_rows = []
        for fold in issued:
            value: Any = fold
            for key in path:
                value = value[key]
            model_rows.append(value)
        macro[model] = {
            metric: float(np.mean([item[metric] for item in model_rows]))
            for metric in ("pair_accuracy", "pair_auc", "pair_log_loss")
        }
    primary_macro = macro.get("pooled_logistic", {})
    checks = {
        "exactly_four_source_families": len(folds) == 4,
        "at_least_three_families_issued": len(issued) >= 3,
        "at_least_one_family_rejected": len(rejected) >= 1,
        "each_issued_family_has_25_pairs_and_0p10_coverage": bool(issued)
        and all(
            fold["accepted_pair_count"] >= MIN_ACCEPTED_PAIRS
            and fold["coverage"] >= MIN_FAMILY_COVERAGE
            for fold in issued
        ),
        "issued_family_macro_accuracy_at_least_0p80": bool(primary_macro)
        and primary_macro["pair_accuracy"] >= 0.80,
        "issued_family_macro_auc_at_least_0p85": bool(primary_macro)
        and primary_macro["pair_auc"] >= 0.85,
        "worst_issued_family_accuracy_at_least_0p75": bool(issued)
        and min(fold["primary_pooled_logistic"]["pair_accuracy"] for fold in issued) >= 0.75,
        "selective_accuracy_improves_over_unselective_in_every_issued_family": bool(issued)
        and all(
            fold["primary_pooled_logistic"]["pair_accuracy"]
            > fold["unselective_pooled_logistic"]["pair_accuracy"]
            for fold in issued
        ),
        "primary_macro_accuracy_exceeds_both_strong_baselines": bool(primary_macro)
        and all(
            primary_macro["pair_accuracy"] > macro[model]["pair_accuracy"]
            for model in ("random_forest", "direct_pos5")
        ),
        "primary_macro_auc_exceeds_both_strong_baselines": bool(primary_macro)
        and all(
            primary_macro["pair_auc"] > macro[model]["pair_auc"]
            for model in ("random_forest", "direct_pos5")
        ),
        "all_loaded_pair_metrics_finite": True,
    }
    return {
        "fixed_margin": MARGIN,
        "minimum_family_coverage": MIN_FAMILY_COVERAGE,
        "minimum_accepted_pairs": MIN_ACCEPTED_PAIRS,
        "folds": folds,
        "pair_decisions": decisions,
        "issued_source_families": [fold["held_out_source"] for fold in issued],
        "rejected_source_families": [fold["held_out_source"] for fold in rejected],
        "issued_family_macro_metrics_on_same_accepted_pairs": macro,
        "advance_gate": {
            "checks": checks,
            "passed": all(checks.values()),
            "passing_only_authorizes_new_final_model_and_RWTH_prediction_commitment": True,
            "passing_does_not_authorize_RWTH_truth_access": True,
        },
        "scientific_evidence_increment": 0,
        "interpretation": "post-A65 result-informed confidence selector over immutable development OOF rows; independent efficacy requires one-time RWTH scoring after a new commitment",
    }


__all__ = [
    "A66ContractError",
    "MARGIN",
    "evaluate_fixed_selector",
    "load_pair_rows",
]
