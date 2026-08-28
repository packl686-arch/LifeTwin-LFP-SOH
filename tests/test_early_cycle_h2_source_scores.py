from __future__ import annotations

import math

import numpy as np
import pandas as pd
import pytest

from lifetwin.data.integrity import canonical_json_sha256
from lifetwin.experiments.early_cycle_h1 import FROZEN_MODEL_SEEDS
from lifetwin.experiments.early_cycle_h2 import H2_THRESHOLD_COLUMNS
from lifetwin.experiments.early_cycle_h2_source_scores import (
    H2_SOURCE_SCORE_COLUMNS,
    H2SourceScoreError,
    build_h2_source_scores,
    freeze_h2_source_threshold_table,
)
from lifetwin.experiments.early_cycle_model_grid import PREDICTION_COLUMNS
from lifetwin.features.early_cycle_landmark import (
    LANDMARK_ID_COLUMNS,
    SHARED_FEATURE_COLUMNS,
)


def _source_family(
    family_suffix: str,
    *,
    prefix_p: int,
    model_seed: int,
) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame, dict[str, object]]:
    family_id = f"SYNTHETIC_FAMILY_{family_suffix}"
    campaign_id = f"SYNTHETIC_CAMPAIGN_{family_suffix}"
    snapshot_id = f"SYNTHETIC_SNAPSHOT_{family_suffix}"
    feature_rows: list[dict[str, object]] = []
    label_rows: list[dict[str, object]] = []
    for index in range(30):
        identity: dict[str, object] = {
            "source_family_id": family_id,
            "campaign_id": campaign_id,
            "snapshot_id": snapshot_id,
            "physical_cell_id": f"SYNTHETIC_CELL_{family_suffix}_{index:03d}",
            "prefix_p": prefix_p,
        }
        feature = dict(identity)
        for feature_index, column in enumerate(SHARED_FEATURE_COLUMNS):
            feature[column] = (
                0.02 * index
                + 0.0003 * index**2
                + 0.001 * feature_index
                + 0.0001 * prefix_p
            )
        feature_rows.append(feature)
        observed = index < 27
        lifetime = 320.0 + 3.0 * index + (10.0 if family_suffix == "B" else 0.0)
        label_rows.append(
            {
                **identity,
                "event_observed": observed,
                "is_right_censored": not observed,
                "l80_cycle": lifetime if observed else math.nan,
                "followup_cycle": lifetime if observed else 280.0 + index,
            }
        )
    features = pd.DataFrame(
        feature_rows, columns=[*LANDMARK_ID_COLUMNS, *SHARED_FEATURE_COLUMNS]
    )
    labels = pd.DataFrame(label_rows)
    predictions = features.loc[:, list(LANDMARK_ID_COLUMNS)].copy()
    predictions["predicted_l80_cycle"] = np.linspace(330.0, 430.0, len(features))
    predictions["uncertainty_log_scale"] = (
        np.linspace(0.03, 0.18, len(features))
        + (model_seed - FROZEN_MODEL_SEEDS[0]) * 1e-6
    )
    predictions = predictions.loc[:, list(PREDICTION_COLUMNS)]
    receipt: dict[str, object] = {
        "execution_scope": "synthetic_test",
        "authorization_id": "SYNTHETIC_TEST_ONLY",
        "model_seed": model_seed,
        "source_physical_cell_count": len(features),
        "source_observed_event_count": 27,
        "target_data_received": False,
        "target_labels_received": False,
        "cross_fitted_prediction_content_sha256": canonical_json_sha256(
            predictions.to_dict(orient="records")
        ),
    }
    return features, labels, predictions, receipt


