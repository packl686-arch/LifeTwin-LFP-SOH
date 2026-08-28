"""A65 four-source, unit-invariant, censor-aware pairwise LODO benchmark.

The benchmark is a development-only response to the one-time A64 Tongji
failure.  It never uses Tongji records.  Each source contributes only pairs
whose threshold-crossing order is identified by non-overlapping interval or
right-censor bounds.  The common feature representation uses the first five
capacity observations divided by their within-cell median, so neither Ah scale
nor a source-specific lifetime coordinate is pooled across families.

The primary model is an ensemble of source-specific logistic experts.  A
target pair is issued only when enough experts consider both cells in-domain,
all supported experts agree, and their minimum probability margin clears a
threshold selected by nested source-family validation.  All outer-family
outcomes remain unavailable to fitting, scaling, OOD cutoffs, and selection.
"""

from __future__ import annotations

from dataclasses import dataclass
import hashlib
import json
import math
from pathlib import Path
from typing import Any, Iterable

import numpy as np
from sklearn.ensemble import RandomForestClassifier

from lifetwin.data.farasis_rpt_prefix_a58 import load_farasis_rpt_model_rows
from lifetwin.experiments import a61_interval_pairwise_lodo as a61
from lifetwin.experiments import a61r1_interval_pairwise_lodo as a61r1
from lifetwin.experiments import a59r2_trajectory_source_within_efficacy as a59r2
from lifetwin.experiments.a59_trajectory_source_within_efficacy import Row


COMMON_FEATURE_NAMES = (
    "capacity_norm_first5_pos_01",
    "capacity_norm_first5_pos_02",
    "capacity_norm_first5_pos_03",
    "capacity_norm_first5_pos_04",
    "capacity_norm_first5_pos_05",
    "capacity_norm_first5_delta_01_to_05",
    "capacity_norm_first5_slope_01_to_05",
    "capacity_norm_first5_iqr_01_to_05",
    "capacity_valid_count_first5",
)
LOGISTIC_C_GRID = (0.001, 0.01, 0.1, 1.0)
OOD_QUANTILE_GRID = (0.95, 0.99, 1.0)
MIN_SUPPORT_FRACTION_GRID = (0.5, 1.0)
MARGIN_GRID = (0.0, 0.05, 0.10, 0.20)
MIN_IDENTIFIABLE_PAIRS = 25
MIN_ACCEPTED_PAIRS = 25
MIN_SELECTION_COVERAGE = 0.10
RANDOM_STATE = 20260828


class A65ContractError(ValueError):
    """Raised when a frozen A65 data or evaluation contract is violated."""


@dataclass(frozen=True)
class Expert:
    source: str
    scaler: a61.Scaler
    coefficient: tuple[float, ...]
    c_value: float
    training_pair_count: int
    training_cell_distances: tuple[float, ...]


def _finite_number(value: Any, *, name: str) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise A65ContractError(f"{name} must be a JSON number")
    result = float(value)
    if not math.isfinite(result):
        raise A65ContractError(f"{name} must be finite")
    return result


def common_first5_features(capacities: Iterable[float]) -> tuple[float, ...]:
    """Return the unit-invariant nine-feature first-five representation."""

    values = np.asarray(list(capacities), dtype=float)
    if values.shape != (5,) or not np.isfinite(values).all() or np.any(values <= 0.0):
        raise A65ContractError("exactly five finite positive capacities are required")
    reference = float(np.median(values))
    normalized = values / reference
    slope = float(np.polyfit(np.arange(1.0, 6.0), normalized, 1)[0])
    q1, q3 = np.percentile(normalized, [25.0, 75.0], method="linear")
    features = tuple(
        float(value)
        for value in (
            *normalized,
            normalized[4] - normalized[0],
            slope,
            q3 - q1,
            5.0,
        )
    )
    if len(features) != len(COMMON_FEATURE_NAMES) or not np.isfinite(features).all():
        raise A65ContractError("common feature vector is malformed")
    return features


