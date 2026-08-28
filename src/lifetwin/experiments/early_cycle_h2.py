from __future__ import annotations

import hashlib
import math
from pathlib import Path
import re
from typing import Mapping

import numpy as np
import pandas as pd

from lifetwin.data.integrity import canonical_json_sha256
from lifetwin.evaluation.selective import (
    absolute_log_lifetime_error,
    hashed_tie_breakers,
    random_rejection_reference,
    selective_risk_curve,
)
from lifetwin.experiments.early_cycle_h1 import (
    FROZEN_BOOTSTRAP_RESAMPLES,
    FROZEN_BOOTSTRAP_SEED,
    FROZEN_MODEL_SEEDS,
    FROZEN_TIE_BREAK_SEED,
    H1_OUTCOME_COLUMNS,
    H1AnalysisError,
    _sha256_file,
    _validate_outcome_rows,
)
from lifetwin.experiments.early_cycle_scores import simplex_weight_grid


H2_SCHEMA_VERSION = "lifetwin.early_cycle_h2_development_analysis.v0.2"
FROZEN_RANDOM_REJECTION_SEED = 2026082381
FROZEN_RANDOM_REJECTION_PERMUTATIONS = 1000
FROZEN_TARGET_SELECTIVE_COVERAGE = 0.8
H2_METHOD_SCORE_COLUMNS = {
    "ambiguity_only": "ambiguity_percentile",
    "domain_only": "domain_percentile",
    "uncertainty_only": "uncertainty_percentile",
    "joint_ambiguity_domain_uncertainty": "joint_risk_score",
}
H2_SINGLE_METHOD_IDS = (
    "ambiguity_only",
    "domain_only",
    "uncertainty_only",
)
H2_JOINT_METHOD_ID = "joint_ambiguity_domain_uncertainty"
H2_SCORE_COLUMNS = (
    "source_family_id",
    "campaign_id",
    "physical_cell_id",
    "prefix_p",
    "model_seed",
    "predicted_l80_cycle",
    "ambiguity_percentile",
    "domain_percentile",
    "uncertainty_percentile",
    "joint_risk_score",
)
H2_THRESHOLD_COLUMNS = (
    "source_family_id",
    "prefix_p",
    "model_seed",
    "method_id",
    "source_threshold",
    "source_score_count",
    "source_realized_coverage",
    "target_row_count_received",
)
H2_OUTCOME_COLUMNS = H1_OUTCOME_COLUMNS
_SHA256 = re.compile(r"^[0-9a-f]{64}$")


class H2AnalysisError(ValueError):
    """Raised when H2 violates the frozen development-only comparison."""


def _preflight_scope(
    execution_scope: str,
    authorization_receipt: Mapping[str, str] | None,
) -> str:
    if execution_scope == "synthetic_test":
        return "SYNTHETIC_H2_ONLY"
    if execution_scope != "authorized_development_analysis":
        raise H2AnalysisError("unsupported H2 execution scope")
    required = {
        "authorization_id",
        "authorization_file_sha256",
        "authorization_content_sha256",
        "protocol_freeze_record_sha256",
        "analysis_code_supplement_lock_file_sha256",
    }
    if authorization_receipt is None or set(authorization_receipt) != required:
        raise H2AnalysisError(
            "authorized H2 requires an exact receipt before outcome rows are read"
        )
    if not str(authorization_receipt["authorization_id"]).strip():
        raise H2AnalysisError("H2 authorization ID cannot be empty")
    for field in required - {"authorization_id"}:
        if not _SHA256.fullmatch(str(authorization_receipt[field])):
            raise H2AnalysisError(f"{field} is not a SHA-256 digest")
    workspace = Path(__file__).resolve().parents[3]
    frozen_bindings = {
        "protocol_freeze_record_sha256": workspace
        / "research"
        / "early_cycle_shift"
        / "PROTOCOL_FREEZE_RECORD_V1_20260823.json",
        "analysis_code_supplement_lock_file_sha256": workspace
        / "research"
        / "early_cycle_shift"
        / "ANALYSIS_CODE_SUPPLEMENT_LOCK_V2_20260823.json",
    }
    for field, artifact in frozen_bindings.items():
        if not artifact.is_file() or authorization_receipt[field] != _sha256_file(
            artifact
        ):
            raise H2AnalysisError(f"H2 authorization binding changed: {field}")
    return str(authorization_receipt["authorization_id"])


