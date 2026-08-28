from __future__ import annotations

from dataclasses import dataclass
from typing import Mapping, Sequence

import numpy as np
import pandas as pd

from lifetwin.data.early_cycle_split import assert_family_lodo_isolation
from lifetwin.data.integrity import canonical_json_sha256
from lifetwin.evaluation.selective import (
    absolute_log_lifetime_error,
    hashed_tie_breakers,
    selective_risk_curve,
    target_accept_count,
)
from lifetwin.experiments.early_cycle_intervals import (
    calibrate_source_log_residual_interval,
)
from lifetwin.experiments.early_cycle_model_grid import (
    CLASSICAL_MODEL_IDS,
    _join_source_labels,
    _validate_feature_frame,
    fit_source_only_candidate,
)
from lifetwin.experiments.early_cycle_scores import (
    build_selective_scores,
    simplex_weight_grid,
)
from lifetwin.experiments.early_cycle_source_cv import (
    SourceGridSelection,
    select_source_only_hyperparameters,
)
from lifetwin.features.early_cycle_landmark import LANDMARK_ID_COLUMNS


LODO_SCHEMA_VERSION = "lifetwin.development_family_lodo.v0.1"
LABEL_COLUMNS = (
    *LANDMARK_ID_COLUMNS,
    "event_observed",
    "is_right_censored",
    "l80_cycle",
    "followup_cycle",
)
LODO_PREDICTION_COLUMNS = (
    *LANDMARK_ID_COLUMNS,
    "predicted_l80_cycle",
    "lower_l80_cycle",
    "upper_l80_cycle",
    "uncertainty_log_scale",
    "ambiguity_percentile",
    "domain_percentile",
    "joint_risk_score",
    "decision",
    "decision_reason",
)


class DevelopmentLodoError(ValueError):
    """Raised when development LODO would leak a held-out family."""


@dataclass(frozen=True)
class DevelopmentLodoFoldOutput:
    held_out_source_family_id: str
    prefix_p: int
    model_seed: int
    model_id: str
    selected_hyperparameters: dict[str, object]
    prediction_bundle: pd.DataFrame
    receipts: dict[str, object]


@dataclass(frozen=True)
class DevelopmentLodoRun:
    selection_record: dict[str, object]
    fold_outputs: tuple[DevelopmentLodoFoldOutput, ...]


@dataclass(frozen=True)
class _CandidateFold:
    target_family_id: str
    prefix_p: int
    model_id: str
    model_seed: int
    source_features: pd.DataFrame
    source_labels: pd.DataFrame
    target_features: pd.DataFrame
    target_labels: pd.DataFrame
    source_selection: SourceGridSelection
    target_predictions: pd.DataFrame
    training_receipt: dict[str, object]


def _preflight_scope(
    execution_scope: str,
    authorization_receipt: Mapping[str, str] | None,
) -> None:
    if execution_scope == "synthetic_test":
        return
    if execution_scope != "authorized_development":
        raise DevelopmentLodoError("unsupported LODO execution scope")
    required = {
        "authorization_id",
        "authorization_file_sha256",
        "authorization_content_sha256",
        "protocol_freeze_record_sha256",
    }
    if authorization_receipt is None or set(authorization_receipt) != required:
        raise DevelopmentLodoError(
            "authorized LODO requires an exact receipt before labels are read"
        )
    authorization_id = str(authorization_receipt["authorization_id"])
    if not authorization_id or authorization_id.startswith("SYNTHETIC_"):
        raise DevelopmentLodoError("development authorization ID is invalid")