def _capacity(item: dict[str, Any], *, position: int) -> float:
    for key in ("capacity_Ah", "discharge_capacity_Ah"):
        if key in item:
            value = _finite_number(item[key], name=f"capacity[{position}]")
            if value <= 0.0:
                raise A65ContractError(f"capacity[{position}] must be positive")
            return value
    raise A65ContractError(f"capacity[{position}] is missing")


def load_p100_common_rows(
    prefix_path: Path, endpoint_path: Path, source: str
) -> tuple[list[Row], dict[str, Any]]:
    """Load a released p100 family and replace features with first-five shape."""

    endpoint_rows, qc = a59r2.load_rows(prefix_path, endpoint_path, source)
    features: dict[str, tuple[float, ...]] = {}
    for record in a59r2.iter_json_objects(prefix_path):
        if record.get("source_family_id") != source:
            raise A65ContractError("p100 prefix source identity drift")
        cell = record.get("anonymous_cell_key")
        if not isinstance(cell, str) or not cell or cell in features:
            raise A65ContractError("p100 prefix identity missing or duplicated")
        observations = record.get("prefix_observations")
        if not isinstance(observations, list):
            raise A65ContractError("p100 prefix observations must be a list")
        if len(observations) != 100:
            continue
        first_five: list[float] = []
        for position, item in enumerate(observations[:5], start=1):
            if not isinstance(item, dict) or item.get("coordinate") != position:
                raise A65ContractError("first-five coordinates must be exact 1..5")
            first_five.append(_capacity(item, position=position))
        features[cell] = common_first5_features(first_five)

    rows: list[Row] = []
    for row in endpoint_rows:
        if row.cell not in features:
            raise A65ContractError("at-risk p100 row lacks a complete common prefix")
        vector = features[row.cell]
        rows.append(
            Row(
                row.source,
                row.cell,
                vector,
                vector,
                row.entry,
                row.left,
                row.right,
                row.censor,
                row.event,
            )
        )
    return rows, {
        **qc,
        "common_feature_schema": list(COMMON_FEATURE_NAMES),
        "common_feature_observations": 5,
        "common_feature_reference": "within_cell_median_first_five",
        "lifetime_coordinate_not_pooled_across_sources": True,
    }


def load_farasis_common_rows(archive_path: Path) -> tuple[list[Row], dict[str, Any]]:
    """Load the frozen Farasis grouped-RPT development representation."""

    source_rows, terminal = load_farasis_rpt_model_rows(archive_path)
    rows = [
        Row(
            item.source_family_id,
            item.anonymous_cell_key,
            item.features,
            item.features,
            0.0,
            item.left,
            item.right,
            item.censor,
            item.event_observed,
        )
        for item in source_rows
    ]
    return rows, {
        "at_risk_complete_prefix_count": len(rows),
        "event_count": sum(row.event for row in rows),
        "right_censored_count": sum(not row.event for row in rows),
        "terminal_reason_counts": terminal,
        "common_feature_schema": list(COMMON_FEATURE_NAMES),
        "common_feature_observations": 5,
        "common_feature_reference": "within_cell_median_first_five_grouped_RPT",
        "source_specific_coordinate": "grouped_RPT_ordinal_after_fifth_unique_RPT",
        "lifetime_coordinate_not_pooled_across_sources": True,
    }


def feature_matrix(rows: list[Row]) -> np.ndarray:
    values = np.asarray([row.early_features for row in rows], dtype=float)
    if values.ndim != 2 or values.shape[1] != len(COMMON_FEATURE_NAMES):
        raise A65ContractError("common feature matrix has the wrong shape")
    if not np.isfinite(values).all():
        raise A65ContractError("common feature matrix is non-finite")
    return values


def feature_records(rows: list[Row]) -> list[dict[str, Any]]:
    records = []
    for row in sorted(rows, key=lambda item: item.cell):
        payload = {
            "source_family_id": row.source,
            "anonymous_cell_key": row.cell,
            "feature_names": list(COMMON_FEATURE_NAMES),
            "features": list(row.early_features),
            "endpoint_or_suffix_values_exported": False,
        }
        payload["matrix_digest"] = hashlib.sha256(
            json.dumps(payload, sort_keys=True, separators=(",", ":")).encode("utf-8")
        ).hexdigest()
        records.append(payload)
    return records


