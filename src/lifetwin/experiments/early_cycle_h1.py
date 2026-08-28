from __future__ import annotations

import hashlib
import math
from pathlib import Path
import re
from typing import Mapping, Sequence

import numpy as np
import pandas as pd

from lifetwin.data.integrity import canonical_json_sha256
from lifetwin.evaluation.selective import (
    absolute_log_lifetime_error,
    hashed_tie_breakers,
    selective_risk_curve,
)


H1_SCHEMA_VERSION = "lifetwin.early_cycle_h1_analysis.v0.2"
FROZEN_MODEL_SEEDS = (
    2026082311,
    2026082312,
    2026082313,
    2026082314,
    2026082315,
)
FROZEN_BOOTSTRAP_SEED = 2026082371
FROZEN_TIE_BREAK_SEED = 2026082391
FROZEN_BOOTSTRAP_RESAMPLES = 2000
H1_INPUT_COLUMNS = (
    "source_family_id",
    "campaign_id",
    "physical_cell_id",
    "prefix_p",
    "model_seed",
    "event_observed",
    "is_right_censored",
    "l80_cycle",
    "followup_cycle",
    "predicted_l80_cycle",
    "risk_score_without_ambiguity",
    "risk_score_with_ambiguity",
)
H1_SCORE_COLUMNS = (
    "source_family_id",
    "campaign_id",
    "physical_cell_id",
    "prefix_p",
    "model_seed",
    "predicted_l80_cycle",
    "risk_score_without_ambiguity",
    "risk_score_with_ambiguity",
)
H1_OUTCOME_COLUMNS = (
    "source_family_id",
    "campaign_id",
    "physical_cell_id",
    "prefix_p",
    "event_observed",
    "is_right_censored",
    "l80_cycle",
    "followup_cycle",
)
_SHA256 = re.compile(r"^[0-9a-f]{64}$")


class H1AnalysisError(ValueError):
    """Raised when H1 cannot be tested under the frozen development design."""


def _sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _preflight_scope(
    execution_scope: str,
    authorization_receipt: Mapping[str, str] | None,
) -> str:
    if execution_scope == "synthetic_test":
        return "SYNTHETIC_H1_ONLY"
    if execution_scope != "authorized_development_analysis":
        raise H1AnalysisError("unsupported H1 execution scope")
    required = {
        "authorization_id",
        "authorization_file_sha256",
        "authorization_content_sha256",
        "protocol_freeze_record_sha256",
        "analysis_code_supplement_lock_file_sha256",
    }
    if authorization_receipt is None or set(authorization_receipt) != required:
        raise H1AnalysisError(
            "authorized H1 requires an exact receipt before outcome rows are read"
        )
    if not str(authorization_receipt["authorization_id"]).strip():
        raise H1AnalysisError("H1 authorization ID cannot be empty")
    for field in required - {"authorization_id"}:
        if not _SHA256.fullmatch(str(authorization_receipt[field])):
            raise H1AnalysisError(f"{field} is not a SHA-256 digest")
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
            raise H1AnalysisError(f"H1 authorization binding changed: {field}")
    return str(authorization_receipt["authorization_id"])


def _parse_boolean(value: object) -> bool | None:
    if isinstance(value, (bool, np.bool_)):
        return bool(value)
    if isinstance(value, str) and value.strip().lower() in {"true", "false"}:
        return value.strip().lower() == "true"
    return None


def risk_score_table_content_sha256(
    score_rows: pd.DataFrame, *, prefix_p: int
) -> str:
    if tuple(score_rows.columns) != H1_SCORE_COLUMNS:
        raise H1AnalysisError("H1 score columns changed")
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