def h2_score_table_content_sha256(
    score_rows: pd.DataFrame, *, prefix_p: int
) -> str:
    if tuple(score_rows.columns) != H2_SCORE_COLUMNS:
        raise H2AnalysisError("H2 score columns changed")
    selected = score_rows[score_rows["prefix_p"] == prefix_p].copy()
    selected = selected.sort_values(
        [
            "source_family_id",
            "campaign_id",
            "physical_cell_id",
            "prefix_p",
            "model_seed",
        ],
        kind="mergesort",
    )
    return canonical_json_sha256(selected.to_dict(orient="records"))


def h2_threshold_table_content_sha256(
    threshold_rows: pd.DataFrame, *, prefix_p: int
) -> str:
    if tuple(threshold_rows.columns) != H2_THRESHOLD_COLUMNS:
        raise H2AnalysisError("H2 threshold columns changed")
    selected = threshold_rows[threshold_rows["prefix_p"] == prefix_p].copy()
    selected = selected.sort_values(
        ["source_family_id", "prefix_p", "model_seed", "method_id"],
        kind="mergesort",
    )
    return canonical_json_sha256(selected.to_dict(orient="records"))


def _validate_threshold_rows(
    frame: pd.DataFrame,
    *,
    execution_scope: str,
) -> pd.DataFrame:
    if tuple(frame.columns) != H2_THRESHOLD_COLUMNS:
        raise H2AnalysisError("H2 threshold columns changed")
    result = frame.copy()
    if result["source_family_id"].isna().any() or (
        result["source_family_id"].astype(str).str.strip() == ""
    ).any():
        raise H2AnalysisError("H2 threshold family IDs must be non-empty")
    result["source_family_id"] = result["source_family_id"].astype(str)
    if execution_scope == "synthetic_test" and not result[
        "source_family_id"
    ].str.startswith("SYNTHETIC_").all():
        raise H2AnalysisError("synthetic H2 thresholds require SYNTHETIC_ families")
    result["prefix_p"] = pd.to_numeric(result["prefix_p"], errors="coerce")
    result["model_seed"] = pd.to_numeric(result["model_seed"], errors="coerce")
    if set(result["prefix_p"].dropna().astype(int)) != {50, 100} or not result[
        "prefix_p"
    ].isin({50, 100}).all():
        raise H2AnalysisError("H2 thresholds require exactly p50 and p100")
    if set(result["model_seed"].dropna().astype(int)) != set(
        FROZEN_MODEL_SEEDS
    ) or not result["model_seed"].isin(FROZEN_MODEL_SEEDS).all():
        raise H2AnalysisError("H2 threshold model seeds changed")
    result["prefix_p"] = result["prefix_p"].astype(int)
    result["model_seed"] = result["model_seed"].astype(int)
    result["method_id"] = result["method_id"].astype(str)
    if set(result["method_id"]) != set(H2_METHOD_SCORE_COLUMNS):
        raise H2AnalysisError("H2 threshold method inventory changed")
    key = ["source_family_id", "prefix_p", "model_seed", "method_id"]
    if result.duplicated(key).any():
        raise H2AnalysisError("H2 source threshold identities are duplicated")
    result["source_threshold"] = pd.to_numeric(
        result["source_threshold"], errors="coerce"
    )
    if not np.isfinite(
        result["source_threshold"].to_numpy(dtype=float)
    ).all() or not result["source_threshold"].between(0, 1).all():
        raise H2AnalysisError("H2 source thresholds must lie in [0, 1]")
    result["source_score_count"] = pd.to_numeric(
        result["source_score_count"], errors="coerce"
    )
    if (
        result["source_score_count"].isna().any()
        or (result["source_score_count"] % 1 != 0).any()
        or (result["source_score_count"] < 25).any()
    ):
        raise H2AnalysisError("H2 source threshold score count is below 25")
    result["source_score_count"] = result["source_score_count"].astype(int)
    result["source_realized_coverage"] = pd.to_numeric(
        result["source_realized_coverage"], errors="coerce"
    )
    if not np.isfinite(
        result["source_realized_coverage"].to_numpy(dtype=float)
    ).all() or not result["source_realized_coverage"].between(0, 1).all():
        raise H2AnalysisError("H2 source realized coverage must lie in [0, 1]")
    result["target_row_count_received"] = pd.to_numeric(
        result["target_row_count_received"], errors="coerce"
    )
    if not (result["target_row_count_received"] == 0).all():
        raise H2AnalysisError("H2 source threshold builder received target rows")
    result["target_row_count_received"] = 0
    return result.sort_values(key, kind="mergesort").reset_index(drop=True)


