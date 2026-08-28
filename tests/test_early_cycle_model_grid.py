from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from lifetwin.data.development_release import LABEL_COLUMNS
from lifetwin.experiments.early_cycle_model_grid import (
    CLASSICAL_MODEL_IDS,
    EarlyCycleModelGridError,
    fit_source_only_candidate,
)
from lifetwin.features.early_cycle_landmark import (
    LANDMARK_ID_COLUMNS,
    SHARED_FEATURE_COLUMNS,
)


def _features(family: str, campaign: str, *, cells: int = 30) -> pd.DataFrame:
    rows: list[dict[str, object]] = []
    for index in range(cells):
        row: dict[str, object] = {
            "source_family_id": family,
            "campaign_id": campaign,
            "snapshot_id": f"SYNTHETIC_{campaign}_SNAPSHOT",
            "physical_cell_id": f"SYNTHETIC_{campaign}_CELL_{index:03d}",
            "prefix_p": 50,
        }
        for feature_index, name in enumerate(SHARED_FEATURE_COLUMNS, start=1):
            row[name] = 0.9 + 0.001 * index + 0.0001 * feature_index
        rows.append(row)
    return pd.DataFrame.from_records(
        rows, columns=[*LANDMARK_ID_COLUMNS, *SHARED_FEATURE_COLUMNS]
    )


def _labels(features: pd.DataFrame) -> pd.DataFrame:
    rows: list[dict[str, object]] = []
    for index, identity in enumerate(
        features.loc[:, list(LANDMARK_ID_COLUMNS)].to_dict(orient="records")
    ):
        observed = index < 25
        followup = 150 + index if observed else 220 + index
        rows.append(
            {
                **identity,
                "event_observed": observed,
                "is_right_censored": not observed,
                "l80_cycle": followup if observed else None,
                "followup_cycle": followup,
                "time_to_event_or_censor": followup - 50,
                "l80_threshold": 0.8,
                "q_ref_rule_id": "SYNTHETIC_QREF",
                "l80_rule_id": "SYNTHETIC_L80",
            }
        )
    return pd.DataFrame.from_records(rows, columns=LABEL_COLUMNS)


PARAMETERS = {
    "source_observed_median": {},
    "ridge_early_features": {"alpha": 1.0},
    "elastic_net_early_features": {
        "alpha": 0.01,
        "l1_ratio": 0.5,
        "max_iter": 20000,
    },
    "random_forest_early_features": {
        "n_estimators": 20,
        "max_depth": 6,
        "min_samples_leaf": 1,
        "max_features": "sqrt",
    },
    "hist_gradient_boosting_early_features": {
        "learning_rate": 0.1,
        "max_leaf_nodes": 7,
        "l2_regularization": 1.0,
        "max_iter": 20,
        "early_stopping": False,
    },
    "gaussian_process_early_features": {
        "kernel": "constant_times_rbf_plus_white",
        "alpha": 0.0001,
        "normalize_y": True,
        "n_restarts_optimizer": 0,
    },
    "lognormal_aft_early_features": {"l2_penalty": 0.1},
}


@pytest.mark.parametrize("model_id", sorted(CLASSICAL_MODEL_IDS))
def test_all_classical_candidates_fit_synthetic_source_without_target_labels(
    model_id: str,
) -> None:
    source = _features("SYNTHETIC_SOURCE_FAMILY", "SYNTHETIC_SOURCE")
    target = _features(
        "SYNTHETIC_TARGET_FAMILY", "SYNTHETIC_TARGET", cells=5
    )

    result = fit_source_only_candidate(
        source,
        _labels(source),
        target,
        model_id=model_id,
        hyperparameters=PARAMETERS[model_id],
        random_seed=2026082311,
        execution_scope="synthetic_test",
    )

    assert len(result.predictions) == 5
    assert np.isfinite(result.predictions["predicted_l80_cycle"]).all()
    assert (result.predictions["predicted_l80_cycle"] > 0).all()
    assert (result.predictions["uncertainty_log_scale"] >= 0).all()
    assert result.training_receipt["target_labels_accepted_by_fit_api"] is False
    assert result.training_receipt["target_statistics_used_for_scaling"] is False
    assert result.training_receipt["source_observed_event_count"] == 25
    assert result.training_receipt["source_right_censored_count"] == 5


def test_real_identity_cannot_use_synthetic_execution_scope() -> None:
    source = _features("REAL_SOURCE", "SYNTHETIC_SOURCE")
    target = _features("SYNTHETIC_TARGET", "SYNTHETIC_TARGET", cells=5)

    with pytest.raises(EarlyCycleModelGridError, match="SYNTHETIC"):
        fit_source_only_candidate(
            source,
            _labels(source),
            target,
            model_id="source_observed_median",
            hyperparameters={},
            random_seed=1,
            execution_scope="synthetic_test",
        )


def test_authorized_scope_requires_exact_receipt() -> None:
    source = _features("REAL_SOURCE", "SYNTHETIC_SOURCE")
    target = _features("REAL_TARGET", "SYNTHETIC_TARGET", cells=5)

    with pytest.raises(EarlyCycleModelGridError, match="authorization receipt"):
        fit_source_only_candidate(
            source,
            _labels(source),
            target,
            model_id="source_observed_median",
            hyperparameters={},
            random_seed=1,
            execution_scope="authorized_development",
        )


def test_source_and_target_family_overlap_fails_closed() -> None:
    source = _features("SYNTHETIC_SHARED", "SYNTHETIC_SOURCE")
    target = _features("SYNTHETIC_SHARED", "SYNTHETIC_TARGET", cells=5)

    with pytest.raises(EarlyCycleModelGridError, match="overlap"):
        fit_source_only_candidate(
            source,
            _labels(source),
            target,
            model_id="source_observed_median",
            hyperparameters={},
            random_seed=1,
            execution_scope="synthetic_test",
        )


def test_outcome_field_in_target_features_fails_closed() -> None:
    source = _features("SYNTHETIC_SOURCE", "SYNTHETIC_SOURCE")
    target = _features("SYNTHETIC_TARGET", "SYNTHETIC_TARGET", cells=5)
    target["followup_cycle"] = 200

    with pytest.raises(EarlyCycleModelGridError, match="outcome or future"):
        fit_source_only_candidate(
            source,
            _labels(source),
            target,
            model_id="source_observed_median",
            hyperparameters={},
            random_seed=1,
            execution_scope="synthetic_test",
        )