def _validate_score_rows(
    frame: pd.DataFrame,
    *,
    execution_scope: str,
    score_receipt_by_prefix: Mapping[int, Mapping[str, object]],
) -> pd.DataFrame:
    if tuple(frame.columns) != H1_SCORE_COLUMNS:
        raise H1AnalysisError("H1 score columns changed")
    result = frame.copy()
    for column in ("source_family_id", "campaign_id", "physical_cell_id"):
        if result[column].isna().any() or (
            result[column].astype(str).str.strip() == ""
        ).any():
            raise H1AnalysisError(f"score {column} must be non-empty")
        result[column] = result[column].astype(str)
        if execution_scope == "synthetic_test" and not result[column].str.startswith(
            "SYNTHETIC_"
        ).all():
            raise H1AnalysisError("synthetic H1 accepts only SYNTHETIC_ identities")
    result["prefix_p"] = pd.to_numeric(result["prefix_p"], errors="coerce")
    result["model_seed"] = pd.to_numeric(result["model_seed"], errors="coerce")
    if set(result["prefix_p"].dropna().astype(int)) != {50, 100} or not result[
        "prefix_p"
    ].isin({50, 100}).all():
        raise H1AnalysisError("H1 scores require exactly p50 and p100")
    if set(result["model_seed"].dropna().astype(int)) != set(
        FROZEN_MODEL_SEEDS
    ) or not result["model_seed"].isin(FROZEN_MODEL_SEEDS).all():
        raise H1AnalysisError("H1 score model seeds changed")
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
        raise H1AnalysisError("H1 score identities are duplicated")
    for column in (
        "predicted_l80_cycle",
        "risk_score_without_ambiguity",
        "risk_score_with_ambiguity",
    ):
        result[column] = pd.to_numeric(result[column], errors="coerce")
        if not np.isfinite(result[column].to_numpy(dtype=float)).all():
            raise H1AnalysisError(f"score {column} must be finite")
    if (result["predicted_l80_cycle"] <= result["prefix_p"]).any():
        raise H1AnalysisError("H1 score predictions must be after the landmark")
    for column in ("risk_score_without_ambiguity", "risk_score_with_ambiguity"):
        if not result[column].between(0, 1).all():
            raise H1AnalysisError(f"{column} must lie in [0, 1]")
    coverage = result.groupby(key[:-1])["model_seed"].nunique()
    if (coverage != len(FROZEN_MODEL_SEEDS)).any():
        raise H1AnalysisError("H1 score seed coverage changed")
    if set(score_receipt_by_prefix) != {50, 100}:
        raise H1AnalysisError("H1 score receipt inventory changed")
    required_receipt = {
        "score_configuration_sha256",
        "risk_score_table_content_sha256",
        "target_label_count_received",
        "score_frozen_before_label_join",
    }
    for prefix in (50, 100):
        receipt = score_receipt_by_prefix[prefix]
        if set(receipt) != required_receipt:
            raise H1AnalysisError("H1 score receipt fields changed")
        if not _SHA256.fullmatch(str(receipt["score_configuration_sha256"])):
            raise H1AnalysisError("score configuration hash is invalid")
        if receipt["target_label_count_received"] != 0:
            raise H1AnalysisError("risk score builder received target labels")
        if receipt["score_frozen_before_label_join"] is not True:
            raise H1AnalysisError("risk scores were not frozen before label join")
        observed_hash = risk_score_table_content_sha256(result, prefix_p=prefix)
        if receipt["risk_score_table_content_sha256"] != observed_hash:
            raise H1AnalysisError("frozen H1 risk score table hash changed")
    return result.sort_values(key, kind="mergesort").reset_index(drop=True)


