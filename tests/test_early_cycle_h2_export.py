from __future__ import annotations

import math

import numpy as np
import pandas as pd
import pytest

from lifetwin.data.integrity import canonical_json_sha256
from lifetwin.experiments.early_cycle_h1 import (
    FROZEN_MODEL_SEEDS,
    H1_OUTCOME_COLUMNS,
)
from lifetwin.experiments.early_cycle_h2 import (
    H2_SCORE_COLUMNS,
    H2_THRESHOLD_COLUMNS,
    evaluate_h2_development,
)
from lifetwin.experiments.early_cycle_h2_export import (
    H2_LODO_EXPORT_PREDICTION_COLUMNS,
    H2_TARGET_SCORE_EXPORT_COLUMNS,
    H2TruthFreeExportError,
    export_truth_free_lodo_to_h2,
)
from lifetwin.experiments.early_cycle_h2_source_scores import (
    H2_SOURCE_SCORE_COLUMNS,
)
from lifetwin.experiments.early_cycle_scores import SCORE_COLUMNS
from lifetwin.features.early_cycle_landmark import LANDMARK_ID_COLUMNS


def _tables():
    prediction_rows: list[dict[str, object]] = []
    target_score_rows: list[dict[str, object]] = []
    source_score_rows: list[dict[str, object]] = []
    outcome_rows: list[dict[str, object]] = []
    target_receipts: dict[tuple[str, int, int], dict[str, object]] = {}
    source_receipts: dict[tuple[str, int, int], dict[str, object]] = {}
    weights_by_prefix = {
        50: (0.5, 0.25, 0.25),
        100: (0.25, 0.5, 0.25),
    }
    for prefix in (50, 100):
        weights = weights_by_prefix[prefix]
        for family_suffix in ("A", "B"):
            family_id = f"SYNTHETIC_FAMILY_{family_suffix}"
            campaign_id = f"SYNTHETIC_CAMPAIGN_{family_suffix}"
            snapshot_id = f"SYNTHETIC_SNAPSHOT_{family_suffix}"
            family_offset = 0.0 if family_suffix == "A" else 30.0
            for cell_index in range(30):
                identity = {
                    "source_family_id": family_id,
                    "campaign_id": campaign_id,
                    "snapshot_id": snapshot_id,
                    "physical_cell_id": (
                        f"SYNTHETIC_CELL_{family_suffix}_{cell_index:03d}"
                    ),
                    "prefix_p": prefix,
                }
                truth = 400.0 + family_offset + 3.0 * cell_index
                observed = cell_index < 27
                outcome_rows.append(
                    {
                        "source_family_id": family_id,
                        "campaign_id": campaign_id,
                        "physical_cell_id": identity["physical_cell_id"],
                        "prefix_p": prefix,
                        "event_observed": observed,
                        "is_right_censored": not observed,
                        "l80_cycle": truth if observed else math.nan,
                        "followup_cycle": truth if observed else 300.0 + cell_index,
                    }
                )
                for seed_index, model_seed in enumerate(FROZEN_MODEL_SEEDS):
                    ambiguity = ((cell_index * 7) % 30) / 29
                    domain = ((cell_index * 11) % 30) / 29
                    uncertainty = ((cell_index * 13) % 30) / 29
                    joint = (
                        weights[0] * ambiguity
                        + weights[1] * domain
                        + weights[2] * uncertainty
                    )
                    uncertainty_raw = 0.03 + 0.1 * uncertainty
                    prediction = truth * np.exp(0.01 + 0.2 * joint + seed_index * 1e-5)
                    prediction_rows.append(
                        {
                            **identity,
                            "model_seed": model_seed,
                            "predicted_l80_cycle": prediction,
                            "lower_l80_cycle": prediction * 0.8,
                            "upper_l80_cycle": prediction * 1.2,
                            "uncertainty_log_scale": uncertainty_raw,
                            "ambiguity_percentile": ambiguity,
                            "domain_percentile": domain,
                            "joint_risk_score": joint,
                            "decision": (
                                "accept" if cell_index < 24 else "abstain"
                            ),
                            "decision_reason": "SYNTHETIC_FROZEN_TARGET_RANK",
                        }
                    )
                    target_score_rows.append(
                        {
                            **identity,
                            "model_seed": model_seed,
                            "ambiguity_raw": 0.01 + ambiguity,
                            "ambiguity_identifiable": True,
                            "ambiguity_percentile": ambiguity,
                            "domain_distance_raw": 0.01 + domain,
                            "domain_percentile": domain,
                            "uncertainty_log_scale_raw": uncertainty_raw,
                            "uncertainty_percentile": uncertainty,
                            "joint_risk_score": joint,
                        }
                    )
            for model_seed in FROZEN_MODEL_SEEDS:
                key = (family_id, prefix, model_seed)
                unit = pd.DataFrame(target_score_rows)
                unit = unit[
                    (unit["source_family_id"] == family_id)
                    & (unit["prefix_p"] == prefix)
                    & (unit["model_seed"] == model_seed)
                ].loc[:, list(SCORE_COLUMNS)].sort_values(
                    list(LANDMARK_ID_COLUMNS), kind="mergesort"
                )
                target_receipts[key] = {
                    "execution_scope": "synthetic_test",
                    "authorization_id": "SYNTHETIC_TEST_ONLY",
                    "joint_weights": list(weights),
                    "target_feature_scaler_fit_rows": 0,
                    "target_label_count_received": 0,
                    "score_content_sha256": canonical_json_sha256(
                        unit.to_dict(orient="records")
                    ),
                }
    for prefix in (50, 100):
        weights = weights_by_prefix[prefix]
        for held_out_suffix, source_suffix in (("A", "B"), ("B", "A")):
            held_out_id = f"SYNTHETIC_FAMILY_{held_out_suffix}"
            source_id = f"SYNTHETIC_FAMILY_{source_suffix}"
            for model_seed in FROZEN_MODEL_SEEDS:
                unit_rows: list[dict[str, object]] = []
                for cell_index in range(30):
                    ambiguity = ((cell_index * 5) % 30) / 29
                    domain = ((cell_index * 9) % 30) / 29
                    uncertainty = ((cell_index * 13) % 30) / 29
                    joint = (
                        weights[0] * ambiguity
                        + weights[1] * domain
                        + weights[2] * uncertainty
                    )
                    unit_rows.append(
                        {
                            "held_out_source_family_id": held_out_id,
                            "source_family_id": source_id,
                            "campaign_id": f"SYNTHETIC_CAMPAIGN_{source_suffix}",
                            "snapshot_id": f"SYNTHETIC_SNAPSHOT_{source_suffix}",
                            "physical_cell_id": (
                                f"SYNTHETIC_CELL_{source_suffix}_{cell_index:03d}"
                            ),
                            "prefix_p": prefix,
                            "model_seed": model_seed,
                            "ambiguity_raw": 0.01 + ambiguity,
                            "ambiguity_identifiable": True,
                            "ambiguity_percentile": ambiguity,
                            "domain_distance_raw": 0.01 + domain,
                            "domain_percentile": domain,
                            "uncertainty_log_scale_raw": 0.03 + uncertainty,
                            "uncertainty_percentile": uncertainty,
                            "joint_risk_score": joint,
                        }
                    )
                unit = pd.DataFrame(unit_rows, columns=H2_SOURCE_SCORE_COLUMNS)
                source_score_rows.extend(unit_rows)
                key = (held_out_id, prefix, model_seed)
                source_receipts[key] = {
                    "execution_scope": "synthetic_test",
                    "authorization_id": "SYNTHETIC_TEST_ONLY",
                    "held_out_source_family_id": held_out_id,
                    "prefix_p": prefix,
                    "model_seed": model_seed,
                    "joint_weights": list(weights),
                    "held_out_feature_rows_received": 0,
                    "held_out_label_rows_received": 0,
                    "source_score_content_sha256": canonical_json_sha256(
                        unit.to_dict(orient="records")
                    ),
                }
    return (
        pd.DataFrame(
            prediction_rows, columns=H2_LODO_EXPORT_PREDICTION_COLUMNS
        ),
        pd.DataFrame(
            target_score_rows, columns=H2_TARGET_SCORE_EXPORT_COLUMNS
        ),
        pd.DataFrame(source_score_rows, columns=H2_SOURCE_SCORE_COLUMNS),
        pd.DataFrame(outcome_rows, columns=H1_OUTCOME_COLUMNS),
        target_receipts,
        source_receipts,
        weights_by_prefix,
    )


