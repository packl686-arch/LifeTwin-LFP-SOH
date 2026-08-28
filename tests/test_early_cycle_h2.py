from __future__ import annotations

import math

import numpy as np
import pandas as pd
import pytest

from lifetwin.experiments.early_cycle_h1 import FROZEN_MODEL_SEEDS
from lifetwin.experiments.early_cycle_h2 import (
    H2_METHOD_SCORE_COLUMNS,
    H2_OUTCOME_COLUMNS,
    H2_SCORE_COLUMNS,
    H2_SINGLE_METHOD_IDS,
    H2_THRESHOLD_COLUMNS,
    H2AnalysisError,
    evaluate_h2_development,
    h2_score_table_content_sha256,
    h2_threshold_table_content_sha256,
)


def _tables() -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    score_rows: list[dict[str, object]] = []
    threshold_rows: list[dict[str, object]] = []
    outcome_rows: list[dict[str, object]] = []
    for prefix in (50, 100):
        for family_suffix in ("A", "B"):
            family = f"SYNTHETIC_FAMILY_{family_suffix}"
            campaign = f"SYNTHETIC_CAMPAIGN_{family_suffix}"
            family_offset = 0.0 if family_suffix == "A" else 30.0
            for seed_index, seed in enumerate(FROZEN_MODEL_SEEDS):
                for method_id in H2_METHOD_SCORE_COLUMNS:
                    threshold_rows.append(
                        {
                            "source_family_id": family,
                            "prefix_p": prefix,
                            "model_seed": seed,
                            "method_id": method_id,
                            "source_threshold": 0.75 + seed_index * 0.005,
                            "source_score_count": 30,
                            "source_realized_coverage": 0.8,
                            "target_row_count_received": 0,
                        }
                    )
            for cell_index in range(30):
                observed = cell_index < 27
                truth = 400.0 + family_offset + cell_index * 3.0
                ambiguity = ((cell_index * 7) % 30) / 29
                domain = ((cell_index * 11) % 30) / 29
                uncertainty = ((cell_index * 13) % 30) / 29
                joint = 0.5 * ambiguity + 0.25 * domain + 0.25 * uncertainty
                outcome_rows.append(
                    {
                        "source_family_id": family,
                        "campaign_id": campaign,
                        "physical_cell_id": (
                            f"SYNTHETIC_CELL_{family_suffix}_{cell_index:03d}"
                        ),
                        "prefix_p": prefix,
                        "event_observed": observed,
                        "is_right_censored": not observed,
                        "l80_cycle": truth if observed else math.nan,
                        "followup_cycle": truth if observed else 250.0,
                    }
                )
                for seed_index, seed in enumerate(FROZEN_MODEL_SEEDS):
                    error = 0.01 + 0.25 * joint + seed_index * 0.0001
                    score_rows.append(
                        {
                            "source_family_id": family,
                            "campaign_id": campaign,
                            "physical_cell_id": (
                                f"SYNTHETIC_CELL_{family_suffix}_{cell_index:03d}"
                            ),
                            "prefix_p": prefix,
                            "model_seed": seed,
                            "predicted_l80_cycle": truth * np.exp(error),
                            "ambiguity_percentile": ambiguity,
                            "domain_percentile": domain,
                            "uncertainty_percentile": uncertainty,
                            "joint_risk_score": joint,
                        }
                    )
    return (
        pd.DataFrame(score_rows, columns=H2_SCORE_COLUMNS),
        pd.DataFrame(threshold_rows, columns=H2_THRESHOLD_COLUMNS),
        pd.DataFrame(outcome_rows, columns=H2_OUTCOME_COLUMNS),
    )


def _receipts(
    scores: pd.DataFrame, thresholds: pd.DataFrame
) -> dict[int, dict[str, object]]:
    return {
        prefix: {
            "score_configuration_sha256": character * 64,
            "risk_score_table_content_sha256": h2_score_table_content_sha256(
                scores, prefix_p=prefix
            ),
            "joint_weights": [0.5, 0.25, 0.25],
            "source_threshold_table_content_sha256": (
                h2_threshold_table_content_sha256(
                    thresholds, prefix_p=prefix
                )
            ),
            "target_label_count_received": 0,
            "score_frozen_before_label_join": True,
        }
        for prefix, character in ((50, "a"), (100, "b"))
    }


def _evaluate(
    scores: pd.DataFrame,
    thresholds: pd.DataFrame,
    outcomes: pd.DataFrame,
) -> dict[str, object]:
    return evaluate_h2_development(
        scores,
        thresholds,
        outcomes,
        score_receipt_by_prefix=_receipts(scores, thresholds),
        execution_scope="synthetic_test",
    )


