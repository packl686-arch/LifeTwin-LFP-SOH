from __future__ import annotations

from dataclasses import dataclass
import math
from pathlib import Path
import re
from typing import Mapping

import numpy as np
import pandas as pd

from lifetwin.data.integrity import canonical_frame_sha256, canonical_json_sha256
from lifetwin.experiments.early_cycle_execution_lock import EXECUTION_LOCK_FILENAME
from lifetwin.experiments.early_cycle_h1 import (
    FROZEN_MODEL_SEEDS,
    H1AnalysisError,
    _sha256_file,
    _validate_outcome_rows,
)
from lifetwin.experiments.early_cycle_model_grid import (
    PREDICTION_COLUMNS,
    _join_source_labels,
    _make_model,
    _validate_feature_frame,
)
from lifetwin.experiments.early_cycle_robustness import (
    FROZEN_ROBUSTNESS_SEEDS,
    ROBUSTNESS_SCENARIOS,
    _cell_rng,
)
from lifetwin.experiments.early_cycle_robustness_reporting import (
    ROBUSTNESS_PREDICTION_COLUMNS,
    _attach_baseline_deltas,
    _campaign_macro_reports,
    _seed_summaries,
    _unit_metrics,
    _validate_receipts,
)
from lifetwin.features.early_cycle_landmark import (
    LANDMARK_ID_COLUMNS,
    SHARED_FEATURE_COLUMNS,
)
from lifetwin.features.early_cycle_relative_retention import (
    RELATIVE_RETENTION_RULE_ID,
    extract_relative_retention_landmark_features,
)
from lifetwin.models.probabilistic import LogNormalAFT


AUTHORIZED_ROBUSTNESS_SCHEMA_VERSION = (
    "lifetwin.authorized_early_cycle_robustness.v0.1"
)
_SHA256 = re.compile(r"^[0-9a-f]{64}$")


class AuthorizedRobustnessError(ValueError):
    """Raised when real fixed-pipeline robustness drifts from its lock."""


@dataclass(frozen=True)
class AuthorizedPerturbationBundle:
    perturbed_prefix_rows: pd.DataFrame
    valid_feature_rows: pd.DataFrame
    invalid_identities: tuple[tuple[str, str, str, str, int], ...]
    receipt: dict[str, object]


def preflight_authorized_robustness(
    execution_scope: str,
    authorization_receipt: Mapping[str, str] | None,
) -> str:
    if execution_scope == "synthetic_test":
        return "SYNTHETIC_AUTHORIZED_ROBUSTNESS_TEST_ONLY"
    if execution_scope != "authorized_development_robustness":
        raise AuthorizedRobustnessError("unsupported robustness execution scope")
    required = {
        "authorization_id",
        "authorization_file_sha256",
        "authorization_content_sha256",
        "protocol_freeze_record_sha256",
        "analysis_code_supplement_lock_file_sha256",
        "execution_supplement_lock_file_sha256",
    }
    if authorization_receipt is None or set(authorization_receipt) != required:
        raise AuthorizedRobustnessError(
            "authorized robustness requires an exact receipt before target rows"
        )
    if not str(authorization_receipt["authorization_id"]).strip():
        raise AuthorizedRobustnessError("robustness authorization ID is empty")
    for field in required - {"authorization_id"}:
        if not _SHA256.fullmatch(str(authorization_receipt[field])):
            raise AuthorizedRobustnessError(f"{field} is not a SHA-256 digest")
    workspace = Path(__file__).resolve().parents[3]
    bindings = {
        "protocol_freeze_record_sha256": workspace
        / "research/early_cycle_shift/PROTOCOL_FREEZE_RECORD_V1_20260823.json",
        "analysis_code_supplement_lock_file_sha256": workspace
        / "research/early_cycle_shift/ANALYSIS_CODE_SUPPLEMENT_LOCK_V2_20260823.json",
        "execution_supplement_lock_file_sha256": workspace
        / "research/early_cycle_shift"
        / EXECUTION_LOCK_FILENAME,
    }
    for field, artifact in bindings.items():
        if not artifact.is_file() or authorization_receipt[field] != _sha256_file(
            artifact
        ):
            raise AuthorizedRobustnessError(
                f"robustness authorization binding changed: {field}"
            )
    return str(authorization_receipt["authorization_id"])


