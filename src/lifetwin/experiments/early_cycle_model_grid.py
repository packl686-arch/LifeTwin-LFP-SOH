from __future__ import annotations

from dataclasses import dataclass
import math
from typing import Mapping

import numpy as np
import pandas as pd

from lifetwin.data.development_release import FORBIDDEN_PREFIX_COLUMN
from lifetwin.data.integrity import canonical_json_sha256
from lifetwin.features.early_cycle_landmark import (
    LANDMARK_ID_COLUMNS,
    SHARED_FEATURE_COLUMNS,
)
from lifetwin.models.probabilistic import LogNormalAFT


CLASSICAL_MODEL_IDS = frozenset(
    {
        "source_observed_median",
        "ridge_early_features",
        "elastic_net_early_features",
        "random_forest_early_features",
        "hist_gradient_boosting_early_features",
        "gaussian_process_early_features",
        "lognormal_aft_early_features",
    }
)
PREDICTION_COLUMNS = (
    *LANDMARK_ID_COLUMNS,
    "predicted_l80_cycle",
    "uncertainty_log_scale",
)


class EarlyCycleModelGridError(ValueError):
    """Raised when a source-only candidate fit would violate the frozen design."""


@dataclass(frozen=True)
class CandidatePrediction:
    model_id: str
    random_seed: int
    predictions: pd.DataFrame
    training_receipt: dict[str, object]


def _boolean_series(values: pd.Series, *, name: str) -> pd.Series:
    mapping = {
        True: True,
        False: False,
        "true": True,
        "false": False,
    }
    normalized = values.map(mapping)
    if normalized.isna().any():
        raise EarlyCycleModelGridError(f"{name} must contain canonical booleans")
    return normalized.astype(bool)


def _validate_feature_frame(frame: pd.DataFrame, *, role: str) -> pd.DataFrame:
    required = {*LANDMARK_ID_COLUMNS, *SHARED_FEATURE_COLUMNS}
    missing = sorted(required - set(frame))
    if missing:
        raise EarlyCycleModelGridError(f"{role} features are missing: {missing}")
    forbidden = sorted(name for name in frame if FORBIDDEN_PREFIX_COLUMN.search(name))
    if forbidden:
        raise EarlyCycleModelGridError(
            f"{role} features contain outcome or future fields: {forbidden}"
        )
    result = frame.loc[:, [*LANDMARK_ID_COLUMNS, *SHARED_FEATURE_COLUMNS]].copy()
    if result.duplicated(list(LANDMARK_ID_COLUMNS)).any():
        raise EarlyCycleModelGridError(f"{role} feature identities are duplicated")
    values = result.loc[:, list(SHARED_FEATURE_COLUMNS)].to_numpy(dtype=float)
    if not np.isfinite(values).all():
        raise EarlyCycleModelGridError(f"{role} feature values must be finite")
    return result.sort_values(list(LANDMARK_ID_COLUMNS), kind="mergesort").reset_index(
        drop=True
    )


