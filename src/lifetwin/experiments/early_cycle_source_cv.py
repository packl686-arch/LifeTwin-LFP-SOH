from __future__ import annotations

from dataclasses import dataclass
import json
import math
from typing import Mapping, Sequence

import numpy as np
import pandas as pd
from sklearn.model_selection import GroupKFold, KFold

from lifetwin.data.integrity import canonical_json_sha256
from lifetwin.experiments.early_cycle_model_grid import (
    CLASSICAL_MODEL_IDS,
    PREDICTION_COLUMNS,
    EarlyCycleModelGridError,
    _fit_candidate_arrays,
    _join_source_labels,
    _validate_execution_scope,
    _validate_feature_frame,
)
from lifetwin.features.early_cycle_landmark import (
    LANDMARK_ID_COLUMNS,
    SHARED_FEATURE_COLUMNS,
)


class SourceCrossValidationError(ValueError):
    """Raised when source-only model selection is not leakage-safe."""


@dataclass(frozen=True)
class SourceGridSelection:
    model_id: str
    selected_hyperparameters: dict[str, object]
    candidate_scores: tuple[dict[str, object], ...]
    cross_fitted_predictions: pd.DataFrame
    receipt: dict[str, object]


def _folds(
    row_count: int,
    *,
    split_seed: int,
    condition_groups: np.ndarray | None,
    maximum_folds: int,
) -> tuple[list[tuple[np.ndarray, np.ndarray]], str]:
    if condition_groups is not None:
        unique_groups = np.unique(condition_groups)
        if len(unique_groups) >= 2:
            splitter = GroupKFold(n_splits=min(maximum_folds, len(unique_groups)))
            folds = list(
                splitter.split(
                    np.arange(row_count), groups=condition_groups
                )
            )
            return folds, "group_kfold_source_condition"
    n_splits = min(maximum_folds, row_count)
    if n_splits < 2:
        raise SourceCrossValidationError("source CV requires at least two cells")
    splitter = KFold(n_splits=n_splits, shuffle=True, random_state=split_seed)
    return list(splitter.split(np.arange(row_count))), "seeded_kfold_physical_cell"