def perturb_relative_retention_prefix(
    prefix_rows: pd.DataFrame,
    *,
    prefix_p: int,
    scenario_id: str,
    robustness_seed: int,
) -> AuthorizedPerturbationBundle:
    """Apply the frozen perturbation to relative retention, cell by cell."""

    if prefix_p not in {50, 100}:
        raise AuthorizedRobustnessError("robustness primary landmark changed")
    if scenario_id not in ROBUSTNESS_SCENARIOS:
        raise AuthorizedRobustnessError("robustness scenario is not frozen")
    if robustness_seed not in FROZEN_ROBUSTNESS_SEEDS:
        raise AuthorizedRobustnessError("robustness seed is not frozen")
    required = {
        *LANDMARK_ID_COLUMNS,
        "cycle_index",
        "discharge_capacity_ah",
    }
    if required - set(prefix_rows):
        raise AuthorizedRobustnessError("robustness prefix columns changed")
    frame = prefix_rows.copy().sort_values(
        [*LANDMARK_ID_COLUMNS[:-1], "cycle_index"], kind="mergesort"
    ).reset_index(drop=True)
    frame["discharge_capacity_ah"] = pd.to_numeric(
        frame["discharge_capacity_ah"], errors="coerce"
    )
    if not np.isfinite(
        frame["discharge_capacity_ah"].to_numpy(dtype=float)
    ).all():
        raise AuthorizedRobustnessError("input discharge capacity is non-finite")
    input_hash = canonical_frame_sha256(
        frame,
        columns=tuple(frame.columns),
        sort_by=[*LANDMARK_ID_COLUMNS[:-1], "cycle_index"],
    )
    scenario = ROBUSTNESS_SCENARIOS[scenario_id]
    sigma = float(scenario["noise_sigma_soh"])
    missing_fraction = float(scenario["missing_fraction"])
    grouping = list(LANDMARK_ID_COLUMNS[:-1])
    valid_features: list[pd.DataFrame] = []
    invalid: list[tuple[str, str, str, str, int]] = []
    total_masked = 0
    total_changed = 0
    absolute_changes: list[float] = []
    for identity, indices in frame.groupby(grouping, sort=True).groups.items():
        positions = np.asarray(list(indices), dtype=int)
        raw = frame.loc[positions, "discharge_capacity_ah"].to_numpy(dtype=float)
        reference = float(raw[0])
        retention = raw / reference
        original_retention = retention.copy()
        if sigma > 0:
            noise_rng = _cell_rng(
                identity,
                robustness_seed=robustness_seed,
                scenario_id=scenario_id,
                stream_id="additive_relative_retention_noise",
            )
            retention = retention + noise_rng.normal(0.0, sigma, size=len(retention))
        if missing_fraction > 0:
            internal = np.arange(1, len(retention) - 1, dtype=int)
            missing_count = max(1, math.floor(missing_fraction * len(internal)))
            missing_rng = _cell_rng(
                identity,
                robustness_seed=robustness_seed,
                scenario_id=scenario_id,
                stream_id="internal_cycle_missingness",
            )
            masked = np.sort(
                missing_rng.choice(internal, size=missing_count, replace=False)
            )
            observed = np.ones(len(retention), dtype=bool)
            observed[masked] = False
            retention[masked] = np.interp(
                masked, np.flatnonzero(observed), retention[observed]
            )
            total_masked += len(masked)
        change = np.abs(retention - original_retention)
        total_changed += int((change > 0).sum())
        absolute_changes.extend(change.tolist())
        frame.loc[positions, "discharge_capacity_ah"] = reference * retention
        cell = frame.loc[positions].copy()
        try:
            bundle = extract_relative_retention_landmark_features(
                cell, prefix_p=prefix_p
            )
        except ValueError:
            invalid.append((*map(str, identity), prefix_p))
        else:
            valid_features.append(bundle.feature_frame)
    if scenario_id == "baseline_unperturbed" and invalid:
        raise AuthorizedRobustnessError("unperturbed baseline contains invalid cells")
    feature_frame = (
        pd.concat(valid_features, ignore_index=True).loc[
            :, [*LANDMARK_ID_COLUMNS, *SHARED_FEATURE_COLUMNS]
        ]
        if valid_features
        else pd.DataFrame(columns=[*LANDMARK_ID_COLUMNS, *SHARED_FEATURE_COLUMNS])
    )
    output_hash = canonical_frame_sha256(
        frame,
        columns=tuple(frame.columns),
        sort_by=[*LANDMARK_ID_COLUMNS[:-1], "cycle_index"],
    )
    payload: dict[str, object] = {
        "schema_version": AUTHORIZED_ROBUSTNESS_SCHEMA_VERSION,
        "feature_proxy_rule_id": RELATIVE_RETENTION_RULE_ID,
        "scenario_id": scenario_id,
        "scenario_parameters": dict(scenario),
        "robustness_seed": robustness_seed,
        "prefix_p": prefix_p,
        "physical_cell_count": frame["physical_cell_id"].nunique(),
        "valid_physical_cell_count": len(feature_frame),
        "invalid_physical_cell_count": len(invalid),
        "prefix_row_count": len(frame),
        "masked_internal_cycle_count_before_interpolation": total_masked,
        "changed_relative_retention_row_count": total_changed,
        "maximum_absolute_relative_retention_change": float(
            max(absolute_changes, default=0.0)
        ),
        "mean_absolute_relative_retention_change": float(
            np.mean(absolute_changes) if absolute_changes else 0.0
        ),
        "input_prefix_content_sha256": input_hash,
        "output_prefix_content_sha256": output_hash,
        "valid_feature_content_sha256": canonical_json_sha256(
            feature_frame.to_dict(orient="records")
        ),
        "assertions": {
            "target_labels_received": False,
            "source_training_rows_received": False,
            "cycle_1_or_cycle_p_masked": False,
            "post_landmark_rows_received": False,
            "invalid_noise_resampled": False,
            "physical_cell_cohort_replaced": False,
        },
    }
    receipt = {**payload, "receipt_content_sha256": canonical_json_sha256(payload)}
    return AuthorizedPerturbationBundle(
        perturbed_prefix_rows=frame,
        valid_feature_rows=feature_frame,
        invalid_identities=tuple(invalid),
        receipt=receipt,
    )


