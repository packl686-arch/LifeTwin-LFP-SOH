from __future__ import annotations

import csv
import hashlib
import json
import math
from pathlib import Path
import re
from typing import Mapping

import numpy as np
import pandas as pd

from lifetwin.data.integrity import canonical_json_sha256


PREDICTION_COMMITMENT_SCHEMA_VERSION = "lifetwin.prediction_commitment.v0.1"
COMMITMENT_COLUMNS = (
    "opaque_cell_id",
    "prefix_p",
    "predicted_l80_cycle",
    "lower_l80_cycle",
    "upper_l80_cycle",
    "uncertainty_log_scale",
    "ambiguity_percentile",
    "domain_percentile",
    "joint_risk_score",
    "decision",
    "decision_reason",
)
COMMITMENT_FILENAMES = {
    50: "predictions_p050.csv",
    100: "predictions_p100.csv",
}
HASHED_FILENAMES = (
    "predictions_p050.csv",
    "predictions_p100.csv",
    "commitment_config.json",
    "commitment_manifest.json",
)
REQUIRED_FILENAMES = frozenset((*HASHED_FILENAMES, "hashes.sha256"))
_SHA256 = re.compile(r"^[0-9a-f]{64}$")


class PredictionCommitmentError(ValueError):
    """Raised when a truth-free prediction commitment is not immutable."""


def _sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _validate_table(frame: pd.DataFrame, *, prefix_p: int) -> pd.DataFrame:
    if tuple(frame.columns) != COMMITMENT_COLUMNS:
        raise PredictionCommitmentError("prediction commitment columns changed")
    if len(frame) < 25:
        raise PredictionCommitmentError("prediction commitment has fewer than 25 cells")
    result = frame.copy()
    if result["opaque_cell_id"].isna().any() or (
        result["opaque_cell_id"].astype(str).str.strip() == ""
    ).any():
        raise PredictionCommitmentError("opaque IDs must be non-empty")
    result["opaque_cell_id"] = result["opaque_cell_id"].astype(str)
    if result["opaque_cell_id"].duplicated().any():
        raise PredictionCommitmentError("opaque IDs are duplicated within a prefix")
    declared_prefix = pd.to_numeric(result["prefix_p"], errors="coerce")
    if not bool((declared_prefix == prefix_p).all()):
        raise PredictionCommitmentError("prediction prefix declaration changed")
    result["prefix_p"] = prefix_p
    numeric_columns = (
        "predicted_l80_cycle",
        "lower_l80_cycle",
        "upper_l80_cycle",
        "uncertainty_log_scale",
        "ambiguity_percentile",
        "domain_percentile",
        "joint_risk_score",
    )
    for column in numeric_columns:
        result[column] = pd.to_numeric(result[column], errors="coerce")
    numeric = result.loc[:, list(numeric_columns)].to_numpy(dtype=float)
    if not np.isfinite(numeric).all():
        raise PredictionCommitmentError("prediction commitment values must be finite")
    if (
        (result["predicted_l80_cycle"] <= prefix_p).any()
        or (result["lower_l80_cycle"] <= 0).any()
        or (result["upper_l80_cycle"] < result["lower_l80_cycle"]).any()
        or (result["predicted_l80_cycle"] < result["lower_l80_cycle"]).any()
        or (result["predicted_l80_cycle"] > result["upper_l80_cycle"]).any()
        or (result["uncertainty_log_scale"] < 0).any()
    ):
        raise PredictionCommitmentError("prediction or interval scale is invalid")
    for column in ("ambiguity_percentile", "domain_percentile", "joint_risk_score"):
        if not result[column].between(0, 1).all():
            raise PredictionCommitmentError(f"{column} must lie in [0, 1]")
    if not set(result["decision"]) <= {"accept", "abstain"}:
        raise PredictionCommitmentError("commitment decisions changed")
    if result["decision_reason"].isna().any() or (
        result["decision_reason"].astype(str).str.strip() == ""
    ).any():
        raise PredictionCommitmentError("decision reasons must be non-empty")
    return result.sort_values("opaque_cell_id", kind="mergesort").reset_index(drop=True)