def select_source_only_hyperparameters(
    source_features: pd.DataFrame,
    source_labels: pd.DataFrame,
    *,
    model_id: str,
    candidate_hyperparameters: Sequence[Mapping[str, object]],
    model_seed: int,
    split_seeds: Sequence[int],
    execution_scope: str,
    authorization_receipt: Mapping[str, str] | None = None,
    condition_groups: Sequence[object] | None = None,
    maximum_folds: int = 5,
) -> SourceGridSelection:
    """Select one classical configuration without receiving any target data."""

    if model_id not in CLASSICAL_MODEL_IDS:
        raise SourceCrossValidationError("model is outside the classical grid")
    if not candidate_hyperparameters:
        raise SourceCrossValidationError("candidate hyperparameter grid is empty")
    canonical_candidates = [
        json.dumps(
            dict(candidate), sort_keys=True, separators=(",", ":"), allow_nan=False
        )
        for candidate in candidate_hyperparameters
    ]
    if len(set(canonical_candidates)) != len(canonical_candidates):
        raise SourceCrossValidationError("candidate hyperparameters are duplicated")
    if not split_seeds or any(
        isinstance(seed, bool) or not isinstance(seed, int) for seed in split_seeds
    ):
        raise SourceCrossValidationError("split seeds must be non-empty integers")
    if isinstance(model_seed, bool) or not isinstance(model_seed, int):
        raise SourceCrossValidationError("model seed must be an integer")
    if maximum_folds < 2:
        raise SourceCrossValidationError("maximum folds must be at least two")

    try:
        source = _validate_feature_frame(source_features, role="source CV")
        authorization_id = _validate_execution_scope(
            source,
            source,
            execution_scope=execution_scope,
            authorization_receipt=authorization_receipt,
        )
        joined = _join_source_labels(source, source_labels)
    except EarlyCycleModelGridError as exc:
        raise SourceCrossValidationError(str(exc)) from exc
    observed = joined["event_observed"].to_numpy(dtype=bool)
    if int(observed.sum()) < maximum_folds:
        raise SourceCrossValidationError(
            "source observed events are insufficient for the frozen fold count"
        )
    groups_array: np.ndarray | None = None
    if condition_groups is not None:
        groups_array = np.asarray(condition_groups, dtype=object)
        if groups_array.shape != (len(source),):
            raise SourceCrossValidationError(
                "condition groups do not align with sorted source features"
            )
        if pd.isna(groups_array).any():
            raise SourceCrossValidationError("condition groups cannot be missing")

    feature_matrix = joined.loc[:, list(SHARED_FEATURE_COLUMNS)].to_numpy(dtype=float)
    observed_log_l80 = np.full(len(joined), np.nan, dtype=float)
    observed_log_l80[observed] = np.log(
        joined.loc[observed, "l80_cycle"].to_numpy(dtype=float)
    )
    score_rows: list[dict[str, object]] = []
    prediction_by_candidate: list[tuple[np.ndarray, np.ndarray]] = []
    split_methods: set[str] = set()
    for candidate_index, candidate in enumerate(candidate_hyperparameters):
        repeated_prediction = np.empty((len(split_seeds), len(source)), dtype=float)
        repeated_uncertainty = np.empty((len(split_seeds), len(source)), dtype=float)
        repeat_losses: list[float] = []
        total_observed_validation = 0
        for repetition, split_seed in enumerate(split_seeds):
            folds, split_method = _folds(
                len(source),
                split_seed=split_seed,
                condition_groups=groups_array,
                maximum_folds=maximum_folds,
            )
            split_methods.add(split_method)
            fold_errors: list[float] = []
            fold_observed_count = 0
            for fold_index, (train_indices, validation_indices) in enumerate(folds):
                train = joined.iloc[train_indices].reset_index(drop=True)
                validation_observed = observed[validation_indices]
                if int(train["event_observed"].sum()) < 2:
                    raise SourceCrossValidationError(
                        "an inner training fold has fewer than two events"
                    )
                if not validation_observed.any():
                    raise SourceCrossValidationError(
                        "an inner validation fold has no observed event"
                    )
                prediction_log, uncertainty = _fit_candidate_arrays(
                    train,
                    feature_matrix[validation_indices],
                    model_id=model_id,
                    hyperparameters=candidate,
                    random_seed=model_seed + repetition * 100 + fold_index,
                )
                repeated_prediction[repetition, validation_indices] = prediction_log
                repeated_uncertainty[repetition, validation_indices] = uncertainty
                errors = np.abs(
                    prediction_log[validation_observed]
                    - observed_log_l80[validation_indices][validation_observed]
                )
                fold_errors.extend(errors.tolist())
                fold_observed_count += len(errors)
            if not np.isfinite(repeated_prediction[repetition]).all() or not np.isfinite(
                repeated_uncertainty[repetition]
            ).all():
                raise SourceCrossValidationError(
                    "cross-fitted prediction did not cover every source cell"
                )
            repeat_losses.append(float(np.mean(fold_errors)))
            total_observed_validation += fold_observed_count
        mean_prediction = np.mean(repeated_prediction, axis=0)
        mean_uncertainty = np.mean(repeated_uncertainty, axis=0)
        prediction_by_candidate.append((mean_prediction, mean_uncertainty))
        score_rows.append(
            {
                "candidate_index": candidate_index,
                "hyperparameters": dict(candidate),
                "mean_absolute_log_error": float(np.mean(repeat_losses)),
                "repetition_losses": repeat_losses,
                "total_observed_validation_predictions": total_observed_validation,
            }
        )

    selected_index = min(
        range(len(score_rows)),
        key=lambda index: (
            float(score_rows[index]["mean_absolute_log_error"]),
            index,
            canonical_candidates[index],
        ),
    )
    selected_prediction, selected_uncertainty = prediction_by_candidate[
        selected_index
    ]
    cross_fitted = source.loc[:, list(LANDMARK_ID_COLUMNS)].copy()
    if (selected_prediction > math.log(np.finfo(float).max)).any():
        raise SourceCrossValidationError("cross-fitted lifetime prediction overflow")
    cross_fitted["predicted_l80_cycle"] = np.exp(selected_prediction)
    cross_fitted["uncertainty_log_scale"] = selected_uncertainty
    cross_fitted = cross_fitted.loc[:, list(PREDICTION_COLUMNS)]
    receipt: dict[str, object] = {
        "execution_scope": execution_scope,
        "authorization_id": authorization_id,
        "model_id": model_id,
        "model_seed": model_seed,
        "split_seeds": list(split_seeds),
        "split_methods": sorted(split_methods),
        "maximum_folds": maximum_folds,
        "candidate_count": len(candidate_hyperparameters),
        "selected_candidate_index": selected_index,
        "source_physical_cell_count": len(source),
        "source_observed_event_count": int(observed.sum()),
        "source_right_censored_count": int((~observed).sum()),
        "target_data_received": False,
        "target_labels_received": False,
        "cross_fitted_prediction_content_sha256": canonical_json_sha256(
            cross_fitted.to_dict(orient="records")
        ),
    }
    return SourceGridSelection(
        model_id=model_id,
        selected_hyperparameters=dict(candidate_hyperparameters[selected_index]),
        candidate_scores=tuple(score_rows),
        cross_fitted_predictions=cross_fitted,
        receipt=receipt,
    )
