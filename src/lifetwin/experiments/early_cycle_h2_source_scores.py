from __future__ import annotations

from dataclasses import dataclass
import math
from pathlib import Path
import re
from typing import Mapping, Sequence

import numpy as np
import pandas as pd
from sklearn.preprocessing import StandardScaler

from lifetwin.data.integrity import canonical_json_sha256
from lifetwin.evaluation.selective import target_accept_count
from lifetwin.experiments.early_cycle_h1 import (
    FROZEN_MODEL_SEEDS,
    _sha256_file,
)
from lifetwin.experiments.early_cycle_h2 import (
    FROZEN_TARGET_SELECTIVE_COVERAGE,
    H2_METHOD_SCORE_COLUMNS,
    H2_THRESHOLD_COLUMNS,
    h2_threshold_table_content_sha256,
)
from lifetwin.experiments.early_cycle_model_grid import (
    PREDICTION_COLUMNS,
    EarlyCycleModelGridError,
    _join_source_labels,
    _validate_feature_frame,
)
from lifetwin.experiments.early_cycle_scores import (
    _dispersion,
    _distance_matrix,
    _midrank_percentile,
    _row_neighbor_values,
    simplex_weight_grid,
)
from lifetwin.features.early_cycle_landmark import (
    LANDMARK_ID_COLUMNS,
    SHARED_FEATURE_COLUMNS,
)


H2_SOURCE_SCORE_SCHEMA_VERSION = "lifetwin.h2_source_cross_fitted_scores.v0.1"
FROZEN_SUPPORT_QUANTILE = 0.99
H2_SOURCE_SCORE_COLUMNS = (
    "held_out_source_family_id",
    *LANDMARK_ID_COLUMNS,
    "model_seed",
    "ambiguity_raw",
    "ambiguity_identifiable",
    "ambiguity_percentile",
    "domain_distance_raw",
    "domain_percentile",
    "uncertainty_log_scale_raw",
    "uncertainty_percentile",
    "joint_risk_score",
)
_SHA256 = re.compile(r"^[0-9a-f]{64}$")


class H2SourceScoreError(ValueError):
    """Raised when a source-only H2 threshold could leak a held-out family."""


@dataclass(frozen=True)
class H2SourceScoreBundle:
    scores: pd.DataFrame
    receipt: dict[str, object]


@dataclass(frozen=True)
class H2SourceThresholdBundle:
    thresholds: pd.DataFrame
    receipt: dict[str, object]


def _preflight_scope(
    execution_scope: str,
    authorization_receipt: Mapping[str, str] | None,
) -> str:
    if execution_scope == "synthetic_test":
        return "SYNTHETIC_TEST_ONLY"
    if execution_scope != "authorized_development":
        raise H2SourceScoreError("unsupported H2 source-score execution scope")
    required = {
        "authorization_id",
        "authorization_file_sha256",
        "authorization_content_sha256",
        "protocol_freeze_record_sha256",
        "analysis_code_supplement_lock_file_sha256",
    }
    if authorization_receipt is None or set(authorization_receipt) != required:
        raise H2SourceScoreError(
            "authorized H2 source scoring requires an exact receipt before labels "
            "are read"
        )
    authorization_id = str(authorization_receipt["authorization_id"])
    if not authorization_id or authorization_id.startswith("SYNTHETIC_"):
        raise H2SourceScoreError("H2 source-score authorization ID is invalid")
    for field in required - {"authorization_id"}:
        if not _SHA256.fullmatch(str(authorization_receipt[field])):
            raise H2SourceScoreError(f"{field} is not a SHA-256 digest")
    workspace = Path(__file__).resolve().parents[3]
    bindings = {
        "protocol_freeze_record_sha256": workspace
        / "research"
        / "early_cycle_shift"
        / "PROTOCOL_FREEZE_RECORD_V1_20260823.json",
        "analysis_code_supplement_lock_file_sha256": workspace
        / "research"
        / "early_cycle_shift"
        / "ANALYSIS_CODE_SUPPLEMENT_LOCK_V2_20260823.json",
    }
    for field, artifact in bindings.items():
        if not artifact.is_file() or authorization_receipt[field] != _sha256_file(
            artifact
        ):
            raise H2SourceScoreError(
                f"H2 source-score authorization binding changed: {field}"
            )
    return authorization_id