def _validate_config(config: Mapping[str, object]) -> dict[str, object]:
    fields = {
        "commitment_id",
        "created_at_utc",
        "design_lock_file_sha256",
        "development_release_plan_file_sha256",
        "model_configuration_sha256",
        "score_configuration_sha256",
        "code_bundle_sha256",
        "environment_lock_sha256",
        "tie_break_seed",
        "threshold_scenario",
        "target_selective_coverage",
    }
    if set(config) != fields:
        raise PredictionCommitmentError("commitment configuration fields changed")
    result = dict(config)
    if not str(result["commitment_id"]).strip():
        raise PredictionCommitmentError("commitment ID must be non-empty")
    for field in (
        "design_lock_file_sha256",
        "development_release_plan_file_sha256",
        "model_configuration_sha256",
        "score_configuration_sha256",
        "code_bundle_sha256",
        "environment_lock_sha256",
    ):
        if not _SHA256.fullmatch(str(result[field])):
            raise PredictionCommitmentError(f"{field} is not a SHA-256 digest")
    if isinstance(result["tie_break_seed"], bool) or not isinstance(
        result["tie_break_seed"], int
    ):
        raise PredictionCommitmentError("tie-break seed must be an integer")
    if result["threshold_scenario"] not in {
        "source_threshold",
        "target_unlabeled_batch_ranking",
    }:
        raise PredictionCommitmentError("threshold scenario changed")
    if not math.isclose(float(result["target_selective_coverage"]), 0.8):
        raise PredictionCommitmentError("target selective coverage changed")
    return result


def _execution_receipt(
    tables: Mapping[int, pd.DataFrame],
    *,
    execution_scope: str,
    input_open_authorization_receipt: Mapping[str, str] | None,
) -> str:
    if execution_scope == "synthetic_test":
        if any(
            not table["opaque_cell_id"].str.startswith("SYNTHETIC_OPAQUE_").all()
            for table in tables.values()
        ):
            raise PredictionCommitmentError(
                "synthetic commitment accepts only SYNTHETIC_OPAQUE_ IDs"
            )
        return "SYNTHETIC_INPUT_ONLY"
    if execution_scope != "authorized_holdout_input":
        raise PredictionCommitmentError("unsupported commitment execution scope")
    required = {
        "input_open_authorization_id",
        "input_open_authorization_file_sha256",
        "model_freeze_record_sha256",
        "holdout_prefix_package_manifest_sha256",
    }
    if (
        input_open_authorization_receipt is None
        or set(input_open_authorization_receipt) != required
        or not str(
            input_open_authorization_receipt["input_open_authorization_id"]
        ).strip()
    ):
        raise PredictionCommitmentError(
            "authorized holdout input requires an exact authorization receipt"
        )
    return str(input_open_authorization_receipt["input_open_authorization_id"])