def _validate_outcome_rows(
    frame: pd.DataFrame, *, execution_scope: str
) -> pd.DataFrame:
    if tuple(frame.columns) != H1_OUTCOME_COLUMNS:
        raise H1AnalysisError("H1 outcome columns changed")
    result = frame.copy()
    for column in ("source_family_id", "campaign_id", "physical_cell_id"):
        if result[column].isna().any() or (
            result[column].astype(str).str.strip() == ""
        ).any():
            raise H1AnalysisError(f"outcome {column} must be non-empty")
        result[column] = result[column].astype(str)
        if execution_scope == "synthetic_test" and not result[column].str.startswith(
            "SYNTHETIC_"
        ).all():
            raise H1AnalysisError("synthetic H1 accepts only SYNTHETIC_ identities")
    result["prefix_p"] = pd.to_numeric(result["prefix_p"], errors="coerce")
    if set(result["prefix_p"].dropna().astype(int)) != {50, 100} or not result[
        "prefix_p"
    ].isin({50, 100}).all():
        raise H1AnalysisError("H1 outcomes require exactly p50 and p100")
    result["prefix_p"] = result["prefix_p"].astype(int)
    key = ["source_family_id", "campaign_id", "physical_cell_id", "prefix_p"]
    if result.duplicated(key).any():
        raise H1AnalysisError("H1 outcome identities are duplicated")
    for column in ("event_observed", "is_right_censored"):
        parsed = result[column].map(_parse_boolean)
        if parsed.isna().any():
            raise H1AnalysisError(f"outcome {column} must be canonical boolean")
        result[column] = parsed.astype(bool)
    if not (result["event_observed"] ^ result["is_right_censored"]).all():
        raise H1AnalysisError("H1 outcome event and censor flags are not exclusive")
    result["l80_cycle"] = pd.to_numeric(result["l80_cycle"], errors="coerce")
    result["followup_cycle"] = pd.to_numeric(
        result["followup_cycle"], errors="coerce"
    )
    observed = result["event_observed"]
    censored = result["is_right_censored"]
    if (
        not np.isfinite(result["followup_cycle"].to_numpy(dtype=float)).all()
        or (result["followup_cycle"] <= result["prefix_p"]).any()
        or not np.isfinite(
            result.loc[observed, "l80_cycle"].to_numpy(dtype=float)
        ).all()
        or not np.allclose(
            result.loc[observed, "l80_cycle"],
            result.loc[observed, "followup_cycle"],
        )
        or result.loc[censored, "l80_cycle"].notna().any()
    ):
        raise H1AnalysisError("H1 outcome contract changed")
    for keys, unit in result.groupby(
        ["source_family_id", "campaign_id", "prefix_p"]
    ):
        if int(unit["event_observed"].sum()) < 25:
            raise H1AnalysisError(f"H1 unit {keys} has fewer than 25 observed events")
    physical_key = ["source_family_id", "campaign_id", "physical_cell_id"]
    common = result.groupby(physical_key).filter(
        lambda unit: unit["prefix_p"].nunique() == 2
    )
    cross_prefix = common.groupby(physical_key, dropna=False).agg(
        event_count=("event_observed", "nunique"),
        censor_count=("is_right_censored", "nunique"),
        l80_count=("l80_cycle", lambda values: values.fillna(-1).nunique()),
        followup_count=("followup_cycle", "nunique"),
    )
    if not cross_prefix.empty and (cross_prefix != 1).any().any():
        raise H1AnalysisError("H1 outcomes change across common p50/p100 cells")
    return result.sort_values(key, kind="mergesort").reset_index(drop=True)


