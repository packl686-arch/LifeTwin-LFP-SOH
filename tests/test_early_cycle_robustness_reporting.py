from __future__ import annotations

import math

import numpy as np
import pandas as pd
import pytest

from lifetwin.experiments.early_cycle_h1 import (
    FROZEN_MODEL_SEEDS,
    H1_OUTCOME_COLUMNS,
)
from lifetwin.experiments.early_cycle_robustness import (
    FROZEN_ROBUSTNESS_SEEDS,
    ROBUSTNESS_SCENARIOS,
)
from lifetwin.experiments.early_cycle_robustness_reporting import (
    ROBUSTNESS_PREDICTION_COLUMNS,
    EarlyCycleRobustnessReportError,
    evaluate_robustness_sensitivity,
    robustness_prediction_table_content_sha256,
)


def _tables() -> tuple[pd.DataFrame, pd.DataFrame]:
    predictions: list[dict[str, object]] = []
    outcomes: list[dict[str, object]] = []
    for prefix in (50, 100):
        for family_suffix in ("A", "B"):
            family_id = f"SYNTHETIC_FAMILY_{family_suffix}"
            campaign_id = f"SYNTHETIC_CAMPAIGN_{family_suffix}"
            family_offset = 0.0 if family_suffix == "A" else 30.0
            for cell_index in range(30):
                cell_id = f"SYNTHETIC_CELL_{family_suffix}_{cell_index:03d}"
                truth = 400.0 + family_offset + 3.0 * cell_index
                observed = cell_index < 27
                outcomes.append(
                    {
                        "source_family_id": family_id,
                        "campaign_id": campaign_id,
                        "physical_cell_id": cell_id,
                        "prefix_p": prefix,
                        "event_observed": observed,
                        "is_right_censored": not observed,
                        "l80_cycle": truth if observed else math.nan,
                        "followup_cycle": truth if observed else 300.0 + cell_index,
                    }
                )
                risk = ((cell_index * 7) % 30) / 29
                for model_seed_index, model_seed in enumerate(FROZEN_MODEL_SEEDS):
                    for robustness_seed_index, robustness_seed in enumerate(
                        FROZEN_ROBUSTNESS_SEEDS
                    ):
                        for scenario_index, scenario_id in enumerate(
                            ROBUSTNESS_SCENARIOS
                        ):
                            error = (
                                0.015
                                + 0.001 * scenario_index
                                + 0.00001 * model_seed_index
                                + 0.000001 * robustness_seed_index
                            )
                            prediction = truth * np.exp(error)
                            predictions.append(
                                {
                                    "source_family_id": family_id,
                                    "campaign_id": campaign_id,
                                    "physical_cell_id": cell_id,
                                    "prefix_p": prefix,
                                    "model_seed": model_seed,
                                    "robustness_seed": robustness_seed,
                                    "scenario_id": scenario_id,
                                    "perturbed_prefix_valid": True,
                                    "predicted_l80_cycle": prediction,
                                    "lower_l80_cycle": prediction * np.exp(-0.08),
                                    "upper_l80_cycle": prediction * np.exp(0.08),
                                    "joint_risk_score": risk,
                                    "decision": (
                                        "accept" if cell_index < 24 else "abstain"
                                    ),
                                }
                            )
    return (
        pd.DataFrame(predictions, columns=ROBUSTNESS_PREDICTION_COLUMNS),
        pd.DataFrame(outcomes, columns=H1_OUTCOME_COLUMNS),
    )


def _receipts(predictions: pd.DataFrame) -> dict[int, dict[str, object]]:
    return {
        prefix: {
            "pipeline_configuration_sha256": character * 64,
            "robustness_prediction_table_content_sha256": (
                robustness_prediction_table_content_sha256(
                    predictions, prefix_p=prefix
                )
            ),
            "target_label_count_received": 0,
            "prediction_frozen_before_outcome_join": True,
            "source_training_perturbed": False,
            "model_refit_or_reselection_performed": False,
            "score_weight_or_threshold_reselected": False,
            "physical_cell_cohort_replaced": False,
        }
        for prefix, character in ((50, "a"), (100, "b"))
    }


def _evaluate(predictions: pd.DataFrame, outcomes: pd.DataFrame):
    return evaluate_robustness_sensitivity(
        predictions,
        outcomes,
        prediction_receipt_by_prefix=_receipts(predictions),
        execution_scope="synthetic_test",
    )


