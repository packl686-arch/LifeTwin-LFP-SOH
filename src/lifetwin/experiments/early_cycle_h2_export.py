from __future__ import annotations

from dataclasses import dataclass
import re
from typing import Mapping, Sequence

import numpy as np
import pandas as pd

from lifetwin.data.integrity import canonical_json_sha256
from lifetwin.experiments.early_cycle_h1 import FROZEN_MODEL_SEEDS
from lifetwin.experiments.early_cycle_h2 import (
    H2_SCORE_COLUMNS,
    h2_score_table_content_sha256,
    h2_threshold_table_content_sha256,
)
from lifetwin.experiments.early_cycle_h2_source_scores import (
    H2_SOURCE_SCORE_COLUMNS,
    H2SourceScoreError,
    _preflight_scope,
    freeze_h2_source_threshold_table,
)
from lifetwin.experiments.early_cycle_lodo import LODO_PREDICTION_COLUMNS
from lifetwin.experiments.early_cycle_scores import SCORE_COLUMNS, simplex_weight_grid
from lifetwin.features.early_cycle_landmark import LANDMARK_ID_COLUMNS


H2_EXPORT_SCHEMA_VERSION = "lifetwin.h2_truth_free_lodo_export.v0.1"
H2_LODO_EXPORT_PREDICTION_COLUMNS = (
    *LANDMARK_ID_COLUMNS,
    "model_seed",
    *LODO_PREDICTION_COLUMNS[len(LANDMARK_ID_COLUMNS) :],
)
H2_TARGET_SCORE_EXPORT_COLUMNS = (
    *LANDMARK_ID_COLUMNS,
    "model_seed",
    *SCORE_COLUMNS[len(LANDMARK_ID_COLUMNS) :],
)
_SHA256 = re.compile(r"^[0-9a-f]{64}$")


class H2TruthFreeExportError(ValueError):
    """Raised when a LODO-to-H2 export is not demonstrably outcome-free."""


@dataclass(frozen=True)
class H2TruthFreeDevelopmentExport:
    risk_score_rows: pd.DataFrame
    source_threshold_rows: pd.DataFrame
    score_receipt_by_prefix: dict[int, dict[str, object]]
    export_receipt: dict[str, object]


def _weights_by_prefix(
    values: Mapping[int, Sequence[float]],
) -> dict[int, tuple[float, float, float]]:
    if set(values) != {50, 100}:
        raise H2TruthFreeExportError("H2 export weight landmark inventory changed")
    normalized: dict[int, tuple[float, float, float]] = {}
    for prefix in (50, 100):
        candidate = values[prefix]
        if len(candidate) != 3 or any(isinstance(value, bool) for value in candidate):
            raise H2TruthFreeExportError("H2 export joint weights changed")
        try:
            weights = tuple(float(value) for value in candidate)
        except (TypeError, ValueError) as exc:
            raise H2TruthFreeExportError("H2 export joint weights changed") from exc
        if weights not in simplex_weight_grid():
            raise H2TruthFreeExportError(
                "H2 export weights are outside the frozen simplex grid"
            )
        normalized[prefix] = weights  # type: ignore[assignment]
    return normalized


def _validate_configuration_hashes(
    values: Mapping[int, str],
) -> dict[int, str]:
    if set(values) != {50, 100}:
        raise H2TruthFreeExportError(
            "H2 export score configuration inventory changed"
        )
    result = {prefix: str(values[prefix]) for prefix in (50, 100)}
    if any(not _SHA256.fullmatch(value) for value in result.values()):
        raise H2TruthFreeExportError("H2 export score configuration hash is invalid")
    return result