def _validate_joint_weights(value: object) -> tuple[float, float, float]:
    if not isinstance(value, (list, tuple)) or len(value) != 3:
        raise H2AnalysisError("H2 joint weights changed")
    if any(isinstance(item, bool) for item in value):
        raise H2AnalysisError("H2 joint weights must be numeric")
    try:
        weights = tuple(float(item) for item in value)
    except (TypeError, ValueError) as exc:
        raise H2AnalysisError("H2 joint weights must be numeric") from exc
    if weights not in simplex_weight_grid():
        raise H2AnalysisError("H2 joint weights are outside the frozen simplex grid")
    return weights  # type: ignore[return-value]


def _validate_score_rows(
    frame: pd.DataFrame,
    *,
    execution_scope: str,
    score_receipt_by_prefix: Mapping[int, Mapping[str, object]],
) -> tuple[pd.DataFrame, dict[int, dict[str, object]]]:
    if tuple(frame.columns) != H2_SCORE_COLUMNS:
        raise H2AnalysisError("H2 score columns changed")
    result = frame.copy()
    for column in ("source_family_id", "campaign_id", "physical_cell_id"):
        if result[column].isna().any() or (
            result[column].astype(str).str.strip() == ""
        ).any():
            raise H2AnalysisError(f"score {column} must be non-empty")
        result[column] = result[column].astype(str)
        if execution_scope == "synthetic_test" and not result[column].str.startswith(
            "SYNTHETIC_"
        ).all():
            raise H2AnalysisError("synthetic H2 accepts only SYNTHETIC_ identities")
    result["prefix_p"] = pd.to_numeric(result["prefix_p"], errors="coerce")
    result["model_seed"] = pd.to_numeric(result["model_seed"], errors="coerce")
    if set(result["prefix_p"].dropna().astype(int)) != {50, 100} or not result[
        "prefix_p"
    ].isin({50, 100}).all():
        raise H2AnalysisError("H2 scores require exactly p50 and p100")
    if set(result["model_seed"].dropna().astype(int)) != set(
        FROZEN_MODEL_SEEDS
    ) or not result["model_seed"].isin(FROZEN_MODEL_SEEDS).all():
        raise H2AnalysisError("H2 model seeds changed")
    result["prefix_p"] = result["prefix_p"].astype(int)
    result["model_seed"] = result["model_seed"].astype(int)
    key = [
        "source_family_id",
        "campaign_id",
        "physical_cell_id",
        "prefix_p",
        "model_seed",
    ]
    if result.duplicated(key).any():
        raise H2AnalysisError("H2 score identities are duplicated")
    result["predicted_l80_cycle"] = pd.to_numeric(
        result["predicted_l80_cycle"], errors="coerce"
    )
    if (
        not np.isfinite(result["predicted_l80_cycle"].to_numpy(dtype=float)).all()
        or (result["predicted_l80_cycle"] <= result["prefix_p"]).any()
    ):
        raise H2AnalysisError("H2 predictions are invalid")
    for column in H2_METHOD_SCORE_COLUMNS.values():
        result[column] = pd.to_numeric(result[column], errors="coerce")
        if not np.isfinite(result[column].to_numpy(dtype=float)).all() or not result[
            column
        ].between(0, 1).all():
            raise H2AnalysisError(f"{column} must lie in [0, 1]")
    seed_coverage = result.groupby(key[:-1])["model_seed"].nunique()
    if (seed_coverage != len(FROZEN_MODEL_SEEDS)).any():
        raise H2AnalysisError("H2 score seed coverage changed")
    if set(score_receipt_by_prefix) != {50, 100}:
        raise H2AnalysisError("H2 score receipt inventory changed")
    required_receipt = {
        "score_configuration_sha256",
        "risk_score_table_content_sha256",
        "joint_weights",
        "source_threshold_table_content_sha256",
        "target_label_count_received",
        "score_frozen_before_label_join",
    }
    normalized_receipts: dict[int, dict[str, object]] = {}
    for prefix in (50, 100):
        receipt = score_receipt_by_prefix[prefix]
        if set(receipt) != required_receipt:
            raise H2AnalysisError("H2 score receipt fields changed")
        if not _SHA256.fullmatch(str(receipt["score_configuration_sha256"])):
            raise H2AnalysisError("H2 score configuration hash is invalid")
        if receipt["target_label_count_received"] != 0:
            raise H2AnalysisError("H2 score builder received target labels")
        if receipt["score_frozen_before_label_join"] is not True:
            raise H2AnalysisError("H2 scores were not frozen before label join")
        weights = _validate_joint_weights(receipt["joint_weights"])
        if not _SHA256.fullmatch(
            str(receipt["source_threshold_table_content_sha256"])
        ):
            raise H2AnalysisError("H2 source threshold table hash is invalid")
        observed_hash = h2_score_table_content_sha256(result, prefix_p=prefix)
        if receipt["risk_score_table_content_sha256"] != observed_hash:
            raise H2AnalysisError("frozen H2 risk score table hash changed")
        selected = result[result["prefix_p"] == prefix]
        expected_joint = (
            weights[0] * selected["ambiguity_percentile"].to_numpy(dtype=float)
            + weights[1] * selected["domain_percentile"].to_numpy(dtype=float)
            + weights[2]
            * selected["uncertainty_percentile"].to_numpy(dtype=float)
        )
        if not np.allclose(
            expected_joint,
            selected["joint_risk_score"].to_numpy(dtype=float),
            rtol=0,
            atol=1e-12,
        ):
            raise H2AnalysisError("H2 joint score differs from frozen component weights")
        normalized_receipts[prefix] = {
            **dict(receipt),
            "joint_weights": list(weights),
        }
    return (
        result.sort_values(key, kind="mergesort").reset_index(drop=True),
        normalized_receipts,
    )


