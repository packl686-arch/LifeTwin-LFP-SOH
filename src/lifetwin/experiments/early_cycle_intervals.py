from __future__ import annotations

from dataclasses import dataclass
import math
from typing import Mapping

import numpy as np
import pandas as pd

from lifetwin.data.integrity import canonical_json_sha256
from lifetwin.features.early_cycle_landmark import LANDMARK_ID_COLUMNS


INTERVAL_COLUMNS = (
    *LANDMARK_ID_COLUMNS,
    "predicted_l80_cycle",
    "lower_l80_cycle",
    "upper_l80_cycle",
    "nominal_interval_coverage",
)


class EarlyCycleIntervalError(ValueError):
    """Raised when a source-only interval cannot be calibrated safely."""


@dataclass(frozen=True)
class SourceConformalIntervalBundle:
    intervals: pd.DataFrame
    receipt: dict[str, object]


def _prediction_frame(frame: pd.DataFrame, *, role: str) -> pd.DataFrame:
    required = {*LANDMARK_ID_COLUMNS, "predicted_l80_cycle"}
    missing = sorted(required - set(frame))
    if missing:
        raise EarlyCycleIntervalError(f"{role} predictions are missing: {missing}")
    selected = frame.loc[:, [*LANDMARK_ID_COLUMNS, "predicted_l80_cycle"]].copy()
    if selected.duplicated(list(LANDMARK_ID_COLUMNS)).any():
        raise EarlyCycleIntervalError(f"{role} prediction identities are duplicated")
    prediction = pd.to_numeric(selected["predicted_l80_cycle"], errors="coerce")
    if not np.isfinite(prediction).all() or (prediction <= 0).any():
        raise EarlyCycleIntervalError(f"{role} predictions must be finite and positive")
    selected["predicted_l80_cycle"] = prediction.astype(float)
    return selected.sort_values(list(LANDMARK_ID_COLUMNS), kind="mergesort").reset_index(
        drop=True
    )


def _scope_receipt(
    source: pd.DataFrame,
    target: pd.DataFrame,
    *,
    execution_scope: str,
    authorization_receipt: Mapping[str, str] | None,
) -> str:
    if execution_scope == "synthetic_test":
        for frame in (source, target):
            for column in LANDMARK_ID_COLUMNS[:-1]:
                if not frame[column].astype(str).str.startswith("SYNTHETIC_").all():
                    raise EarlyCycleIntervalError(
                        "synthetic scope accepts only SYNTHETIC_ identities"
                    )
        return "SYNTHETIC_TEST_ONLY"
    if execution_scope != "authorized_development":
        raise EarlyCycleIntervalError("unsupported interval execution scope")
    required = {
        "authorization_id",
        "authorization_file_sha256",
        "authorization_content_sha256",
        "protocol_freeze_record_sha256",
    }
    if authorization_receipt is None or set(authorization_receipt) != required:
        raise EarlyCycleIntervalError(
            "authorized interval calibration requires an exact receipt"
        )
    authorization_id = str(authorization_receipt["authorization_id"])
    if not authorization_id or authorization_id.startswith("SYNTHETIC_"):
        raise EarlyCycleIntervalError("interval authorization ID is invalid")
    return authorization_id


def calibrate_source_log_residual_interval(
    source_calibration_predictions: pd.DataFrame,
    source_calibration_labels: pd.DataFrame,
    target_predictions: pd.DataFrame,
    *,
    nominal_coverage: float = 0.9,
    execution_scope: str,
    authorization_receipt: Mapping[str, str] | None = None,
) -> SourceConformalIntervalBundle:
    """Calibrate log-residual intervals without accepting target truth."""

    source = _prediction_frame(
        source_calibration_predictions, role="source calibration"
    )
    target = _prediction_frame(target_predictions, role="target")
    if set(source["source_family_id"]) & set(target["source_family_id"]):
        raise EarlyCycleIntervalError("source calibration and target families overlap")
    authorization_id = _scope_receipt(
        source,
        target,
        execution_scope=execution_scope,
        authorization_receipt=authorization_receipt,
    )
    if not math.isclose(nominal_coverage, 0.9):
        raise EarlyCycleIntervalError("primary nominal interval coverage is frozen at 0.9")
    required_labels = {
        *LANDMARK_ID_COLUMNS,
        "event_observed",
        "l80_cycle",
    }
    missing = sorted(required_labels - set(source_calibration_labels))
    if missing:
        raise EarlyCycleIntervalError(f"source calibration labels are missing: {missing}")
    labels = source_calibration_labels.loc[:, list(required_labels)].copy()
    labels["event_observed"] = labels["event_observed"].map(
        {True: True, False: False, "true": True, "false": False}
    )
    if labels["event_observed"].isna().any():
        raise EarlyCycleIntervalError("source event flags are invalid")
    observed = labels.loc[labels["event_observed"].astype(bool)].copy()
    observed["l80_cycle"] = pd.to_numeric(observed["l80_cycle"], errors="coerce")
    if not np.isfinite(observed["l80_cycle"]).all() or (
        observed["l80_cycle"] <= 0
    ).any():
        raise EarlyCycleIntervalError("observed source L80 values are invalid")
    joined = source.merge(
        observed,
        on=list(LANDMARK_ID_COLUMNS),
        how="inner",
        validate="one_to_one",
    )
    if len(joined) < 10:
        raise EarlyCycleIntervalError(
            "source conformal calibration requires at least 10 observed events"
        )
    residual = np.abs(
        np.log(joined["l80_cycle"].to_numpy(dtype=float))
        - np.log(joined["predicted_l80_cycle"].to_numpy(dtype=float))
    )
    alpha = 1 - nominal_coverage
    rank = min(len(residual), math.ceil((len(residual) + 1) * (1 - alpha)))
    radius = float(np.sort(residual)[rank - 1])
    target_log = np.log(target["predicted_l80_cycle"].to_numpy(dtype=float))
    intervals = target.copy()
    intervals["lower_l80_cycle"] = np.exp(target_log - radius)
    intervals["upper_l80_cycle"] = np.exp(target_log + radius)
    intervals["nominal_interval_coverage"] = nominal_coverage
    intervals = intervals.loc[:, list(INTERVAL_COLUMNS)]
    receipt: dict[str, object] = {
        "execution_scope": execution_scope,
        "authorization_id": authorization_id,
        "method": "source_split_conformal_absolute_log_residual",
        "nominal_interval_coverage": nominal_coverage,
        "source_observed_calibration_count": len(joined),
        "finite_sample_rank": rank,
        "absolute_log_residual_radius": radius,
        "target_prediction_count": len(target),
        "target_label_count_received": 0,
        "formal_cross_domain_coverage_claim_allowed": False,
        "interval_content_sha256": canonical_json_sha256(
            intervals.to_dict(orient="records")
        ),
    }
    return SourceConformalIntervalBundle(intervals=intervals, receipt=receipt)