def _validate_input(frame: pd.DataFrame, *, execution_scope: str) -> pd.DataFrame:
    if tuple(frame.columns) != H1_INPUT_COLUMNS:
        raise H1AnalysisError("H1 input columns changed")
    result = frame.copy()
    identity_columns = ("source_family_id", "campaign_id", "physical_cell_id")
    for column in identity_columns:
        if result[column].isna().any() or (
            result[column].astype(str).str.strip() == ""
        ).any():
            raise H1AnalysisError(f"{column} must be non-empty")
        result[column] = result[column].astype(str)
        if execution_scope == "synthetic_test" and not result[column].str.startswith(
            "SYNTHETIC_"
        ).all():
            raise H1AnalysisError("synthetic H1 accepts only SYNTHETIC_ identities")
    result["prefix_p"] = pd.to_numeric(result["prefix_p"], errors="coerce")
    result["model_seed"] = pd.to_numeric(result["model_seed"], errors="coerce")
    if not result["prefix_p"].isin({50, 100}).all() or set(
        result["prefix_p"].astype(int)
    ) != {50, 100}:
        raise H1AnalysisError("H1 requires exactly p50 and p100")
    if not result["model_seed"].isin(FROZEN_MODEL_SEEDS).all() or set(
        result["model_seed"].astype(int)
    ) != set(FROZEN_MODEL_SEEDS):
        raise H1AnalysisError("H1 model seeds changed")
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
        raise H1AnalysisError("H1 cell-prefix-seed rows are duplicated")
    for column in ("event_observed", "is_right_censored"):
        parsed = result[column].map(_parse_boolean)
        if parsed.isna().any():
            raise H1AnalysisError(f"{column} must be a canonical boolean")
        result[column] = parsed.astype(bool)
    if not (result["event_observed"] ^ result["is_right_censored"]).all():
        raise H1AnalysisError("H1 event and censor flags are not exclusive")
    numeric_columns = (
        "l80_cycle",
        "followup_cycle",
        "predicted_l80_cycle",
        "risk_score_without_ambiguity",
        "risk_score_with_ambiguity",
    )
    for column in numeric_columns:
        result[column] = pd.to_numeric(result[column], errors="coerce")
    if (
        not np.isfinite(result["followup_cycle"].to_numpy(dtype=float)).all()
        or not np.isfinite(
            result["predicted_l80_cycle"].to_numpy(dtype=float)
        ).all()
        or (result["followup_cycle"] <= result["prefix_p"]).any()
        or (result["predicted_l80_cycle"] <= result["prefix_p"]).any()
    ):
        raise H1AnalysisError("H1 follow-up or predictions are invalid")
    observed = result["event_observed"]
    censored = result["is_right_censored"]
    if (
        not np.isfinite(
            result.loc[observed, "l80_cycle"].to_numpy(dtype=float)
        ).all()
        or (result.loc[observed, "l80_cycle"] <= result.loc[observed, "prefix_p"]).any()
        or not np.allclose(
            result.loc[observed, "l80_cycle"],
            result.loc[observed, "followup_cycle"],
        )
        or result.loc[censored, "l80_cycle"].notna().any()
    ):
        raise H1AnalysisError("H1 observed/censored outcome contract changed")
    for column in ("risk_score_without_ambiguity", "risk_score_with_ambiguity"):
        if not np.isfinite(result[column].to_numpy(dtype=float)).all() or not result[
            column
        ].between(0, 1).all():
            raise H1AnalysisError(f"{column} must lie in [0, 1]")
    truth_key = [
        "source_family_id",
        "campaign_id",
        "physical_cell_id",
        "prefix_p",
    ]
    consistency = result.groupby(truth_key, dropna=False).agg(
        seed_count=("model_seed", "nunique"),
        event_count=("event_observed", "nunique"),
        censor_count=("is_right_censored", "nunique"),
        l80_count=("l80_cycle", lambda values: values.fillna(-1).nunique()),
        followup_count=("followup_cycle", "nunique"),
    )
    if (
        (consistency["seed_count"] != len(FROZEN_MODEL_SEEDS)).any()
        or (consistency.drop(columns="seed_count") != 1).any().any()
    ):
        raise H1AnalysisError("truth or seed coverage changes across repetitions")
    if result["source_family_id"].nunique() < 2:
        raise H1AnalysisError("H1 requires both development target families")
    for keys, unit in result.groupby(
        ["source_family_id", "campaign_id", "prefix_p", "model_seed"]
    ):
        if int(unit["event_observed"].sum()) < 25:
            raise H1AnalysisError(f"H1 unit {keys} has fewer than 25 observed events")
    return result.sort_values(key, kind="mergesort").reset_index(drop=True)


def _spearman(x: Sequence[float], y: Sequence[float]) -> float | None:
    left = pd.Series(np.asarray(x, dtype=float)).rank(method="average")
    right = pd.Series(np.asarray(y, dtype=float)).rank(method="average")
    if left.nunique() < 2 or right.nunique() < 2:
        return None
    return float(left.corr(right, method="pearson"))