def _derived_random_seed(*, family_id: str, campaign_id: str, prefix_p: int, model_seed: int) -> int:
    identity = (
        f"{FROZEN_RANDOM_REJECTION_SEED}\0{family_id}\0{campaign_id}"
        f"\0{prefix_p}\0{model_seed}"
    )
    return int.from_bytes(hashlib.sha256(identity.encode()).digest()[:4], "big")


def _compact_curve(curve: Mapping[str, object]) -> dict[str, object]:
    return {
        "aurc": float(curve["aurc"]),
        "target_coverage_requested": float(curve["target_coverage_requested"]),
        "target_accepted_count": int(curve["target_accepted_count"]),
        "target_coverage_realized": float(curve["target_coverage_realized"]),
        "target_accepted_risk": float(curve["target_accepted_risk"]),
        "full_coverage_risk": float(curve["full_coverage_risk"]),
        "risk_score_tie_count": int(curve["risk_score_tie_count"]),
    }


def _unit_report(
    unit: pd.DataFrame,
    *,
    thresholds: Mapping[str, Mapping[str, float | int]],
) -> dict[str, object]:
    observed = unit[unit["event_observed"]].reset_index(drop=True)
    error = absolute_log_lifetime_error(
        observed["l80_cycle"], observed["predicted_l80_cycle"]
    )
    identities = (
        observed["source_family_id"].astype(str)
        + "\0"
        + observed["campaign_id"].astype(str)
        + "\0"
        + observed["physical_cell_id"].astype(str)
    ).tolist()
    tie = hashed_tie_breakers(identities, seed=FROZEN_TIE_BREAK_SEED)
    ranked: dict[str, object] = {}
    fixed_threshold: dict[str, object] = {}
    for method_id, score_column in H2_METHOD_SCORE_COLUMNS.items():
        ranked[method_id] = _compact_curve(
            selective_risk_curve(
                error,
                observed[score_column],
                tie_breakers=tie,
                target_coverage=FROZEN_TARGET_SELECTIVE_COVERAGE,
            )
        )
        threshold = float(thresholds[method_id]["source_threshold"])
        accepted_all = unit[score_column] <= threshold
        accepted_observed = observed[score_column] <= threshold
        accepted_error = error[accepted_observed.to_numpy(dtype=bool)]
        fixed_threshold[method_id] = {
            "source_threshold": threshold,
            "source_score_count": int(
                thresholds[method_id]["source_score_count"]
            ),
            "source_realized_coverage": float(
                thresholds[method_id]["source_realized_coverage"]
            ),
            "eligible_count": len(unit),
            "accepted_count_all_eligible": int(accepted_all.sum()),
            "coverage_all_eligible": float(accepted_all.mean()),
            "observed_event_count": len(observed),
            "accepted_observed_event_count": int(accepted_observed.sum()),
            "coverage_observed_complete_cases": float(accepted_observed.mean()),
            "accepted_risk_observed_complete_cases": (
                float(np.mean(accepted_error)) if len(accepted_error) else None
            ),
        }
    family_id = str(unit["source_family_id"].iloc[0])
    campaign_id = str(unit["campaign_id"].iloc[0])
    prefix_p = int(unit["prefix_p"].iloc[0])
    model_seed = int(unit["model_seed"].iloc[0])
    random_seed = _derived_random_seed(
        family_id=family_id,
        campaign_id=campaign_id,
        prefix_p=prefix_p,
        model_seed=model_seed,
    )
    return {
        "source_family_id": family_id,
        "campaign_id": campaign_id,
        "prefix_p": prefix_p,
        "model_seed": model_seed,
        "eligible_count": len(unit),
        "observed_event_count": len(observed),
        "right_censored_count": int(unit["is_right_censored"].sum()),
        "no_rejection_full_coverage_risk": float(np.mean(error)),
        "target_unlabeled_batch_ranking_observed_complete_case_diagnostic": ranked,
        "source_threshold_actions_frozen_before_target_outcomes": fixed_threshold,
        "random_rejection_observed_complete_case_reference": (
            random_rejection_reference(
                error,
                n_permutations=FROZEN_RANDOM_REJECTION_PERMUTATIONS,
                random_seed=random_seed,
                target_coverage=FROZEN_TARGET_SELECTIVE_COVERAGE,
            )
        ),
    }