class FixedSourcePredictor:
    """One source fit replayed once, then reused for every target perturbation."""

    def __init__(
        self,
        source_features: pd.DataFrame,
        source_labels: pd.DataFrame,
        *,
        model_id: str,
        hyperparameters: Mapping[str, object],
        random_seed: int,
    ) -> None:
        self.model_id = model_id
        self.random_seed = random_seed
        self.hyperparameters = dict(hyperparameters)
        source = _validate_feature_frame(source_features, role="robustness source")
        joined = _join_source_labels(source, source_labels)
        observed = joined["event_observed"].to_numpy(dtype=bool)
        train_matrix = joined.loc[
            :, list(SHARED_FEATURE_COLUMNS)
        ].to_numpy(dtype=float)
        observed_log_l80 = np.log(
            joined.loc[observed, "l80_cycle"].to_numpy(dtype=float)
        )
        self._model: object | None = None
        self._constant_prediction: float | None = None
        self._constant_uncertainty: float | None = None
        self._residual_scale: float | None = None
        if model_id == "source_observed_median":
            median = float(np.median(observed_log_l80))
            self._constant_prediction = median
            self._constant_uncertainty = float(
                np.median(np.abs(observed_log_l80 - median))
            )
        elif model_id == "lognormal_aft_early_features":
            duration = np.where(
                observed,
                joined["l80_cycle"].to_numpy(dtype=float),
                joined["followup_cycle"].to_numpy(dtype=float),
            )
            self._model = LogNormalAFT(
                l2_penalty=float(hyperparameters["l2_penalty"])
            ).fit(
                train_matrix,
                duration,
                is_censored=~observed,
            )
        else:
            model = _make_model(
                model_id, hyperparameters, random_seed=random_seed
            )
            model.fit(  # type: ignore[attr-defined]
                train_matrix[observed], observed_log_l80
            )
            self._model = model
            if model_id != "gaussian_process_early_features":
                train_prediction = np.asarray(
                    model.predict(train_matrix[observed]),  # type: ignore[attr-defined]
                    dtype=float,
                )
                self._residual_scale = float(
                    np.sqrt(np.mean(np.square(observed_log_l80 - train_prediction)))
                )

    def predict(self, target_features: pd.DataFrame) -> pd.DataFrame:
        target = _validate_feature_frame(
            target_features, role="robustness perturbed target"
        )
        matrix = target.loc[:, list(SHARED_FEATURE_COLUMNS)].to_numpy(dtype=float)
        if self.model_id == "source_observed_median":
            predicted_log = np.full(len(target), self._constant_prediction)
            uncertainty = np.full(len(target), self._constant_uncertainty)
        elif self.model_id == "lognormal_aft_early_features":
            model = self._model
            predicted_log = model.predict_log_location(matrix)  # type: ignore[attr-defined]
            uncertainty = np.full(len(target), model.sigma_)  # type: ignore[attr-defined]
        elif self.model_id == "gaussian_process_early_features":
            model = self._model
            scaler = model.steps[0][1]  # type: ignore[attr-defined]
            regressor = model.steps[1][1]  # type: ignore[attr-defined]
            predicted_log, uncertainty = regressor.predict(
                scaler.transform(matrix), return_std=True
            )
        else:
            model = self._model
            predicted_log = np.asarray(
                model.predict(matrix), dtype=float  # type: ignore[attr-defined]
            )
            if self.model_id == "random_forest_early_features":
                tree_prediction = np.column_stack(
                    [
                        tree.predict(matrix)
                        for tree in model.estimators_  # type: ignore[attr-defined]
                    ]
                )
                uncertainty = np.std(tree_prediction, axis=1, ddof=0)
            else:
                uncertainty = np.full(len(target), self._residual_scale)
        predicted_log = np.asarray(predicted_log, dtype=float)
        uncertainty = np.asarray(uncertainty, dtype=float)
        if not np.isfinite(predicted_log).all() or not np.isfinite(
            uncertainty
        ).all():
            raise AuthorizedRobustnessError(
                "fixed-pipeline robustness prediction is non-finite"
            )
        result = target.loc[:, list(LANDMARK_ID_COLUMNS)].copy()
        result["predicted_l80_cycle"] = np.exp(predicted_log)
        result["uncertainty_log_scale"] = uncertainty
        return result.loc[:, list(PREDICTION_COLUMNS)]