def test_h2_synthetic_development_comparison_is_not_confirmatory() -> None:
    scores, thresholds, outcomes = _tables()
    report = _evaluate(scores, thresholds, outcomes)

    assert report["h2_confirmatory_support_evaluated"] is False
    assert report["h2_scientific_support_claim_allowed"] is False
    assert report["assertions"]["joint_score_formula_validated"] is True
    assert report["assertions"]["sealed_holdout_rows_received"] is False
    assert report["method_ids"] == [
        "no_rejection",
        "random_rejection",
        *H2_METHOD_SCORE_COLUMNS,
    ]
    for prefix in ("50", "100"):
        prefix_report = report["prefix_reports"][prefix]
        assert len(prefix_report["unit_reports"]) == 10
        assert prefix_report["paired_bootstrap"]["bootstrap_resamples"] == 2000
        aggregate = prefix_report["aggregate_reports"]
        assert set(aggregate["method_reports"]) == set(H2_METHOD_SCORE_COLUMNS)
        for baseline_id in H2_SINGLE_METHOD_IDS:
            comparison = aggregate["joint_vs_single_point_comparisons"][
                baseline_id
            ]
            assert comparison[
                "joint_minus_baseline_median_seed_campaign_macro_aurc"
            ] < 0
            assert comparison[
                "joint_minus_baseline_median_seed_campaign_macro_80_percent_risk"
            ] < 0
        assert all(
            unit["observed_event_count"] == 27
            for unit in prefix_report["unit_reports"]
        )
        joint_thresholds = {
            unit["source_threshold_actions_frozen_before_target_outcomes"][
                "joint_ambiguity_domain_uncertainty"
            ]["source_threshold"]
            for unit in prefix_report["unit_reports"]
        }
        assert len(joint_thresholds) == len(FROZEN_MODEL_SEEDS)
        assert len(prefix_report["source_threshold_table_content_sha256"]) == 64


def test_h2_report_is_deterministic() -> None:
    scores, thresholds, outcomes = _tables()

    first = _evaluate(scores, thresholds, outcomes)
    second = _evaluate(scores, thresholds, outcomes)

    assert first["analysis_content_sha256"] == second["analysis_content_sha256"]


def test_h2_rejects_joint_score_not_matching_frozen_weights() -> None:
    scores, thresholds, outcomes = _tables()
    scores.loc[0, "joint_risk_score"] += 0.001

    with pytest.raises(H2AnalysisError, match="differs from frozen"):
        _evaluate(scores, thresholds, outcomes)


def test_h2_rejects_score_changed_after_receipt() -> None:
    scores, thresholds, outcomes = _tables()
    receipts = _receipts(scores, thresholds)
    scores.loc[0, "ambiguity_percentile"] += 0.001

    with pytest.raises(H2AnalysisError, match="risk score table hash changed"):
        evaluate_h2_development(
            scores,
            thresholds,
            outcomes,
            score_receipt_by_prefix=receipts,
            execution_scope="synthetic_test",
        )


def test_h2_rejects_receipt_showing_target_label_leakage() -> None:
    scores, thresholds, outcomes = _tables()
    receipts = _receipts(scores, thresholds)
    receipts[50]["target_label_count_received"] = 1

    with pytest.raises(H2AnalysisError, match="received target labels"):
        evaluate_h2_development(
            scores,
            thresholds,
            outcomes,
            score_receipt_by_prefix=receipts,
            execution_scope="synthetic_test",
        )


def test_h2_rejects_threshold_builder_target_row_leakage() -> None:
    scores, thresholds, outcomes = _tables()
    thresholds.loc[0, "target_row_count_received"] = 1

    with pytest.raises(H2AnalysisError, match="received target rows"):
        _evaluate(scores, thresholds, outcomes)


def test_h2_rejects_missing_fold_seed_threshold_unit() -> None:
    scores, thresholds, outcomes = _tables()
    attacked = thresholds[
        ~(
            (thresholds["source_family_id"] == "SYNTHETIC_FAMILY_A")
            & (thresholds["prefix_p"] == 50)
            & (thresholds["model_seed"] == FROZEN_MODEL_SEEDS[0])
        )
    ].reset_index(drop=True)

    with pytest.raises(H2AnalysisError, match="unit sets differ"):
        _evaluate(scores, attacked, outcomes)


def test_h2_rejects_score_outcome_identity_mismatch() -> None:
    scores, thresholds, outcomes = _tables()
    outcomes.loc[0, "physical_cell_id"] = "SYNTHETIC_CELL_NOT_IN_SCORES"

    with pytest.raises(H2AnalysisError, match="identity sets differ"):
        _evaluate(scores, thresholds, outcomes)


def test_real_h2_checks_authorization_before_outcome_rows() -> None:
    with pytest.raises(H2AnalysisError, match="before outcome rows are read"):
        evaluate_h2_development(
            pd.DataFrame(),
            pd.DataFrame(),
            pd.DataFrame(),
            score_receipt_by_prefix={},
            execution_scope="authorized_development_analysis",
        )


def test_h2_rejects_non_synthetic_identity_in_synthetic_scope() -> None:
    scores, thresholds, outcomes = _tables()
    scores.loc[0, "physical_cell_id"] = "REAL_CELL_001"

    with pytest.raises(H2AnalysisError, match="SYNTHETIC"):
        _evaluate(scores, thresholds, outcomes)


def test_h2_rejects_observed_campaign_below_frozen_minimum() -> None:
    scores, thresholds, outcomes = _tables()
    mask = (
        (outcomes["source_family_id"] == "SYNTHETIC_FAMILY_A")
        & (outcomes["prefix_p"] == 50)
        & outcomes["physical_cell_id"].isin(
            ["SYNTHETIC_CELL_A_000", "SYNTHETIC_CELL_A_001", "SYNTHETIC_CELL_A_002"]
        )
    )
    outcomes.loc[mask, "event_observed"] = False
    outcomes.loc[mask, "is_right_censored"] = True
    outcomes.loc[mask, "l80_cycle"] = math.nan
    outcomes.loc[mask, "followup_cycle"] = 250.0

    with pytest.raises(H2AnalysisError, match="fewer than 25"):
        _evaluate(scores, thresholds, outcomes)