def _aggregate_unit_reports(unit_reports: list[dict[str, object]]) -> dict[str, object]:
    method_reports: dict[str, object] = {}
    for method_id in H2_METHOD_SCORE_COLUMNS:
        seed_reports: list[dict[str, object]] = []
        for seed in FROZEN_MODEL_SEEDS:
            selected = [row for row in unit_reports if row["model_seed"] == seed]
            ranked = [
                row[
                    "target_unlabeled_batch_ranking_observed_complete_case_diagnostic"
                ][method_id]
                for row in selected
            ]
            threshold = [
                row["source_threshold_actions_frozen_before_target_outcomes"][
                    method_id
                ]
                for row in selected
            ]
            estimable_threshold_risk = [
                row["accepted_risk_observed_complete_cases"]
                for row in threshold
                if row["accepted_risk_observed_complete_cases"] is not None
            ]
            seed_reports.append(
                {
                    "model_seed": seed,
                    "campaign_count": len(selected),
                    "campaign_macro_aurc": float(
                        np.mean([row["aurc"] for row in ranked])
                    ),
                    "campaign_macro_80_percent_risk": float(
                        np.mean([row["target_accepted_risk"] for row in ranked])
                    ),
                    "worst_campaign_aurc": float(
                        np.max([row["aurc"] for row in ranked])
                    ),
                    "worst_campaign_80_percent_risk": float(
                        np.max([row["target_accepted_risk"] for row in ranked])
                    ),
                    "source_threshold_campaign_macro_eligible_coverage": float(
                        np.mean([row["coverage_all_eligible"] for row in threshold])
                    ),
                    "source_threshold_campaign_macro_observed_risk": (
                        float(np.mean(estimable_threshold_risk))
                        if len(estimable_threshold_risk) == len(threshold)
                        else None
                    ),
                }
            )
        method_reports[method_id] = {
            "seed_reports": seed_reports,
            "median_seed_campaign_macro_aurc": float(
                np.median([row["campaign_macro_aurc"] for row in seed_reports])
            ),
            "median_seed_campaign_macro_80_percent_risk": float(
                np.median(
                    [row["campaign_macro_80_percent_risk"] for row in seed_reports]
                )
            ),
            "worst_unit_aurc": float(
                np.max([row["worst_campaign_aurc"] for row in seed_reports])
            ),
            "worst_unit_80_percent_risk": float(
                np.max(
                    [row["worst_campaign_80_percent_risk"] for row in seed_reports]
                )
            ),
        }
    no_rejection_seed_macro = []
    random_seed_macro: list[dict[str, float | int]] = []
    for seed in FROZEN_MODEL_SEEDS:
        selected = [row for row in unit_reports if row["model_seed"] == seed]
        no_rejection_seed_macro.append(
            {
                "model_seed": seed,
                "campaign_macro_full_coverage_risk": float(
                    np.mean(
                        [row["no_rejection_full_coverage_risk"] for row in selected]
                    )
                ),
            }
        )
        random_seed_macro.append(
            {
                "model_seed": seed,
                "campaign_macro_random_mean_aurc": float(
                    np.mean(
                        [
                            row["random_rejection_observed_complete_case_reference"][
                                "aurc"
                            ]["mean"]
                            for row in selected
                        ]
                    )
                ),
                "campaign_macro_random_mean_80_percent_risk": float(
                    np.mean(
                        [
                            row["random_rejection_observed_complete_case_reference"][
                                "target_accepted_risk"
                            ]["mean"]
                            for row in selected
                        ]
                    )
                ),
            }
        )
    joint = method_reports[H2_JOINT_METHOD_ID]
    comparisons: dict[str, object] = {}
    for baseline_id in H2_SINGLE_METHOD_IDS:
        baseline = method_reports[baseline_id]
        comparisons[baseline_id] = {
            "joint_minus_baseline_median_seed_campaign_macro_aurc": float(
                joint["median_seed_campaign_macro_aurc"]
                - baseline["median_seed_campaign_macro_aurc"]
            ),
            "joint_minus_baseline_median_seed_campaign_macro_80_percent_risk": (
                float(
                    joint["median_seed_campaign_macro_80_percent_risk"]
                    - baseline["median_seed_campaign_macro_80_percent_risk"]
                )
            ),
            "negative_delta_favors_joint": True,
        }
    return {
        "method_reports": method_reports,
        "no_rejection_seed_campaign_macro_reports": no_rejection_seed_macro,
        "random_rejection_seed_campaign_macro_reports": random_seed_macro,
        "joint_vs_single_point_comparisons": comparisons,
    }