def _cell_distances(scaled: np.ndarray) -> np.ndarray:
    if scaled.ndim != 2 or not np.isfinite(scaled).all():
        raise A65ContractError("scaled cell feature matrix is malformed")
    return np.sqrt(np.mean(np.square(scaled), axis=1))


def _fit_expert(
    source: str,
    rows: list[Row],
    pairs: list[a61.Pair],
    c_value: float,
) -> tuple[Expert, Any]:
    scaler = a61.fit_scaler([feature_matrix(rows)])
    scaled = scaler.transform(feature_matrix(rows))
    differences, labels = a61.pair_matrix(scaled, pairs)
    model = a61._fit_logistic(
        differences, labels, np.ones(len(labels), dtype=float), c_value
    )
    distances = _cell_distances(scaled)
    return (
        Expert(
            source=source,
            scaler=scaler,
            coefficient=tuple(float(value) for value in model.coef_[0]),
            c_value=float(c_value),
            training_pair_count=len(pairs),
            training_cell_distances=tuple(float(value) for value in distances),
        ),
        model,
    )


def _expert_target(
    expert: Expert,
    model: Any,
    target_rows: list[Row],
    target_pairs: list[a61.Pair],
) -> dict[str, Any]:
    scaled = expert.scaler.transform(feature_matrix(target_rows))
    differences, labels = a61.pair_matrix(scaled, target_pairs)
    probability, clipped = a61r1.bounded_probability(
        model.predict_proba(differences)[:, 1], stage=f"A65/{expert.source}"
    )
    cell_distance = _cell_distances(scaled)
    pair_distance = np.asarray(
        [
            max(cell_distance[pair.first_index], cell_distance[pair.second_index])
            for pair in target_pairs
        ],
        dtype=float,
    )
    return {
        "expert": expert,
        "probability": probability,
        "labels": labels,
        "pair_distance": pair_distance,
        "probability_clipped_count": clipped,
    }


def _logit(probability: np.ndarray) -> np.ndarray:
    bounded, _ = a61r1.bounded_probability(probability, stage="A65/logit")
    return np.log(bounded) - np.log1p(-bounded)


def _masked_metrics(
    labels: np.ndarray, probability: np.ndarray, accepted: np.ndarray
) -> dict[str, Any]:
    if len(labels) == 0 or len(probability) != len(labels) or len(accepted) != len(labels):
        raise A65ContractError("metric vectors are empty or misaligned")
    count = int(np.count_nonzero(accepted))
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
    selected_labels = labels[accepted]
    selected_probability = probability[accepted]
    result = a61._metrics(selected_labels, selected_probability)
    return {
        "status": "scored",
        "accepted_pair_count": count,
        "coverage": float(count / len(labels)),
        **result,
        "selective_risk": 1.0 - result["pair_accuracy"],
    }