def _join_source_labels(
    features: pd.DataFrame, labels: pd.DataFrame
) -> pd.DataFrame:
    required = {
        *LANDMARK_ID_COLUMNS,
        "event_observed",
        "is_right_censored",
        "l80_cycle",
        "followup_cycle",
    }
    missing = sorted(required - set(labels))
    if missing:
        raise EarlyCycleModelGridError(f"source labels are missing: {missing}")
    selected = labels.loc[:, list(required)].copy()
    if selected.duplicated(list(LANDMARK_ID_COLUMNS)).any():
        raise EarlyCycleModelGridError("source label identities are duplicated")
    selected["event_observed"] = _boolean_series(
        selected["event_observed"], name="event_observed"
    )
    selected["is_right_censored"] = _boolean_series(
        selected["is_right_censored"], name="is_right_censored"
    )
    if bool(
        (selected["event_observed"] == selected["is_right_censored"]).any()
    ):
        raise EarlyCycleModelGridError("event and censor flags must be exclusive")
    joined = features.merge(
        selected,
        on=list(LANDMARK_ID_COLUMNS),
        how="left",
        validate="one_to_one",
    )
    if joined[["event_observed", "is_right_censored"]].isna().any().any():
        raise EarlyCycleModelGridError("a source feature row has no label")
    if len(joined) != len(selected):
        raise EarlyCycleModelGridError("source feature and label identity sets differ")
    joined["followup_cycle"] = pd.to_numeric(
        joined["followup_cycle"], errors="coerce"
    )
    joined["l80_cycle"] = pd.to_numeric(joined["l80_cycle"], errors="coerce")
    prefix = joined["prefix_p"].to_numpy(dtype=int)
    event = joined["event_observed"].to_numpy(dtype=bool)
    followup = joined["followup_cycle"].to_numpy(dtype=float)
    l80 = joined["l80_cycle"].to_numpy(dtype=float)
    if not np.isfinite(followup).all() or (followup <= prefix).any():
        raise EarlyCycleModelGridError("source follow-up must be after the landmark")
    if not np.isfinite(l80[event]).all() or not np.isnan(l80[~event]).all():
        raise EarlyCycleModelGridError("source L80 event/censor values changed")
    if not np.allclose(l80[event], followup[event]):
        raise EarlyCycleModelGridError("observed L80 must equal event follow-up")
    return joined


def _validate_execution_scope(
    source: pd.DataFrame,
    target: pd.DataFrame,
    *,
    execution_scope: str,
    authorization_receipt: Mapping[str, str] | None,
) -> str:
    if execution_scope == "synthetic_test":
        identity_columns = (
            "source_family_id",
            "campaign_id",
            "snapshot_id",
            "physical_cell_id",
        )
        for frame in (source, target):
            for column in identity_columns:
                if not frame[column].astype(str).str.startswith("SYNTHETIC_").all():
                    raise EarlyCycleModelGridError(
                        "synthetic scope accepts only SYNTHETIC_ identities"
                    )
        return "SYNTHETIC_TEST_ONLY"
    if execution_scope != "authorized_development":
        raise EarlyCycleModelGridError("unsupported model execution scope")
    required_receipt = {
        "authorization_id",
        "authorization_file_sha256",
        "authorization_content_sha256",
        "protocol_freeze_record_sha256",
    }
    if authorization_receipt is None or set(authorization_receipt) != required_receipt:
        raise EarlyCycleModelGridError(
            "authorized development requires an exact authorization receipt"
        )
    authorization_id = str(authorization_receipt["authorization_id"])
    if not authorization_id or authorization_id.startswith("SYNTHETIC_"):
        raise EarlyCycleModelGridError("development authorization ID is invalid")
    return authorization_id