def _sampled_curves(
    error: np.ndarray,
    score: np.ndarray,
    tie: np.ndarray,
    draws: np.ndarray,
) -> tuple[np.ndarray, np.ndarray]:
    sampled_error = error[draws]
    sampled_score = score[draws]
    sampled_tie = tie[draws]
    draw_position = np.broadcast_to(np.arange(draws.shape[1]), draws.shape)
    order = np.lexsort(
        (draw_position, sampled_tie, sampled_score), axis=1
    )
    cumulative_risk = np.cumsum(
        np.take_along_axis(sampled_error, order, axis=1), axis=1
    ) / np.arange(1, draws.shape[1] + 1)
    target_count = max(
        1, math.floor(FROZEN_TARGET_SELECTIVE_COVERAGE * draws.shape[1])
    )
    return np.mean(cumulative_risk, axis=1), cumulative_risk[:, target_count - 1]


def _paired_bootstrap(observed: pd.DataFrame) -> dict[str, object]:
    campaign_keys = list(
        observed.loc[:, ["source_family_id", "campaign_id"]]
        .drop_duplicates()
        .itertuples(index=False, name=None)
    )
    unit_arrays: dict[tuple[str, str, int], dict[str, np.ndarray]] = {}
    for family_id, campaign_id in campaign_keys:
        reference_ids: tuple[str, ...] | None = None
        for seed in FROZEN_MODEL_SEEDS:
            unit = observed[
                (observed["source_family_id"] == family_id)
                & (observed["campaign_id"] == campaign_id)
                & (observed["model_seed"] == seed)
            ].sort_values("physical_cell_id", kind="mergesort")
            identities = tuple(unit["physical_cell_id"].astype(str))
            if reference_ids is None:
                reference_ids = identities
            elif identities != reference_ids:
                raise H2AnalysisError("H2 bootstrap physical-cell order differs by seed")
            arrays = {
                "error": absolute_log_lifetime_error(
                    unit["l80_cycle"], unit["predicted_l80_cycle"]
                ),
                "tie": hashed_tie_breakers(
                    [f"{family_id}\0{campaign_id}\0{item}" for item in identities],
                    seed=FROZEN_TIE_BREAK_SEED,
                ),
            }
            for method_id, column in H2_METHOD_SCORE_COLUMNS.items():
                arrays[method_id] = unit[column].to_numpy(dtype=float)
            unit_arrays[(family_id, campaign_id, seed)] = arrays
    rng = np.random.default_rng(FROZEN_BOOTSTRAP_SEED)
    campaign_draws = {
        key: rng.integers(
            0,
            len(unit_arrays[(*key, FROZEN_MODEL_SEEDS[0])]["error"]),
            size=(
                FROZEN_BOOTSTRAP_RESAMPLES,
                len(unit_arrays[(*key, FROZEN_MODEL_SEEDS[0])]["error"]),
            ),
        )
        for key in campaign_keys
    }
    unit_deltas = {
        baseline_id: {
            "aurc": np.empty(
                (
                    len(FROZEN_MODEL_SEEDS),
                    len(campaign_keys),
                    FROZEN_BOOTSTRAP_RESAMPLES,
                ),
                dtype=float,
            ),
            "risk_80": np.empty(
                (
                    len(FROZEN_MODEL_SEEDS),
                    len(campaign_keys),
                    FROZEN_BOOTSTRAP_RESAMPLES,
                ),
                dtype=float,
            ),
        }
        for baseline_id in H2_SINGLE_METHOD_IDS
    }
    for seed_index, seed in enumerate(FROZEN_MODEL_SEEDS):
        for campaign_index, (family_id, campaign_id) in enumerate(campaign_keys):
            arrays = unit_arrays[(family_id, campaign_id, seed)]
            draws = campaign_draws[(family_id, campaign_id)]
            joint_aurc, joint_risk = _sampled_curves(
                arrays["error"],
                arrays[H2_JOINT_METHOD_ID],
                arrays["tie"],
                draws,
            )
            for baseline_id in H2_SINGLE_METHOD_IDS:
                baseline_aurc, baseline_risk = _sampled_curves(
                    arrays["error"],
                    arrays[baseline_id],
                    arrays["tie"],
                    draws,
                )
                unit_deltas[baseline_id]["aurc"][seed_index, campaign_index] = (
                    joint_aurc - baseline_aurc
                )
                unit_deltas[baseline_id]["risk_80"][
                    seed_index, campaign_index
                ] = joint_risk - baseline_risk
    statistics = {
        baseline_id: {
            metric: np.median(np.mean(values, axis=1), axis=0)
            for metric, values in metrics.items()
        }
        for baseline_id, metrics in unit_deltas.items()
    }

    def interval(values: np.ndarray) -> dict[str, float]:
        return {
            "lower": float(np.quantile(values, 0.025)),
            "median": float(np.quantile(values, 0.5)),
            "upper": float(np.quantile(values, 0.975)),
        }

    return {
        "bootstrap_unit": "physical_cell_within_campaign_paired_across_methods_and_seeds",
        "bootstrap_resamples": FROZEN_BOOTSTRAP_RESAMPLES,
        "bootstrap_seed": FROZEN_BOOTSTRAP_SEED,
        "confidence_level": 0.95,
        "joint_minus_single_method_intervals": {
            baseline_id: {
                "campaign_macro_aurc_delta": interval(
                    statistics[baseline_id]["aurc"]
                ),
                "campaign_macro_80_percent_risk_delta": interval(
                    statistics[baseline_id]["risk_80"]
                ),
                "negative_delta_favors_joint": True,
            }
            for baseline_id in H2_SINGLE_METHOD_IDS
        },
    }