def _selector(
    predictions: list[dict[str, Any]],
    *,
    ood_quantile: float,
    minimum_support_fraction: float,
    margin: float,
) -> dict[str, Any]:
    if not predictions:
        raise A65ContractError("selector requires at least one expert")
    labels = predictions[0]["labels"]
    if any(not np.array_equal(labels, item["labels"]) for item in predictions):
        raise A65ContractError("expert target labels differ")
    probability = np.vstack([item["probability"] for item in predictions])
    cutoffs = np.asarray(
        [
            np.quantile(
                np.asarray(item["expert"].training_cell_distances, dtype=float),
                ood_quantile,
                method="linear",
            )
            for item in predictions
        ],
        dtype=float,
    )
    support = np.vstack(
        [item["pair_distance"] <= cutoff for item, cutoff in zip(predictions, cutoffs, strict=True)]
    )
    required = max(1, int(math.ceil(minimum_support_fraction * len(predictions))))
    support_count = np.sum(support, axis=0)
    enough_support = support_count >= required
    votes = probability >= 0.5
    positive = np.sum(votes & support, axis=0)
    negative = np.sum((~votes) & support, axis=0)
    unanimous = (positive == support_count) | (negative == support_count)
    expert_margin = np.abs(probability - 0.5)
    masked_margin = np.where(support, expert_margin, np.inf)
    minimum_margin = np.min(masked_margin, axis=0)
    minimum_margin = np.where(support_count > 0, minimum_margin, 0.0)
    logits = np.vstack([_logit(item["probability"]) for item in predictions])
    logit_sum = np.sum(np.where(support, logits, 0.0), axis=0)
    denominator = np.maximum(support_count, 1)
    ensemble_probability = a61._sigmoid(logit_sum / denominator)
    ensemble_probability, clipped = a61r1.bounded_probability(
        ensemble_probability, stage="A65/selector_ensemble"
    )
    accepted = enough_support & unanimous & (minimum_margin >= margin)
    return {
        "labels": labels,
        "probability": ensemble_probability,
        "accepted": accepted,
        "support": support,
        "support_count": support_count,
        "minimum_margin": minimum_margin,
        "ood_cutoffs": cutoffs,
        "ensemble_probability_clipped_count": clipped,
        "metrics": _masked_metrics(labels, ensemble_probability, accepted),
    }


def _unselective_expert_metrics(predictions: list[dict[str, Any]]) -> dict[str, Any]:
    labels = predictions[0]["labels"]
    probability = a61._sigmoid(
        np.mean(np.vstack([_logit(item["probability"]) for item in predictions]), axis=0)
    )
    probability, clipped = a61r1.bounded_probability(
        probability, stage="A65/unselective_expert_ensemble"
    )
    return {
        **_masked_metrics(labels, probability, np.ones(len(labels), dtype=bool)),
        "probability": probability,
        "probability_clipped_count": clipped,
    }


def _candidate_grid() -> list[dict[str, float]]:
    return [
        {
            "c_value": c_value,
            "ood_quantile": quantile,
            "minimum_support_fraction": support,
            "margin": margin,
        }
        for c_value in LOGISTIC_C_GRID
        for quantile in OOD_QUANTILE_GRID
        for support in MIN_SUPPORT_FRACTION_GRID
        for margin in MARGIN_GRID
    ]


def _candidate_identity(candidate: dict[str, float]) -> str:
    return (
        f"C={candidate['c_value']};q={candidate['ood_quantile']};"
        f"support={candidate['minimum_support_fraction']};margin={candidate['margin']}"
    )