def _validate_prediction_rows(
    frame: pd.DataFrame, *, execution_scope: str
) -> pd.DataFrame:
    if tuple(frame.columns) != H2_LODO_EXPORT_PREDICTION_COLUMNS:
        raise H2TruthFreeExportError("LODO export prediction columns changed")
    result = frame.copy()
    for column in LANDMARK_ID_COLUMNS[:-1]:
        if result[column].isna().any() or (
            result[column].astype(str).str.strip() == ""
        ).any():
            raise H2TruthFreeExportError(f"LODO export {column} cannot be empty")
        result[column] = result[column].astype(str)
        if execution_scope == "synthetic_test" and not result[column].str.startswith(
            "SYNTHETIC_"
        ).all():
            raise H2TruthFreeExportError(
                "synthetic LODO export requires SYNTHETIC_ identities"
            )
    result["prefix_p"] = pd.to_numeric(result["prefix_p"], errors="coerce")
    result["model_seed"] = pd.to_numeric(result["model_seed"], errors="coerce")
    if set(result["prefix_p"].dropna().astype(int)) != {50, 100} or not result[
        "prefix_p"
    ].isin({50, 100}).all():
        raise H2TruthFreeExportError("LODO export requires exactly p50 and p100")
    if set(result["model_seed"].dropna().astype(int)) != set(
        FROZEN_MODEL_SEEDS
    ) or not result["model_seed"].isin(FROZEN_MODEL_SEEDS).all():
        raise H2TruthFreeExportError("LODO export model seeds changed")
    result["prefix_p"] = result["prefix_p"].astype(int)
    result["model_seed"] = result["model_seed"].astype(int)
    key = [*LANDMARK_ID_COLUMNS, "model_seed"]
    if result.duplicated(key).any():
        raise H2TruthFreeExportError("LODO export prediction identities are duplicated")
    numeric = [
        "predicted_l80_cycle",
        "lower_l80_cycle",
        "upper_l80_cycle",
        "uncertainty_log_scale",
        "ambiguity_percentile",
        "domain_percentile",
        "joint_risk_score",
    ]
    for column in numeric:
        result[column] = pd.to_numeric(result[column], errors="coerce")
    if not np.isfinite(result[numeric].to_numpy(dtype=float)).all():
        raise H2TruthFreeExportError("LODO export predictions are non-finite")
    if (
        (result["predicted_l80_cycle"] <= result["prefix_p"]).any()
        or (result["lower_l80_cycle"] <= 0).any()
        or (result["lower_l80_cycle"] > result["predicted_l80_cycle"]).any()
        or (result["predicted_l80_cycle"] > result["upper_l80_cycle"]).any()
        or (result["uncertainty_log_scale"] < 0).any()
    ):
        raise H2TruthFreeExportError("LODO export prediction contract changed")
    for column in ("ambiguity_percentile", "domain_percentile", "joint_risk_score"):
        if not result[column].between(0, 1).all():
            raise H2TruthFreeExportError(f"{column} must lie in [0, 1]")
    if not result["decision"].isin({"accept", "abstain"}).all():
        raise H2TruthFreeExportError("LODO export decision contract changed")
    if result["source_family_id"].nunique() < 2:
        raise H2TruthFreeExportError(
            "LODO H2 export requires both development target families"
        )
    return result.sort_values(key, kind="mergesort").reset_index(drop=True)


def _validate_target_scores(
    frame: pd.DataFrame,
    *,
    predictions: pd.DataFrame,
    target_score_receipts: Mapping[tuple[str, int, int], Mapping[str, object]],
    weights: Mapping[int, tuple[float, float, float]],
    execution_scope: str,
    authorization_id: str,
) -> pd.DataFrame:
    if tuple(frame.columns) != H2_TARGET_SCORE_EXPORT_COLUMNS:
        raise H2TruthFreeExportError("target score export columns changed")
    result = frame.copy()
    key = [*LANDMARK_ID_COLUMNS, "model_seed"]
    if result.duplicated(key).any():
        raise H2TruthFreeExportError("target score export identities are duplicated")
    prediction_keys = set(predictions.loc[:, key].itertuples(index=False, name=None))
    score_keys = set(result.loc[:, key].itertuples(index=False, name=None))
    if prediction_keys != score_keys:
        raise H2TruthFreeExportError(
            "LODO prediction and target score identity sets differ"
        )
    result = predictions.loc[:, key].merge(
        result,
        on=key,
        how="left",
        validate="one_to_one",
        sort=False,
    )
    numeric = [
        "ambiguity_raw",
        "ambiguity_percentile",
        "domain_distance_raw",
        "domain_percentile",
        "uncertainty_log_scale_raw",
        "uncertainty_percentile",
        "joint_risk_score",
    ]
    for column in numeric:
        result[column] = pd.to_numeric(result[column], errors="coerce")
    if not np.isfinite(result[numeric].to_numpy(dtype=float)).all():
        raise H2TruthFreeExportError("target scores are non-finite")
    for column in (
        "ambiguity_percentile",
        "domain_percentile",
        "uncertainty_percentile",
        "joint_risk_score",
    ):
        if not result[column].between(0, 1).all():
            raise H2TruthFreeExportError(f"target {column} must lie in [0, 1]")
    comparison = predictions.merge(result, on=key, validate="one_to_one")
    pairs = (
        ("ambiguity_percentile_x", "ambiguity_percentile_y"),
        ("domain_percentile_x", "domain_percentile_y"),
        ("joint_risk_score_x", "joint_risk_score_y"),
        ("uncertainty_log_scale", "uncertainty_log_scale_raw"),
    )
    if any(
        not np.allclose(
            comparison[left].to_numpy(dtype=float),
            comparison[right].to_numpy(dtype=float),
            rtol=0,
            atol=1e-12,
        )
        for left, right in pairs
    ):
        raise H2TruthFreeExportError("LODO prediction and target scores differ")
    expected_receipt_keys = {
        (str(family), int(prefix), int(seed))
        for family, prefix, seed in result[
            ["source_family_id", "prefix_p", "model_seed"]
        ].drop_duplicates().itertuples(index=False, name=None)
    }
    if set(target_score_receipts) != expected_receipt_keys:
        raise H2TruthFreeExportError("target score receipt unit inventory changed")
    required_receipt = {
        "execution_scope",
        "authorization_id",
        "joint_weights",
        "target_feature_scaler_fit_rows",
        "target_label_count_received",
        "score_content_sha256",
    }
    for unit_key in sorted(expected_receipt_keys):
        receipt = target_score_receipts[unit_key]
        missing = sorted(required_receipt - set(receipt))
        if missing:
            raise H2TruthFreeExportError(
                f"target score receipt is missing fields: {missing}"
            )
        unit = result[
            (result["source_family_id"] == unit_key[0])
            & (result["prefix_p"] == unit_key[1])
            & (result["model_seed"] == unit_key[2])
        ]
        score_unit = unit.loc[:, list(SCORE_COLUMNS)].sort_values(
            list(LANDMARK_ID_COLUMNS), kind="mergesort"
        )
        observed_hash = canonical_json_sha256(score_unit.to_dict(orient="records"))
        if (
            receipt["execution_scope"] != execution_scope
            or receipt["authorization_id"] != authorization_id
            or tuple(float(value) for value in receipt["joint_weights"])
            != weights[unit_key[1]]
            or receipt["target_feature_scaler_fit_rows"] != 0
            or receipt["target_label_count_received"] != 0
            or receipt["score_content_sha256"] != observed_hash
        ):
            raise H2TruthFreeExportError(
                "target score receipt does not bind its outcome-free unit"
            )
    return result.sort_values(key, kind="mergesort").reset_index(drop=True)


