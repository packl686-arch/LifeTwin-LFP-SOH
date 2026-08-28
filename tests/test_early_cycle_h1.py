from __future__ import annotations

import math

import numpy as np
import pandas as pd
import pytest

from lifetwin.experiments.early_cycle_h1 import (
    FROZEN_MODEL_SEEDS,
    H1_INPUT_COLUMNS,
    H1_OUTCOME_COLUMNS,
    H1_SCORE_COLUMNS,
    H1AnalysisError,
    evaluate_h1_development,
    risk_score_table_content_sha256,
)


def _rows() -> pd.DataFrame:
    rows: list[dict[str, object]] = []
    for prefix in (50, 100):
        for family_suffix in ("A", "B"):
            family = f"SYNTHETIC_FAMILY_{family_suffix}"
            campaign = f"SYNTHETIC_CAMPAIGN_{family_suffix}"
            family_offset = 0.0 if family_suffix == "A" else 30.0
            for seed_index, seed in enumerate(FROZEN_MODEL_SEEDS):
                for cell_index in range(30):
                    observed = cell_index < 27
                    truth = 400.0 + family_offset + cell_index * 3.0
                    error = 0.01 + 0.20 * cell_index / 29 + seed_index * 0.0001
                    rows.append(
                        {
                            "source_family_id": family,
                            "campaign_id": campaign,
                            "physical_cell_id": (
                                f"SYNTHETIC_CELL_{family_suffix}_{cell_index:03d}"
                            ),
                            "prefix_p": prefix,
                            "model_seed": seed,
                            "event_observed": observed,
                            "is_right_censored": not observed,
                            "l80_cycle": truth if observed else math.nan,
                            "followup_cycle": truth if observed else 250.0,
                            "predicted_l80_cycle": truth * np.exp(error),
                            "risk_score_without_ambiguity": 1 - cell_index / 29,
                            "risk_score_with_ambiguity": cell_index / 29,
                        }
                    )
    return pd.DataFrame(rows, columns=H1_INPUT_COLUMNS)


