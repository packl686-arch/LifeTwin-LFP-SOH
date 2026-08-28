from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from lifetwin.data.development_release import LABEL_COLUMNS
from lifetwin.experiments.early_cycle_source_cv import (
    SourceCrossValidationError,
    select_source_only_hyperparameters,
)
from lifetwin.features.early_cycle_landmark import (
    LANDMARK_ID_COLUMNS,
    SHARED_FEATURE_COLUMNS,
)


def _features(*, cells: int = 30) -> pd.DataFrame:
    rows = []
    for index in range(cells):
        row: dict[str, object] = {
            "source_family_id": "SYNTHETIC_SOURCE_FAMILY",
            "campaign_id": "SYNTHETIC_SOURCE_CAMPAIGN",
            "snapshot_id": "SYNTHETIC_SOURCE_SNAPSHOT",
            "physical_cell_id": f"SYNTHETIC_CELL_{index:03d}",
            "prefix_p": 50,
        }
        for feature_index, name in enumerate(SHARED_FEATURE_COLUMNS):
            row[name] = index / cells + feature_index * 0.0001
        rows.append(row)
    return pd.DataFrame(rows, columns=[*LANDMARK_ID_COLUMNS, *SHARED_FEATURE_COLUMNS])


def _labels(features: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for index, identity in enumerate(
        features.loc[:, list(LANDMARK_ID_COLUMNS)].to_dict(orient="records")
    ):
        observed = index < len(features) - 5
        followup = 120 + index if observed else 220 + index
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
    return pd.DataFrame(rows, columns=LABEL_COLUMNS)


def test_source_only_cv_selects_deterministically_and_predicts_every_source_cell() -> None:
    features = _features()
    kwargs = {
        "model_id": "ridge_early_features",
        "candidate_hyperparameters": [{"alpha": 0.1}, {"alpha": 1.0}],
        "model_seed": 2026082311,
        "split_seeds": [2026082321, 2026082322],
        "execution_scope": "synthetic_test",
        "maximum_folds": 5,
    }
    first = select_source_only_hyperparameters(
        features, _labels(features), **kwargs
    )
    second = select_source_only_hyperparameters(
        features, _labels(features), **kwargs
    )

    assert first.selected_hyperparameters == second.selected_hyperparameters
    assert first.candidate_scores == second.candidate_scores
    pd.testing.assert_frame_equal(
        first.cross_fitted_predictions, second.cross_fitted_predictions
    )
    assert len(first.cross_fitted_predictions) == 30
    assert np.isfinite(first.cross_fitted_predictions.iloc[:, -2:]).all().all()
    assert first.receipt["target_data_received"] is False
    assert first.receipt["target_labels_received"] is False


def test_source_condition_groups_never_cross_inner_fold() -> None:
    features = _features()
    groups = [f"GROUP_{index // 10}" for index in range(len(features))]
    result = select_source_only_hyperparameters(
        features,
        _labels(features),
        model_id="source_observed_median",
        candidate_hyperparameters=[{}],
        model_seed=1,
        split_seeds=[2],
        execution_scope="synthetic_test",
        condition_groups=groups,
        maximum_folds=5,
    )

    assert result.receipt["split_methods"] == ["group_kfold_source_condition"]


def test_duplicate_grid_candidate_fails_closed() -> None:
    features = _features()

    with pytest.raises(SourceCrossValidationError, match="duplicated"):
        select_source_only_hyperparameters(
            features,
            _labels(features),
            model_id="ridge_early_features",
            candidate_hyperparameters=[{"alpha": 1.0}, {"alpha": 1.0}],
            model_seed=1,
            split_seeds=[2],
            execution_scope="synthetic_test",
        )


def test_non_synthetic_identity_cannot_use_synthetic_cv_scope() -> None:
    features = _features()
    features.loc[0, "source_family_id"] = "REAL_SOURCE_FAMILY"

    with pytest.raises(SourceCrossValidationError, match="SYNTHETIC"):
        select_source_only_hyperparameters(
            features,
            _labels(features),
            model_id="source_observed_median",
            candidate_hyperparameters=[{}],
            model_seed=1,
            split_seeds=[2],
            execution_scope="synthetic_test",
        )
