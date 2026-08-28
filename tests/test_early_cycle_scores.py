from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from lifetwin.data.development_release import LABEL_COLUMNS
from lifetwin.experiments.early_cycle_scores import (
    EarlyCycleScoreError,
    build_selective_scores,
    simplex_weight_grid,
)
from lifetwin.features.early_cycle_landmark import (
    LANDMARK_ID_COLUMNS,
    SHARED_FEATURE_COLUMNS,
)


def _features(
    family: str, campaign: str, *, cells: int, offset: float = 0.0
) -> pd.DataFrame:
    rows: list[dict[str, object]] = []
    for index in range(cells):
        row: dict[str, object] = {
            "source_family_id": family,
            "campaign_id": campaign,
            "snapshot_id": f"SYNTHETIC_{campaign}_SNAPSHOT",
            "physical_cell_id": f"SYNTHETIC_{campaign}_CELL_{index:03d}",
            "prefix_p": 50,
        }
        for feature_index, name in enumerate(SHARED_FEATURE_COLUMNS):
            row[name] = offset + index / max(1, cells - 1) + feature_index * 0.001
        rows.append(row)
    return pd.DataFrame(rows, columns=[*LANDMARK_ID_COLUMNS, *SHARED_FEATURE_COLUMNS])


def _labels(features: pd.DataFrame) -> pd.DataFrame:
    rows: list[dict[str, object]] = []
    for index, identity in enumerate(
        features.loc[:, list(LANDMARK_ID_COLUMNS)].to_dict(orient="records")
    ):
        observed = index < len(features) - 3
        followup = 120 + index if observed else 200 + index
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


def test_frozen_simplex_grid_has_fifteen_unique_weight_triples() -> None:
    grid = simplex_weight_grid()

    assert len(grid) == 15
    assert len(set(grid)) == 15
    assert all(sum(weights) == 1 for weights in grid)
    assert (0.5, 0.25, 0.25) in grid


def test_scores_use_source_only_scaling_and_no_target_labels() -> None:
    source = _features(
        "SYNTHETIC_SOURCE_FAMILY", "SYNTHETIC_SOURCE", cells=30
    )
    target = _features(
        "SYNTHETIC_TARGET_FAMILY", "SYNTHETIC_TARGET", cells=5, offset=0.1
    )
    bundle = build_selective_scores(
        source,
        _labels(source),
        target,
        source_cross_fitted_uncertainty=np.linspace(0.05, 0.2, len(source)),
        target_uncertainty=np.linspace(0.08, 0.16, len(target)),
        neighbor_k=5,
        ambiguity_dispersion="median_absolute_deviation",
        joint_weights=(0.5, 0.25, 0.25),
        execution_scope="synthetic_test",
    )

    assert len(bundle.scores) == 5
    assert bundle.scores["joint_risk_score"].between(0, 1).all()
    assert bundle.receipt["source_feature_scaler_fit_rows"] == 30
    assert bundle.receipt["target_feature_scaler_fit_rows"] == 0
    assert bundle.receipt["target_label_count_received"] == 0
    assert len(bundle.receipt["score_content_sha256"]) == 64


def test_far_target_becomes_not_identifiable_and_uses_neutral_ambiguity() -> None:
    source = _features(
        "SYNTHETIC_SOURCE_FAMILY", "SYNTHETIC_SOURCE", cells=30
    )
    target = _features(
        "SYNTHETIC_TARGET_FAMILY", "SYNTHETIC_TARGET", cells=2, offset=100.0
    )
    bundle = build_selective_scores(
        source,
        _labels(source),
        target,
        source_cross_fitted_uncertainty=np.linspace(0.05, 0.2, len(source)),
        target_uncertainty=[0.1, 0.1],
        neighbor_k=5,
        ambiguity_dispersion="interquartile_range",
        joint_weights=(0.5, 0.25, 0.25),
        execution_scope="synthetic_test",
    )

    assert not bundle.scores["ambiguity_identifiable"].any()
    assert (bundle.scores["ambiguity_percentile"] == 0.5).all()
    assert bundle.receipt["target_ambiguity_not_identifiable_count"] == 2


def test_target_feature_shift_does_not_change_source_support_threshold() -> None:
    source = _features(
        "SYNTHETIC_SOURCE_FAMILY", "SYNTHETIC_SOURCE", cells=30
    )
    labels = _labels(source)
    common = {
        "source_cross_fitted_uncertainty": np.linspace(0.05, 0.2, len(source)),
        "target_uncertainty": [0.1, 0.1],
        "neighbor_k": 5,
        "ambiguity_dispersion": "median_absolute_deviation",
        "joint_weights": (0.5, 0.25, 0.25),
        "execution_scope": "synthetic_test",
    }
    near = build_selective_scores(
        source,
        labels,
        _features(
            "SYNTHETIC_TARGET_FAMILY", "SYNTHETIC_NEAR", cells=2, offset=0.1
        ),
        **common,
    )
    far = build_selective_scores(
        source,
        labels,
        _features(
            "SYNTHETIC_TARGET_FAMILY", "SYNTHETIC_FAR", cells=2, offset=100.0
        ),
        **common,
    )

    assert near.receipt["support_threshold"] == far.receipt["support_threshold"]


def test_non_grid_joint_weights_fail_closed() -> None:
    source = _features("SYNTHETIC_SOURCE", "SYNTHETIC_SOURCE", cells=30)
    target = _features("SYNTHETIC_TARGET", "SYNTHETIC_TARGET", cells=2)

    with pytest.raises(EarlyCycleScoreError, match="simplex grid"):
        build_selective_scores(
            source,
            _labels(source),
            target,
            source_cross_fitted_uncertainty=np.ones(len(source)),
            target_uncertainty=np.ones(len(target)),
            neighbor_k=5,
            ambiguity_dispersion="median_absolute_deviation",
            joint_weights=(0.34, 0.33, 0.33),
            execution_scope="synthetic_test",
        )


def test_censored_labels_are_not_used_as_neighbor_lifetimes() -> None:
    source = _features("SYNTHETIC_SOURCE", "SYNTHETIC_SOURCE", cells=8)
    labels = _labels(source)
    assert labels["event_observed"].sum() == 5
    target = _features("SYNTHETIC_TARGET", "SYNTHETIC_TARGET", cells=2)

    with pytest.raises(EarlyCycleScoreError, match="cannot support neighbor k"):
        build_selective_scores(
            source,
            labels,
            target,
            source_cross_fitted_uncertainty=np.ones(len(source)),
            target_uncertainty=np.ones(len(target)),
            neighbor_k=5,
            ambiguity_dispersion="median_absolute_deviation",
            joint_weights=(0.5, 0.25, 0.25),
            execution_scope="synthetic_test",
        )