def _validate_family_inputs(
    family_features: Mapping[str, pd.DataFrame],
    family_labels: Mapping[str, pd.DataFrame],
    *,
    execution_scope: str,
) -> tuple[dict[str, pd.DataFrame], dict[str, pd.DataFrame]]:
    if set(family_features) != set(family_labels) or len(family_features) < 2:
        raise DevelopmentLodoError(
            "LODO requires matching feature/label mappings for at least two families"
        )
    features: dict[str, pd.DataFrame] = {}
    labels: dict[str, pd.DataFrame] = {}
    campaign_to_family: dict[str, str] = {}
    for family_id in sorted(family_features):
        if not family_id.strip():
            raise DevelopmentLodoError("source family IDs cannot be empty")
        try:
            feature = _validate_feature_frame(
                family_features[family_id], role=f"family {family_id}"
            )
            joined = _join_source_labels(feature, family_labels[family_id])
        except ValueError as exc:
            raise DevelopmentLodoError(str(exc)) from exc
        if set(feature["source_family_id"].astype(str)) != {family_id}:
            raise DevelopmentLodoError("mapping key and feature family differ")
        if set(feature["prefix_p"].astype(int)) != {50, 100}:
            raise DevelopmentLodoError("each family must contain p50 and p100")
        if execution_scope == "synthetic_test":
            for column in LANDMARK_ID_COLUMNS[:-1]:
                if not feature[column].astype(str).str.startswith("SYNTHETIC_").all():
                    raise DevelopmentLodoError(
                        "synthetic LODO accepts only SYNTHETIC_ identities"
                    )
        for campaign_id in feature["campaign_id"].astype(str).unique():
            previous = campaign_to_family.setdefault(campaign_id, family_id)
            if previous != family_id:
                raise DevelopmentLodoError("a campaign spans source families")
        label = joined.loc[:, list(LABEL_COLUMNS)].copy()
        for prefix in (50, 100):
            prefix_label = label[label["prefix_p"] == prefix]
            for campaign_id, campaign in prefix_label.groupby("campaign_id"):
                if int(campaign["event_observed"].sum()) < 25:
                    raise DevelopmentLodoError(
                        f"{campaign_id} p{prefix} has fewer than 25 observed events"
                    )
        features[family_id] = feature
        labels[family_id] = label
    all_features = pd.concat(features.values(), ignore_index=True)
    for target_family in features:
        split = np.where(
            all_features["source_family_id"] == target_family, "test", "train"
        )
        assert_family_lodo_isolation(all_features.assign(split=split))
    return features, labels


def _validate_grid(
    candidate_grid: Mapping[str, Sequence[Mapping[str, object]]],
    model_order: Sequence[str],
    model_seeds: Sequence[int],
    split_seeds: Sequence[int],
    neighbor_k_grid: Sequence[int],
    ambiguity_dispersions: Sequence[str],
) -> None:
    if list(candidate_grid) != list(model_order) or len(set(model_order)) != len(
        model_order
    ):
        raise DevelopmentLodoError(
            "candidate grid keys must equal the predeclared model order"
        )
    if not model_order or not set(model_order) <= CLASSICAL_MODEL_IDS:
        raise DevelopmentLodoError("candidate grid contains unsupported models")
    if any(not candidate_grid[model_id] for model_id in model_order):
        raise DevelopmentLodoError("each model requires a hyperparameter grid")
    for name, seeds in (("model", model_seeds), ("split", split_seeds)):
        if not seeds or len(set(seeds)) != len(seeds) or any(
            isinstance(seed, bool) or not isinstance(seed, int) for seed in seeds
        ):
            raise DevelopmentLodoError(f"{name} seeds must be unique integers")
    if not neighbor_k_grid or any(
        isinstance(value, bool) or not isinstance(value, int) or value < 1
        for value in neighbor_k_grid
    ):
        raise DevelopmentLodoError("neighbor grid must contain positive integers")
    if not ambiguity_dispersions or not set(ambiguity_dispersions) <= {
        "median_absolute_deviation",
        "interquartile_range",
    }:
        raise DevelopmentLodoError("ambiguity dispersion grid changed")


def _source_and_target(
    features: Mapping[str, pd.DataFrame],
    labels: Mapping[str, pd.DataFrame],
    *,
    target_family_id: str,
    prefix_p: int,
) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    source_feature = pd.concat(
        [
            frame[frame["prefix_p"] == prefix_p]
            for family_id, frame in features.items()
            if family_id != target_family_id
        ],
        ignore_index=True,
    ).sort_values(list(LANDMARK_ID_COLUMNS), kind="mergesort").reset_index(drop=True)
    source_label = pd.concat(
        [
            frame[frame["prefix_p"] == prefix_p]
            for family_id, frame in labels.items()
            if family_id != target_family_id
        ],
        ignore_index=True,
    ).sort_values(list(LANDMARK_ID_COLUMNS), kind="mergesort").reset_index(drop=True)
    target_feature = features[target_family_id]
    target_feature = target_feature[target_feature["prefix_p"] == prefix_p].reset_index(
        drop=True
    )
    target_label = labels[target_family_id]
    target_label = target_label[target_label["prefix_p"] == prefix_p].reset_index(
        drop=True
    )
    if set(source_feature["source_family_id"]) & set(
        target_feature["source_family_id"]
    ):
        raise DevelopmentLodoError("source and target family sets overlap")
    return source_feature, source_label, target_feature, target_label


