from __future__ import annotations

from typing import Mapping

import numpy as np
import pandas as pd

from lifetwin.data.integrity import canonical_json_sha256
from lifetwin.evaluation.selective import (
    absolute_log_lifetime_error,
    hashed_tie_breakers,
    selective_risk_curve,
)
from lifetwin.experiments.early_cycle_h1 import (
    FROZEN_MODEL_SEEDS,
    FROZEN_TIE_BREAK_SEED,
    H1_OUTCOME_COLUMNS,
    H1AnalysisError,
    _validate_outcome_rows,
)
from lifetwin.experiments.early_cycle_h2 import (
    FROZEN_TARGET_SELECTIVE_COVERAGE,
)
from lifetwin.experiments.early_cycle_robustness import (
    FROZEN_ROBUSTNESS_SEEDS,
    ROBUSTNESS_SCENARIOS,
)


ROBUSTNESS_REPORT_SCHEMA_VERSION = "lifetwin.early_cycle_robustness_report.v0.1"
ROBUSTNESS_PREDICTION_COLUMNS = (
    "source_family_id",
    "campaign_id",
    "physical_cell_id",
    "prefix_p",
    "model_seed",
    "robustness_seed",
    "scenario_id",
    "perturbed_prefix_valid",
    "predicted_l80_cycle",
    "lower_l80_cycle",
    "upper_l80_cycle",
    "joint_risk_score",
    "decision",
)
ROBUSTNESS_OUTCOME_COLUMNS = H1_OUTCOME_COLUMNS
_METRIC_DIRECTIONS = {
    "mean_absolute_log_l80_error": "higher_is_worse",
    "aurc": "higher_is_worse",
    "risk_at_80_percent_selective_coverage": "higher_is_worse",
    "empirical_interval_coverage": "lower_is_worse",
    "mean_log_interval_width": "higher_is_worse",
    "abstain_rate": "higher_is_worse",
}


class EarlyCycleRobustnessReportError(ValueError):
    """Raised when a robustness report violates its result-free contract."""


def robustness_prediction_table_content_sha256(
    rows: pd.DataFrame, *, prefix_p: int
) -> str:
    if tuple(rows.columns) != ROBUSTNESS_PREDICTION_COLUMNS:
        raise EarlyCycleRobustnessReportError(
            "robustness prediction columns changed"
        )
    selected = rows[rows["prefix_p"] == prefix_p].sort_values(
        [
            "source_family_id",
            "campaign_id",
            "physical_cell_id",
            "prefix_p",
            "model_seed",
            "robustness_seed",
            "scenario_id",
        ],
        kind="mergesort",
    )
    records = selected.astype(object).where(pd.notna(selected), None)
    return canonical_json_sha256(records.to_dict(orient="records"))


def _validate_receipts(
    rows: pd.DataFrame,
    receipts: Mapping[int, Mapping[str, object]],
) -> dict[int, dict[str, object]]:
    if set(receipts) != {50, 100}:
        raise EarlyCycleRobustnessReportError(
            "robustness prediction receipt inventory changed"
        )
    required = {
        "pipeline_configuration_sha256",
        "robustness_prediction_table_content_sha256",
        "target_label_count_received",
        "prediction_frozen_before_outcome_join",
        "source_training_perturbed",
        "model_refit_or_reselection_performed",
        "score_weight_or_threshold_reselected",
        "physical_cell_cohort_replaced",
    }
    normalized: dict[int, dict[str, object]] = {}
    for prefix in (50, 100):
        receipt = receipts[prefix]
        if set(receipt) != required:
            raise EarlyCycleRobustnessReportError(
                "robustness prediction receipt fields changed"
            )
        hashes = (
            str(receipt["pipeline_configuration_sha256"]),
            str(receipt["robustness_prediction_table_content_sha256"]),
        )
        if any(len(value) != 64 or set(value) - set("0123456789abcdef") for value in hashes):
            raise EarlyCycleRobustnessReportError(
                "robustness prediction receipt hash is invalid"
            )
        expected_false = (
            "source_training_perturbed",
            "model_refit_or_reselection_performed",
            "score_weight_or_threshold_reselected",
            "physical_cell_cohort_replaced",
        )
        if receipt["target_label_count_received"] != 0:
            raise EarlyCycleRobustnessReportError(
                "robustness prediction builder received target labels"
            )
        if receipt["prediction_frozen_before_outcome_join"] is not True or any(
            receipt[field] is not False for field in expected_false
        ):
            raise EarlyCycleRobustnessReportError(
                "robustness fixed-pipeline receipt changed"
            )
        observed_hash = robustness_prediction_table_content_sha256(
            rows, prefix_p=prefix
        )
        if receipt["robustness_prediction_table_content_sha256"] != observed_hash:
            raise EarlyCycleRobustnessReportError(
                "frozen robustness prediction table hash changed"
            )
        normalized[prefix] = dict(receipt)
    return normalized