def _statistics(
    unit: pd.DataFrame,
    *,
    sample_suffix: str = "",
) -> dict[str, float | int | None]:
    error = absolute_log_lifetime_error(
        unit["l80_cycle"], unit["predicted_l80_cycle"]
    )
    identities = (
        unit["source_family_id"].astype(str)
        + "\0"
        + unit["campaign_id"].astype(str)
        + "\0"
        + unit["physical_cell_id"].astype(str)
        + sample_suffix
    ).tolist()
    tie = hashed_tie_breakers(identities, seed=FROZEN_TIE_BREAK_SEED)
    without = selective_risk_curve(
        error,
        unit["risk_score_without_ambiguity"],
        tie_breakers=tie,
        target_coverage=0.8,
    )
    with_ambiguity = selective_risk_curve(
        error,
        unit["risk_score_with_ambiguity"],
        tie_breakers=tie,
        target_coverage=0.8,
    )
    return {
        "observed_event_count": len(unit),
        "spearman_rho_with_ambiguity": _spearman(
            unit["risk_score_with_ambiguity"], error
        ),
        "aurc_without_ambiguity": float(without["aurc"]),
        "aurc_with_ambiguity": float(with_ambiguity["aurc"]),
        "aurc_delta_with_minus_without": float(
            with_ambiguity["aurc"] - without["aurc"]
        ),
        "risk_80_without_ambiguity": float(without["target_accepted_risk"]),
        "risk_80_with_ambiguity": float(with_ambiguity["target_accepted_risk"]),
    }


def _within_campaign_risk_quartiles(unit: pd.DataFrame) -> dict[str, object]:
    error = absolute_log_lifetime_error(
        unit["l80_cycle"], unit["predicted_l80_cycle"]
    )
    risk = unit["risk_score_with_ambiguity"].to_numpy(dtype=float)
    percentile_rank = pd.Series(risk).rank(method="average", pct=True).to_numpy()
    quartile = np.clip(np.ceil(4 * percentile_rank), 1, 4).astype(int)
    reports: list[dict[str, object]] = []
    for quartile_index in range(1, 5):
        selected = quartile == quartile_index
        reports.append(
            {
                "risk_quartile": quartile_index,
                "observed_event_count": int(selected.sum()),
                "mean_absolute_log_error": (
                    float(np.mean(error[selected])) if selected.any() else None
                ),
                "median_absolute_log_error": (
                    float(np.median(error[selected])) if selected.any() else None
                ),
                "minimum_risk_score": (
                    float(np.min(risk[selected])) if selected.any() else None
                ),
                "maximum_risk_score": (
                    float(np.max(risk[selected])) if selected.any() else None
                ),
            }
        )
    identified_means = [
        float(report["mean_absolute_log_error"])
        for report in reports
        if report["mean_absolute_log_error"] is not None
    ]
    return {
        "assignment": "within_campaign_average_rank_quartiles",
        "risk_score_unique_count": int(len(np.unique(risk))),
        "risk_score_tied_observation_count": int(len(risk) - len(np.unique(risk))),
        "quartile_reports": reports,
        "nondecreasing_identified_quartile_mean_error": bool(
            all(
                right >= left
                for left, right in zip(identified_means, identified_means[1:])
            )
        ),
    }