def _make_model(
    model_id: str, hyperparameters: Mapping[str, object], *, random_seed: int
) -> object:
    if model_id == "ridge_early_features":
        from sklearn.linear_model import Ridge
        from sklearn.pipeline import make_pipeline
        from sklearn.preprocessing import StandardScaler

        return make_pipeline(
            StandardScaler(), Ridge(alpha=float(hyperparameters["alpha"]))
        )
    if model_id == "elastic_net_early_features":
        from sklearn.linear_model import ElasticNet
        from sklearn.pipeline import make_pipeline
        from sklearn.preprocessing import StandardScaler

        return make_pipeline(
            StandardScaler(),
            ElasticNet(
                alpha=float(hyperparameters["alpha"]),
                l1_ratio=float(hyperparameters["l1_ratio"]),
                max_iter=int(hyperparameters.get("max_iter", 20000)),
                random_state=random_seed,
            ),
        )
    if model_id == "random_forest_early_features":
        from sklearn.ensemble import RandomForestRegressor

        return RandomForestRegressor(
            n_estimators=int(hyperparameters["n_estimators"]),
            max_depth=hyperparameters.get("max_depth"),
            min_samples_leaf=int(hyperparameters["min_samples_leaf"]),
            max_features=hyperparameters["max_features"],
            random_state=random_seed,
            n_jobs=1,
        )
    if model_id == "hist_gradient_boosting_early_features":
        from sklearn.ensemble import HistGradientBoostingRegressor

        return HistGradientBoostingRegressor(
            learning_rate=float(hyperparameters["learning_rate"]),
            max_leaf_nodes=int(hyperparameters["max_leaf_nodes"]),
            l2_regularization=float(hyperparameters["l2_regularization"]),
            max_iter=int(hyperparameters.get("max_iter", 500)),
            early_stopping=bool(hyperparameters.get("early_stopping", False)),
            random_state=random_seed,
        )
    if model_id == "gaussian_process_early_features":
        from sklearn.gaussian_process import GaussianProcessRegressor
        from sklearn.gaussian_process.kernels import ConstantKernel, Matern, RBF, WhiteKernel
        from sklearn.pipeline import make_pipeline
        from sklearn.preprocessing import StandardScaler

        kernel_name = str(hyperparameters["kernel"])
        if kernel_name == "constant_times_rbf_plus_white":
            base_kernel = RBF(length_scale=1.0)
        elif kernel_name == "constant_times_matern_nu_1p5_plus_white":
            base_kernel = Matern(length_scale=1.0, nu=1.5)
        else:
            raise EarlyCycleModelGridError("unsupported Gaussian-process kernel")
        kernel = ConstantKernel(1.0) * base_kernel + WhiteKernel(1e-3)
        return make_pipeline(
            StandardScaler(),
            GaussianProcessRegressor(
                kernel=kernel,
                alpha=float(hyperparameters["alpha"]),
                normalize_y=bool(hyperparameters.get("normalize_y", True)),
                n_restarts_optimizer=int(
                    hyperparameters.get("n_restarts_optimizer", 2)
                ),
                random_state=random_seed,
            ),
        )
    raise EarlyCycleModelGridError(f"unsupported point model: {model_id}")


def _fit_candidate_arrays(
    joined_source: pd.DataFrame,
    target_matrix: np.ndarray,
    *,
    model_id: str,
    hyperparameters: Mapping[str, object],
    random_seed: int,
) -> tuple[np.ndarray, np.ndarray]:
    train_matrix_all = joined_source.loc[
        :, list(SHARED_FEATURE_COLUMNS)
    ].to_numpy(dtype=float)
    observed = joined_source["event_observed"].to_numpy(dtype=bool)
    if int(observed.sum()) < 2:
        raise EarlyCycleModelGridError("at least two source events are required")
    observed_l80 = joined_source.loc[observed, "l80_cycle"].to_numpy(dtype=float)
    observed_log_l80 = np.log(observed_l80)

    if model_id == "source_observed_median":
        predicted_log = np.full(
            len(target_matrix), float(np.median(observed_log_l80))
        )
        uncertainty = np.full(
            len(target_matrix),
            float(
                np.median(
                    np.abs(observed_log_l80 - np.median(observed_log_l80))
                )
            ),
        )
    elif model_id == "lognormal_aft_early_features":
        duration = np.where(
            observed,
            joined_source["l80_cycle"].to_numpy(dtype=float),
            joined_source["followup_cycle"].to_numpy(dtype=float),
        )
        model = LogNormalAFT(
            l2_penalty=float(hyperparameters["l2_penalty"])
        ).fit(
            train_matrix_all,
            duration,
            is_censored=~observed,
        )
        predicted_log = model.predict_log_location(target_matrix)
        uncertainty = np.full(len(target_matrix), model.sigma_)
    else:
        model = _make_model(model_id, hyperparameters, random_seed=random_seed)
        train_matrix = train_matrix_all[observed]
        model.fit(train_matrix, observed_log_l80)  # type: ignore[attr-defined]
        if model_id == "gaussian_process_early_features":
            scaler = model.steps[0][1]  # type: ignore[attr-defined]
            regressor = model.steps[1][1]  # type: ignore[attr-defined]
            transformed = scaler.transform(target_matrix)
            predicted_log, uncertainty = regressor.predict(
                transformed, return_std=True
            )
        else:
            predicted_log = np.asarray(
                model.predict(target_matrix), dtype=float  # type: ignore[attr-defined]
            )
            train_prediction = np.asarray(
                model.predict(train_matrix), dtype=float  # type: ignore[attr-defined]
            )
            residual_scale = float(
                np.sqrt(np.mean(np.square(observed_log_l80 - train_prediction)))
            )
            if model_id == "random_forest_early_features":
                tree_prediction = np.column_stack(
                    [
                        tree.predict(target_matrix)
                        for tree in model.estimators_  # type: ignore[attr-defined]
                    ]
                )
                uncertainty = np.std(tree_prediction, axis=1, ddof=0)
            else:
                uncertainty = np.full(len(target_matrix), residual_scale)
    predicted_log = np.asarray(predicted_log, dtype=float)
    uncertainty = np.asarray(uncertainty, dtype=float)
    return predicted_log, uncertainty