def _parse_boolean(values: pd.Series, *, name: str) -> pd.Series:
    parsed = values.map({True: True, False: False, "true": True, "false": False})
    if parsed.isna().any():
        raise EarlyCycleRobustnessReportError(f"{name} must be canonical boolean")
    return parsed.astype(bool)


def _validate_predictions(
    frame: pd.DataFrame,
    *,
    execution_scope: str,
    prediction_receipt_by_prefix: Mapping[int, Mapping[str, object]],
) -> tuple[pd.DataFrame, dict[int, dict[str, object]]]:
    if execution_scope != "synthetic_test":
        raise EarlyCycleRobustnessReportError(
            "real robustness reporting requires a future execution lock"
        )
    if tuple(frame.columns) != ROBUSTNESS_PREDICTION_COLUMNS:
        raise EarlyCycleRobustnessReportError(
            "robustness prediction columns changed"
        )
    result = frame.copy()
    for column in ("source_family_id", "campaign_id", "physical_cell_id"):
        if result[column].isna().any() or (
            result[column].astype(str).str.strip() == ""
        ).any():
            raise EarlyCycleRobustnessReportError(f"{column} cannot be empty")
        result[column] = result[column].astype(str)
        if not result[column].str.startswith("SYNTHETIC_").all():
            raise EarlyCycleRobustnessReportError(
                "synthetic robustness reporting requires SYNTHETIC_ identities"
            )
    result["prefix_p"] = pd.to_numeric(result["prefix_p"], errors="coerce")
    result["model_seed"] = pd.to_numeric(result["model_seed"], errors="coerce")
    result["robustness_seed"] = pd.to_numeric(
        result["robustness_seed"], errors="coerce"
    )
    if set(result["prefix_p"].dropna().astype(int)) != {50, 100} or not result[
        "prefix_p"
    ].isin({50, 100}).all():
        raise EarlyCycleRobustnessReportError(
            "robustness reporting requires p50 and p100"
        )
    if set(result["model_seed"].dropna().astype(int)) != set(
        FROZEN_MODEL_SEEDS
    ) or not result["model_seed"].isin(FROZEN_MODEL_SEEDS).all():
        raise EarlyCycleRobustnessReportError("robustness model seeds changed")
    if set(result["robustness_seed"].dropna().astype(int)) != set(
        FROZEN_ROBUSTNESS_SEEDS
    ) or not result["robustness_seed"].isin(FROZEN_ROBUSTNESS_SEEDS).all():
        raise EarlyCycleRobustnessReportError("robustness perturbation seeds changed")
    result["prefix_p"] = result["prefix_p"].astype(int)
    result["model_seed"] = result["model_seed"].astype(int)
    result["robustness_seed"] = result["robustness_seed"].astype(int)
    result["scenario_id"] = result["scenario_id"].astype(str)
    if set(result["scenario_id"]) != set(ROBUSTNESS_SCENARIOS):
        raise EarlyCycleRobustnessReportError("robustness scenario inventory changed")
    result["perturbed_prefix_valid"] = _parse_boolean(
        result["perturbed_prefix_valid"], name="perturbed_prefix_valid"
    )
    key = [
        "source_family_id",
        "campaign_id",
        "physical_cell_id",
        "prefix_p",
        "model_seed",
        "robustness_seed",
        "scenario_id",
    ]
    if result.duplicated(key).any():
        raise EarlyCycleRobustnessReportError(
            "robustness prediction identities are duplicated"
        )
    numeric = [
        "predicted_l80_cycle",
        "lower_l80_cycle",
        "upper_l80_cycle",
        "joint_risk_score",
    ]
    for column in numeric:
        result[column] = pd.to_numeric(result[column], errors="coerce")
    valid = result["perturbed_prefix_valid"]
    invalid = ~valid
    if not np.isfinite(result.loc[valid, numeric].to_numpy(dtype=float)).all():
        raise EarlyCycleRobustnessReportError(
            "valid robustness predictions contain non-finite values"
        )
    if result.loc[invalid, numeric].notna().any().any():
        raise EarlyCycleRobustnessReportError(
            "invalid perturbed prefixes cannot carry predictions"
        )
    if (
        (result.loc[valid, "lower_l80_cycle"] <= 0).any()
        or (
            result.loc[valid, "lower_l80_cycle"]
            > result.loc[valid, "predicted_l80_cycle"]
        ).any()
        or (
            result.loc[valid, "predicted_l80_cycle"]
            > result.loc[valid, "upper_l80_cycle"]
        ).any()
        or not result.loc[valid, "joint_risk_score"].between(0, 1).all()
    ):
        raise EarlyCycleRobustnessReportError(
            "valid robustness prediction or interval contract changed"
        )
    result["decision"] = result["decision"].astype(str)
    if not result.loc[valid, "decision"].isin({"accept", "abstain"}).all() or not (
        result.loc[invalid, "decision"] == "not_estimable_invalid_prefix"
    ).all():
        raise EarlyCycleRobustnessReportError("robustness decision contract changed")
    baseline = result[result["scenario_id"] == "baseline_unperturbed"]
    if not baseline["perturbed_prefix_valid"].all():
        raise EarlyCycleRobustnessReportError(
            "unperturbed robustness baseline must be valid"
        )
    cell_unit = [
        "source_family_id",
        "campaign_id",
        "physical_cell_id",
        "prefix_p",
    ]
    expected_repetitions = (
        len(FROZEN_MODEL_SEEDS)
        * len(FROZEN_ROBUSTNESS_SEEDS)
        * len(ROBUSTNESS_SCENARIOS)
    )
    repetition_counts = result.groupby(cell_unit).size()
    if (repetition_counts != expected_repetitions).any():
        raise EarlyCycleRobustnessReportError(
            "physical-cell cohort or robustness unit grid changed"
        )
    unit_columns = [
        "source_family_id",
        "campaign_id",
        "prefix_p",
        "model_seed",
        "robustness_seed",
        "scenario_id",
    ]
    cohort_sizes = result.groupby(unit_columns)["physical_cell_id"].nunique()
    campaign_sizes = result.groupby(
        ["source_family_id", "campaign_id", "prefix_p"]
    )["physical_cell_id"].nunique()
    for keys, count in cohort_sizes.items():
        expected_count = int(campaign_sizes.loc[keys[:3]])
        if count != expected_count:
            raise EarlyCycleRobustnessReportError(
                "a robustness unit replaced or dropped physical cells"
            )
    receipts = _validate_receipts(result, prediction_receipt_by_prefix)
    return result.sort_values(key, kind="mergesort").reset_index(drop=True), receipts