def evaluate_h2_development(
    risk_score_rows: pd.DataFrame,
    source_threshold_rows: pd.DataFrame,
    outcome_rows: pd.DataFrame,
    *,
    score_receipt_by_prefix: Mapping[int, Mapping[str, object]],
    execution_scope: str,
    authorization_receipt: Mapping[str, str] | None = None,
) -> dict[str, object]:
    """Compare frozen H2 methods on development folds, never as confirmation."""
    authorization_id = _preflight_scope(execution_scope, authorization_receipt)
    scores, receipts = _validate_score_rows(
        risk_score_rows,
        execution_scope=execution_scope,
        score_receipt_by_prefix=score_receipt_by_prefix,
    )
    thresholds = _validate_threshold_rows(
        source_threshold_rows, execution_scope=execution_scope
    )
    score_unit_columns = ["source_family_id", "prefix_p", "model_seed"]
    score_units = set(
        scores.loc[:, score_unit_columns]
        .drop_duplicates()
        .itertuples(index=False, name=None)
    )
    threshold_units = set(
        thresholds.loc[:, score_unit_columns]
        .drop_duplicates()
        .itertuples(index=False, name=None)
    )
    if score_units != threshold_units:
        raise H2AnalysisError("H2 score and source-threshold unit sets differ")
    for prefix in (50, 100):
        observed_threshold_hash = h2_threshold_table_content_sha256(
            thresholds, prefix_p=prefix
        )
        if receipts[prefix][
            "source_threshold_table_content_sha256"
        ] != observed_threshold_hash:
            raise H2AnalysisError("frozen H2 source threshold table hash changed")
    try:
        outcomes = _validate_outcome_rows(
            outcome_rows, execution_scope=execution_scope
        )
    except H1AnalysisError as exc:
        raise H2AnalysisError(str(exc).replace("H1", "H2")) from exc
    identity_columns = [
        "source_family_id",
        "campaign_id",
        "physical_cell_id",
        "prefix_p",
    ]
    score_identities = set(
        scores.loc[:, identity_columns].itertuples(index=False, name=None)
    )
    outcome_identities = set(
        outcomes.loc[:, identity_columns].itertuples(index=False, name=None)
    )
    if score_identities != outcome_identities:
        raise H2AnalysisError("H2 score and outcome identity sets differ")
    joined = scores.merge(
        outcomes,
        on=identity_columns,
        how="inner",
        validate="many_to_one",
        sort=False,
    )
    if len(joined) != len(scores):
        raise H2AnalysisError("H2 score and outcome join changed row count")
    if joined["source_family_id"].nunique() < 2:
        raise H2AnalysisError("H2 requires both development target families")
    prefix_reports: dict[str, object] = {}
    for prefix in (50, 100):
        prefix_frame = joined[joined["prefix_p"] == prefix].reset_index(drop=True)
        unit_reports: list[dict[str, object]] = []
        for keys, unit in prefix_frame.groupby(
            ["source_family_id", "campaign_id", "model_seed"], sort=True
        ):
            selected_thresholds = thresholds[
                (thresholds["source_family_id"] == keys[0])
                & (thresholds["prefix_p"] == prefix)
                & (thresholds["model_seed"] == keys[2])
            ]
            threshold_by_method = {
                str(row.method_id): {
                    "source_threshold": float(row.source_threshold),
                    "source_score_count": int(row.source_score_count),
                    "source_realized_coverage": float(
                        row.source_realized_coverage
                    ),
                }
                for row in selected_thresholds.itertuples(index=False)
            }
            if set(threshold_by_method) != set(H2_METHOD_SCORE_COLUMNS):
                raise H2AnalysisError("H2 source threshold unit is incomplete")
            unit_reports.append(
                _unit_report(unit, thresholds=threshold_by_method)
            )
        prefix_reports[str(prefix)] = {
            "status": "evaluated_development_only_not_confirmatory",
            "unit_reports": unit_reports,
            "aggregate_reports": _aggregate_unit_reports(unit_reports),
            "paired_bootstrap": _paired_bootstrap(
                prefix_frame[prefix_frame["event_observed"]].reset_index(drop=True)
            ),
            "score_configuration_sha256": receipts[prefix][
                "score_configuration_sha256"
            ],
            "risk_score_table_content_sha256": receipts[prefix][
                "risk_score_table_content_sha256"
            ],
            "joint_weights": receipts[prefix]["joint_weights"],
            "source_threshold_table_content_sha256": receipts[prefix][
                "source_threshold_table_content_sha256"
            ],
        }
    payload: dict[str, object] = {
        "schema_version": H2_SCHEMA_VERSION,
        "execution_scope": execution_scope,
        "authorization_id": authorization_id,
        "evaluation_role": "development_configuration_evidence_only",
        "primary_error": "absolute_natural_log_L80_error",
        "primary_population": "observed_L80_after_landmark_complete_cases",
        "method_ids": [
            "no_rejection",
            "random_rejection",
            *H2_METHOD_SCORE_COLUMNS,
        ],
        "threshold_scenarios": [
            "source_threshold_from_source_cross_fitted_scores_only",
            "target_unlabeled_batch_ranking_reported_as_transductive",
        ],
        "prefix_reports": prefix_reports,
        "h2_confirmatory_support_evaluated": False,
        "h2_scientific_support_claim_allowed": False,
        "process_sealed_support_rule": (
            "joint_score_beats_each_single_nonrandom_score_on_both_AURC_and_"
            "80pct_risk_or_has_paired_bootstrap_upper_bound_below_zero_for_one_"
            "metric_without_worsening_the_other"
        ),
        "assertions": {
            "target_labels_used_to_construct_scores": False,
            "source_thresholds_fit_target_rows": 0,
            "score_table_hash_validated_before_label_join": True,
            "joint_score_formula_validated": True,
            "right_censored_rows_point_scored": False,
            "fallback_counted_in_primary_selective_coverage": False,
            "sealed_holdout_rows_received": False,
            "development_result_is_confirmatory": False,
        },
    }
    return {**payload, "analysis_content_sha256": canonical_json_sha256(payload)}