def _parse_boolean(values: pd.Series, *, name: str) -> pd.Series:
    parsed = values.map({True: True, False: False, "true": True, "false": False})
    if parsed.isna().any():
        raise AuthorizedRobustnessError(f"{name} must be canonical boolean")
    return parsed.astype(bool)


def _validate_authorized_prediction_rows(
    frame: pd.DataFrame,
    *,
    prediction_receipt_by_prefix: Mapping[int, Mapping[str, object]],
) -> tuple[pd.DataFrame, dict[int, dict[str, object]]]:
    if tuple(frame.columns) != ROBUSTNESS_PREDICTION_COLUMNS:
        raise AuthorizedRobustnessError("robustness prediction columns changed")
    result = frame.copy()
    for column in ("source_family_id", "campaign_id", "physical_cell_id"):
        if result[column].isna().any() or (
            result[column].astype(str).str.strip() == ""
        ).any():
            raise AuthorizedRobustnessError(f"{column} cannot be empty")
        result[column] = result[column].astype(str)
        if result[column].str.startswith("SYNTHETIC_").any():
            raise AuthorizedRobustnessError(
                "authorized robustness cannot contain synthetic identities"
            )
    for column in ("prefix_p", "model_seed", "robustness_seed"):
        result[column] = pd.to_numeric(result[column], errors="coerce")
    if set(result["prefix_p"].dropna().astype(int)) != {50, 100}:
        raise AuthorizedRobustnessError("robustness prefixes changed")
    if set(result["model_seed"].dropna().astype(int)) != set(FROZEN_MODEL_SEEDS):
        raise AuthorizedRobustnessError("robustness model seeds changed")
    if set(result["robustness_seed"].dropna().astype(int)) != set(
        FROZEN_ROBUSTNESS_SEEDS
    ):
        raise AuthorizedRobustnessError("robustness seeds changed")
    result[["prefix_p", "model_seed", "robustness_seed"]] = result[
        ["prefix_p", "model_seed", "robustness_seed"]
    ].astype(int)
    result["scenario_id"] = result["scenario_id"].astype(str)
    if set(result["scenario_id"]) != set(ROBUSTNESS_SCENARIOS):
        raise AuthorizedRobustnessError("robustness scenarios changed")
    result["perturbed_prefix_valid"] = _parse_boolean(
        result["perturbed_prefix_valid"], name="perturbed_prefix_valid"
    )
    key = [
        "source_family_id",
        "campaign_id",
        "physical_cell_id",
        "prefix_p",
        "model_seed",
        "robustness_seed",
        "scenario_id",
    ]
    if result.duplicated(key).any():
        raise AuthorizedRobustnessError("robustness identities are duplicated")
    numeric = [
        "predicted_l80_cycle",
        "lower_l80_cycle",
        "upper_l80_cycle",
        "joint_risk_score",
    ]
    for column in numeric:
        result[column] = pd.to_numeric(result[column], errors="coerce")
    valid = result["perturbed_prefix_valid"]
    invalid = ~valid
    if not np.isfinite(result.loc[valid, numeric].to_numpy(dtype=float)).all():
        raise AuthorizedRobustnessError("valid robustness predictions are non-finite")
    if result.loc[invalid, numeric].notna().any().any():
        raise AuthorizedRobustnessError("invalid prefixes carry predictions")
    if (
        (result.loc[valid, "lower_l80_cycle"] <= 0).any()
        or (
            result.loc[valid, "lower_l80_cycle"]
            > result.loc[valid, "predicted_l80_cycle"]
        ).any()
        or (
            result.loc[valid, "predicted_l80_cycle"]
            > result.loc[valid, "upper_l80_cycle"]
        ).any()
        or not result.loc[valid, "joint_risk_score"].between(0, 1).all()
    ):
        raise AuthorizedRobustnessError("robustness prediction contract changed")
    if not result.loc[valid, "decision"].isin({"accept", "abstain"}).all() or not (
        result.loc[invalid, "decision"] == "not_estimable_invalid_prefix"
    ).all():
        raise AuthorizedRobustnessError("robustness decisions changed")
    baseline = result[result["scenario_id"] == "baseline_unperturbed"]
    if not baseline["perturbed_prefix_valid"].all():
        raise AuthorizedRobustnessError("unperturbed baseline must be valid")
    cell_unit = [
        "source_family_id",
        "campaign_id",
        "physical_cell_id",
        "prefix_p",
    ]
    expected_repetitions = (
        len(FROZEN_MODEL_SEEDS)
        * len(FROZEN_ROBUSTNESS_SEEDS)
        * len(ROBUSTNESS_SCENARIOS)
    )
    if (result.groupby(cell_unit).size() != expected_repetitions).any():
        raise AuthorizedRobustnessError("robustness physical cohort changed")
    unit_columns = [
        "source_family_id",
        "campaign_id",
        "prefix_p",
        "model_seed",
        "robustness_seed",
        "scenario_id",
    ]
    campaign_sizes = result.groupby(
        ["source_family_id", "campaign_id", "prefix_p"]
    )["physical_cell_id"].nunique()
    for keys, count in result.groupby(unit_columns)["physical_cell_id"].nunique().items():
        if count != int(campaign_sizes.loc[keys[:3]]):
            raise AuthorizedRobustnessError("a robustness unit dropped cells")
    try:
        receipts = _validate_receipts(result, prediction_receipt_by_prefix)
    except ValueError as exc:
        raise AuthorizedRobustnessError(str(exc)) from exc
    return result.sort_values(key, kind="mergesort").reset_index(drop=True), receipts