def _validate_joint_weights(
    joint_weights: Sequence[float],
) -> tuple[float, float, float]:
    if len(joint_weights) != 3 or any(isinstance(value, bool) for value in joint_weights):
        raise H2SourceScoreError("joint weights must contain three numeric values")
    try:
        weights = tuple(float(value) for value in joint_weights)
    except (TypeError, ValueError) as exc:
        raise H2SourceScoreError("joint weights must be numeric") from exc
    if weights not in simplex_weight_grid():
        raise H2SourceScoreError("joint weights are outside the frozen simplex grid")
    return weights  # type: ignore[return-value]


def _validate_cross_fitted_predictions(
    source: pd.DataFrame,
    predictions: pd.DataFrame,
    *,
    source_cv_receipt: Mapping[str, object],
    model_seed: int,
    execution_scope: str,
    authorization_id: str,
    observed_event_count: int,
) -> pd.DataFrame:
    if tuple(predictions.columns) != PREDICTION_COLUMNS:
        raise H2SourceScoreError("source cross-fitted prediction columns changed")
    result = predictions.copy()
    if result.duplicated(list(LANDMARK_ID_COLUMNS)).any():
        raise H2SourceScoreError("source cross-fitted identities are duplicated")
    source_identities = set(
        source.loc[:, list(LANDMARK_ID_COLUMNS)].itertuples(index=False, name=None)
    )
    prediction_identities = set(
        result.loc[:, list(LANDMARK_ID_COLUMNS)].itertuples(index=False, name=None)
    )
    if source_identities != prediction_identities:
        raise H2SourceScoreError(
            "source features and cross-fitted prediction identities differ"
        )
    result = source.loc[:, list(LANDMARK_ID_COLUMNS)].merge(
        result,
        on=list(LANDMARK_ID_COLUMNS),
        how="left",
        validate="one_to_one",
        sort=False,
    )
    for column in ("predicted_l80_cycle", "uncertainty_log_scale"):
        result[column] = pd.to_numeric(result[column], errors="coerce")
    if (
        not np.isfinite(
            result[["predicted_l80_cycle", "uncertainty_log_scale"]].to_numpy(
                dtype=float
            )
        ).all()
        or (result["predicted_l80_cycle"] <= 0).any()
        or (result["uncertainty_log_scale"] < 0).any()
    ):
        raise H2SourceScoreError("source cross-fitted predictions are invalid")
    required_receipt = {
        "execution_scope",
        "authorization_id",
        "model_seed",
        "source_physical_cell_count",
        "source_observed_event_count",
        "target_data_received",
        "target_labels_received",
        "cross_fitted_prediction_content_sha256",
    }
    missing = sorted(required_receipt - set(source_cv_receipt))
    if missing:
        raise H2SourceScoreError(
            f"source CV receipt is missing required fields: {missing}"
        )
    observed_hash = canonical_json_sha256(
        result.loc[:, list(PREDICTION_COLUMNS)].to_dict(orient="records")
    )
    if (
        source_cv_receipt["execution_scope"] != execution_scope
        or source_cv_receipt["authorization_id"] != authorization_id
        or source_cv_receipt["model_seed"] != model_seed
        or source_cv_receipt["source_physical_cell_count"] != len(source)
        or source_cv_receipt["source_observed_event_count"] != observed_event_count
        or source_cv_receipt["target_data_received"] is not False
        or source_cv_receipt["target_labels_received"] is not False
        or source_cv_receipt["cross_fitted_prediction_content_sha256"]
        != observed_hash
    ):
        raise H2SourceScoreError("source CV receipt does not bind this source fold")
    return result.loc[:, list(PREDICTION_COLUMNS)]