def _point_report(observed: pd.DataFrame) -> dict[str, object]:
    unit_reports: list[dict[str, object]] = []
    group_columns = [
        "source_family_id",
        "campaign_id",
        "model_seed",
    ]
    for keys, unit in observed.groupby(group_columns, sort=True):
        statistics = _statistics(unit)
        if statistics["spearman_rho_with_ambiguity"] is None:
            raise H1AnalysisError("H1 Spearman is not identifiable in a primary unit")
        unit_reports.append(
            {
                "source_family_id": keys[0],
                "campaign_id": keys[1],
                "model_seed": int(keys[2]),
                **statistics,
                "within_campaign_risk_quartiles": (
                    _within_campaign_risk_quartiles(unit)
                ),
            }
        )
    seed_macro: list[dict[str, object]] = []
    for seed in FROZEN_MODEL_SEEDS:
        selected = [row for row in unit_reports if row["model_seed"] == seed]
        seed_macro.append(
            {
                "model_seed": seed,
                "campaign_macro_spearman": float(
                    np.mean(
                        [float(row["spearman_rho_with_ambiguity"]) for row in selected]
                    )
                ),
                "campaign_macro_aurc_delta": float(
                    np.mean(
                        [float(row["aurc_delta_with_minus_without"]) for row in selected]
                    )
                ),
            }
        )
    family_reports: list[dict[str, object]] = []
    for family_id in sorted(observed["source_family_id"].unique()):
        seed_values = []
        for seed in FROZEN_MODEL_SEEDS:
            selected = [
                row
                for row in unit_reports
                if row["source_family_id"] == family_id
                and row["model_seed"] == seed
            ]
            seed_values.append(
                float(
                    np.mean(
                        [float(row["spearman_rho_with_ambiguity"]) for row in selected]
                    )
                )
            )
        family_reports.append(
            {
                "source_family_id": family_id,
                "median_seed_spearman": float(np.median(seed_values)),
                "all_seed_spearman": seed_values,
            }
        )
    return {
        "unit_reports": unit_reports,
        "seed_campaign_macro_reports": seed_macro,
        "target_family_reports": family_reports,
        "median_seed_campaign_macro_spearman": float(
            np.median([row["campaign_macro_spearman"] for row in seed_macro])
        ),
        "median_seed_campaign_macro_aurc_delta": float(
            np.median([row["campaign_macro_aurc_delta"] for row in seed_macro])
        ),
    }


