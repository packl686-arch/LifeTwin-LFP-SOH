from __future__ import annotations

import hashlib
import json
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
    prediction_interval_metrics,
    random_rejection_reference,
    selective_risk_curve,
)
from lifetwin.experiments.early_cycle_commitment import (
    COMMITMENT_COLUMNS,
    COMMITMENT_FILENAMES,
    validate_prediction_commitment,
)


SEALED_TRUTH_SCHEMA_VERSION = "lifetwin.sealed_truth.v0.1"
SEALED_SCORE_SCHEMA_VERSION = "lifetwin.sealed_score.v0.1"
TRUTH_COLUMNS = (
    "opaque_cell_id",
    "prefix_p",
    "event_observed",
    "is_right_censored",
    "l80_cycle",
    "followup_cycle",
)
TRUTH_FILENAMES = frozenset(
    {"eligible_truth.csv", "truth_manifest.json", "hashes.sha256"}
)
SCORE_FILENAMES = frozenset(
    {"aggregate_metrics.json", "scoring_manifest.json", "hashes.sha256"}
)
_SHA256 = re.compile(r"^[0-9a-f]{64}$")
_CURVE_COVERAGES = tuple(index / 10 for index in range(1, 11))


class SealedScoringError(ValueError):
    """Raised when sealed scoring would violate a frozen boundary."""


def _sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _parse_boolean(value: object) -> bool | None:
    if isinstance(value, (bool, np.bool_)):
        return bool(value)
    if isinstance(value, (int, np.integer)) and value in {0, 1}:
        return bool(value)
    if isinstance(value, str):
        normalized = value.strip().lower()
        if normalized in {"true", "1"}:
            return True
        if normalized in {"false", "0"}:
            return False
    return None


def _eligible_index_sha256(frame: pd.DataFrame) -> str:
    index = {
        str(prefix): sorted(
            frame.loc[frame["prefix_p"] == prefix, "opaque_cell_id"].tolist()
        )
        for prefix in (50, 100)
    }
    return canonical_json_sha256(index)


def _validate_truth_table(frame: pd.DataFrame) -> pd.DataFrame:
    if tuple(frame.columns) != TRUTH_COLUMNS:
        raise SealedScoringError("sealed truth columns changed")
    result = frame.copy()
    if result["opaque_cell_id"].isna().any() or (
        result["opaque_cell_id"].astype(str).str.strip() == ""
    ).any():
        raise SealedScoringError("sealed truth opaque IDs must be non-empty")
    result["opaque_cell_id"] = result["opaque_cell_id"].astype(str)
    result["prefix_p"] = pd.to_numeric(result["prefix_p"], errors="coerce")
    if set(result["prefix_p"].dropna().astype(int)) != {50, 100} or not result[
        "prefix_p"
    ].isin({50, 100}).all():
        raise SealedScoringError("sealed truth must contain only p50 and p100")
    result["prefix_p"] = result["prefix_p"].astype(int)
    if result.duplicated(["opaque_cell_id", "prefix_p"]).any():
        raise SealedScoringError("sealed truth cell-prefix identities are duplicated")
    for column in ("event_observed", "is_right_censored"):
        parsed = result[column].map(_parse_boolean)
        if parsed.isna().any():
            raise SealedScoringError(f"{column} must be a strict boolean")
        result[column] = parsed.astype(bool)
    if not (result["event_observed"] ^ result["is_right_censored"]).all():
        raise SealedScoringError(
            "each sealed truth row must be observed xor right-censored"
        )
    result["l80_cycle"] = pd.to_numeric(result["l80_cycle"], errors="coerce")
    result["followup_cycle"] = pd.to_numeric(
        result["followup_cycle"], errors="coerce"
    )
    if not np.isfinite(result["followup_cycle"].to_numpy(dtype=float)).all():
        raise SealedScoringError("follow-up cycles must be finite")
    observed = result["event_observed"]
    censored = result["is_right_censored"]
    if (
        result.loc[observed, "l80_cycle"].isna().any()
        or not np.isfinite(
            result.loc[observed, "l80_cycle"].to_numpy(dtype=float)
        ).all()
        or (result.loc[observed, "l80_cycle"] <= result.loc[observed, "prefix_p"]).any()
        or (
            result.loc[observed, "followup_cycle"]
            < result.loc[observed, "l80_cycle"]
        ).any()
    ):
        raise SealedScoringError("observed L80 or follow-up is invalid")
    if (
        result.loc[censored, "l80_cycle"].notna().any()
        or (
            result.loc[censored, "followup_cycle"]
            <= result.loc[censored, "prefix_p"]
        ).any()
    ):
        raise SealedScoringError(
            "right-censored outcomes cannot contain extrapolated L80 labels"
        )
    for prefix in (50, 100):
        prefix_rows = result[result["prefix_p"] == prefix]
        if len(prefix_rows) < 25 or int(prefix_rows["event_observed"].sum()) < 25:
            raise SealedScoringError(
                f"p{prefix} sealed truth has fewer than 25 observed outcomes"
            )
    shared = result.pivot(index="opaque_cell_id", columns="prefix_p")
    if 50 in shared["event_observed"] and 100 in shared["event_observed"]:
        common = shared["event_observed"].dropna()
        common = common[common.notna().all(axis=1)]
        if len(common) < 25:
            raise SealedScoringError("common p50/p100 truth cohort is below 25")
        if not (common[50] == common[100]).all():
            raise SealedScoringError("event status differs across common prefixes")
        common_ids = common.index
        for column in ("l80_cycle", "followup_cycle"):
            values = shared[column].loc[common_ids]
            equal = values[50].eq(values[100]) | (
                values[50].isna() & values[100].isna()
            )
            if not equal.all():
                raise SealedScoringError(
                    f"{column} differs across common physical cells"
                )
    return result.sort_values(
        ["prefix_p", "opaque_cell_id"], kind="mergesort"
    ).reset_index(drop=True)