def evaluate_authorized_robustness_sensitivity(
    robustness_prediction_rows: pd.DataFrame,
    outcome_rows: pd.DataFrame,
    *,
    prediction_receipt_by_prefix: Mapping[int, Mapping[str, object]],
    execution_scope: str,
    authorization_receipt: Mapping[str, str] | None,
) -> dict[str, object]:
    authorization_id = preflight_authorized_robustness(
        execution_scope, authorization_receipt
    )
    predictions, receipts = _validate_authorized_prediction_rows(
        robustness_prediction_rows,
        prediction_receipt_by_prefix=prediction_receipt_by_prefix,
    )
    try:
        outcomes = _validate_outcome_rows(
            outcome_rows, execution_scope="authorized_development_analysis"
        )
    except H1AnalysisError as exc:
        raise AuthorizedRobustnessError(str(exc).replace("H1", "robustness")) from exc
    identity = ["source_family_id", "campaign_id", "physical_cell_id", "prefix_p"]
    prediction_identities = set(
        predictions.loc[:, identity]
        .drop_duplicates()
        .itertuples(index=False, name=None)
    )
    outcome_identities = set(outcomes.loc[:, identity].itertuples(index=False, name=None))
    if prediction_identities != outcome_identities:
        raise AuthorizedRobustnessError(
            "robustness prediction and outcome identities differ"
        )
    joined = predictions.merge(
        outcomes, on=identity, how="inner", validate="many_to_one", sort=False
    )
    campaign_reports = _attach_baseline_deltas(
        [
            _unit_metrics(unit)
            for _, unit in joined.groupby(
                [
                    "source_family_id",
                    "campaign_id",
                    "prefix_p",
                    "model_seed",
                    "robustness_seed",
                    "scenario_id",
                ],
                sort=True,
            )
        ]
    )
    macro_reports = _campaign_macro_reports(campaign_reports)
    seed_summaries = _seed_summaries(macro_reports)
    payload: dict[str, object] = {
        "schema_version": AUTHORIZED_ROBUSTNESS_SCHEMA_VERSION,
        "execution_scope": execution_scope,
        "authorization_id": authorization_id,
        "analysis_role": "real_descriptive_target_prefix_sensitivity_only",
        "primary_landmarks": [50, 100],
        "scenario_ids": list(ROBUSTNESS_SCENARIOS),
        "model_seeds": list(FROZEN_MODEL_SEEDS),
        "robustness_seeds": list(FROZEN_ROBUSTNESS_SEEDS),
        "campaign_unit_reports": campaign_reports,
        "campaign_macro_seed_unit_reports": macro_reports,
        "frozen_seed_summaries": seed_summaries,
        "prediction_receipts": {str(key): value for key, value in receipts.items()},
        "binary_robustness_success_claim_defined": False,
        "can_rescue_failed_h1_or_h2": False,
        "assertions": {
            "target_labels_used_to_build_predictions": False,
            "prediction_hashes_checked_before_outcome_validation": True,
            "source_training_perturbed": False,
            "model_refit_or_reselection_per_scenario_performed": False,
            "score_weight_or_threshold_reselected": False,
            "physical_cell_cohort_replaced": False,
            "right_censored_rows_point_scored": False,
            "real_robustness_executed": True,
        },
    }
    return {**payload, "report_content_sha256": canonical_json_sha256(payload)}