def _bootstrap_report(observed: pd.DataFrame) -> dict[str, object]:
    rng = np.random.default_rng(FROZEN_BOOTSTRAP_SEED)
    campaign_keys = list(
        observed.loc[:, ["source_family_id", "campaign_id"]]
        .drop_duplicates()
        .itertuples(index=False, name=None)
    )
    unit_arrays: dict[tuple[str, str, int], tuple[np.ndarray, ...]] = {}
    for family_id, campaign_id in campaign_keys:
        for seed in FROZEN_MODEL_SEEDS:
            unit = observed[
                (observed["source_family_id"] == family_id)
                & (observed["campaign_id"] == campaign_id)
                & (observed["model_seed"] == seed)
            ].reset_index(drop=True)
            error = absolute_log_lifetime_error(
                unit["l80_cycle"], unit["predicted_l80_cycle"]
            )
            identity = (
                unit["source_family_id"].astype(str)
                + "\0"
                + unit["campaign_id"].astype(str)
                + "\0"
                + unit["physical_cell_id"].astype(str)
            ).tolist()
            unit_arrays[(family_id, campaign_id, seed)] = (
                error,
                unit["risk_score_without_ambiguity"].to_numpy(dtype=float),
                unit["risk_score_with_ambiguity"].to_numpy(dtype=float),
                hashed_tie_breakers(identity, seed=FROZEN_TIE_BREAK_SEED),
            )

    def sampled_statistics(
        arrays: tuple[np.ndarray, ...], draw: np.ndarray
    ) -> tuple[float, float]:
        error, risk_without, risk_with, base_tie = arrays
        sampled_error = error[draw]
        sampled_with = risk_with[draw]
        def average_rank(values: np.ndarray) -> np.ndarray:
            order = np.argsort(values, kind="stable")
            ordered = values[order]
            group_start = np.concatenate(
                (np.asarray([True]), ordered[1:] != ordered[:-1])
            )
            group_id = np.cumsum(group_start) - 1
            count = np.bincount(group_id)
            start = np.cumsum(count) - count
            average = start + (count - 1) / 2 + 1
            ranks = np.empty(len(values), dtype=float)
            ranks[order] = average[group_id]
            return ranks

        error_rank = average_rank(sampled_error)
        risk_rank = average_rank(sampled_with)
        if np.ptp(error_rank) == 0 or np.ptp(risk_rank) == 0:
            rho = math.nan
        else:
            centered_error = error_rank - float(np.mean(error_rank))
            centered_risk = risk_rank - float(np.mean(risk_rank))
            denominator = math.sqrt(
                float(np.dot(centered_error, centered_error))
                * float(np.dot(centered_risk, centered_risk))
            )
            rho = float(np.dot(centered_error, centered_risk) / denominator)
        sampled_tie = base_tie[draw]
        draw_position = np.arange(len(draw), dtype=int)

        def aurc(sampled_risk: np.ndarray) -> float:
            order = np.lexsort((draw_position, sampled_tie, sampled_risk))
            cumulative = np.cumsum(sampled_error[order])
            return float(np.mean(cumulative / np.arange(1, len(draw) + 1)))

        delta = aurc(sampled_with) - aurc(risk_without[draw])
        return rho, delta

    rho_statistics = np.empty(FROZEN_BOOTSTRAP_RESAMPLES, dtype=float)
    delta_statistics = np.empty(FROZEN_BOOTSTRAP_RESAMPLES, dtype=float)
    for repetition in range(FROZEN_BOOTSTRAP_RESAMPLES):
        campaign_draws = {
            (family_id, campaign_id): rng.integers(
                0,
                len(unit_arrays[(family_id, campaign_id, FROZEN_MODEL_SEEDS[0])][0]),
                size=len(
                    unit_arrays[(family_id, campaign_id, FROZEN_MODEL_SEEDS[0])][0]
                ),
            )
            for family_id, campaign_id in campaign_keys
        }
        seed_rho: list[float] = []
        seed_delta: list[float] = []
        for seed in FROZEN_MODEL_SEEDS:
            campaign_rho: list[float] = []
            campaign_delta: list[float] = []
            for family_id, campaign_id in campaign_keys:
                arrays = unit_arrays[(family_id, campaign_id, seed)]
                draw = campaign_draws[(family_id, campaign_id)]
                rho, delta = sampled_statistics(arrays, draw)
                campaign_rho.append(rho)
                campaign_delta.append(delta)
            seed_rho.append(float(np.mean(campaign_rho)))
            seed_delta.append(float(np.mean(campaign_delta)))
        rho_statistics[repetition] = float(np.median(seed_rho))
        delta_statistics[repetition] = float(np.median(seed_delta))
    finite = np.isfinite(rho_statistics)
    if int(finite.sum()) < math.ceil(0.95 * FROZEN_BOOTSTRAP_RESAMPLES):
        raise H1AnalysisError("too many H1 bootstrap Spearman replicates are undefined")
    rho_finite = rho_statistics[finite]
    return {
        "bootstrap_unit": "physical_cell_within_campaign",
        "bootstrap_resamples": FROZEN_BOOTSTRAP_RESAMPLES,
        "bootstrap_seed": FROZEN_BOOTSTRAP_SEED,
        "confidence_level": 0.95,
        "finite_spearman_replicates": len(rho_finite),
        "median_seed_campaign_macro_spearman": {
            "lower": float(np.quantile(rho_finite, 0.025)),
            "median": float(np.quantile(rho_finite, 0.5)),
            "upper": float(np.quantile(rho_finite, 0.975)),
        },
        "median_seed_campaign_macro_aurc_delta": {
            "lower": float(np.quantile(delta_statistics, 0.025)),
            "median": float(np.quantile(delta_statistics, 0.5)),
            "upper": float(np.quantile(delta_statistics, 0.975)),
        },
    }


