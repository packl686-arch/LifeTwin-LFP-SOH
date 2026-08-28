from __future__ import annotations

from dataclasses import dataclass
import math
from typing import Mapping, Sequence

import numpy as np
import pandas as pd
from sklearn.preprocessing import StandardScaler

from lifetwin.data.integrity import canonical_json_sha256
from lifetwin.experiments.early_cycle_model_grid import (
    _join_source_labels,
    _validate_execution_scope,
    _validate_feature_frame,
)
from lifetwin.features.early_cycle_landmark import (
    LANDMARK_ID_COLUMNS,
    SHARED_FEATURE_COLUMNS,
)


SCORE_COLUMNS = (
    *LANDMARK_ID_COLUMNS,
    "ambiguity_raw",
    "ambiguity_identifiable",
    "ambiguity_percentile",
    "domain_distance_raw",
    "domain_percentile",
    "uncertainty_log_scale_raw",
    "uncertainty_percentile",
    "joint_risk_score",
)


class EarlyCycleScoreError(ValueError):
    """Raised when a leakage-safe selective risk score cannot be identified."""


@dataclass(frozen=True)
class SelectiveScoreBundle:
    scores: pd.DataFrame
    receipt: dict[str, object]


def simplex_weight_grid(*, step: float = 0.25) -> tuple[tuple[float, float, float], ...]:
    if not math.isclose(step, 0.25):
        raise EarlyCycleScoreError("the frozen joint-score step is 0.25")
    denominator = 4
    return tuple(
        (alpha / denominator, beta / denominator, gamma / denominator)
        for alpha in range(denominator + 1)
        for beta in range(denominator + 1 - alpha)
        for gamma in [denominator - alpha - beta]
    )


def _distance_matrix(left: np.ndarray, right: np.ndarray) -> np.ndarray:
    squared = np.sum(np.square(left[:, None, :] - right[None, :, :]), axis=2)
    return np.sqrt(np.maximum(squared, 0.0))


def _row_neighbor_values(
    distances: np.ndarray,
    values: np.ndarray,
    *,
    k: int,
    exclude_diagonal: bool,
) -> tuple[np.ndarray, np.ndarray]:
    working = distances.copy()
    if exclude_diagonal:
        if working.shape[0] != working.shape[1]:
            raise EarlyCycleScoreError("diagonal exclusion requires a square matrix")
        np.fill_diagonal(working, np.inf)
    if k < 1 or k > working.shape[1] - int(exclude_diagonal):
        raise EarlyCycleScoreError("neighbor k exceeds available source support")
    indices = np.argpartition(working, kth=k - 1, axis=1)[:, :k]
    selected_distances = np.take_along_axis(working, indices, axis=1)
    ordering = np.argsort(selected_distances, axis=1, kind="stable")
    indices = np.take_along_axis(indices, ordering, axis=1)
    selected_distances = np.take_along_axis(working, indices, axis=1)
    return selected_distances, values[indices]


def _dispersion(values: np.ndarray, *, method: str) -> np.ndarray:
    if method == "median_absolute_deviation":
        center = np.median(values, axis=1, keepdims=True)
        return np.median(np.abs(values - center), axis=1)
    if method == "interquartile_range":
        return np.quantile(values, 0.75, axis=1) - np.quantile(
            values, 0.25, axis=1
        )
    raise EarlyCycleScoreError("unsupported ambiguity dispersion")


def _midrank_percentile(reference: np.ndarray, values: np.ndarray) -> np.ndarray:
    if len(reference) == 0 or not np.isfinite(reference).all():
        raise EarlyCycleScoreError("score reference must be finite and non-empty")
    result = np.empty(len(values), dtype=float)
    for index, value in enumerate(values):
        less = int(np.sum(reference < value))
        equal = int(np.sum(reference == value))
        result[index] = (less + 0.5 * equal) / len(reference)
    return np.clip(result, 0.0, 1.0)