def _unit_metrics(unit: pd.DataFrame) -> dict[str, object]:
    invalid_count = int((~unit["perturbed_prefix_valid"]).sum())
    identity = {
        "source_family_id": str(unit["source_family_id"].iloc[0]),
        "campaign_id": str(unit["campaign_id"].iloc[0]),
        "prefix_p": int(unit["prefix_p"].iloc[0]),
        "model_seed": int(unit["model_seed"].iloc[0]),
        "robustness_seed": int(unit["robustness_seed"].iloc[0]),
        "scenario_id": str(unit["scenario_id"].iloc[0]),
    }
    if invalid_count:
        return {
            **identity,
            "status": "not_estimable_invalid_perturbed_prefix",
            "eligible_count": len(unit),
            "observed_event_count": int(unit["event_observed"].sum()),
            "invalid_perturbed_prefix_count": invalid_count,
            "metrics": None,
            "delta_from_same_seed_unperturbed_baseline": None,
        }
    observed = unit[unit["event_observed"]]
    error = absolute_log_lifetime_error(
        observed["l80_cycle"], observed["predicted_l80_cycle"]
    )
    tie_ids = (
        observed["source_family_id"].astype(str)
        + "\0"
        + observed["campaign_id"].astype(str)
        + "\0"
        + observed["physical_cell_id"].astype(str)
    ).tolist()
    curve = selective_risk_curve(
        error,
        observed["joint_risk_score"],
        tie_breakers=hashed_tie_breakers(tie_ids, seed=FROZEN_TIE_BREAK_SEED),
        target_coverage=FROZEN_TARGET_SELECTIVE_COVERAGE,
    )
    metrics = {
        "mean_absolute_log_l80_error": float(np.mean(error)),
        "aurc": float(curve["aurc"]),
        "risk_at_80_percent_selective_coverage": float(
            curve["target_accepted_risk"]
        ),
        "empirical_interval_coverage": float(
            np.mean(
                (observed["l80_cycle"] >= observed["lower_l80_cycle"])
                & (observed["l80_cycle"] <= observed["upper_l80_cycle"])
            )
        ),
        "mean_log_interval_width": float(
            np.mean(
                np.log(
                    observed["upper_l80_cycle"].to_numpy(dtype=float)
                    / observed["lower_l80_cycle"].to_numpy(dtype=float)
                )
            )
        ),
        "abstain_rate": float(np.mean(unit["decision"] == "abstain")),
    }
    return {
        **identity,
        "status": "evaluated_descriptive_sensitivity_only",
        "eligible_count": len(unit),
        "observed_event_count": len(observed),
        "invalid_perturbed_prefix_count": 0,
        "metrics": metrics,
        "delta_from_same_seed_unperturbed_baseline": None,
    }


