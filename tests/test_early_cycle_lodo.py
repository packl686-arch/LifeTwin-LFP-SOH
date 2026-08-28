from __future__ import annotations

import math

import pandas as pd
import pytest

from lifetwin.experiments.early_cycle_lodo import (
    LABEL_COLUMNS,
    LODO_PREDICTION_COLUMNS,
    DevelopmentLodoError,
    run_development_family_lodo,
)
from lifetwin.features.early_cycle_landmark import (
    LANDMARK_ID_COLUMNS,
    SHARED_FEATURE_COLUMNS,
)


def _family(family_suffix: str) -> tuple[pd.DataFrame, pd.DataFrame]:
    family_id = f"SYNTHETIC_FAMILY_{family_suffix}"
    campaign_id = f"SYNTHETIC_CAMPAIGN_{family_suffix}"
    snapshot_id = f"SYNTHETIC_SNAPSHOT_{family_suffix}"
    feature_rows: list[dict[str, object]] = []
    label_rows: list[dict[str, object]] = []
    family_offset = 0.0 if family_suffix == "A" else 20.0
    for prefix in (50, 100):
        for index in range(30):
            identity: dict[str, object] = {
                "source_family_id": family_id,
                "campaign_id": campaign_id,
                "snapshot_id": snapshot_id,
                "physical_cell_id": f"SYNTHETIC_CELL_{family_suffix}_{index:03d}",
                "prefix_p": prefix,
            }
            lifetime = 300.0 + family_offset + index * 2.0
            scale = lifetime / 1000.0
            feature = dict(identity)
            for feature_index, column in enumerate(SHARED_FEATURE_COLUMNS):
                feature[column] = scale + feature_index * 0.01 + prefix * 0.0001
            feature_rows.append(feature)
            observed = index < 27
            label_rows.append(
                {
                    **identity,
                    "event_observed": observed,
                    "is_right_censored": not observed,
                    "l80_cycle": lifetime if observed else math.nan,
                    "followup_cycle": lifetime if observed else 250.0 + index,
                }
            )
    return (
        pd.DataFrame(feature_rows, columns=[*LANDMARK_ID_COLUMNS, *SHARED_FEATURE_COLUMNS]),
        pd.DataFrame(label_rows, columns=LABEL_COLUMNS),
    )


def _inputs() -> tuple[dict[str, pd.DataFrame], dict[str, pd.DataFrame]]:
    feature_a, label_a = _family("A")
    feature_b, label_b = _family("B")
    return (
        {
            "SYNTHETIC_FAMILY_A": feature_a,
            "SYNTHETIC_FAMILY_B": feature_b,
        },
        {
            "SYNTHETIC_FAMILY_A": label_a,
            "SYNTHETIC_FAMILY_B": label_b,
        },
    )


def _run(
    features: dict[str, pd.DataFrame], labels: dict[str, pd.DataFrame]
):
    return run_development_family_lodo(
        features,
        labels,
        candidate_grid={
            "source_observed_median": [{}],
            "ridge_early_features": [{"alpha": 0.1}, {"alpha": 1.0}],
        },
        model_order=["source_observed_median", "ridge_early_features"],
        model_seeds=[2026082311],
        split_seeds=[2026082321],
        neighbor_k_grid=[5],
        ambiguity_dispersions=["median_absolute_deviation"],
        tie_break_seed=2026082391,
        execution_scope="synthetic_test",
    )


def test_family_lodo_runs_end_to_end_without_holdout_or_label_leakage() -> None:
    features, labels = _inputs()

    result = _run(features, labels)

    record = result.selection_record
    assert record["synthetic_execution_only"] is True
    assert record["formal_lodo_completed"] is False
    assert record["assertions"]["held_out_family_used_in_fit"] is False
    assert record["assertions"]["sealed_holdout_input_received"] is False
    assert len(result.fold_outputs) == 4
    assert set(record["model_selection_by_prefix"]) == {"50", "100"}
    for fold in result.fold_outputs:
        assert tuple(fold.prediction_bundle.columns) == LODO_PREDICTION_COLUMNS
        assert int((fold.prediction_bundle["decision"] == "accept").sum()) == 24
        assert not {
            "event_observed",
            "is_right_censored",
            "l80_cycle",
            "followup_cycle",
        } & set(fold.prediction_bundle)
        assert fold.receipts["fit"]["target_labels_accepted_by_fit_api"] is False
        assert fold.receipts["scores"]["target_label_count_received"] == 0
        assert fold.receipts["interval"]["target_label_count_received"] == 0


def test_family_lodo_is_deterministic_for_frozen_seeds() -> None:
    first_features, first_labels = _inputs()
    second_features, second_labels = _inputs()

    first = _run(first_features, first_labels)
    second = _run(second_features, second_labels)

    assert (
        first.selection_record["selection_record_content_sha256"]
        == second.selection_record["selection_record_content_sha256"]
    )
    assert [
        fold.receipts["prediction_bundle_content_sha256"]
        for fold in first.fold_outputs
    ] == [
        fold.receipts["prediction_bundle_content_sha256"]
        for fold in second.fold_outputs
    ]


def test_family_lodo_rejects_campaign_crossing_families() -> None:
    features, labels = _inputs()
    features["SYNTHETIC_FAMILY_B"]["campaign_id"] = "SYNTHETIC_CAMPAIGN_A"
    labels["SYNTHETIC_FAMILY_B"]["campaign_id"] = "SYNTHETIC_CAMPAIGN_A"

    with pytest.raises(DevelopmentLodoError, match="campaign spans"):
        _run(features, labels)


def test_family_lodo_rejects_campaign_below_observed_minimum() -> None:
    features, labels = _inputs()
    target = labels["SYNTHETIC_FAMILY_B"]
    indices = target.index[(target["prefix_p"] == 50) & target["event_observed"]]
    for index in indices[:3]:
        target.loc[index, "event_observed"] = False
        target.loc[index, "is_right_censored"] = True
        target.loc[index, "l80_cycle"] = math.nan
        target.loc[index, "followup_cycle"] = 250.0

    with pytest.raises(DevelopmentLodoError, match="fewer than 25"):
        _run(features, labels)


def test_real_lodo_checks_authorization_before_input_validation() -> None:
    with pytest.raises(DevelopmentLodoError, match="before labels are read"):
        run_development_family_lodo(
            {},
            {},
            candidate_grid={"source_observed_median": [{}]},
            model_order=["source_observed_median"],
            model_seeds=[2026082311],
            split_seeds=[2026082321],
            execution_scope="authorized_development",
        )


def test_model_order_must_match_grid_order() -> None:
    features, labels = _inputs()

    with pytest.raises(DevelopmentLodoError, match="predeclared model order"):
        run_development_family_lodo(
            features,
            labels,
            candidate_grid={
                "ridge_early_features": [{"alpha": 1.0}],
                "source_observed_median": [{}],
            },
            model_order=["source_observed_median", "ridge_early_features"],
            model_seeds=[2026082311],
            split_seeds=[2026082321],
            execution_scope="synthetic_test",
        )