def _select_primary_candidate(
    train_sources: list[str],
    rows_by_source: dict[str, list[Row]],
    pairs_by_source: dict[str, list[a61.Pair]],
) -> tuple[dict[str, float], dict[str, Any]]:
    cache: dict[tuple[str, float], list[dict[str, Any]]] = {}
    for validation_source in train_sources:
        fitting_sources = [source for source in train_sources if source != validation_source]
        for c_value in LOGISTIC_C_GRID:
            predictions = []
            for source in fitting_sources:
                expert, model = _fit_expert(
                    source, rows_by_source[source], pairs_by_source[source], c_value
                )
                predictions.append(
                    _expert_target(
                        expert,
                        model,
                        rows_by_source[validation_source],
                        pairs_by_source[validation_source],
                    )
                )
            cache[(validation_source, c_value)] = predictions

    summaries: list[dict[str, Any]] = []
    for index, candidate in enumerate(_candidate_grid()):
        family = {}
        for validation_source in train_sources:
            selected = _selector(
                cache[(validation_source, candidate["c_value"])],
                ood_quantile=candidate["ood_quantile"],
                minimum_support_fraction=candidate["minimum_support_fraction"],
                margin=candidate["margin"],
            )
            family[validation_source] = selected["metrics"]
        eligible = all(
            item["accepted_pair_count"] >= MIN_ACCEPTED_PAIRS
            and item["coverage"] >= MIN_SELECTION_COVERAGE
            and item["pair_auc"] is not None
            for item in family.values()
        )
        scored = [item for item in family.values() if item["pair_accuracy"] is not None]
        minimum_accuracy = min((item["pair_accuracy"] for item in scored), default=-1.0)
        macro_auc = float(np.mean([item["pair_auc"] for item in scored])) if scored and all(item["pair_auc"] is not None for item in scored) else -1.0
        macro_accuracy = float(np.mean([item["pair_accuracy"] for item in scored])) if scored else -1.0
        macro_log_loss = float(np.mean([item["pair_log_loss"] for item in scored])) if scored else float("inf")
        macro_coverage = float(np.mean([item["coverage"] for item in family.values()]))
        summaries.append(
            {
                "grid_index": index,
                "candidate_id": _candidate_identity(candidate),
                "candidate": candidate,
                "eligible": eligible,
                "minimum_family_accuracy": minimum_accuracy,
                "macro_auc": macro_auc,
                "macro_accuracy": macro_accuracy,
                "macro_log_loss": macro_log_loss,
                "macro_coverage": macro_coverage,
                "family_metrics": family,
            }
        )
    eligible_rows = [item for item in summaries if item["eligible"]]
    pool = eligible_rows if eligible_rows else summaries
    selected = max(
        pool,
        key=lambda item: (
            item["minimum_family_accuracy"],
            item["macro_auc"],
            item["macro_accuracy"],
            -item["macro_log_loss"],
            item["macro_coverage"],
            -item["grid_index"],
        ),
    )
    return dict(selected["candidate"]), {
        "selection_status": "minimum_contract_met" if eligible_rows else "fallback_no_candidate_met_minimum_contract",
        "selected_candidate_id": selected["candidate_id"],
        "selected_summary": selected,
        "candidate_count": len(summaries),
        "eligible_candidate_count": len(eligible_rows),
        "all_candidate_summaries": summaries,
    }