def build_h2_source_scores(
    source_features: pd.DataFrame,
    source_labels: pd.DataFrame,
    source_cross_fitted_predictions: pd.DataFrame,
    *,
    source_cv_receipt: Mapping[str, object],
    held_out_source_family_id: str,
    prefix_p: int,
    model_seed: int,
    neighbor_k: int,
    ambiguity_dispersion: str,
    joint_weights: Sequence[float],
    execution_scope: str,
    authorization_receipt: Mapping[str, str] | None = None,
    support_quantile: float = FROZEN_SUPPORT_QUANTILE,
) -> H2SourceScoreBundle:
    """Build one fold's threshold scores without receiving held-out rows."""
    authorization_id = _preflight_scope(execution_scope, authorization_receipt)
    if not isinstance(held_out_source_family_id, str) or not (
        held_out_source_family_id.strip()
    ):
        raise H2SourceScoreError("held-out source family ID cannot be empty")
    if execution_scope == "synthetic_test" and not held_out_source_family_id.startswith(
        "SYNTHETIC_"
    ):
        raise H2SourceScoreError("synthetic held-out family must start with SYNTHETIC_")
    if prefix_p not in {50, 100}:
        raise H2SourceScoreError("H2 source scores require p50 or p100")
    if model_seed not in FROZEN_MODEL_SEEDS:
        raise H2SourceScoreError("H2 source-score model seed changed")
    if isinstance(neighbor_k, bool) or not isinstance(neighbor_k, int) or neighbor_k < 1:
        raise H2SourceScoreError("neighbor k must be a positive integer")
    if ambiguity_dispersion not in {
        "median_absolute_deviation",
        "interquartile_range",
    }:
        raise H2SourceScoreError("ambiguity dispersion changed")
    if not math.isclose(
        support_quantile, FROZEN_SUPPORT_QUANTILE, rel_tol=0, abs_tol=1e-12
    ):
        raise H2SourceScoreError("H2 source support quantile changed")
    weights = _validate_joint_weights(joint_weights)
    try:
        source = _validate_feature_frame(source_features, role="H2 threshold source")
        joined = _join_source_labels(source, source_labels)
    except EarlyCycleModelGridError as exc:
        raise H2SourceScoreError(str(exc)) from exc
    if len(source) < 25:
        raise H2SourceScoreError("H2 source threshold requires at least 25 scores")
    if set(source["prefix_p"].astype(int)) != {prefix_p}:
        raise H2SourceScoreError("source score fold mixes landmark prefixes")
    source_family_ids = set(source["source_family_id"].astype(str))
    if held_out_source_family_id in source_family_ids:
        raise H2SourceScoreError("held-out family appears in source threshold rows")
    if execution_scope == "synthetic_test":
        for column in LANDMARK_ID_COLUMNS[:-1]:
            if not source[column].astype(str).str.startswith("SYNTHETIC_").all():
                raise H2SourceScoreError(
                    "synthetic source scores require SYNTHETIC_ identities"
                )
    observed = joined["event_observed"].to_numpy(dtype=bool)
    observed_count = int(observed.sum())
    if observed_count <= neighbor_k:
        raise H2SourceScoreError("observed source labels cannot support neighbor k")
    if len(source) <= neighbor_k:
        raise H2SourceScoreError("source domain cannot support neighbor k")
    cross_fitted = _validate_cross_fitted_predictions(
        source,
        source_cross_fitted_predictions,
        source_cv_receipt=source_cv_receipt,
        model_seed=model_seed,
        execution_scope=execution_scope,
        authorization_id=authorization_id,
        observed_event_count=observed_count,
    )

    source_matrix = source.loc[:, list(SHARED_FEATURE_COLUMNS)].to_numpy(dtype=float)
    source_scaled = StandardScaler().fit_transform(source_matrix)
    observed_scaled = source_scaled[observed]
    observed_log_l80 = np.log(
        joined.loc[observed, "l80_cycle"].to_numpy(dtype=float)
    )

    observed_pairwise = _distance_matrix(observed_scaled, observed_scaled)
    _, observed_neighbor_labels = _row_neighbor_values(
        observed_pairwise,
        observed_log_l80,
        k=neighbor_k,
        exclude_diagonal=True,
    )
    observed_ambiguity_reference = _dispersion(
        observed_neighbor_labels, method=ambiguity_dispersion
    )

    all_to_observed = _distance_matrix(source_scaled, observed_scaled)
    observed_positions = np.flatnonzero(observed)
    for observed_column, source_row in enumerate(observed_positions):
        all_to_observed[source_row, observed_column] = np.inf
    _, all_neighbor_labels = _row_neighbor_values(
        all_to_observed,
        observed_log_l80,
        k=neighbor_k,
        exclude_diagonal=False,
    )
    ambiguity_raw = _dispersion(all_neighbor_labels, method=ambiguity_dispersion)

    source_pairwise = _distance_matrix(source_scaled, source_scaled)
    domain_distances, _ = _row_neighbor_values(
        source_pairwise,
        np.arange(len(source), dtype=float),
        k=neighbor_k,
        exclude_diagonal=True,
    )
    domain_raw = np.median(domain_distances, axis=1)
    support_threshold = float(np.quantile(domain_raw, support_quantile))
    ambiguity_identifiable = domain_raw <= support_threshold
    ambiguity_percentile = _midrank_percentile(
        observed_ambiguity_reference, ambiguity_raw
    )
    ambiguity_percentile = np.where(
        ambiguity_identifiable, ambiguity_percentile, 0.5
    )
    domain_percentile = _midrank_percentile(domain_raw, domain_raw)
    uncertainty = cross_fitted["uncertainty_log_scale"].to_numpy(dtype=float)
    uncertainty_percentile = _midrank_percentile(uncertainty, uncertainty)
    joint = (
        weights[0] * ambiguity_percentile
        + weights[1] * domain_percentile
        + weights[2] * uncertainty_percentile
    )

    scores = source.loc[:, list(LANDMARK_ID_COLUMNS)].copy()
    scores.insert(0, "held_out_source_family_id", held_out_source_family_id)
    scores["model_seed"] = model_seed
    scores["ambiguity_raw"] = ambiguity_raw
    scores["ambiguity_identifiable"] = ambiguity_identifiable
    scores["ambiguity_percentile"] = ambiguity_percentile
    scores["domain_distance_raw"] = domain_raw
    scores["domain_percentile"] = domain_percentile
    scores["uncertainty_log_scale_raw"] = uncertainty
    scores["uncertainty_percentile"] = uncertainty_percentile
    scores["joint_risk_score"] = joint
    scores = scores.loc[:, list(H2_SOURCE_SCORE_COLUMNS)].sort_values(
        [
            "held_out_source_family_id",
            "source_family_id",
            "campaign_id",
            "snapshot_id",
            "physical_cell_id",
            "prefix_p",
            "model_seed",
        ],
        kind="mergesort",
    ).reset_index(drop=True)
    numeric_columns = [
        "ambiguity_raw",
        "ambiguity_percentile",
        "domain_distance_raw",
        "domain_percentile",
        "uncertainty_log_scale_raw",
        "uncertainty_percentile",
        "joint_risk_score",
    ]
    if not np.isfinite(scores[numeric_columns].to_numpy(dtype=float)).all():
        raise H2SourceScoreError("H2 source scores are non-finite")
    receipt: dict[str, object] = {
        "schema_version": H2_SOURCE_SCORE_SCHEMA_VERSION,
        "execution_scope": execution_scope,
        "authorization_id": authorization_id,
        "held_out_source_family_id": held_out_source_family_id,
        "source_family_ids": sorted(source_family_ids),
        "prefix_p": prefix_p,
        "model_seed": model_seed,
        "neighbor_k": neighbor_k,
        "ambiguity_dispersion": ambiguity_dispersion,
        "support_quantile": support_quantile,
        "support_threshold": support_threshold,
        "joint_weights": list(weights),
        "source_score_count": len(scores),
        "source_observed_label_count": observed_count,
        "source_right_censored_count": int((~observed).sum()),
        "source_feature_scaler_fit_rows": len(source),
        "held_out_feature_rows_received": 0,
        "held_out_label_rows_received": 0,
        "source_cross_fitted_prediction_content_sha256": source_cv_receipt[
            "cross_fitted_prediction_content_sha256"
        ],
        "source_score_content_sha256": canonical_json_sha256(
            scores.to_dict(orient="records")
        ),
    }
    return H2SourceScoreBundle(scores=scores, receipt=receipt)