def _campaign_point_rows(
    predictions: pd.DataFrame, labels: pd.DataFrame
) -> list[dict[str, object]]:
    joined = predictions.merge(
        labels,
        on=list(LANDMARK_ID_COLUMNS),
        how="inner",
        validate="one_to_one",
    )
    if len(joined) != len(predictions) or len(joined) != len(labels):
        raise DevelopmentLodoError("target prediction/label identity sets differ")
    rows: list[dict[str, object]] = []
    for campaign_id, campaign in joined.groupby("campaign_id", sort=True):
        observed = campaign[campaign["event_observed"]]
        if len(observed) < 25:
            raise DevelopmentLodoError("target campaign observed cohort fell below 25")
        errors = absolute_log_lifetime_error(
            observed["l80_cycle"], observed["predicted_l80_cycle"]
        )
        rows.append(
            {
                "campaign_id": str(campaign_id),
                "observed_event_count": len(observed),
                "mean_absolute_log_error": float(np.mean(errors)),
            }
        )
    return rows


def _model_summary(
    unit_rows: Sequence[Mapping[str, object]], model_seeds: Sequence[int]
) -> dict[str, object]:
    seed_reports: list[dict[str, object]] = []
    for seed in model_seeds:
        selected = [row for row in unit_rows if row["model_seed"] == seed]
        risks = np.asarray(
            [row["mean_absolute_log_error"] for row in selected], dtype=float
        )
        seed_reports.append(
            {
                "model_seed": seed,
                "campaign_unit_count": len(risks),
                "campaign_macro_mean_absolute_log_error": float(np.mean(risks)),
                "worst_campaign_mean_absolute_log_error": float(np.max(risks)),
            }
        )
    return {
        "seed_reports": seed_reports,
        "mean_seed_campaign_macro_mean_absolute_log_error": float(
            np.mean(
                [
                    report["campaign_macro_mean_absolute_log_error"]
                    for report in seed_reports
                ]
            )
        ),
        "worst_seed_campaign_mean_absolute_log_error": float(
            np.max(
                [
                    report["worst_campaign_mean_absolute_log_error"]
                    for report in seed_reports
                ]
            )
        ),
    }


def _score_campaign_rows(
    predictions: pd.DataFrame,
    scores: pd.DataFrame,
    labels: pd.DataFrame,
    *,
    tie_break_seed: int,
) -> list[dict[str, object]]:
    joined = predictions.merge(
        scores,
        on=list(LANDMARK_ID_COLUMNS),
        how="inner",
        validate="one_to_one",
    ).merge(
        labels,
        on=list(LANDMARK_ID_COLUMNS),
        how="inner",
        validate="one_to_one",
    )
    if len(joined) != len(predictions) or len(joined) != len(labels):
        raise DevelopmentLodoError("score evaluation identity sets differ")
    rows: list[dict[str, object]] = []
    for campaign_id, campaign in joined.groupby("campaign_id", sort=True):
        observed = campaign[campaign["event_observed"]]
        errors = absolute_log_lifetime_error(
            observed["l80_cycle"], observed["predicted_l80_cycle"]
        )
        identities = (
            observed["source_family_id"].astype(str)
            + "\0"
            + observed["physical_cell_id"].astype(str)
        ).tolist()
        curve = selective_risk_curve(
            errors,
            observed["joint_risk_score"],
            tie_breakers=hashed_tie_breakers(identities, seed=tie_break_seed),
            target_coverage=0.8,
        )
        rows.append(
            {
                "campaign_id": str(campaign_id),
                "observed_event_count": len(observed),
                "aurc": curve["aurc"],
                "target_80_percent_risk": curve["target_accepted_risk"],
            }
        )
    return rows