def _export(
    predictions: pd.DataFrame,
    target_scores: pd.DataFrame,
    source_scores: pd.DataFrame,
    target_receipts,
    source_receipts,
    weights,
):
    return export_truth_free_lodo_to_h2(
        predictions,
        target_scores,
        source_scores,
        target_score_receipts=target_receipts,
        source_score_receipts=source_receipts,
        joint_weights_by_prefix=weights,
        score_configuration_sha256_by_prefix={50: "a" * 64, 100: "b" * 64},
        execution_scope="synthetic_test",
    )


def test_truth_free_export_feeds_h2_without_outcome_in_its_api() -> None:
    tables = _tables()
    predictions, target_scores, source_scores, outcomes, target_receipts, source_receipts, weights = tables

    exported = _export(
        predictions,
        target_scores,
        source_scores,
        target_receipts,
        source_receipts,
        weights,
    )
    report = evaluate_h2_development(
        exported.risk_score_rows,
        exported.source_threshold_rows,
        outcomes,
        score_receipt_by_prefix=exported.score_receipt_by_prefix,
        execution_scope="synthetic_test",
    )

    assert tuple(exported.risk_score_rows.columns) == H2_SCORE_COLUMNS
    assert tuple(exported.source_threshold_rows.columns) == H2_THRESHOLD_COLUMNS
    assert exported.export_receipt["target_outcome_rows_received"] == 0
    assert exported.export_receipt["target_label_rows_received"] == 0
    assert exported.export_receipt["assertions"][
        "frozen_lodo_module_modified_by_export"
    ] is False
    assert report["h2_confirmatory_support_evaluated"] is False