def _training_stack(
    sources: list[str],
    rows_by_source: dict[str, list[Row]],
    pairs_by_source: dict[str, list[a61.Pair]],
    scaler: a61.Scaler,
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    differences, labels = [], []
    source_pairs: dict[str, list[a61.Pair]] = {}
    for source in sorted(sources):
        matrix = scaler.transform(feature_matrix(rows_by_source[source]))
        current_x, current_y = a61.pair_matrix(matrix, pairs_by_source[source])
        differences.append(current_x)
        labels.append(current_y)
        source_pairs[source] = pairs_by_source[source]
    return (
        np.vstack(differences),
        np.concatenate(labels),
        a61._family_equal_weights(source_pairs),
    )


def _select_pooled_c(
    train_sources: list[str],
    rows_by_source: dict[str, list[Row]],
    pairs_by_source: dict[str, list[a61.Pair]],
) -> tuple[float, dict[str, float]]:
    scores = {}
    for c_value in LOGISTIC_C_GRID:
        losses = []
        for validation in train_sources:
            fitting = [source for source in train_sources if source != validation]
            scaler = a61.fit_scaler(feature_matrix(rows_by_source[source]) for source in fitting)
            x, y, weight = _training_stack(fitting, rows_by_source, pairs_by_source, scaler)
            model = a61._fit_logistic(x, y, weight, c_value)
            validation_x, validation_y = a61.pair_matrix(
                scaler.transform(feature_matrix(rows_by_source[validation])),
                pairs_by_source[validation],
            )
            probability, _ = a61r1.bounded_probability(
                model.predict_proba(validation_x)[:, 1], stage="A65/pooled_inner"
            )
            losses.append(a61._metrics(validation_y, probability)["pair_log_loss"])
        scores[str(c_value)] = float(np.mean(losses))
    best = min(scores.values())
    selected = min(float(key) for key, value in scores.items() if abs(value - best) <= 1e-12)
    return selected, scores


def _pooled_logistic(
    train_sources: list[str],
    target_source: str,
    rows_by_source: dict[str, list[Row]],
    pairs_by_source: dict[str, list[a61.Pair]],
) -> tuple[dict[str, Any], np.ndarray]:
    c_value, inner = _select_pooled_c(train_sources, rows_by_source, pairs_by_source)
    scaler = a61.fit_scaler(feature_matrix(rows_by_source[source]) for source in train_sources)
    x, y, weight = _training_stack(train_sources, rows_by_source, pairs_by_source, scaler)
    model = a61._fit_logistic(x, y, weight, c_value)
    target_x, target_y = a61.pair_matrix(
        scaler.transform(feature_matrix(rows_by_source[target_source])), pairs_by_source[target_source]
    )
    probability, clipped = a61r1.bounded_probability(
        model.predict_proba(target_x)[:, 1], stage="A65/pooled_outer"
    )
    return {
        "model_id": "family_equal_pooled_logistic_first5",
        "selected_c": c_value,
        "inner_family_macro_log_loss_by_c": inner,
        "probability_clipped_count": clipped,
        **a61._metrics(target_y, probability),
    }, probability


def _random_forest(
    train_sources: list[str],
    target_source: str,
    rows_by_source: dict[str, list[Row]],
    pairs_by_source: dict[str, list[a61.Pair]],
) -> tuple[dict[str, Any], np.ndarray]:
    scaler = a61.fit_scaler(feature_matrix(rows_by_source[source]) for source in train_sources)
    x, y, weight = _training_stack(train_sources, rows_by_source, pairs_by_source, scaler)
    model = RandomForestClassifier(
        n_estimators=500,
        max_depth=4,
        min_samples_leaf=5,
        max_features="sqrt",
        random_state=RANDOM_STATE,
        n_jobs=1,
    ).fit(x, y, sample_weight=weight)
    target_x, target_y = a61.pair_matrix(
        scaler.transform(feature_matrix(rows_by_source[target_source])), pairs_by_source[target_source]
    )
    forward = model.predict_proba(target_x)[:, 1]
    reverse = model.predict_proba(-target_x)[:, 1]
    probability, clipped = a61r1.bounded_probability(
        0.5 * (forward + 1.0 - reverse), stage="A65/rf_outer"
    )
    return {
        "model_id": "family_equal_random_forest_first5",
        "fixed_hyperparameters": {
            "n_estimators": 500,
            "max_depth": 4,
            "min_samples_leaf": 5,
            "max_features": "sqrt",
            "random_state": RANDOM_STATE,
        },
        "probability_clipped_count": clipped,
        **a61._metrics(target_y, probability),
    }, probability


def _direct_pos5(
    train_sources: list[str],
    target_source: str,
    rows_by_source: dict[str, list[Row]],
    pairs_by_source: dict[str, list[a61.Pair]],
) -> tuple[dict[str, Any], np.ndarray]:
    training = np.concatenate([feature_matrix(rows_by_source[source])[:, 4] for source in train_sources])
    scale = float(np.std(training, ddof=0))
    if not math.isfinite(scale) or scale <= 1e-12:
        scale = 1.0
    target = feature_matrix(rows_by_source[target_source])[:, [4]] / scale
    differences, labels = a61.pair_matrix(target, pairs_by_source[target_source])
    probability, clipped = a61r1.bounded_probability(
        a61._sigmoid(differences[:, 0]), stage="A65/direct_pos5"
    )
    return {
        "model_id": "direct_normalized_pos5_capacity_rank",
        "outcome_free_training_scale": scale,
        "probability_clipped_count": clipped,
        **a61._metrics(labels, probability),
    }, probability


def run_four_source_lodo(
    rows_by_source: dict[str, list[Row]], qc_by_source: dict[str, Any]
) -> dict[str, Any]:
    if len(rows_by_source) != 4 or set(rows_by_source) != set(qc_by_source):
        raise A65ContractError("A65 requires exactly four bound development families")
    rows_by_source = {
        source: sorted(rows, key=lambda row: row.cell) for source, rows in rows_by_source.items()
    }
    for source, rows in rows_by_source.items():
        if not rows or any(row.source != source for row in rows):
            raise A65ContractError("row source identity does not equal bound family")
        feature_matrix(rows)
    pairs_by_source = {
        source: a61.comparable_pairs(rows) for source, rows in rows_by_source.items()
    }
    if any(len(pairs) < MIN_IDENTIFIABLE_PAIRS for pairs in pairs_by_source.values()):
        raise A65ContractError("a source has fewer than 25 identifiable pairs")

    folds: list[dict[str, Any]] = []
    pair_predictions: list[dict[str, Any]] = []
    for target_source in sorted(rows_by_source):
        train_sources = [source for source in sorted(rows_by_source) if source != target_source]
        candidate, selection = _select_primary_candidate(
            train_sources, rows_by_source, pairs_by_source
        )
        expert_outputs = []
        expert_records = []
        for source in train_sources:
            expert, model = _fit_expert(
                source, rows_by_source[source], pairs_by_source[source], candidate["c_value"]
            )
            target = _expert_target(
                expert, model, rows_by_source[target_source], pairs_by_source[target_source]
            )
            expert_outputs.append(target)
            expert_records.append(
                {
                    "source_family_id": source,
                    "c_value": candidate["c_value"],
                    "training_pair_count": expert.training_pair_count,
                    "scaler": {"mean": list(expert.scaler.mean), "scale": list(expert.scaler.scale)},
                    "coefficient": list(expert.coefficient),
                    "training_cell_distance_min": min(expert.training_cell_distances),
                    "training_cell_distance_max": max(expert.training_cell_distances),
                    "target_probability_clipped_count": target["probability_clipped_count"],
                }
            )
        primary = _selector(
            expert_outputs,
            ood_quantile=candidate["ood_quantile"],
            minimum_support_fraction=candidate["minimum_support_fraction"],
            margin=candidate["margin"],
        )
        unselective = _unselective_expert_metrics(expert_outputs)
        family_decision = (
            "issue_selected_pairs"
            if primary["metrics"]["accepted_pair_count"] >= MIN_ACCEPTED_PAIRS
            and primary["metrics"]["coverage"] >= MIN_SELECTION_COVERAGE
            else "reject_entire_source_family"
        )
        pooled, pooled_probability = _pooled_logistic(
            train_sources, target_source, rows_by_source, pairs_by_source
        )
        forest, forest_probability = _random_forest(
            train_sources, target_source, rows_by_source, pairs_by_source
        )
        direct, direct_probability = _direct_pos5(
            train_sources, target_source, rows_by_source, pairs_by_source
        )
        labels = primary["labels"]
        for index, pair in enumerate(pairs_by_source[target_source]):
            pair_predictions.append(
                {
                    "held_out_source": target_source,
                    "first_cell": pair.first_cell,
                    "second_cell": pair.second_cell,
                    "label_first_later": int(labels[index]),
                    "relation": pair.relation,
                    "primary_probability_first_later": float(primary["probability"][index]),
                    "primary_accepted": bool(primary["accepted"][index]),
                    "expert_probability_first_later": [
                        float(item["probability"][index]) for item in expert_outputs
                    ],
                    "expert_pair_supported": [
                        bool(primary["support"][expert_index, index])
                        for expert_index in range(len(expert_outputs))
                    ],
                    "pooled_logistic_probability_first_later": float(pooled_probability[index]),
                    "random_forest_probability_first_later": float(forest_probability[index]),
                    "direct_pos5_probability_first_later": float(direct_probability[index]),
                }
            )
        folds.append(
            {
                "held_out_source": target_source,
                "training_sources": train_sources,
                "at_risk_row_count": len(rows_by_source[target_source]),
                "identifiable_pair_count": len(pairs_by_source[target_source]),
                "qc": qc_by_source[target_source],
                "primary_candidate": candidate,
                "inner_source_family_selection": selection,
                "source_experts": expert_records,
                "family_decision": family_decision,
                "primary_selective_metrics": primary["metrics"],
                "primary_ood_cutoff_by_expert": {
                    source: float(value)
                    for source, value in zip(train_sources, primary["ood_cutoffs"], strict=True)
                },
                "unselective_expert_metrics": {
                    key: value for key, value in unselective.items() if key != "probability"
                },
                "strong_baselines": [pooled, forest, direct],
            }
        )

    issued = [fold for fold in folds if fold["family_decision"] == "issue_selected_pairs"]
    baseline_ids = [
        "family_equal_pooled_logistic_first5",
        "family_equal_random_forest_first5",
        "direct_normalized_pos5_capacity_rank",
    ]
    baseline_macro = {}
    for model_id in baseline_ids:
        values = [
            next(item for item in fold["strong_baselines"] if item["model_id"] == model_id)
            for fold in folds
        ]
        baseline_macro[model_id] = {
            metric: float(np.mean([item[metric] for item in values]))
            for metric in ("pair_accuracy", "pair_auc", "pair_log_loss")
        }
    issued_accuracy = [fold["primary_selective_metrics"]["pair_accuracy"] for fold in issued]
    issued_auc = [fold["primary_selective_metrics"]["pair_auc"] for fold in issued]
    selective_risk_nonworse = all(
        fold["primary_selective_metrics"]["selective_risk"]
        <= fold["unselective_expert_metrics"]["selective_risk"] + 0.02
        for fold in issued
    )
    checks = {
        "four_unique_development_families": len(rows_by_source) == 4,
        "minimum_25_identifiable_pairs_every_family": all(
            len(pairs) >= MIN_IDENTIFIABLE_PAIRS for pairs in pairs_by_source.values()
        ),
        "at_least_three_held_out_families_issued": len(issued) >= 3,
        "each_issued_family_has_25_pairs_and_0p10_coverage": bool(issued)
        and all(
            fold["primary_selective_metrics"]["accepted_pair_count"] >= MIN_ACCEPTED_PAIRS
            and fold["primary_selective_metrics"]["coverage"] >= MIN_SELECTION_COVERAGE
            for fold in issued
        ),
        "issued_family_macro_accuracy_at_least_0p75": bool(issued_accuracy)
        and float(np.mean(issued_accuracy)) >= 0.75,
        "issued_family_macro_auc_at_least_0p80": bool(issued_auc)
        and all(value is not None for value in issued_auc)
        and float(np.mean(issued_auc)) >= 0.80,
        "worst_issued_family_accuracy_at_least_0p65": bool(issued_accuracy)
        and min(issued_accuracy) >= 0.65,
        "selective_risk_not_worse_than_unselective_by_more_than_0p02": selective_risk_nonworse,
        "input_identity_and_numerical_contracts_passed": True,
    }
    return {
        "folds": folds,
        "pair_predictions": pair_predictions,
        "feature_names": list(COMMON_FEATURE_NAMES),
        "pair_count_by_source": {
            source: len(pairs) for source, pairs in pairs_by_source.items()
        },
        "row_count_by_source": {
            source: len(rows) for source, rows in rows_by_source.items()
        },
        "issued_source_families": [fold["held_out_source"] for fold in issued],
        "rejected_source_families": [
            fold["held_out_source"] for fold in folds if fold not in issued
        ],
        "strong_baseline_family_macro_metrics": baseline_macro,
        "advance_gate": {
            "checks": checks,
            "passed": all(checks.values()),
            "passing_only_authorizes_a_separate_final_model_and_RWTH_prediction_commitment": True,
            "passing_does_not_authorize_RWTH_truth_access": True,
        },
        "tongji": {
            "outcomes_used_in_A65": False,
            "A64_consumed_failed_holdout_reused_as_unseen": False,
        },
        "scientific_evidence_increment": 0,
        "interpretation": "post-A64 result-informed four-development-family LODO/OOD benchmark; source-specific time coordinates are never pooled and RWTH remains unopened",
    }


__all__ = [
    "A65ContractError",
    "COMMON_FEATURE_NAMES",
    "common_first5_features",
    "feature_records",
    "load_farasis_common_rows",
    "load_p100_common_rows",
    "run_four_source_lodo",
]