def _attach_baseline_deltas(
    reports: list[dict[str, object]],
) -> list[dict[str, object]]:
    keys = (
        "source_family_id",
        "campaign_id",
        "prefix_p",
        "model_seed",
        "robustness_seed",
    )
    baseline = {
        tuple(report[key] for key in keys): report
        for report in reports
        if report["scenario_id"] == "baseline_unperturbed"
    }
    for report in reports:
        reference = baseline[tuple(report[key] for key in keys)]
        metrics = report["metrics"]
        reference_metrics = reference["metrics"]
        if metrics is None or reference_metrics is None:
            report["delta_from_same_seed_unperturbed_baseline"] = None
        else:
            report["delta_from_same_seed_unperturbed_baseline"] = {
                metric: float(metrics[metric] - reference_metrics[metric])
                for metric in _METRIC_DIRECTIONS
            }
    return reports


def _campaign_macro_reports(
    campaign_reports: list[dict[str, object]],
) -> list[dict[str, object]]:
    frame = pd.DataFrame(campaign_reports)
    group_columns = ["prefix_p", "model_seed", "robustness_seed", "scenario_id"]
    rows: list[dict[str, object]] = []
    for keys, indices in frame.groupby(group_columns, sort=True).groups.items():
        selected = [campaign_reports[int(index)] for index in indices]
        invalid_count = sum(
            int(report["invalid_perturbed_prefix_count"]) for report in selected
        )
        estimable = all(report["metrics"] is not None for report in selected)
        metrics = None
        deltas = None
        worst_campaign = None
        if estimable:
            metrics = {
                metric: float(
                    np.mean([report["metrics"][metric] for report in selected])
                )
                for metric in _METRIC_DIRECTIONS
            }
            deltas = {
                metric: float(
                    np.mean(
                        [
                            report["delta_from_same_seed_unperturbed_baseline"][
                                metric
                            ]
                            for report in selected
                        ]
                    )
                )
                for metric in _METRIC_DIRECTIONS
            }
            worst_campaign = {}
            for metric, direction in _METRIC_DIRECTIONS.items():
                chosen = (
                    max(selected, key=lambda report: report["metrics"][metric])
                    if direction == "higher_is_worse"
                    else min(selected, key=lambda report: report["metrics"][metric])
                )
                worst_campaign[metric] = {
                    "source_family_id": chosen["source_family_id"],
                    "campaign_id": chosen["campaign_id"],
                    "value": float(chosen["metrics"][metric]),
                    "direction": direction,
                }
        rows.append(
            {
                "prefix_p": int(keys[0]),
                "model_seed": int(keys[1]),
                "robustness_seed": int(keys[2]),
                "scenario_id": str(keys[3]),
                "status": (
                    "evaluated_campaign_macro"
                    if estimable
                    else "not_estimable_incomplete_campaign_grid"
                ),
                "campaign_count": len(selected),
                "invalid_perturbed_prefix_count": invalid_count,
                "campaign_macro_metrics": metrics,
                "campaign_macro_delta_from_baseline": deltas,
                "worst_campaign_by_metric": worst_campaign,
            }
        )
    return rows