def test_truth_free_export_is_row_order_invariant() -> None:
    tables = _tables()
    predictions, target_scores, source_scores, _, target_receipts, source_receipts, weights = tables

    first = _export(
        predictions,
        target_scores,
        source_scores,
        target_receipts,
        source_receipts,
        weights,
    )
    second = _export(
        predictions.sample(frac=1.0, random_state=11),
        target_scores.sample(frac=1.0, random_state=12),
        source_scores.sample(frac=1.0, random_state=13),
        target_receipts,
        source_receipts,
        weights,
    )

    assert (
        first.export_receipt["export_content_sha256"]
        == second.export_receipt["export_content_sha256"]
    )
    pd.testing.assert_frame_equal(first.risk_score_rows, second.risk_score_rows)
    pd.testing.assert_frame_equal(
        first.source_threshold_rows, second.source_threshold_rows
    )


def test_export_rejects_target_score_receipt_with_label_leakage() -> None:
    tables = _tables()
    predictions, target_scores, source_scores, _, target_receipts, source_receipts, weights = tables
    first_key = next(iter(target_receipts))
    target_receipts[first_key]["target_label_count_received"] = 1

    with pytest.raises(H2TruthFreeExportError, match="outcome-free unit"):
        _export(
            predictions,
            target_scores,
            source_scores,
            target_receipts,
            source_receipts,
            weights,
        )


def test_export_rejects_source_receipt_with_held_out_label_rows() -> None:
    tables = _tables()
    predictions, target_scores, source_scores, _, target_receipts, source_receipts, weights = tables
    first_key = next(iter(source_receipts))
    source_receipts[first_key]["held_out_label_rows_received"] = 1

    with pytest.raises(H2TruthFreeExportError, match="held-out-free unit"):
        _export(
            predictions,
            target_scores,
            source_scores,
            target_receipts,
            source_receipts,
            weights,
        )


def test_export_rejects_lodo_and_score_value_mismatch() -> None:
    tables = _tables()
    predictions, target_scores, source_scores, _, target_receipts, source_receipts, weights = tables
    predictions.loc[0, "ambiguity_percentile"] += 0.001

    with pytest.raises(H2TruthFreeExportError, match="predictions are non-finite|differ"):
        _export(
            predictions,
            target_scores,
            source_scores,
            target_receipts,
            source_receipts,
            weights,
        )


def test_export_rejects_missing_source_fold_seed_receipt() -> None:
    tables = _tables()
    predictions, target_scores, source_scores, _, target_receipts, source_receipts, weights = tables
    source_receipts.pop(next(iter(source_receipts)))

    with pytest.raises(H2TruthFreeExportError, match="receipt unit inventory"):
        _export(
            predictions,
            target_scores,
            source_scores,
            target_receipts,
            source_receipts,
            weights,
        )


def test_real_export_checks_authorization_before_input_rows() -> None:
    with pytest.raises(H2TruthFreeExportError, match="before labels are read"):
        export_truth_free_lodo_to_h2(
            pd.DataFrame(),
            pd.DataFrame(),
            pd.DataFrame(),
            target_score_receipts={},
            source_score_receipts={},
            joint_weights_by_prefix={50: (0.5, 0.25, 0.25), 100: (0.5, 0.25, 0.25)},
            score_configuration_sha256_by_prefix={50: "a" * 64, 100: "b" * 64},
            execution_scope="authorized_development",
        )