def evaluate_h1_development(
    risk_score_rows: pd.DataFrame,
    outcome_rows: pd.DataFrame,
    *,
    ambiguity_weight_by_prefix: Mapping[int, float],
    score_receipt_by_prefix: Mapping[int, Mapping[str, object]],
    execution_scope: str,
    authorization_receipt: Mapping[str, str] | None = None,
) -> dict[str, object]:
    """Evaluate frozen H1 after validating pre-label risk-score receipts."""
    authorization_id = _preflight_scope(execution_scope, authorization_receipt)
    if set(ambiguity_weight_by_prefix) != {50, 100}:
        raise H1AnalysisError("H1 prefix configuration inventory changed")
    for prefix in (50, 100):
        weight = ambiguity_weight_by_prefix[prefix]
        if not math.isfinite(weight) or not 0 <= weight <= 1:
            raise H1AnalysisError("ambiguity weights must lie in [0, 1]")
    scores = _validate_score_rows(
        risk_score_rows,
        execution_scope=execution_scope,
        score_receipt_by_prefix=score_receipt_by_prefix,
    )
    outcomes = _validate_outcome_rows(outcome_rows, execution_scope=execution_scope)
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
        raise H1AnalysisError("H1 score and outcome identity sets differ")
    merged = scores.merge(
        outcomes,
        on=identity_columns,
        how="inner",
        validate="many_to_one",
        sort=False,
    )
    if len(merged) != len(scores):
        raise H1AnalysisError("H1 score and outcome join changed row count")
    frame = _validate_input(
        merged.loc[:, H1_INPUT_COLUMNS], execution_scope=execution_scope
    )
    prefix_reports: dict[str, object] = {}
    supported_prefixes: list[int] = []
    for prefix in (50, 100):
        observed = frame[
            (frame["prefix_p"] == prefix) & frame["event_observed"]
        ].reset_index(drop=True)
        if ambiguity_weight_by_prefix[prefix] == 0:
            prefix_reports[str(prefix)] = {
                "status": "not_estimable_zero_selected_ambiguity_weight",
                "h1_supported": False,
                "observed_event_rows_across_seeds": len(observed),
                "score_configuration_sha256": score_receipt_by_prefix[prefix][
                    "score_configuration_sha256"
                ],
                "risk_score_table_content_sha256": score_receipt_by_prefix[prefix][
                    "risk_score_table_content_sha256"
                ],
                "ambiguity_weight": ambiguity_weight_by_prefix[prefix],
            }
            continue
        point = _point_report(observed)
        bootstrap = _bootstrap_report(observed)
        all_families_positive = all(
            report["median_seed_spearman"] > 0
            for report in point["target_family_reports"]
        )
        bootstrap_lower_positive = (
            bootstrap["median_seed_campaign_macro_spearman"]["lower"] > 0
        )
        ambiguity_reduces_macro_aurc = (
            point["median_seed_campaign_macro_aurc_delta"] < 0
        )
        supported = bool(
            all_families_positive
            and bootstrap_lower_positive
            and ambiguity_reduces_macro_aurc
        )
        if supported:
            supported_prefixes.append(prefix)
        prefix_reports[str(prefix)] = {
            "status": "evaluated",
            "h1_supported": supported,
            "all_development_target_folds_positive_median_seed_spearman": (
                all_families_positive
            ),
            "campaign_macro_bootstrap_lower_spearman_above_zero": (
                bootstrap_lower_positive
            ),
            "ambiguity_addition_reduces_macro_aurc": (
                ambiguity_reduces_macro_aurc
            ),
            "point_estimates": point,
            "bootstrap": bootstrap,
            "score_configuration_sha256": score_receipt_by_prefix[prefix][
                "score_configuration_sha256"
            ],
            "risk_score_table_content_sha256": score_receipt_by_prefix[prefix][
                "risk_score_table_content_sha256"
            ],
            "ambiguity_weight": ambiguity_weight_by_prefix[prefix],
        }
    payload: dict[str, object] = {
        "schema_version": H1_SCHEMA_VERSION,
        "execution_scope": execution_scope,
        "authorization_id": authorization_id,
        "primary_error": "absolute_natural_log_L80_error",
        "primary_population": "observed_L80_after_landmark_complete_cases",
        "prefix_reports": prefix_reports,
        "h1_supported_for_at_least_one_primary_landmark": bool(supported_prefixes),
        "supported_primary_landmarks": supported_prefixes,
        "failure_action_if_unsupported": (
            "remove_forecastability_as_core_contribution_do_not_redefine_score_after_results"
        ),
        "assertions": {
            "right_censored_rows_point_scored": False,
            "target_labels_used_to_construct_risk_scores": False,
            "risk_score_table_hash_validated_before_label_join": True,
            "sealed_holdout_rows_received": False,
            "bootstrap_unit_is_physical_cell_within_campaign": True,
            "frozen_seeds_used": True,
        },
    }
    return {
        **payload,
        "analysis_content_sha256": canonical_json_sha256(payload),
    }