def write_prediction_commitment(
    predictions_by_prefix: Mapping[int, pd.DataFrame],
    output_directory: str | Path,
    *,
    commitment_config: Mapping[str, object],
    execution_scope: str,
    input_open_authorization_receipt: Mapping[str, str] | None = None,
) -> dict[str, object]:
    if set(predictions_by_prefix) != {50, 100}:
        raise PredictionCommitmentError("p50 and p100 commitments are both required")
    tables = {
        prefix: _validate_table(predictions_by_prefix[prefix], prefix_p=prefix)
        for prefix in (50, 100)
    }
    common = len(
        set(tables[50]["opaque_cell_id"]) & set(tables[100]["opaque_cell_id"])
    )
    if common < 25:
        raise PredictionCommitmentError("common p50/p100 opaque cohort is below 25")
    config = _validate_config(commitment_config)
    authorization_id = _execution_receipt(
        tables,
        execution_scope=execution_scope,
        input_open_authorization_receipt=input_open_authorization_receipt,
    )
    output = Path(output_directory)
    expected_name = f"prediction_commitment_{config['commitment_id']}"
    if output.name != expected_name:
        raise PredictionCommitmentError("prediction commitment directory name changed")
    if output.exists() and any(output.iterdir()):
        raise FileExistsError(f"refusing to overwrite prediction commitment: {output}")
    output.mkdir(parents=True, exist_ok=True)
    for prefix in (50, 100):
        tables[prefix].to_csv(
            output / COMMITMENT_FILENAMES[prefix],
            index=False,
            columns=list(COMMITMENT_COLUMNS),
            lineterminator="\n",
        )
    config_payload = {
        **config,
        "truth_fields_present": False,
        "individual_outcomes_present": False,
        "commitment_config_content_sha256": canonical_json_sha256(config),
    }
    (output / "commitment_config.json").write_text(
        json.dumps(config_payload, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    content_hashes = {
        filename: _sha256_file(output / filename)
        for filename in (
            "predictions_p050.csv",
            "predictions_p100.csv",
            "commitment_config.json",
        )
    }
    payload: dict[str, object] = {
        "schema_version": PREDICTION_COMMITMENT_SCHEMA_VERSION,
        "commitment_id": config["commitment_id"],
        "created_at_utc": config["created_at_utc"],
        "execution_scope": execution_scope,
        "input_open_authorization_id": authorization_id,
        "prefix_cell_counts": {
            "50": len(tables[50]),
            "100": len(tables[100]),
        },
        "common_opaque_cell_count": common,
        "accepted_counts": {
            str(prefix): int((tables[prefix]["decision"] == "accept").sum())
            for prefix in (50, 100)
        },
        "content_file_sha256": content_hashes,
        "assertions": {
            "truth_received_by_commitment_writer": False,
            "individual_outcomes_in_commitment": False,
            "configuration_and_predictions_committed_together": True,
            "p50_and_p100_both_committed": True,
            "commitment_itself_authorizes_truth_release": False,
            "commitment_itself_authorizes_scoring": False,
        },
    }
    manifest = {
        **payload,
        "manifest_content_sha256": canonical_json_sha256(payload),
    }
    (output / "commitment_manifest.json").write_text(
        json.dumps(manifest, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    hashes = [
        f"{_sha256_file(output / filename)}  {filename}"
        for filename in HASHED_FILENAMES
    ]
    (output / "hashes.sha256").write_text(
        "\n".join(hashes) + "\n", encoding="utf-8"
    )
    return manifest


def validate_prediction_commitment(
    package_directory: str | Path,
) -> dict[str, object]:
    package = Path(package_directory)
    issues: list[str] = []
    if not package.is_dir():
        return {
            "status": "invalid",
            "machine_commitment_valid": False,
            "issues": ["commitment directory is missing"],
            "truth_release_authorized_by_validation": False,
            "scoring_authorized_by_validation": False,
        }
    observed_files = frozenset(path.name for path in package.iterdir())
    if observed_files != REQUIRED_FILENAMES:
        issues.append("commitment file inventory changed")
    if not REQUIRED_FILENAMES <= observed_files:
        return {
            "status": "invalid",
            "machine_commitment_valid": False,
            "issues": issues,
            "truth_release_authorized_by_validation": False,
            "scoring_authorized_by_validation": False,
        }
    manifest = json.loads(
        (package / "commitment_manifest.json").read_text(encoding="utf-8")
    )
    payload = dict(manifest)
    content_hash = payload.pop("manifest_content_sha256", None)
    if canonical_json_sha256(payload) != content_hash:
        issues.append("commitment manifest hash changed")
    if manifest.get("schema_version") != PREDICTION_COMMITMENT_SCHEMA_VERSION:
        issues.append("commitment schema changed")
    declared_hashes: dict[str, str] = {}
    for line in (package / "hashes.sha256").read_text(encoding="utf-8").splitlines():
        parts = line.split()
        if len(parts) != 2:
            issues.append("invalid hashes.sha256 line")
            continue
        declared_hashes[parts[1]] = parts[0]
    if set(declared_hashes) != set(HASHED_FILENAMES):
        issues.append("commitment hash inventory changed")
    for filename in HASHED_FILENAMES:
        if declared_hashes.get(filename) != _sha256_file(package / filename):
            issues.append(f"commitment file hash changed: {filename}")
    try:
        tables = {}
        for prefix in (50, 100):
            with (package / COMMITMENT_FILENAMES[prefix]).open(
                "r", encoding="utf-8-sig", newline=""
            ) as stream:
                tables[prefix] = _validate_table(
                    pd.DataFrame(list(csv.DictReader(stream))), prefix_p=prefix
                )
        common = len(
            set(tables[50]["opaque_cell_id"])
            & set(tables[100]["opaque_cell_id"])
        )
        if common != manifest.get("common_opaque_cell_count"):
            issues.append("common opaque cohort count changed")
    except (OSError, ValueError, KeyError, TypeError) as exc:
        issues.append(str(exc))
    return {
        "status": "valid" if not issues else "invalid",
        "machine_commitment_valid": not issues,
        "issues": issues,
        "truth_release_authorized_by_validation": False,
        "scoring_authorized_by_validation": False,
    }
