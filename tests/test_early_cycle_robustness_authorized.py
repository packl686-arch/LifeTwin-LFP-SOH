from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from lifetwin.experiments.early_cycle_h1 import FROZEN_MODEL_SEEDS
from lifetwin.experiments.early_cycle_robustness import (
    FROZEN_ROBUSTNESS_SEEDS,
    ROBUSTNESS_SCENARIOS,
)
from lifetwin.experiments.early_cycle_robustness_authorized import (
    AuthorizedRobustnessError,
    FixedSourcePredictor,
    _validate_authorized_prediction_rows,
    perturb_relative_retention_prefix,
    preflight_authorized_robustness,
)
from lifetwin.experiments.early_cycle_robustness_reporting import (
    ROBUSTNESS_PREDICTION_COLUMNS,
    robustness_prediction_table_content_sha256,
)
from lifetwin.features.early_cycle_landmark import (
    LANDMARK_ID_COLUMNS,
    SHARED_FEATURE_COLUMNS,
)


def _prefix() -> pd.DataFrame:
    rows = []
    for cell_index in range(3):
        for cycle in range(1, 51):
            rows.append(
                {
                    "source_family_id": "REAL_FAMILY",
                    "campaign_id": "REAL_CAMPAIGN",
                    "snapshot_id": "REAL_SNAPSHOT",
                    "physical_cell_id": f"REAL_CELL_{cell_index}",
                    "prefix_p": 50,
                    "cycle_index": cycle,
                    "discharge_capacity_ah": 0.04 * (1 - cycle * 0.001),
                }
            )
    return pd.DataFrame(rows)


def _features(family: str, count: int = 30) -> pd.DataFrame:
    rows = []
    for index in range(count):
        row = {
            "source_family_id": family,
            "campaign_id": f"{family}_CAMPAIGN",
            "snapshot_id": f"{family}_SNAPSHOT",
            "physical_cell_id": f"{family}_CELL_{index:03d}",
            "prefix_p": 50,
        }
        for feature_index, column in enumerate(SHARED_FEATURE_COLUMNS):
            row[column] = 0.5 + 0.01 * feature_index + 0.001 * index
        rows.append(row)
    return pd.DataFrame(rows, columns=[*LANDMARK_ID_COLUMNS, *SHARED_FEATURE_COLUMNS])


def _labels(features: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for index, identity in enumerate(
        features.loc[:, list(LANDMARK_ID_COLUMNS)].to_dict(orient="records")
    ):
        rows.append(
            {
                **identity,
                "event_observed": True,
                "is_right_censored": False,
                "l80_cycle": 300 + index,
                "followup_cycle": 300 + index,
            }
        )
    return pd.DataFrame(rows)


def test_relative_retention_perturbation_is_deterministic() -> None:
    first = perturb_relative_retention_prefix(
        _prefix(),
        prefix_p=50,
        scenario_id="combined_noise_0p005_missing_0p10",
        robustness_seed=FROZEN_ROBUSTNESS_SEEDS[0],
    )
    second = perturb_relative_retention_prefix(
        _prefix().sample(frac=1, random_state=7),
        prefix_p=50,
        scenario_id="combined_noise_0p005_missing_0p10",
        robustness_seed=FROZEN_ROBUSTNESS_SEEDS[0],
    )

    assert first.receipt["receipt_content_sha256"] == second.receipt[
        "receipt_content_sha256"
    ]
    assert first.receipt["masked_internal_cycle_count_before_interpolation"] == 12
    assert not first.invalid_identities


def test_unperturbed_bundle_keeps_all_cells() -> None:
    bundle = perturb_relative_retention_prefix(
        _prefix(),
        prefix_p=50,
        scenario_id="baseline_unperturbed",
        robustness_seed=FROZEN_ROBUSTNESS_SEEDS[0],
    )

    assert len(bundle.valid_feature_rows) == 3
    assert bundle.receipt["changed_relative_retention_row_count"] == 0


def test_fixed_source_median_replays_without_target_labels() -> None:
    source = _features("REAL_SOURCE")
    target = _features("REAL_TARGET", count=5)
    predictor = FixedSourcePredictor(
        source,
        _labels(source),
        model_id="source_observed_median",
        hyperparameters={},
        random_seed=2026082311,
    )

    prediction = predictor.predict(target)

    assert len(prediction) == 5
    assert np.isfinite(prediction["predicted_l80_cycle"]).all()
    assert set(prediction["source_family_id"]) == {"REAL_TARGET"}


def test_real_robustness_fails_before_rows_without_execution_lock_receipt() -> None:
    with pytest.raises(AuthorizedRobustnessError, match="before target rows"):
        preflight_authorized_robustness(
            "authorized_development_robustness", None
        )


def test_authorized_prediction_cohort_size_is_indexed_by_prefix() -> None:
    rows = []
    for prefix_p in (50, 100):
        for model_seed in FROZEN_MODEL_SEEDS:
            for robustness_seed in FROZEN_ROBUSTNESS_SEEDS:
                for scenario_id in ROBUSTNESS_SCENARIOS:
                    rows.append(
                        {
                            "source_family_id": "REAL_FAMILY",
                            "campaign_id": "REAL_CAMPAIGN",
                            "physical_cell_id": "REAL_CELL",
                            "prefix_p": prefix_p,
                            "model_seed": model_seed,
                            "robustness_seed": robustness_seed,
                            "scenario_id": scenario_id,
                            "perturbed_prefix_valid": True,
                            "predicted_l80_cycle": 300.0,
                            "lower_l80_cycle": 250.0,
                            "upper_l80_cycle": 350.0,
                            "joint_risk_score": 0.5,
                            "decision": "accept",
                        }
                    )
    predictions = pd.DataFrame(rows, columns=ROBUSTNESS_PREDICTION_COLUMNS)
    receipts = {
        prefix_p: {
            "pipeline_configuration_sha256": "0" * 64,
            "robustness_prediction_table_content_sha256": (
                robustness_prediction_table_content_sha256(
                    predictions, prefix_p=prefix_p
                )
            ),
            "target_label_count_received": 0,
            "prediction_frozen_before_outcome_join": True,
            "source_training_perturbed": False,
            "model_refit_or_reselection_performed": False,
            "score_weight_or_threshold_reselected": False,
            "physical_cell_cohort_replaced": False,
        }
        for prefix_p in (50, 100)
    }

    validated, _ = _validate_authorized_prediction_rows(
        predictions, prediction_receipt_by_prefix=receipts
    )

    assert len(validated) == 400