def _validate_source_score_receipts(
    source_scores: pd.DataFrame,
    *,
    source_score_receipts: Mapping[tuple[str, int, int], Mapping[str, object]],
    weights: Mapping[int, tuple[float, float, float]],
    execution_scope: str,
    authorization_id: str,
) -> None:
    unit_columns = ["held_out_source_family_id", "prefix_p", "model_seed"]
    expected = {
        (str(family), int(prefix), int(seed))
        for family, prefix, seed in source_scores[unit_columns]
        .drop_duplicates()
        .itertuples(index=False, name=None)
    }
    if set(source_score_receipts) != expected:
        raise H2TruthFreeExportError("source score receipt unit inventory changed")
    required = {
        "execution_scope",
        "authorization_id",
        "held_out_source_family_id",
        "prefix_p",
        "model_seed",
        "joint_weights",
        "held_out_feature_rows_received",
        "held_out_label_rows_received",
        "source_score_content_sha256",
    }
    for key in sorted(expected):
        receipt = source_score_receipts[key]
        missing = sorted(required - set(receipt))
        if missing:
            raise H2TruthFreeExportError(
                f"source score receipt is missing fields: {missing}"
            )
        unit = source_scores[
            (source_scores["held_out_source_family_id"] == key[0])
            & (source_scores["prefix_p"] == key[1])
            & (source_scores["model_seed"] == key[2])
        ].sort_values(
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
        )
        observed_hash = canonical_json_sha256(unit.to_dict(orient="records"))
        if (
            receipt["execution_scope"] != execution_scope
            or receipt["authorization_id"] != authorization_id
            or receipt["held_out_source_family_id"] != key[0]
            or receipt["prefix_p"] != key[1]
            or receipt["model_seed"] != key[2]
            or tuple(float(value) for value in receipt["joint_weights"])
            != weights[key[1]]
            or receipt["held_out_feature_rows_received"] != 0
            or receipt["held_out_label_rows_received"] != 0
            or receipt["source_score_content_sha256"] != observed_hash
        ):
            raise H2TruthFreeExportError(
                "source score receipt does not bind its held-out-free unit"
            )