def fit_source_only_candidate(
    source_features: pd.DataFrame,
    source_labels: pd.DataFrame,
    target_features: pd.DataFrame,
    *,
    model_id: str,
    hyperparameters: Mapping[str, object],
    random_seed: int,
    execution_scope: str,
    authorization_receipt: Mapping[str, str] | None = None,
) -> CandidatePrediction:
    """Fit one frozen candidate without accepting target labels in the API."""

    if model_id not in CLASSICAL_MODEL_IDS:
        raise EarlyCycleModelGridError("model is outside the executable classical grid")
    if isinstance(random_seed, bool) or not isinstance(random_seed, int):
        raise EarlyCycleModelGridError("random seed must be an integer")
    source = _validate_feature_frame(source_features, role="source")
    target = _validate_feature_frame(target_features, role="target")
    source_families = set(source["source_family_id"])
    target_families = set(target["source_family_id"])
    if source_families & target_families:
        raise EarlyCycleModelGridError("source and target families overlap")
    authorization_id = _validate_execution_scope(
        source,
        target,
        execution_scope=execution_scope,
        authorization_receipt=authorization_receipt,
    )
    joined = _join_source_labels(source, source_labels)
    target_matrix = target.loc[:, list(SHARED_FEATURE_COLUMNS)].to_numpy(dtype=float)
    observed = joined["event_observed"].to_numpy(dtype=bool)
    predicted_log, uncertainty = _fit_candidate_arrays(
        joined,
        target_matrix,
        model_id=model_id,
        hyperparameters=hyperparameters,
        random_seed=random_seed,
    )

    if not np.isfinite(predicted_log).all() or not np.isfinite(uncertainty).all():
        raise EarlyCycleModelGridError("candidate predictions are non-finite")
    if (uncertainty < 0).any() or (predicted_log > math.log(np.finfo(float).max)).any():
        raise EarlyCycleModelGridError("candidate prediction scale is invalid")
    prediction = target.loc[:, list(LANDMARK_ID_COLUMNS)].copy()
    prediction["predicted_l80_cycle"] = np.exp(predicted_log)
    prediction["uncertainty_log_scale"] = uncertainty
    prediction = prediction.loc[:, list(PREDICTION_COLUMNS)]

    source_identities = [
        "\0".join(map(str, row))
        for row in source.loc[:, list(LANDMARK_ID_COLUMNS)].itertuples(
            index=False, name=None
        )
    ]
    target_identities = [
        "\0".join(map(str, row))
        for row in target.loc[:, list(LANDMARK_ID_COLUMNS)].itertuples(
            index=False, name=None
        )
    ]
    receipt: dict[str, object] = {
        "model_id": model_id,
        "hyperparameters": dict(hyperparameters),
        "random_seed": random_seed,
        "execution_scope": execution_scope,
        "authorization_id": authorization_id,
        "source_physical_cell_count": len(source),
        "source_observed_event_count": int(observed.sum()),
        "source_right_censored_count": int((~observed).sum()),
        "target_physical_cell_count": len(target),
        "source_identity_sha256": canonical_json_sha256(source_identities),
        "target_identity_sha256": canonical_json_sha256(target_identities),
        "target_labels_accepted_by_fit_api": False,
        "target_statistics_used_for_scaling": False,
        "model_training_performed": True,
    }
    return CandidatePrediction(
        model_id=model_id,
        random_seed=random_seed,
        predictions=prediction,
        training_receipt=receipt,
    )