def _validate_source_score_table(
    source_score_rows: pd.DataFrame,
    *,
    expected_held_out_source_family_ids: Sequence[str],
    joint_weights_by_prefix: Mapping[int, Sequence[float]],
    execution_scope: str,
) -> tuple[pd.DataFrame, dict[int, tuple[float, float, float]]]:
    if tuple(source_score_rows.columns) != H2_SOURCE_SCORE_COLUMNS:
        raise H2SourceScoreError("H2 source score table columns changed")
    expected_families = tuple(sorted(str(value) for value in expected_held_out_source_family_ids))
    if (
        len(expected_families) < 2
        or len(set(expected_families)) != len(expected_families)
        or any(not value for value in expected_families)
    ):
        raise H2SourceScoreError("at least two unique held-out families are required")
    if execution_scope == "synthetic_test" and not all(
        value.startswith("SYNTHETIC_") for value in expected_families
    ):
        raise H2SourceScoreError("synthetic held-out families must start with SYNTHETIC_")
    if set(joint_weights_by_prefix) != {50, 100}:
        raise H2SourceScoreError("joint-weight landmark inventory changed")
    weights = {
        prefix: _validate_joint_weights(joint_weights_by_prefix[prefix])
        for prefix in (50, 100)
    }
    result = source_score_rows.copy()
    identity_text_columns = (
        "held_out_source_family_id",
        "source_family_id",
        "campaign_id",
        "snapshot_id",
        "physical_cell_id",
    )
    for column in identity_text_columns:
        if result[column].isna().any() or (
            result[column].astype(str).str.strip() == ""
        ).any():
            raise H2SourceScoreError(f"{column} cannot be empty")
        result[column] = result[column].astype(str)
        if execution_scope == "synthetic_test" and not result[column].str.startswith(
            "SYNTHETIC_"
        ).all():
            raise H2SourceScoreError("synthetic source score identities changed")
    if set(result["held_out_source_family_id"]) != set(expected_families):
        raise H2SourceScoreError("held-out source family inventory changed")
    if (
        result["held_out_source_family_id"] == result["source_family_id"]
    ).any():
        raise H2SourceScoreError("held-out family appears in its source score rows")
    result["prefix_p"] = pd.to_numeric(result["prefix_p"], errors="coerce")
    result["model_seed"] = pd.to_numeric(result["model_seed"], errors="coerce")
    if set(result["prefix_p"].dropna().astype(int)) != {50, 100} or not result[
        "prefix_p"
    ].isin({50, 100}).all():
        raise H2SourceScoreError("source scores require exactly p50 and p100")
    if set(result["model_seed"].dropna().astype(int)) != set(
        FROZEN_MODEL_SEEDS
    ) or not result["model_seed"].isin(FROZEN_MODEL_SEEDS).all():
        raise H2SourceScoreError("source-score seed inventory changed")
    result["prefix_p"] = result["prefix_p"].astype(int)
    result["model_seed"] = result["model_seed"].astype(int)
    key = [
        "held_out_source_family_id",
        "source_family_id",
        "campaign_id",
        "snapshot_id",
        "physical_cell_id",
        "prefix_p",
        "model_seed",
    ]
    if result.duplicated(key).any():
        raise H2SourceScoreError("H2 source score identities are duplicated")
    result["ambiguity_identifiable"] = result["ambiguity_identifiable"].map(
        {True: True, False: False, "true": True, "false": False}
    )
    if result["ambiguity_identifiable"].isna().any():
        raise H2SourceScoreError("ambiguity identifiability must be boolean")
    for column in (
        "ambiguity_raw",
        "domain_distance_raw",
        "uncertainty_log_scale_raw",
    ):
        result[column] = pd.to_numeric(result[column], errors="coerce")
        if not np.isfinite(result[column].to_numpy(dtype=float)).all() or (
            result[column] < 0
        ).any():
            raise H2SourceScoreError(f"{column} must be finite and nonnegative")
    for column in H2_METHOD_SCORE_COLUMNS.values():
        result[column] = pd.to_numeric(result[column], errors="coerce")
        if not np.isfinite(result[column].to_numpy(dtype=float)).all() or not result[
            column
        ].between(0, 1).all():
            raise H2SourceScoreError(f"{column} must lie in [0, 1]")
    expected_units = {
        (family_id, prefix, seed)
        for family_id in expected_families
        for prefix in (50, 100)
        for seed in FROZEN_MODEL_SEEDS
    }
    observed_units = set(
        result[
            ["held_out_source_family_id", "prefix_p", "model_seed"]
        ].drop_duplicates().itertuples(index=False, name=None)
    )
    if observed_units != expected_units:
        raise H2SourceScoreError("H2 source-score fold/landmark/seed units differ")
    counts = result.groupby(
        ["held_out_source_family_id", "prefix_p", "model_seed"]
    ).size()
    if (counts < 25).any():
        raise H2SourceScoreError("an H2 source threshold unit has fewer than 25 scores")
    for prefix in (50, 100):
        selected = result[result["prefix_p"] == prefix]
        expected_joint = (
            weights[prefix][0]
            * selected["ambiguity_percentile"].to_numpy(dtype=float)
            + weights[prefix][1]
            * selected["domain_percentile"].to_numpy(dtype=float)
            + weights[prefix][2]
            * selected["uncertainty_percentile"].to_numpy(dtype=float)
        )
        if not np.allclose(
            expected_joint,
            selected["joint_risk_score"].to_numpy(dtype=float),
            rtol=0,
            atol=1e-12,
        ):
            raise H2SourceScoreError(
                "source joint risk differs from the frozen prefix weights"
            )
    return result.sort_values(key, kind="mergesort").reset_index(drop=True), weights