def write_synthetic_sealed_truth_package(
    truth: pd.DataFrame,
    output_directory: str | Path,
    *,
    truth_package_id: str,
    created_at_utc: str,
) -> dict[str, object]:
    """Create test-only sealed truth; real truth must come from its custodian."""
    table = _validate_truth_table(truth)
    if not table["opaque_cell_id"].str.startswith("SYNTHETIC_OPAQUE_").all():
        raise SealedScoringError(
            "synthetic truth writer accepts only SYNTHETIC_OPAQUE_ IDs"
        )
    if not truth_package_id.strip() or not created_at_utc.strip():
        raise SealedScoringError("truth package metadata cannot be empty")
    output = Path(output_directory)
    if output.name != f"sealed_truth_{truth_package_id}":
        raise SealedScoringError("sealed truth directory name changed")
    if output.exists() and any(output.iterdir()):
        raise FileExistsError(f"refusing to overwrite sealed truth: {output}")
    output.mkdir(parents=True, exist_ok=True)
    table.to_csv(
        output / "eligible_truth.csv",
        index=False,
        columns=list(TRUTH_COLUMNS),
        lineterminator="\n",
    )
    payload: dict[str, object] = {
        "schema_version": SEALED_TRUTH_SCHEMA_VERSION,
        "truth_package_id": truth_package_id,
        "created_at_utc": created_at_utc,
        "execution_scope": "synthetic_test",
        "prefix_case_counts": {
            str(prefix): int((table["prefix_p"] == prefix).sum())
            for prefix in (50, 100)
        },
        "prefix_observed_counts": {
            str(prefix): int(
                ((table["prefix_p"] == prefix) & table["event_observed"]).sum()
            )
            for prefix in (50, 100)
        },
        "eligible_opaque_id_index_sha256": _eligible_index_sha256(table),
        "truth_csv_file_sha256": _sha256_file(output / "eligible_truth.csv"),
        "assertions": {
            "right_censored_l80_extrapolated": False,
            "truth_available_to_prediction_commitment_writer": False,
            "package_itself_authorizes_scoring": False,
        },
    }
    manifest = {**payload, "manifest_content_sha256": canonical_json_sha256(payload)}
    (output / "truth_manifest.json").write_text(
        json.dumps(manifest, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    hashes = (
        f"{_sha256_file(output / 'eligible_truth.csv')}  eligible_truth.csv\n"
        f"{_sha256_file(output / 'truth_manifest.json')}  truth_manifest.json\n"
    )
    (output / "hashes.sha256").write_text(hashes, encoding="utf-8")
    return manifest


def _read_sealed_truth(package_directory: Path) -> tuple[pd.DataFrame, dict[str, object]]:
    observed_files = frozenset(path.name for path in package_directory.iterdir())
    if observed_files != TRUTH_FILENAMES:
        raise SealedScoringError("sealed truth file inventory changed")
    manifest = json.loads(
        (package_directory / "truth_manifest.json").read_text(encoding="utf-8")
    )
    payload = dict(manifest)
    content_hash = payload.pop("manifest_content_sha256", None)
    if canonical_json_sha256(payload) != content_hash:
        raise SealedScoringError("sealed truth manifest hash changed")
    if manifest.get("schema_version") != SEALED_TRUTH_SCHEMA_VERSION:
        raise SealedScoringError("sealed truth schema changed")
    declared: dict[str, str] = {}
    for line in (package_directory / "hashes.sha256").read_text(
        encoding="utf-8"
    ).splitlines():
        parts = line.split()
        if len(parts) != 2:
            raise SealedScoringError("invalid sealed truth hash line")
        declared[parts[1]] = parts[0]
    if set(declared) != {"eligible_truth.csv", "truth_manifest.json"}:
        raise SealedScoringError("sealed truth hash inventory changed")
    for filename in declared:
        if declared[filename] != _sha256_file(package_directory / filename):
            raise SealedScoringError(f"sealed truth file hash changed: {filename}")
    table = _validate_truth_table(
        pd.read_csv(package_directory / "eligible_truth.csv")
    )
    if manifest.get("truth_csv_file_sha256") != _sha256_file(
        package_directory / "eligible_truth.csv"
    ):
        raise SealedScoringError("sealed truth CSV manifest hash changed")
    if manifest.get("eligible_opaque_id_index_sha256") != _eligible_index_sha256(
        table
    ):
        raise SealedScoringError("eligible opaque-ID index changed")
    expected_counts = {
        str(prefix): int((table["prefix_p"] == prefix).sum())
        for prefix in (50, 100)
    }
    if manifest.get("prefix_case_counts") != expected_counts:
        raise SealedScoringError("sealed truth case counts changed")
    expected_observed = {
        str(prefix): int(
            ((table["prefix_p"] == prefix) & table["event_observed"]).sum()
        )
        for prefix in (50, 100)
    }
    if manifest.get("prefix_observed_counts") != expected_observed:
        raise SealedScoringError("sealed truth observed counts changed")
    return table, manifest


def validate_sealed_truth_package(package_directory: str | Path) -> dict[str, object]:
    try:
        table, manifest = _read_sealed_truth(Path(package_directory))
    except (OSError, ValueError, KeyError, TypeError) as exc:
        return {
            "status": "invalid",
            "machine_truth_package_valid": False,
            "issues": [str(exc)],
            "scoring_authorized_by_validation": False,
        }
    return {
        "status": "valid",
        "machine_truth_package_valid": True,
        "issues": [],
        "truth_package_id": manifest["truth_package_id"],
        "case_count": len(table),
        "scoring_authorized_by_validation": False,
    }


def _validate_scoring_config(config: Mapping[str, object]) -> dict[str, object]:
    fields = {
        "scoring_run_id",
        "created_at_utc",
        "commitment_id",
        "tie_break_seed",
        "random_rejection_seed",
        "random_rejection_permutations",
        "target_selective_coverage",
        "nominal_interval_coverage",
        "primary_error",
        "primary_evaluation_population",
        "right_censored_policy",
        "output_policy",
    }
    if set(config) != fields:
        raise SealedScoringError("sealed scoring configuration fields changed")
    result = dict(config)
    for field in ("scoring_run_id", "created_at_utc", "commitment_id"):
        if not str(result[field]).strip():
            raise SealedScoringError(f"{field} cannot be empty")
    for field in ("tie_break_seed", "random_rejection_seed"):
        if (
            isinstance(result[field], bool)
            or not isinstance(result[field], int)
            or int(result[field]) < 0
        ):
            raise SealedScoringError(f"{field} must be a non-negative integer")
    if result["random_rejection_permutations"] != 1000:
        raise SealedScoringError("random rejection permutations changed")
    if not math.isclose(float(result["target_selective_coverage"]), 0.8):
        raise SealedScoringError("target selective coverage changed")
    if not math.isclose(float(result["nominal_interval_coverage"]), 0.9):
        raise SealedScoringError("nominal interval coverage changed")
    expected = {
        "primary_error": "absolute_natural_log_L80_error",
        "primary_evaluation_population": "observed_L80_after_landmark_complete_cases",
        "right_censored_policy": "retain_counts_never_extrapolate_exclude_from_primary_metrics",
        "output_policy": "aggregate_only_no_cell_ids_no_individual_outcomes",
    }
    for field, value in expected.items():
        if result[field] != value:
            raise SealedScoringError(f"{field} changed")
    return result


def _authorize_scoring_before_truth_open(
    commitment_directory: Path,
    truth_directory: Path,
    *,
    config: Mapping[str, object],
    execution_scope: str,
    scoring_authorization_receipt: Mapping[str, str] | None,
) -> str:
    if execution_scope == "synthetic_test":
        return "SYNTHETIC_SCORING_ONLY"
    if execution_scope != "authorized_one_time_scoring":
        raise SealedScoringError("unsupported sealed scoring execution scope")
    required = {
        "scoring_authorization_id",
        "scoring_authorization_file_sha256",
        "prediction_commitment_manifest_file_sha256",
        "sealed_truth_manifest_file_sha256",
        "eligible_opaque_id_index_sha256",
        "scoring_code_file_sha256",
        "scoring_config_content_sha256",
    }
    if scoring_authorization_receipt is None or set(
        scoring_authorization_receipt
    ) != required:
        raise SealedScoringError(
            "one-time scoring requires an exact authorization receipt before truth open"
        )
    if not str(scoring_authorization_receipt["scoring_authorization_id"]).strip():
        raise SealedScoringError("scoring authorization ID cannot be empty")
    for field in required - {"scoring_authorization_id"}:
        if not _SHA256.fullmatch(str(scoring_authorization_receipt[field])):
            raise SealedScoringError(f"{field} is not a SHA-256 digest")
    expected_hashes = {
        "prediction_commitment_manifest_file_sha256": _sha256_file(
            commitment_directory / "commitment_manifest.json"
        ),
        "sealed_truth_manifest_file_sha256": _sha256_file(
            truth_directory / "truth_manifest.json"
        ),
        "scoring_code_file_sha256": _sha256_file(Path(__file__)),
        "scoring_config_content_sha256": canonical_json_sha256(config),
    }
    for field, expected in expected_hashes.items():
        if scoring_authorization_receipt[field] != expected:
            raise SealedScoringError(f"authorization binding changed: {field}")
    return str(scoring_authorization_receipt["scoring_authorization_id"])


def _load_commitment_tables(
    package_directory: Path,
) -> tuple[dict[int, pd.DataFrame], dict[str, object]]:
    report = validate_prediction_commitment(package_directory)
    if not report["machine_commitment_valid"]:
        raise SealedScoringError(
            "prediction commitment is invalid: " + "; ".join(report["issues"])
        )
    manifest = json.loads(
        (package_directory / "commitment_manifest.json").read_text(encoding="utf-8")
    )
    tables: dict[int, pd.DataFrame] = {}
    for prefix in (50, 100):
        table = pd.read_csv(package_directory / COMMITMENT_FILENAMES[prefix])
        if tuple(table.columns) != COMMITMENT_COLUMNS:
            raise SealedScoringError("prediction commitment columns changed at scoring")
        tables[prefix] = table
    return tables, manifest


def _spearman_rho(x: np.ndarray, y: np.ndarray) -> float | None:
    x_rank = pd.Series(x).rank(method="average").to_numpy(dtype=float)
    y_rank = pd.Series(y).rank(method="average").to_numpy(dtype=float)
    if np.ptp(x_rank) == 0 or np.ptp(y_rank) == 0:
        return None
    return float(np.corrcoef(x_rank, y_rank)[0, 1])


def _compact_curve(curve: Mapping[str, object]) -> list[dict[str, object]]:
    accepted = np.asarray(curve["accepted_count"], dtype=int)
    realized = np.asarray(curve["selective_coverage"], dtype=float)
    risk = np.asarray(curve["accepted_risk"], dtype=float)
    points: list[dict[str, object]] = []
    used: set[int] = set()
    for requested in _CURVE_COVERAGES:
        target = max(1, math.floor(requested * len(accepted)))
        if target in used:
            continue
        used.add(target)
        index = target - 1
        points.append(
            {
                "requested_coverage": requested,
                "accepted_count": int(accepted[index]),
                "realized_coverage": float(realized[index]),
                "accepted_risk": float(risk[index]),
            }
        )
    return points


def _score_prefix(
    joined: pd.DataFrame,
    *,
    config: Mapping[str, object],
) -> dict[str, object]:
    observed = joined[joined["event_observed"]].copy()
    truth = observed["l80_cycle"].to_numpy(dtype=float)
    prediction = observed["predicted_l80_cycle"].to_numpy(dtype=float)
    errors = absolute_log_lifetime_error(truth, prediction)
    risk = observed["joint_risk_score"].to_numpy(dtype=float)
    tie = hashed_tie_breakers(
        observed["opaque_cell_id"].tolist(), seed=int(config["tie_break_seed"])
    )
    curve = selective_risk_curve(
        errors,
        risk,
        tie_breakers=tie,
        target_coverage=float(config["target_selective_coverage"]),
    )
    interval = prediction_interval_metrics(
        truth,
        observed["lower_l80_cycle"].to_numpy(dtype=float),
        observed["upper_l80_cycle"].to_numpy(dtype=float),
        nominal_coverage=float(config["nominal_interval_coverage"]),
    )
    accepted_observed = observed["decision"] == "accept"
    accepted_errors = errors[accepted_observed.to_numpy()]
    all_accepted = joined["decision"] == "accept"
    ranks = pd.Series(risk).rank(method="first")
    quartile = pd.qcut(ranks, q=4, labels=False)
    quartiles = [
        {
            "quartile": int(index + 1),
            "sample_count": int((quartile == index).sum()),
            "mean_absolute_log_error": float(np.mean(errors[quartile == index])),
        }
        for index in range(4)
    ]
    return {
        "eligible_case_count": len(joined),
        "observed_event_count": len(observed),
        "right_censored_count": int(joined["is_right_censored"].sum()),
        "point_metrics_observed_only": {
            "mean_absolute_log_error": float(np.mean(errors)),
            "median_absolute_log_error": float(np.median(errors)),
            "mae_cycles": float(np.mean(np.abs(prediction - truth))),
            "mape_percent": float(
                100 * np.mean(np.abs(prediction - truth) / truth)
            ),
            "rmse_log_l80": float(
                np.sqrt(np.mean((np.log(prediction) - np.log(truth)) ** 2))
            ),
        },
        "committed_decision": {
            "accepted_count_all_eligible": int(all_accepted.sum()),
            "abstained_count_all_eligible": int((~all_accepted).sum()),
            "coverage_all_eligible": float(all_accepted.mean()),
            "accepted_count_observed": int(accepted_observed.sum()),
            "coverage_observed": float(accepted_observed.mean()),
            "accepted_risk_observed": (
                float(np.mean(accepted_errors)) if len(accepted_errors) else None
            ),
        },
        "ranked_selective_metrics_observed_only": {
            "aurc": curve["aurc"],
            "target_coverage_requested": curve["target_coverage_requested"],
            "target_accepted_count": curve["target_accepted_count"],
            "target_coverage_realized": curve["target_coverage_realized"],
            "target_accepted_risk": curve["target_accepted_risk"],
            "full_coverage_risk": curve["full_coverage_risk"],
            "risk_score_tie_count": curve["risk_score_tie_count"],
            "risk_coverage_points": _compact_curve(curve),
        },
        "random_rejection_reference_observed_only": random_rejection_reference(
            errors,
            n_permutations=int(config["random_rejection_permutations"]),
            random_seed=int(config["random_rejection_seed"]),
            target_coverage=float(config["target_selective_coverage"]),
        ),
        "risk_error_association_observed_only": {
            "spearman_rho": _spearman_rho(risk, errors),
            "risk_quartiles": quartiles,
        },
        "interval_metrics_observed_only": interval,
        "censoring_statement": (
            "right-censored cases counted only; no L80 value extrapolated or point-scored"
        ),
    }


def _paired_prefix_summary(joined: Mapping[int, pd.DataFrame]) -> dict[str, object]:
    p50 = joined[50].loc[
        joined[50]["event_observed"],
        ["opaque_cell_id", "l80_cycle", "predicted_l80_cycle"],
    ]
    p100 = joined[100].loc[
        joined[100]["event_observed"],
        ["opaque_cell_id", "l80_cycle", "predicted_l80_cycle"],
    ]
    common = p50.merge(p100, on="opaque_cell_id", suffixes=("_p50", "_p100"))
    if len(common) < 25:
        raise SealedScoringError("common observed p50/p100 scoring cohort is below 25")
    error50 = absolute_log_lifetime_error(
        common["l80_cycle_p50"], common["predicted_l80_cycle_p50"]
    )
    error100 = absolute_log_lifetime_error(
        common["l80_cycle_p100"], common["predicted_l80_cycle_p100"]
    )
    delta = error100 - error50
    return {
        "common_observed_physical_cell_count": len(common),
        "p50_mean_absolute_log_error": float(np.mean(error50)),
        "p100_mean_absolute_log_error": float(np.mean(error100)),
        "p100_minus_p50_mean_absolute_log_error": float(np.mean(delta)),
        "fraction_with_lower_error_at_p100": float(np.mean(error100 < error50)),
        "interpretation": "negative mean delta favors p100 on the paired cohort",
    }


def score_prediction_commitment(
    commitment_directory: str | Path,
    sealed_truth_directory: str | Path,
    output_directory: str | Path,
    *,
    scoring_config: Mapping[str, object],
    execution_scope: str,
    scoring_authorization_receipt: Mapping[str, str] | None = None,
) -> dict[str, object]:
    """Score once and emit aggregates only; never emit cell-level joined data."""
    config = _validate_scoring_config(scoring_config)
    commitment_path = Path(commitment_directory)
    truth_path = Path(sealed_truth_directory)
    output = Path(output_directory)
    if output.name != f"sealed_score_{config['scoring_run_id']}":
        raise SealedScoringError("sealed score directory name changed")
    if output.exists() and any(output.iterdir()):
        raise FileExistsError(f"refusing to overwrite sealed score: {output}")
    authorization_id = _authorize_scoring_before_truth_open(
        commitment_path,
        truth_path,
        config=config,
        execution_scope=execution_scope,
        scoring_authorization_receipt=scoring_authorization_receipt,
    )
    commitment_tables, commitment_manifest = _load_commitment_tables(
        commitment_path
    )
    truth, truth_manifest = _read_sealed_truth(truth_path)
    if config["commitment_id"] != commitment_manifest["commitment_id"]:
        raise SealedScoringError("scoring config commitment ID changed")
    if execution_scope == "synthetic_test" and (
        not truth["opaque_cell_id"].str.startswith("SYNTHETIC_OPAQUE_").all()
        or any(
            not table["opaque_cell_id"].str.startswith("SYNTHETIC_OPAQUE_").all()
            for table in commitment_tables.values()
        )
    ):
        raise SealedScoringError("synthetic scoring accepts only synthetic opaque IDs")
    if execution_scope == "authorized_one_time_scoring":
        assert scoring_authorization_receipt is not None
        if (
            scoring_authorization_receipt["eligible_opaque_id_index_sha256"]
            != truth_manifest["eligible_opaque_id_index_sha256"]
        ):
            raise SealedScoringError("authorized eligible opaque-ID index changed")
    joined: dict[int, pd.DataFrame] = {}
    for prefix in (50, 100):
        prediction = commitment_tables[prefix]
        outcome = truth[truth["prefix_p"] == prefix]
        if set(prediction["opaque_cell_id"]) != set(outcome["opaque_cell_id"]):
            raise SealedScoringError(f"p{prefix} commitment/truth identity sets differ")
        joined[prefix] = prediction.merge(
            outcome,
            on=["opaque_cell_id", "prefix_p"],
            how="inner",
            validate="one_to_one",
        )
    metrics: dict[str, object] = {
        "schema_version": SEALED_SCORE_SCHEMA_VERSION,
        "scoring_run_id": config["scoring_run_id"],
        "evaluation_role": "process-sealed-retrospective-holdout",
        "primary_population": config["primary_evaluation_population"],
        "prefix_reports": {
            str(prefix): _score_prefix(joined[prefix], config=config)
            for prefix in (50, 100)
        },
        "paired_prefix_report": _paired_prefix_summary(joined),
        "claims_boundary": {
            "external_confirmation_claim_allowed": False,
            "formal_zero_label_interval_coverage_claim_allowed": False,
            "individual_outcomes_returned": False,
            "right_censored_L80_extrapolated": False,
        },
    }
    output.mkdir(parents=True, exist_ok=True)
    (output / "aggregate_metrics.json").write_text(
        json.dumps(metrics, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    provenance = {
        "schema_version": SEALED_SCORE_SCHEMA_VERSION,
        "scoring_run_id": config["scoring_run_id"],
        "created_at_utc": config["created_at_utc"],
        "execution_scope": execution_scope,
        "scoring_authorization_id": authorization_id,
        "commitment_id": commitment_manifest["commitment_id"],
        "truth_package_id": truth_manifest["truth_package_id"],
        "commitment_manifest_file_sha256": _sha256_file(
            commitment_path / "commitment_manifest.json"
        ),
        "truth_manifest_file_sha256": _sha256_file(
            truth_path / "truth_manifest.json"
        ),
        "eligible_opaque_id_index_sha256": truth_manifest[
            "eligible_opaque_id_index_sha256"
        ],
        "scoring_config_content_sha256": canonical_json_sha256(config),
        "scoring_code_file_sha256": _sha256_file(Path(__file__)),
        "aggregate_metrics_file_sha256": _sha256_file(
            output / "aggregate_metrics.json"
        ),
        "assertions": {
            "commitment_validated_before_join": True,
            "authorization_checked_before_truth_csv_open": True,
            "aggregate_only_output": True,
            "cell_ids_or_individual_outcomes_written": False,
            "scoring_output_authorizes_rerun": False,
        },
    }
    manifest = {
        **provenance,
        "manifest_content_sha256": canonical_json_sha256(provenance),
    }
    (output / "scoring_manifest.json").write_text(
        json.dumps(manifest, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    hashes = (
        f"{_sha256_file(output / 'aggregate_metrics.json')}  aggregate_metrics.json\n"
        f"{_sha256_file(output / 'scoring_manifest.json')}  scoring_manifest.json\n"
    )
    (output / "hashes.sha256").write_text(hashes, encoding="utf-8")
    return manifest


def validate_sealed_score_package(package_directory: str | Path) -> dict[str, object]:
    package = Path(package_directory)
    issues: list[str] = []
    if not package.is_dir():
        issues.append("sealed score directory is missing")
    else:
        observed = frozenset(path.name for path in package.iterdir())
        if observed != SCORE_FILENAMES:
            issues.append("sealed score file inventory changed")
    if issues:
        return {"status": "invalid", "machine_score_valid": False, "issues": issues}
    try:
        manifest = json.loads(
            (package / "scoring_manifest.json").read_text(encoding="utf-8")
        )
        payload = dict(manifest)
        content_hash = payload.pop("manifest_content_sha256", None)
        if canonical_json_sha256(payload) != content_hash:
            issues.append("sealed score manifest hash changed")
        if manifest.get("schema_version") != SEALED_SCORE_SCHEMA_VERSION:
            issues.append("sealed score schema changed")
        declared: dict[str, str] = {}
        for line in (package / "hashes.sha256").read_text(
            encoding="utf-8"
        ).splitlines():
            parts = line.split()
            if len(parts) != 2:
                issues.append("invalid sealed score hash line")
                continue
            declared[parts[1]] = parts[0]
        if set(declared) != {"aggregate_metrics.json", "scoring_manifest.json"}:
            issues.append("sealed score hash inventory changed")
        for filename in declared:
            if declared[filename] != _sha256_file(package / filename):
                issues.append(f"sealed score file hash changed: {filename}")
        metrics = json.loads(
            (package / "aggregate_metrics.json").read_text(encoding="utf-8")
        )
        if metrics.get("schema_version") != SEALED_SCORE_SCHEMA_VERSION:
            issues.append("aggregate metric schema changed")
        if manifest.get("aggregate_metrics_file_sha256") != _sha256_file(
            package / "aggregate_metrics.json"
        ):
            issues.append("aggregate metric manifest hash changed")
        text = json.dumps(metrics, ensure_ascii=False)
        if "SYNTHETIC_OPAQUE_" in text or "REAL_OPAQUE_" in text:
            issues.append("individual opaque IDs leaked into aggregate metrics")
    except (OSError, ValueError, KeyError, TypeError) as exc:
        issues.append(str(exc))
    return {
        "status": "valid" if not issues else "invalid",
        "machine_score_valid": not issues,
        "issues": issues,
        "rerun_authorized_by_validation": False,
    }
