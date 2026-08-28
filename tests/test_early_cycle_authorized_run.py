from __future__ import annotations

import json
from pathlib import Path

import pandas as pd
import pytest

from lifetwin.experiments.early_cycle_authorized_run import (
    FROZEN_EXECUTABLE_MODEL_ORDER,
    _a2_all_primary_units_nonidentifiable_h1_report,
    _expand_hyperparameters,
    _read_frozen_prediction_csv,
    frozen_candidate_grid,
)
from lifetwin.experiments.early_cycle_model_grid import PREDICTION_COLUMNS
from lifetwin.experiments.early_cycle_h1 import FROZEN_MODEL_SEEDS
from scripts.run_authorized_early_cycle_development import (
    guard_robustness_output_target,
)


ROOT = Path(__file__).resolve().parents[1]


def test_frozen_candidate_grid_expands_all_seven_primary_models() -> None:
    grid, order = frozen_candidate_grid(
        ROOT / "research/early_cycle_shift/EXPERIMENT_DESIGN_LOCK_V0.json"
    )

    assert order == FROZEN_EXECUTABLE_MODEL_ORDER
    assert {name: len(values) for name, values in grid.items()} == {
        "source_observed_median": 1,
        "ridge_early_features": 6,
        "elastic_net_early_features": 9,
        "random_forest_early_features": 18,
        "hist_gradient_boosting_early_features": 12,
        "gaussian_process_early_features": 6,
        "lognormal_aft_early_features": 5,
    }
    assert sum(len(values) for values in grid.values()) == 57


def test_complexity_tie_order_is_fixed_before_results() -> None:
    ridge = _expand_hyperparameters(
        "ridge_early_features", {"alpha": [0.001, 1.0, 100.0]}
    )
    forest = _expand_hyperparameters(
        "random_forest_early_features",
        {
            "n_estimators": 500,
            "max_depth": [None, 6, 12],
            "min_samples_leaf": [1, 3, 5],
            "max_features": ["sqrt", 0.5],
        },
    )

    assert [row["alpha"] for row in ridge] == [100.0, 1.0, 0.001]
    assert forest[0]["max_depth"] == 6
    assert forest[0]["min_samples_leaf"] == 5
    assert forest[0]["max_features"] == "sqrt"
    assert forest[-1]["max_depth"] is None
    assert forest[-1]["min_samples_leaf"] == 1


def test_execution_script_has_three_explicit_stages() -> None:
    script = (
        ROOT / "scripts/run_authorized_early_cycle_development.py"
    ).read_text(encoding="utf-8")

    assert 'add_parser("prepare")' in script
    assert 'add_parser("lodo")' in script
    assert 'add_parser("analyze")' in script
    assert 'add_parser("robustness")' in script
    assert script.count('add_argument("--execution-lock"') == 3
    assert '"sealed_holdout_opened": False' in script
    json.dumps({"script_length": len(script)})


def test_legacy_robustness_target_fails_before_expensive_computation(
    tmp_path: Path,
) -> None:
    target = tmp_path / "robustness_v1"
    target.mkdir()
    (target / "robustness_report.json").write_text("historical", encoding="utf-8")

    with pytest.raises(FileExistsError, match="legacy robustness_v1"):
        guard_robustness_output_target(target)


def test_new_robustness_target_is_allowed_only_when_absent(tmp_path: Path) -> None:
    guard_robustness_output_target(tmp_path / "robustness_v2_a1")
    existing = tmp_path / "robustness_v2_a1"
    existing.mkdir()
    with pytest.raises(FileExistsError, match="output target already exists"):
        guard_robustness_output_target(existing)


def test_frozen_prediction_csv_uses_exact_float_round_trip(tmp_path: Path) -> None:
    path = tmp_path / "frozen_prediction.csv"
    expected_prediction = 2368.3835285329615
    expected_uncertainty = 0.27769070460687706
    pd.DataFrame(
        [
            {
                "source_family_id": "SOURCE_A",
                "campaign_id": "CAMPAIGN_A",
                "snapshot_id": "SNAPSHOT_A",
                "physical_cell_id": "CELL_A",
                "prefix_p": 50,
                "predicted_l80_cycle": expected_prediction,
                "uncertainty_log_scale": expected_uncertainty,
            }
        ]
    ).to_csv(path, index=False)

    observed = _read_frozen_prediction_csv(path, PREDICTION_COLUMNS)

    assert float(observed.loc[0, "predicted_l80_cycle"]).hex() == (
        expected_prediction.hex()
    )
    assert float(observed.loc[0, "uncertainty_log_scale"]).hex() == (
        expected_uncertainty.hex()
    )


def test_a2_h1_recovery_is_nonestimable_and_never_imputes_spearman() -> None:
    score_rows = []
    outcome_rows = []
    for prefix in (50, 100):
        for family in ("FAMILY_A", "FAMILY_B"):
            campaign = f"CAMPAIGN_{family[-1]}"
            for cell_index in range(25):
                outcome_rows.append(
                    {
                        "source_family_id": family,
                        "campaign_id": campaign,
                        "physical_cell_id": f"{family}_CELL_{cell_index:03d}",
                        "prefix_p": prefix,
                        "event_observed": True,
                        "is_right_censored": False,
                        "l80_cycle": 300.0 + cell_index,
                        "followup_cycle": 300.0 + cell_index,
                    }
                )
                for seed in FROZEN_MODEL_SEEDS:
                    score_rows.append(
                        {
                            "source_family_id": family,
                            "campaign_id": campaign,
                            "physical_cell_id": f"{family}_CELL_{cell_index:03d}",
                            "prefix_p": prefix,
                            "model_seed": seed,
                            "predicted_l80_cycle": 330.0 + cell_index * 2,
                            "risk_score_without_ambiguity": 0.75,
                            "risk_score_with_ambiguity": 0.875,
                        }
                    )
    h1_scores = pd.DataFrame(score_rows)
    outcomes = pd.DataFrame(outcome_rows).drop_duplicates()
    receipts = {
        prefix: {
            "score_configuration_sha256": str(prefix) * 32,
            "risk_score_table_content_sha256": str(prefix // 10) * 64,
        }
        for prefix in (50, 100)
    }
    configurations = {
        prefix: {"joint_weights": [0.5, 0.5, 0.0]} for prefix in (50, 100)
    }

    report = _a2_all_primary_units_nonidentifiable_h1_report(
        h1_scores,
        outcomes,
        h1_receipts=receipts,
        configurations=configurations,
        authorization_id="SYNTHETIC_AUTHORIZATION",
    )

    assert report["h1_supported_for_at_least_one_primary_landmark"] is False
    assert report["supported_primary_landmarks"] == []
    assert report["result_status"] == (
        "not_estimable_constant_joint_risk_in_all_primary_units"
    )
    assert all(
        report["prefix_reports"][str(prefix)]["primary_unit_count"] == 10
        for prefix in (50, 100)
    )
    assert report["assertions"]["undefined_spearman_coerced_to_zero"] is False
    assert report["assertions"]["undefined_primary_units_dropped"] is False