def freeze_h2_source_threshold_table(
    source_score_rows: pd.DataFrame,
    *,
    expected_held_out_source_family_ids: Sequence[str],
    joint_weights_by_prefix: Mapping[int, Sequence[float]],
    execution_scope: str,
    authorization_receipt: Mapping[str, str] | None = None,
) -> H2SourceThresholdBundle:
    """Freeze source-only 80% thresholds for every held-out fold and seed."""
    authorization_id = _preflight_scope(execution_scope, authorization_receipt)
    scores, weights = _validate_source_score_table(
        source_score_rows,
        expected_held_out_source_family_ids=expected_held_out_source_family_ids,
        joint_weights_by_prefix=joint_weights_by_prefix,
        execution_scope=execution_scope,
    )
    rows: list[dict[str, object]] = []
    group_columns = ["held_out_source_family_id", "prefix_p", "model_seed"]
    for keys, unit in scores.groupby(group_columns, sort=True):
        for method_id, score_column in H2_METHOD_SCORE_COLUMNS.items():
            values = np.sort(unit[score_column].to_numpy(dtype=float), kind="stable")
            accepted_count = target_accept_count(
                len(values), target_coverage=FROZEN_TARGET_SELECTIVE_COVERAGE
            )
            threshold = float(values[accepted_count - 1])
            realized_coverage = float(np.mean(values <= threshold))
            rows.append(
                {
                    "source_family_id": str(keys[0]),
                    "prefix_p": int(keys[1]),
                    "model_seed": int(keys[2]),
                    "method_id": method_id,
                    "source_threshold": threshold,
                    "source_score_count": len(values),
                    "source_realized_coverage": realized_coverage,
                    "target_row_count_received": 0,
                }
            )
    thresholds = pd.DataFrame(rows, columns=H2_THRESHOLD_COLUMNS).sort_values(
        ["source_family_id", "prefix_p", "model_seed", "method_id"],
        kind="mergesort",
    ).reset_index(drop=True)
    receipt: dict[str, object] = {
        "schema_version": H2_SOURCE_SCORE_SCHEMA_VERSION,
        "execution_scope": execution_scope,
        "authorization_id": authorization_id,
        "held_out_source_family_ids": sorted(
            str(value) for value in expected_held_out_source_family_ids
        ),
        "prefixes": [50, 100],
        "model_seeds": list(FROZEN_MODEL_SEEDS),
        "target_coverage": FROZEN_TARGET_SELECTIVE_COVERAGE,
        "threshold_rule": "sorted_source_score_at_floor_0.8n_minus_one_with_ties",
        "joint_weights_by_prefix": {
            str(prefix): list(weights[prefix]) for prefix in (50, 100)
        },
        "source_score_row_count": len(scores),
        "target_feature_rows_received": 0,
        "target_label_rows_received": 0,
        "source_score_table_content_sha256": canonical_json_sha256(
            scores.to_dict(orient="records")
        ),
        "threshold_table_content_sha256_by_prefix": {
            str(prefix): h2_threshold_table_content_sha256(
                thresholds, prefix_p=prefix
            )
            for prefix in (50, 100)
        },
        "threshold_table_content_sha256": canonical_json_sha256(
            thresholds.to_dict(orient="records")
        ),
    }
    return H2SourceThresholdBundle(thresholds=thresholds, receipt=receipt)