def export_truth_free_lodo_to_h2(
    lodo_prediction_rows: pd.DataFrame,
    target_selective_score_rows: pd.DataFrame,
    source_cross_fitted_score_rows: pd.DataFrame,
    *,
    target_score_receipts: Mapping[
        tuple[str, int, int], Mapping[str, object]
    ],
    source_score_receipts: Mapping[
        tuple[str, int, int], Mapping[str, object]
    ],
    joint_weights_by_prefix: Mapping[int, Sequence[float]],
    score_configuration_sha256_by_prefix: Mapping[int, str],
    execution_scope: str,
    authorization_receipt: Mapping[str, str] | None = None,
) -> H2TruthFreeDevelopmentExport:
    """Export H2 inputs without accepting target outcomes or modifying frozen LODO."""
    try:
        authorization_id = _preflight_scope(execution_scope, authorization_receipt)
    except H2SourceScoreError as exc:
        raise H2TruthFreeExportError(str(exc)) from exc
    weights = _weights_by_prefix(joint_weights_by_prefix)
    configuration_hashes = _validate_configuration_hashes(
        score_configuration_sha256_by_prefix
    )
    predictions = _validate_prediction_rows(
        lodo_prediction_rows, execution_scope=execution_scope
    )
    target_scores = _validate_target_scores(
        target_selective_score_rows,
        predictions=predictions,
        target_score_receipts=target_score_receipts,
        weights=weights,
        execution_scope=execution_scope,
        authorization_id=authorization_id,
    )
    if tuple(source_cross_fitted_score_rows.columns) != H2_SOURCE_SCORE_COLUMNS:
        raise H2TruthFreeExportError("source score export columns changed")
    target_families = sorted(predictions["source_family_id"].astype(str).unique())
    source_scores = source_cross_fitted_score_rows.copy()
    _validate_source_score_receipts(
        source_scores,
        source_score_receipts=source_score_receipts,
        weights=weights,
        execution_scope=execution_scope,
        authorization_id=authorization_id,
    )
    try:
        threshold_bundle = freeze_h2_source_threshold_table(
            source_scores,
            expected_held_out_source_family_ids=target_families,
            joint_weights_by_prefix=weights,
            execution_scope=execution_scope,
            authorization_receipt=authorization_receipt,
        )
    except H2SourceScoreError as exc:
        raise H2TruthFreeExportError(str(exc)) from exc
    joined = predictions.merge(
        target_scores.loc[
            :,
            [
                *LANDMARK_ID_COLUMNS,
                "model_seed",
                "uncertainty_percentile",
            ],
        ],
        on=[*LANDMARK_ID_COLUMNS, "model_seed"],
        how="inner",
        validate="one_to_one",
        sort=False,
    )
    risk_scores = joined.loc[
        :,
        [
            "source_family_id",
            "campaign_id",
            "physical_cell_id",
            "prefix_p",
            "model_seed",
            "predicted_l80_cycle",
            "ambiguity_percentile",
            "domain_percentile",
            "uncertainty_percentile",
            "joint_risk_score",
        ],
    ].sort_values(
        [
            "source_family_id",
            "campaign_id",
            "physical_cell_id",
            "prefix_p",
            "model_seed",
        ],
        kind="mergesort",
    ).reset_index(drop=True)
    risk_scores = risk_scores.loc[:, list(H2_SCORE_COLUMNS)]
    thresholds = threshold_bundle.thresholds
    receipts: dict[int, dict[str, object]] = {}
    for prefix in (50, 100):
        receipts[prefix] = {
            "score_configuration_sha256": configuration_hashes[prefix],
            "risk_score_table_content_sha256": h2_score_table_content_sha256(
                risk_scores, prefix_p=prefix
            ),
            "joint_weights": list(weights[prefix]),
            "source_threshold_table_content_sha256": (
                h2_threshold_table_content_sha256(thresholds, prefix_p=prefix)
            ),
            "target_label_count_received": 0,
            "score_frozen_before_label_join": True,
        }
    payload: dict[str, object] = {
        "schema_version": H2_EXPORT_SCHEMA_VERSION,
        "execution_scope": execution_scope,
        "authorization_id": authorization_id,
        "development_target_family_ids": target_families,
        "prefixes": [50, 100],
        "model_seeds": list(FROZEN_MODEL_SEEDS),
        "target_prediction_row_count": len(predictions),
        "target_score_row_count": len(target_scores),
        "source_score_row_count": len(source_scores),
        "source_threshold_row_count": len(thresholds),
        "target_outcome_rows_received": 0,
        "target_label_rows_received": 0,
        "risk_score_table_content_sha256_by_prefix": {
            str(prefix): receipts[prefix]["risk_score_table_content_sha256"]
            for prefix in (50, 100)
        },
        "source_threshold_table_content_sha256_by_prefix": {
            str(prefix): receipts[prefix][
                "source_threshold_table_content_sha256"
            ]
            for prefix in (50, 100)
        },
        "assertions": {
            "frozen_lodo_module_modified_by_export": False,
            "target_outcomes_accepted_by_export_api": False,
            "target_labels_used_to_build_scores": False,
            "held_out_rows_used_to_build_source_thresholds": False,
            "fold_prefix_seed_method_threshold_identity_preserved": True,
        },
    }
    export_receipt = {
        **payload,
        "export_content_sha256": canonical_json_sha256(payload),
    }
    return H2TruthFreeDevelopmentExport(
        risk_score_rows=risk_scores,
        source_threshold_rows=thresholds,
        score_receipt_by_prefix=receipts,
        export_receipt=export_receipt,
    )