def test_robustness_reporting_covers_frozen_grid_without_binary_claim() -> None:
    predictions, outcomes = _tables()

    report = _evaluate(predictions, outcomes)

    assert report["binary_robustness_success_claim_defined"] is False
    assert report["can_rescue_failed_h1_or_h2"] is False
    assert len(report["campaign_unit_reports"]) == 2 * 2 * 5 * 5 * 8
    assert len(report["campaign_macro_seed_unit_reports"]) == 2 * 5 * 5 * 8
    assert len(report["frozen_seed_summaries"]) == 2 * 8
    assert all(
        row["status"] == "evaluated_all_frozen_seed_units"
        for row in report["frozen_seed_summaries"]
    )
    noisy = next(
        row
        for row in report["frozen_seed_summaries"]
        if row["prefix_p"] == 50 and row["scenario_id"] == "noise_sigma_soh_0p01"
    )
    assert (
        noisy["frozen_seed_delta_from_baseline_summary"][
            "mean_absolute_log_l80_error"
        ]["mean"]
        > 0
    )
    assert report["assertions"]["right_censored_rows_point_scored"] is False


def test_robustness_report_is_row_order_invariant() -> None:
    predictions, outcomes = _tables()

    first = _evaluate(predictions, outcomes)
    second = _evaluate(
        predictions.sample(frac=1.0, random_state=20260823),
        outcomes.sample(frac=1.0, random_state=20260824),
    )

    assert first["report_content_sha256"] == second["report_content_sha256"]


def test_invalid_perturbed_prefix_makes_whole_campaign_unit_not_estimable() -> None:
    predictions, outcomes = _tables()
    mask = (
        (predictions["source_family_id"] == "SYNTHETIC_FAMILY_A")
        & (predictions["prefix_p"] == 50)
        & (predictions["model_seed"] == FROZEN_MODEL_SEEDS[0])
        & (predictions["robustness_seed"] == FROZEN_ROBUSTNESS_SEEDS[0])
        & (predictions["scenario_id"] == "noise_sigma_soh_0p01")
        & (predictions["physical_cell_id"] == "SYNTHETIC_CELL_A_000")
    )
    predictions.loc[mask, "perturbed_prefix_valid"] = False
    predictions.loc[
        mask,
        [
            "predicted_l80_cycle",
            "lower_l80_cycle",
            "upper_l80_cycle",
            "joint_risk_score",
        ],
    ] = math.nan
    predictions.loc[mask, "decision"] = "not_estimable_invalid_prefix"

    report = _evaluate(predictions, outcomes)

    campaign = next(
        row
        for row in report["campaign_unit_reports"]
        if row["source_family_id"] == "SYNTHETIC_FAMILY_A"
        and row["prefix_p"] == 50
        and row["model_seed"] == FROZEN_MODEL_SEEDS[0]
        and row["robustness_seed"] == FROZEN_ROBUSTNESS_SEEDS[0]
        and row["scenario_id"] == "noise_sigma_soh_0p01"
    )
    assert campaign["status"] == "not_estimable_invalid_perturbed_prefix"
    assert campaign["metrics"] is None
    summary = next(
        row
        for row in report["frozen_seed_summaries"]
        if row["prefix_p"] == 50 and row["scenario_id"] == "noise_sigma_soh_0p01"
    )
    assert summary["status"] == "not_estimable_incomplete_seed_grid"
    assert summary["invalid_perturbed_prefix_count"] == 1


def test_robustness_reporting_rejects_physical_cohort_drop() -> None:
    predictions, outcomes = _tables()
    attacked = predictions.iloc[1:].reset_index(drop=True)

    with pytest.raises(EarlyCycleRobustnessReportError, match="cohort or robustness"):
        _evaluate(attacked, outcomes)


def test_receipt_target_label_leakage_fails_before_outcome_validation() -> None:
    predictions, _ = _tables()
    receipts = _receipts(predictions)
    receipts[50]["target_label_count_received"] = 1

    with pytest.raises(EarlyCycleRobustnessReportError, match="received target labels"):
        evaluate_robustness_sensitivity(
            predictions,
            pd.DataFrame(),
            prediction_receipt_by_prefix=receipts,
            execution_scope="synthetic_test",
        )


def test_real_robustness_reporting_remains_locked_before_outcomes() -> None:
    with pytest.raises(EarlyCycleRobustnessReportError, match="future execution lock"):
        evaluate_robustness_sensitivity(
            pd.DataFrame(),
            pd.DataFrame(),
            prediction_receipt_by_prefix={},
            execution_scope="authorized_development_robustness",
        )