def _split(frame: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    scores = frame.loc[:, H1_SCORE_COLUMNS].copy()
    outcomes = frame.loc[:, H1_OUTCOME_COLUMNS].drop_duplicates().copy()
    return scores, outcomes


def _receipts(scores: pd.DataFrame) -> dict[int, dict[str, object]]:
    return {
        prefix: {
            "score_configuration_sha256": character * 64,
            "risk_score_table_content_sha256": risk_score_table_content_sha256(
                scores, prefix_p=prefix
            ),
            "target_label_count_received": 0,
            "score_frozen_before_label_join": True,
        }
        for prefix, character in ((50, "a"), (100, "b"))
    }


def _evaluate(frame: pd.DataFrame, *, weights: dict[int, float] | None = None):
    scores, outcomes = _split(frame)
    return evaluate_h1_development(
        scores,
        outcomes,
        ambiguity_weight_by_prefix=weights or {50: 0.5, 100: 0.5},
        score_receipt_by_prefix=_receipts(scores),
        execution_scope="synthetic_test",
    )


def test_h1_positive_synthetic_signal_satisfies_frozen_rule() -> None:
    report = _evaluate(_rows())

    assert report["h1_supported_for_at_least_one_primary_landmark"] is True
    assert report["supported_primary_landmarks"] == [50, 100]
    for prefix in ("50", "100"):
        prefix_report = report["prefix_reports"][prefix]
        assert prefix_report["h1_supported"] is True
        assert prefix_report[
            "all_development_target_folds_positive_median_seed_spearman"
        ] is True
        assert prefix_report[
            "campaign_macro_bootstrap_lower_spearman_above_zero"
        ] is True
        assert prefix_report["ambiguity_addition_reduces_macro_aurc"] is True
        assert prefix_report["bootstrap"]["bootstrap_resamples"] == 2000
        assert all(
            unit["observed_event_count"] == 27
            for unit in prefix_report["point_estimates"]["unit_reports"]
        )
        for unit in prefix_report["point_estimates"]["unit_reports"]:
            quartiles = unit["within_campaign_risk_quartiles"]
            assert quartiles["risk_score_tied_observation_count"] == 0
            assert quartiles["nondecreasing_identified_quartile_mean_error"] is True
            assert len(quartiles["quartile_reports"]) == 4
    assert report["assertions"]["right_censored_rows_point_scored"] is False
    assert report["assertions"]["sealed_holdout_rows_received"] is False
    assert report["assertions"][
        "risk_score_table_hash_validated_before_label_join"
    ] is True


def test_zero_selected_ambiguity_weight_is_explicitly_not_estimable() -> None:
    report = _evaluate(_rows(), weights={50: 0.0, 100: 0.0})

    assert report["h1_supported_for_at_least_one_primary_landmark"] is False
    assert report["prefix_reports"]["50"]["status"] == (
        "not_estimable_zero_selected_ambiguity_weight"
    )


def test_h1_rejects_observed_campaign_below_frozen_minimum() -> None:
    attacked = _rows()
    mask = (
        (attacked["source_family_id"] == "SYNTHETIC_FAMILY_A")
        & (attacked["prefix_p"] == 50)
        & attacked["physical_cell_id"].isin(
            ["SYNTHETIC_CELL_A_000", "SYNTHETIC_CELL_A_001", "SYNTHETIC_CELL_A_002"]
        )
    )
    attacked.loc[mask, "event_observed"] = False
    attacked.loc[mask, "is_right_censored"] = True
    attacked.loc[mask, "l80_cycle"] = math.nan
    attacked.loc[mask, "followup_cycle"] = 250.0

    with pytest.raises(H1AnalysisError, match="fewer than 25"):
        _evaluate(attacked)


def test_h1_rejects_score_outcome_identity_mismatch() -> None:
    scores, outcomes = _split(_rows())
    outcomes.loc[0, "physical_cell_id"] = "SYNTHETIC_CELL_MISSING_FROM_SCORES"

    with pytest.raises(H1AnalysisError, match="identity sets differ"):
        evaluate_h1_development(
            scores,
            outcomes,
            ambiguity_weight_by_prefix={50: 0.5, 100: 0.5},
            score_receipt_by_prefix=_receipts(scores),
            execution_scope="synthetic_test",
        )


def test_h1_rejects_score_changed_after_receipt() -> None:
    scores, outcomes = _split(_rows())
    receipts = _receipts(scores)
    scores.loc[0, "risk_score_with_ambiguity"] += 0.001

    with pytest.raises(H1AnalysisError, match="risk score table hash changed"):
        evaluate_h1_development(
            scores,
            outcomes,
            ambiguity_weight_by_prefix={50: 0.5, 100: 0.5},
            score_receipt_by_prefix=receipts,
            execution_scope="synthetic_test",
        )


def test_h1_rejects_outcome_change_across_common_prefixes() -> None:
    scores, outcomes = _split(_rows())
    mask = (
        (outcomes["physical_cell_id"] == "SYNTHETIC_CELL_A_000")
        & (outcomes["prefix_p"] == 100)
    )
    outcomes.loc[mask, "l80_cycle"] += 1.0
    outcomes.loc[mask, "followup_cycle"] += 1.0

    with pytest.raises(H1AnalysisError, match="change across common"):
        evaluate_h1_development(
            scores,
            outcomes,
            ambiguity_weight_by_prefix={50: 0.5, 100: 0.5},
            score_receipt_by_prefix=_receipts(scores),
            execution_scope="synthetic_test",
        )


def test_h1_rejects_receipt_showing_target_labels_reached_score_builder() -> None:
    scores, outcomes = _split(_rows())
    receipts = _receipts(scores)
    receipts[50]["target_label_count_received"] = 1

    with pytest.raises(H1AnalysisError, match="received target labels"):
        evaluate_h1_development(
            scores,
            outcomes,
            ambiguity_weight_by_prefix={50: 0.5, 100: 0.5},
            score_receipt_by_prefix=receipts,
            execution_scope="synthetic_test",
        )


def test_real_h1_checks_authorization_before_outcome_rows() -> None:
    with pytest.raises(H1AnalysisError, match="before outcome rows are read"):
        evaluate_h1_development(
            pd.DataFrame(),
            pd.DataFrame(),
            ambiguity_weight_by_prefix={50: 0.5, 100: 0.5},
            score_receipt_by_prefix={},
            execution_scope="authorized_development_analysis",
        )


def test_h1_rejects_non_synthetic_identity_in_synthetic_scope() -> None:
    attacked = _rows()
    attacked.loc[0, "physical_cell_id"] = "REAL_CELL_001"

    with pytest.raises(H1AnalysisError, match="SYNTHETIC"):
        _evaluate(attacked)