def _build_unit(
    *,
    held_out_suffix: str,
    source_suffix: str,
    prefix_p: int,
    model_seed: int,
):
    features, labels, predictions, receipt = _source_family(
        source_suffix, prefix_p=prefix_p, model_seed=model_seed
    )
    weights = (0.5, 0.25, 0.25) if prefix_p == 50 else (0.25, 0.5, 0.25)
    return build_h2_source_scores(
        features,
        labels,
        predictions,
        source_cv_receipt=receipt,
        held_out_source_family_id=f"SYNTHETIC_FAMILY_{held_out_suffix}",
        prefix_p=prefix_p,
        model_seed=model_seed,
        neighbor_k=5,
        ambiguity_dispersion="median_absolute_deviation",
        joint_weights=weights,
        execution_scope="synthetic_test",
    )


def _all_source_scores() -> pd.DataFrame:
    frames: list[pd.DataFrame] = []
    for held_out_suffix, source_suffix in (("A", "B"), ("B", "A")):
        for prefix_p in (50, 100):
            for model_seed in FROZEN_MODEL_SEEDS:
                frames.append(
                    _build_unit(
                        held_out_suffix=held_out_suffix,
                        source_suffix=source_suffix,
                        prefix_p=prefix_p,
                        model_seed=model_seed,
                    ).scores
                )
    return pd.concat(frames, ignore_index=True).loc[
        :, list(H2_SOURCE_SCORE_COLUMNS)
    ]


def _freeze(scores: pd.DataFrame):
    return freeze_h2_source_threshold_table(
        scores,
        expected_held_out_source_family_ids=[
            "SYNTHETIC_FAMILY_A",
            "SYNTHETIC_FAMILY_B",
        ],
        joint_weights_by_prefix={
            50: (0.5, 0.25, 0.25),
            100: (0.25, 0.5, 0.25),
        },
        execution_scope="synthetic_test",
    )


def test_source_scores_are_source_only_and_cross_fitted_receipt_bound() -> None:
    bundle = _build_unit(
        held_out_suffix="A",
        source_suffix="B",
        prefix_p=50,
        model_seed=FROZEN_MODEL_SEEDS[0],
    )

    assert tuple(bundle.scores.columns) == H2_SOURCE_SCORE_COLUMNS
    assert len(bundle.scores) == 30
    assert set(bundle.scores["held_out_source_family_id"]) == {
        "SYNTHETIC_FAMILY_A"
    }
    assert set(bundle.scores["source_family_id"]) == {"SYNTHETIC_FAMILY_B"}
    assert bundle.scores["joint_risk_score"].between(0, 1).all()
    assert bundle.receipt["held_out_feature_rows_received"] == 0
    assert bundle.receipt["held_out_label_rows_received"] == 0
    assert bundle.receipt["source_score_count"] == 30
    assert len(bundle.receipt["source_score_content_sha256"]) == 64


def test_observed_source_ambiguity_excludes_its_own_lifetime() -> None:
    features, labels, predictions, receipt = _source_family(
        "B", prefix_p=50, model_seed=FROZEN_MODEL_SEEDS[0]
    )
    common = {
        "source_cv_receipt": receipt,
        "held_out_source_family_id": "SYNTHETIC_FAMILY_A",
        "prefix_p": 50,
        "model_seed": FROZEN_MODEL_SEEDS[0],
        "neighbor_k": 5,
        "ambiguity_dispersion": "median_absolute_deviation",
        "joint_weights": (0.5, 0.25, 0.25),
        "execution_scope": "synthetic_test",
    }
    baseline = build_h2_source_scores(features, labels, predictions, **common)
    attacked_labels = labels.copy()
    attacked_labels.loc[0, "l80_cycle"] = 10000.0
    attacked_labels.loc[0, "followup_cycle"] = 10000.0
    attacked = build_h2_source_scores(
        features, attacked_labels, predictions, **common
    )
    cell_id = "SYNTHETIC_CELL_B_000"
    baseline_raw = baseline.scores.loc[
        baseline.scores["physical_cell_id"] == cell_id, "ambiguity_raw"
    ].iloc[0]
    attacked_raw = attacked.scores.loc[
        attacked.scores["physical_cell_id"] == cell_id, "ambiguity_raw"
    ].iloc[0]

    assert attacked_raw == baseline_raw