def _decision_bundle(
    predictions: pd.DataFrame,
    intervals: pd.DataFrame,
    scores: pd.DataFrame,
    *,
    tie_break_seed: int,
) -> pd.DataFrame:
    selected_scores = scores.loc[
        :,
        [
            *LANDMARK_ID_COLUMNS,
            "ambiguity_percentile",
            "domain_percentile",
            "joint_risk_score",
        ],
    ]
    joined = predictions.merge(
        intervals.loc[
            :,
            [*LANDMARK_ID_COLUMNS, "lower_l80_cycle", "upper_l80_cycle"],
        ],
        on=list(LANDMARK_ID_COLUMNS),
        how="inner",
        validate="one_to_one",
    ).merge(
        selected_scores,
        on=list(LANDMARK_ID_COLUMNS),
        how="inner",
        validate="one_to_one",
    )
    identities = (
        joined["source_family_id"].astype(str)
        + "\0"
        + joined["physical_cell_id"].astype(str)
    ).tolist()
    tie = hashed_tie_breakers(identities, seed=tie_break_seed)
    order = np.lexsort((tie, joined["joint_risk_score"].to_numpy(dtype=float)))
    accept_count = target_accept_count(len(joined), target_coverage=0.8)
    accepted = np.zeros(len(joined), dtype=bool)
    accepted[order[:accept_count]] = True
    joined["decision"] = np.where(accepted, "accept", "abstain")
    joined["decision_reason"] = np.where(
        accepted,
        "target_unlabeled_batch_rank_within_frozen_accept_count",
        "higher_joint_risk_outside_frozen_accept_count",
    )
    result = joined.loc[:, list(LODO_PREDICTION_COLUMNS)].copy()
    forbidden = {"event_observed", "is_right_censored", "l80_cycle", "followup_cycle"}
    if set(result) & forbidden:
        raise DevelopmentLodoError("outcome leaked into LODO prediction bundle")
    return result.sort_values(list(LANDMARK_ID_COLUMNS), kind="mergesort").reset_index(
        drop=True
    )