def _seed_summaries(
    macro_reports: list[dict[str, object]],
) -> list[dict[str, object]]:
    frame = pd.DataFrame(macro_reports)
    rows: list[dict[str, object]] = []
    expected_seed_units = len(FROZEN_MODEL_SEEDS) * len(FROZEN_ROBUSTNESS_SEEDS)
    for keys, indices in frame.groupby(["prefix_p", "scenario_id"], sort=True).groups.items():
        selected = [macro_reports[int(index)] for index in indices]
        complete = len(selected) == expected_seed_units and all(
            report["campaign_macro_metrics"] is not None for report in selected
        )
        summary = None
        delta_summary = None
        if complete:
            summary = {}
            delta_summary = {}
            for metric, direction in _METRIC_DIRECTIONS.items():
                values = np.asarray(
                    [report["campaign_macro_metrics"][metric] for report in selected],
                    dtype=float,
                )
                deltas = np.asarray(
                    [
                        report["campaign_macro_delta_from_baseline"][metric]
                        for report in selected
                    ],
                    dtype=float,
                )
                summary[metric] = {
                    "mean": float(np.mean(values)),
                    "median": float(np.median(values)),
                    "worst": float(
                        np.max(values)
                        if direction == "higher_is_worse"
                        else np.min(values)
                    ),
                    "worst_direction": direction,
                }
                delta_summary[metric] = {
                    "mean": float(np.mean(deltas)),
                    "median": float(np.median(deltas)),
                    "minimum": float(np.min(deltas)),
                    "maximum": float(np.max(deltas)),
                }
        rows.append(
            {
                "prefix_p": int(keys[0]),
                "scenario_id": str(keys[1]),
                "status": (
                    "evaluated_all_frozen_seed_units"
                    if complete
                    else "not_estimable_incomplete_seed_grid"
                ),
                "expected_model_by_robustness_seed_units": expected_seed_units,
                "received_seed_units": len(selected),
                "invalid_perturbed_prefix_count": sum(
                    int(report["invalid_perturbed_prefix_count"])
                    for report in selected
                ),
                "frozen_seed_metric_summary": summary,
                "frozen_seed_delta_from_baseline_summary": delta_summary,
            }
        )
    return rows


def evaluate_robustness_sensitivity(
    robustness_prediction_rows: pd.DataFrame,
    outcome_rows: pd.DataFrame,
    *,
    prediction_receipt_by_prefix: Mapping[int, Mapping[str, object]],
    execution_scope: str,
) -> dict[str, object]:
    """Report fixed-pipeline sensitivity; no binary robustness claim is allowed."""
    predictions, receipts = _validate_predictions(
        robustness_prediction_rows,
        execution_scope=execution_scope,
        prediction_receipt_by_prefix=prediction_receipt_by_prefix,
    )
    try:
        outcomes = _validate_outcome_rows(
            outcome_rows, execution_scope=execution_scope
        )
    except H1AnalysisError as exc:
        raise EarlyCycleRobustnessReportError(
            str(exc).replace("H1", "robustness")
        ) from exc
    identity = ["source_family_id", "campaign_id", "physical_cell_id", "prefix_p"]
    prediction_identities = set(
        predictions.loc[:, identity].drop_duplicates().itertuples(
            index=False, name=None
        )
    )
    outcome_identities = set(
        outcomes.loc[:, identity].itertuples(index=False, name=None)
    )
    if prediction_identities != outcome_identities:
        raise EarlyCycleRobustnessReportError(
            "robustness prediction and outcome identity sets differ"
        )
    joined = predictions.merge(
        outcomes,
        on=identity,
        how="inner",
        validate="many_to_one",
        sort=False,
    )
    campaign_reports = _attach_baseline_deltas(
        [
            _unit_metrics(unit)
            for _, unit in joined.groupby(
                [
                    "source_family_id",
                    "campaign_id",
                    "prefix_p",
                    "model_seed",
                    "robustness_seed",
                    "scenario_id",
                ],
                sort=True,
            )
        ]
    )
    macro_reports = _campaign_macro_reports(campaign_reports)
    seed_summaries = _seed_summaries(macro_reports)
    payload: dict[str, object] = {
        "schema_version": ROBUSTNESS_REPORT_SCHEMA_VERSION,
        "execution_scope": execution_scope,
        "analysis_role": "descriptive_target_prefix_sensitivity_only",
        "primary_landmarks": [50, 100],
        "scenario_ids": list(ROBUSTNESS_SCENARIOS),
        "model_seeds": list(FROZEN_MODEL_SEEDS),
        "robustness_seeds": list(FROZEN_ROBUSTNESS_SEEDS),
        "metric_directions": dict(_METRIC_DIRECTIONS),
        "campaign_unit_reports": campaign_reports,
        "campaign_macro_seed_unit_reports": macro_reports,
        "frozen_seed_summaries": seed_summaries,
        "prediction_receipts": {str(key): value for key, value in receipts.items()},
        "binary_robustness_success_claim_defined": False,
        "can_rescue_failed_h1_or_h2": False,
        "assertions": {
            "target_labels_used_to_build_predictions": False,
            "prediction_hashes_checked_before_outcome_validation": True,
            "source_training_perturbed": False,
            "model_refit_or_reselection_performed": False,
            "score_weight_or_threshold_reselected": False,
            "physical_cell_cohort_replaced": False,
            "right_censored_rows_point_scored": False,
            "real_robustness_executed": False,
        },
    }
    return {**payload, "report_content_sha256": canonical_json_sha256(payload)}