def test_source_score_rejects_held_out_family_in_source_rows() -> None:
    features, labels, predictions, receipt = _source_family(
        "A", prefix_p=50, model_seed=FROZEN_MODEL_SEEDS[0]
    )

    with pytest.raises(H2SourceScoreError, match="held-out family appears"):
        build_h2_source_scores(
            features,
            labels,
            predictions,
            source_cv_receipt=receipt,
            held_out_source_family_id="SYNTHETIC_FAMILY_A",
            prefix_p=50,
            model_seed=FROZEN_MODEL_SEEDS[0],
            neighbor_k=5,
            ambiguity_dispersion="median_absolute_deviation",
            joint_weights=(0.5, 0.25, 0.25),
            execution_scope="synthetic_test",
        )


def test_source_score_rejects_cv_receipt_that_saw_target_data() -> None:
    features, labels, predictions, receipt = _source_family(
        "B", prefix_p=50, model_seed=FROZEN_MODEL_SEEDS[0]
    )
    receipt["target_data_received"] = True

    with pytest.raises(H2SourceScoreError, match="does not bind"):
        build_h2_source_scores(
            features,
            labels,
            predictions,
            source_cv_receipt=receipt,
            held_out_source_family_id="SYNTHETIC_FAMILY_A",
            prefix_p=50,
            model_seed=FROZEN_MODEL_SEEDS[0],
            neighbor_k=5,
            ambiguity_dispersion="median_absolute_deviation",
            joint_weights=(0.5, 0.25, 0.25),
            execution_scope="synthetic_test",
        )


def test_threshold_table_has_every_fold_prefix_seed_method_and_is_deterministic() -> None:
    scores = _all_source_scores()

    first = _freeze(scores)
    second = _freeze(scores.sample(frac=1.0, random_state=20260823))

    assert tuple(first.thresholds.columns) == H2_THRESHOLD_COLUMNS
    assert len(first.thresholds) == 2 * 2 * len(FROZEN_MODEL_SEEDS) * 4
    assert (first.thresholds["source_score_count"] == 30).all()
    assert (first.thresholds["source_realized_coverage"] >= 0.8).all()
    assert (first.thresholds["target_row_count_received"] == 0).all()
    pd.testing.assert_frame_equal(first.thresholds, second.thresholds)
    assert (
        first.receipt["threshold_table_content_sha256"]
        == second.receipt["threshold_table_content_sha256"]
    )


def test_threshold_table_rejects_missing_fold_seed_unit() -> None:
    scores = _all_source_scores()
    attacked = scores[
        ~(
            (scores["held_out_source_family_id"] == "SYNTHETIC_FAMILY_A")
            & (scores["prefix_p"] == 50)
            & (scores["model_seed"] == FROZEN_MODEL_SEEDS[0])
        )
    ].reset_index(drop=True)

    with pytest.raises(H2SourceScoreError, match="units differ"):
        _freeze(attacked)


def test_threshold_table_rejects_held_out_row_masquerading_as_source() -> None:
    scores = _all_source_scores()
    scores.loc[0, "source_family_id"] = scores.loc[
        0, "held_out_source_family_id"
    ]

    with pytest.raises(H2SourceScoreError, match="held-out family appears"):
        _freeze(scores)


def test_threshold_table_rejects_joint_score_weight_drift() -> None:
    scores = _all_source_scores()
    scores.loc[0, "joint_risk_score"] += 0.001

    with pytest.raises(H2SourceScoreError, match="frozen prefix weights"):
        _freeze(scores)


def test_real_source_scoring_checks_authorization_before_labels() -> None:
    with pytest.raises(H2SourceScoreError, match="before labels are read"):
        build_h2_source_scores(
            pd.DataFrame(),
            pd.DataFrame(),
            pd.DataFrame(),
            source_cv_receipt={},
            held_out_source_family_id="FAMILY_A",
            prefix_p=50,
            model_seed=FROZEN_MODEL_SEEDS[0],
            neighbor_k=5,
            ambiguity_dispersion="median_absolute_deviation",
            joint_weights=(0.5, 0.25, 0.25),
            execution_scope="authorized_development",
        )