def run_development_family_lodo(
    family_features: Mapping[str, pd.DataFrame],
    family_labels: Mapping[str, pd.DataFrame],
    *,
    candidate_grid: Mapping[str, Sequence[Mapping[str, object]]],
    model_order: Sequence[str],
    model_seeds: Sequence[int],
    split_seeds: Sequence[int],
    neighbor_k_grid: Sequence[int] = (5, 10, 20),
    ambiguity_dispersions: Sequence[str] = (
        "median_absolute_deviation",
        "interquartile_range",
    ),
    tie_break_seed: int = 2026082391,
    execution_scope: str,
    authorization_receipt: Mapping[str, str] | None = None,
) -> DevelopmentLodoRun:
    """Run family-held-out development selection without any sealed-holdout input."""
    _preflight_scope(execution_scope, authorization_receipt)
    _validate_grid(
        candidate_grid,
        model_order,
        model_seeds,
        split_seeds,
        neighbor_k_grid,
        ambiguity_dispersions,
    )
    if isinstance(tie_break_seed, bool) or not isinstance(tie_break_seed, int):
        raise DevelopmentLodoError("tie-break seed must be an integer")
    features, labels = _validate_family_inputs(
        family_features, family_labels, execution_scope=execution_scope
    )
    candidate_folds: dict[tuple[int, str, int, str], _CandidateFold] = {}
    model_reports: dict[str, object] = {}
    selected_models: dict[int, str] = {}
    for prefix in (50, 100):
        prefix_reports: list[dict[str, object]] = []
        for model_index, model_id in enumerate(model_order):
            unit_rows: list[dict[str, object]] = []
            for model_seed in model_seeds:
                for target_family_id in sorted(features):
                    source_feature, source_label, target_feature, target_label = (
                        _source_and_target(
                            features,
                            labels,
                            target_family_id=target_family_id,
                            prefix_p=prefix,
                        )
                    )
                    selection = select_source_only_hyperparameters(
                        source_feature,
                        source_label,
                        model_id=model_id,
                        candidate_hyperparameters=candidate_grid[model_id],
                        model_seed=model_seed,
                        split_seeds=split_seeds,
                        execution_scope=execution_scope,
                        authorization_receipt=authorization_receipt,
                    )
                    fitted = fit_source_only_candidate(
                        source_feature,
                        source_label,
                        target_feature,
                        model_id=model_id,
                        hyperparameters=selection.selected_hyperparameters,
                        random_seed=model_seed,
                        execution_scope=execution_scope,
                        authorization_receipt=authorization_receipt,
                    )
                    record = _CandidateFold(
                        target_family_id=target_family_id,
                        prefix_p=prefix,
                        model_id=model_id,
                        model_seed=model_seed,
                        source_features=source_feature,
                        source_labels=source_label,
                        target_features=target_feature,
                        target_labels=target_label,
                        source_selection=selection,
                        target_predictions=fitted.predictions,
                        training_receipt=fitted.training_receipt,
                    )
                    candidate_folds[(prefix, model_id, model_seed, target_family_id)] = (
                        record
                    )
                    for row in _campaign_point_rows(
                        fitted.predictions, target_label
                    ):
                        unit_rows.append(
                            {
                                **row,
                                "model_seed": model_seed,
                                "held_out_source_family_id": target_family_id,
                            }
                        )
            summary = _model_summary(unit_rows, model_seeds)
            prefix_reports.append(
                {
                    "model_id": model_id,
                    "predeclared_order_index": model_index,
                    **summary,
                }
            )
        selected = min(
            prefix_reports,
            key=lambda report: (
                report["mean_seed_campaign_macro_mean_absolute_log_error"],
                report["worst_seed_campaign_mean_absolute_log_error"],
                report["predeclared_order_index"],
            ),
        )
        selected_models[prefix] = str(selected["model_id"])
        model_reports[str(prefix)] = {
            "candidate_reports": prefix_reports,
            "selected_model_id": selected["model_id"],
            "selection_objective": (
                "mean_across_frozen_seeds_of_campaign_macro_absolute_log_error_then_"
                "worst_seed_campaign_error_then_predeclared_model_order"
            ),
        }

    selected_score_configs: dict[int, dict[str, object]] = {}
    selected_score_bundles: dict[tuple[int, int, str], object] = {}
    score_reports: dict[str, object] = {}
    weights = simplex_weight_grid()
    for prefix in (50, 100):
        model_id = selected_models[prefix]
        configurations: list[dict[str, object]] = []
        bundle_cache: dict[
            tuple[int, str, tuple[float, float, float]],
            dict[tuple[int, str], object],
        ] = {}
        for neighbor_index, neighbor_k in enumerate(neighbor_k_grid):
            for dispersion_index, dispersion in enumerate(ambiguity_dispersions):
                for weight in weights:
                    unit_rows: list[dict[str, object]] = []
                    bundles: dict[tuple[int, str], object] = {}
                    for model_seed in model_seeds:
                        for target_family_id in sorted(features):
                            fold = candidate_folds[
                                (prefix, model_id, model_seed, target_family_id)
                            ]
                            score = build_selective_scores(
                                fold.source_features,
                                fold.source_labels,
                                fold.target_features,
                                source_cross_fitted_uncertainty=fold.source_selection.cross_fitted_predictions[
                                    "uncertainty_log_scale"
                                ],
                                target_uncertainty=fold.target_predictions[
                                    "uncertainty_log_scale"
                                ],
                                neighbor_k=neighbor_k,
                                ambiguity_dispersion=dispersion,
                                joint_weights=weight,
                                execution_scope=execution_scope,
                                authorization_receipt=authorization_receipt,
                            )
                            bundles[(model_seed, target_family_id)] = score
                            for row in _score_campaign_rows(
                                fold.target_predictions,
                                score.scores,
                                fold.target_labels,
                                tie_break_seed=tie_break_seed,
                            ):
                                unit_rows.append(
                                    {
                                        **row,
                                        "model_seed": model_seed,
                                        "held_out_source_family_id": target_family_id,
                                    }
                                )
                    mean_aurc = float(
                        np.mean([float(row["aurc"]) for row in unit_rows])
                    )
                    worst_risk = float(
                        np.max(
                            [float(row["target_80_percent_risk"]) for row in unit_rows]
                        )
                    )
                    distance = float(sum((value - 1 / 3) ** 2 for value in weight))
                    configurations.append(
                        {
                            "neighbor_k": neighbor_k,
                            "ambiguity_dispersion": dispersion,
                            "joint_weights": list(weight),
                            "development_campaign_macro_aurc": mean_aurc,
                            "worst_campaign_80_percent_risk": worst_risk,
                            "equal_weight_squared_distance": distance,
                            "neighbor_order_index": neighbor_index,
                            "dispersion_order_index": dispersion_index,
                        }
                    )
                    bundle_cache[(neighbor_k, dispersion, weight)] = bundles
        selected = min(
            configurations,
            key=lambda report: (
                report["development_campaign_macro_aurc"],
                report["worst_campaign_80_percent_risk"],
                report["equal_weight_squared_distance"],
                tuple(report["joint_weights"]),
                report["neighbor_order_index"],
                report["dispersion_order_index"],
            ),
        )
        selected_weight = tuple(float(value) for value in selected["joint_weights"])
        selected_score_configs[prefix] = {
            "neighbor_k": selected["neighbor_k"],
            "ambiguity_dispersion": selected["ambiguity_dispersion"],
            "joint_weights": list(selected_weight),
        }
        chosen = bundle_cache[
            (
                int(selected["neighbor_k"]),
                str(selected["ambiguity_dispersion"]),
                selected_weight,
            )
        ]
        for (model_seed, target_family_id), bundle in chosen.items():
            selected_score_bundles[(prefix, model_seed, target_family_id)] = bundle
        score_reports[str(prefix)] = {
            "configuration_count": len(configurations),
            "selected_configuration": selected_score_configs[prefix],
            "selected_development_campaign_macro_aurc": selected[
                "development_campaign_macro_aurc"
            ],
            "selected_worst_campaign_80_percent_risk": selected[
                "worst_campaign_80_percent_risk"
            ],
            "selection_role": "development_only_not_confirmatory",
        }

    fold_outputs: list[DevelopmentLodoFoldOutput] = []
    for prefix in (50, 100):
        model_id = selected_models[prefix]
        for model_seed in model_seeds:
            for target_family_id in sorted(features):
                fold = candidate_folds[(prefix, model_id, model_seed, target_family_id)]
                score = selected_score_bundles[(prefix, model_seed, target_family_id)]
                interval = calibrate_source_log_residual_interval(
                    fold.source_selection.cross_fitted_predictions,
                    fold.source_labels,
                    fold.target_predictions,
                    nominal_coverage=0.9,
                    execution_scope=execution_scope,
                    authorization_receipt=authorization_receipt,
                )
                prediction_bundle = _decision_bundle(
                    fold.target_predictions,
                    interval.intervals,
                    score.scores,
                    tie_break_seed=tie_break_seed,
                )
                fold_outputs.append(
                    DevelopmentLodoFoldOutput(
                        held_out_source_family_id=target_family_id,
                        prefix_p=prefix,
                        model_seed=model_seed,
                        model_id=model_id,
                        selected_hyperparameters=(
                            fold.source_selection.selected_hyperparameters
                        ),
                        prediction_bundle=prediction_bundle,
                        receipts={
                            "inner_cv": fold.source_selection.receipt,
                            "fit": fold.training_receipt,
                            "scores": score.receipt,
                            "interval": interval.receipt,
                            "prediction_bundle_content_sha256": canonical_json_sha256(
                                prediction_bundle.to_dict(orient="records")
                            ),
                        },
                    )
                )
    payload: dict[str, object] = {
        "schema_version": LODO_SCHEMA_VERSION,
        "execution_scope": execution_scope,
        "development_source_family_ids": sorted(features),
        "primary_landmarks": [50, 100],
        "model_seeds": list(model_seeds),
        "inner_split_seeds": list(split_seeds),
        "tie_break_seed": tie_break_seed,
        "model_selection_by_prefix": model_reports,
        "selective_score_selection_by_prefix": score_reports,
        "fold_output_count": len(fold_outputs),
        "assertions": {
            "held_out_family_used_in_fit": False,
            "target_labels_passed_to_model_fit_api": False,
            "target_labels_passed_to_score_builder_api": False,
            "target_statistics_used_for_feature_scaling": False,
            "sealed_holdout_input_received": False,
            "sealed_holdout_truth_received": False,
            "right_censored_l80_extrapolated": False,
            "development_labels_used_for_development_selection": True,
        },
        "formal_lodo_completed": execution_scope == "authorized_development",
        "synthetic_execution_only": execution_scope == "synthetic_test",
    }
    selection_record = {
        **payload,
        "selection_record_content_sha256": canonical_json_sha256(payload),
    }
    return DevelopmentLodoRun(
        selection_record=selection_record,
        fold_outputs=tuple(fold_outputs),
    )