def build_selective_scores(
    source_features: pd.DataFrame,
    source_labels: pd.DataFrame,
    target_features: pd.DataFrame,
    *,
    source_cross_fitted_uncertainty: Sequence[float],
    target_uncertainty: Sequence[float],
    neighbor_k: int,
    ambiguity_dispersion: str,
    joint_weights: tuple[float, float, float],
    execution_scope: str,
    authorization_receipt: Mapping[str, str] | None = None,
    support_quantile: float = 0.99,
) -> SelectiveScoreBundle:
    source = _validate_feature_frame(source_features, role="source")
    target = _validate_feature_frame(target_features, role="target")
    if set(source["source_family_id"]) & set(target["source_family_id"]):
        raise EarlyCycleScoreError("source and target families overlap")
    authorization_id = _validate_execution_scope(
        source,
        target,
        execution_scope=execution_scope,
        authorization_receipt=authorization_receipt,
    )
    joined = _join_source_labels(source, source_labels)
    observed = joined["event_observed"].to_numpy(dtype=bool)
    if int(observed.sum()) <= neighbor_k:
        raise EarlyCycleScoreError("observed source labels cannot support neighbor k")
    if len(source) <= neighbor_k:
        raise EarlyCycleScoreError("source domain cannot support neighbor k")
    if not 0 < support_quantile < 1:
        raise EarlyCycleScoreError("support quantile must lie in (0, 1)")
    if len(joint_weights) != 3 or not all(
        math.isfinite(value) and value >= 0 for value in joint_weights
    ):
        raise EarlyCycleScoreError("joint weights must be three finite nonnegative values")
    if not math.isclose(sum(joint_weights), 1.0, abs_tol=1e-12):
        raise EarlyCycleScoreError("joint weights must sum to one")
    if joint_weights not in simplex_weight_grid():
        raise EarlyCycleScoreError("joint weights are outside the frozen simplex grid")

    source_uncertainty = np.asarray(source_cross_fitted_uncertainty, dtype=float)
    target_uncertainty_array = np.asarray(target_uncertainty, dtype=float)
    if source_uncertainty.shape != (len(source),) or target_uncertainty_array.shape != (
        len(target),
    ):
        raise EarlyCycleScoreError("uncertainty vectors do not match feature rows")
    if (
        not np.isfinite(source_uncertainty).all()
        or not np.isfinite(target_uncertainty_array).all()
        or (source_uncertainty < 0).any()
        or (target_uncertainty_array < 0).any()
    ):
        raise EarlyCycleScoreError("uncertainty vectors must be finite and nonnegative")

    source_matrix = source.loc[:, list(SHARED_FEATURE_COLUMNS)].to_numpy(dtype=float)
    target_matrix = target.loc[:, list(SHARED_FEATURE_COLUMNS)].to_numpy(dtype=float)
    scaler = StandardScaler().fit(source_matrix)
    source_scaled = scaler.transform(source_matrix)
    target_scaled = scaler.transform(target_matrix)

    observed_scaled = source_scaled[observed]
    observed_log_l80 = np.log(
        joined.loc[observed, "l80_cycle"].to_numpy(dtype=float)
    )
    observed_pairwise = _distance_matrix(observed_scaled, observed_scaled)
    _, source_neighbor_labels = _row_neighbor_values(
        observed_pairwise,
        observed_log_l80,
        k=neighbor_k,
        exclude_diagonal=True,
    )
    source_ambiguity_reference = _dispersion(
        source_neighbor_labels, method=ambiguity_dispersion
    )
    target_to_observed = _distance_matrix(target_scaled, observed_scaled)
    _, target_neighbor_labels = _row_neighbor_values(
        target_to_observed,
        observed_log_l80,
        k=neighbor_k,
        exclude_diagonal=False,
    )
    target_ambiguity_raw = _dispersion(
        target_neighbor_labels, method=ambiguity_dispersion
    )

    source_domain_pairwise = _distance_matrix(source_scaled, source_scaled)
    source_domain_distances, _ = _row_neighbor_values(
        source_domain_pairwise,
        np.arange(len(source), dtype=float),
        k=neighbor_k,
        exclude_diagonal=True,
    )
    source_domain_reference = np.median(source_domain_distances, axis=1)
    target_domain_distances, _ = _row_neighbor_values(
        _distance_matrix(target_scaled, source_scaled),
        np.arange(len(source), dtype=float),
        k=neighbor_k,
        exclude_diagonal=False,
    )
    target_domain_raw = np.median(target_domain_distances, axis=1)
    support_threshold = float(np.quantile(source_domain_reference, support_quantile))
    ambiguity_identifiable = target_domain_raw <= support_threshold

    ambiguity_percentile = _midrank_percentile(
        source_ambiguity_reference, target_ambiguity_raw
    )
    ambiguity_percentile = np.where(
        ambiguity_identifiable, ambiguity_percentile, 0.5
    )
    domain_percentile = _midrank_percentile(
        source_domain_reference, target_domain_raw
    )
    uncertainty_percentile = _midrank_percentile(
        source_uncertainty, target_uncertainty_array
    )
    alpha, beta, gamma = joint_weights
    joint = (
        alpha * ambiguity_percentile
        + beta * domain_percentile
        + gamma * uncertainty_percentile
    )

    scores = target.loc[:, list(LANDMARK_ID_COLUMNS)].copy()
    scores["ambiguity_raw"] = target_ambiguity_raw
    scores["ambiguity_identifiable"] = ambiguity_identifiable
    scores["ambiguity_percentile"] = ambiguity_percentile
    scores["domain_distance_raw"] = target_domain_raw
    scores["domain_percentile"] = domain_percentile
    scores["uncertainty_log_scale_raw"] = target_uncertainty_array
    scores["uncertainty_percentile"] = uncertainty_percentile
    scores["joint_risk_score"] = joint
    scores = scores.loc[:, list(SCORE_COLUMNS)]
    if not np.isfinite(
        scores[
            [
                "ambiguity_raw",
                "ambiguity_percentile",
                "domain_distance_raw",
                "domain_percentile",
                "uncertainty_log_scale_raw",
                "uncertainty_percentile",
                "joint_risk_score",
            ]
        ].to_numpy(dtype=float)
    ).all():
        raise EarlyCycleScoreError("selective scores are non-finite")

    receipt: dict[str, object] = {
        "execution_scope": execution_scope,
        "authorization_id": authorization_id,
        "neighbor_k": neighbor_k,
        "ambiguity_dispersion": ambiguity_dispersion,
        "support_quantile": support_quantile,
        "support_threshold": support_threshold,
        "joint_weights": list(joint_weights),
        "source_feature_scaler_fit_rows": len(source),
        "target_feature_scaler_fit_rows": 0,
        "source_observed_label_count": int(observed.sum()),
        "target_label_count_received": 0,
        "target_ambiguity_identifiable_count": int(ambiguity_identifiable.sum()),
        "target_ambiguity_not_identifiable_count": int(
            (~ambiguity_identifiable).sum()
        ),
        "score_content_sha256": canonical_json_sha256(
            scores.to_dict(orient="records")
        ),
    }
    return SelectiveScoreBundle(scores=scores, receipt=receipt)
