from __future__ import annotations

from dataclasses import dataclass
import math

import numpy as np
import pandas as pd

from lifetwin.data.development_release import FORBIDDEN_PREFIX_COLUMN
from lifetwin.data.integrity import canonical_frame_sha256, canonical_json_sha256


LANDMARK_ID_COLUMNS = (
    "source_family_id",
    "campaign_id",
    "snapshot_id",
    "physical_cell_id",
    "prefix_p",
)
SHARED_FEATURE_COLUMNS = (
    "soh_cycle_1",
    "soh_cycle_10",
    "soh_cycle_p",
    "delta_soh_cycle_1_to_p",
    "least_squares_slope_cycles_1_to_p",
    "least_squares_slope_last_10_cycles",
    "mean_first_difference",
    "variance_first_difference_ddof_0",
    "natural_log_variance_delta_soh_cycle_10_to_p_with_floor_1e-12",
    "minimum_soh_1_to_p",
    "maximum_soh_1_to_p",
    "mean_soh_1_to_p",
    "standard_deviation_soh_1_to_p_ddof_0",
)


class EarlyCycleFeatureError(ValueError):
    """Raised when outcome-free landmark features cannot be derived exactly."""


@dataclass(frozen=True)
class LandmarkFeatureBundle:
    prefix_p: int
    feature_frame: pd.DataFrame
    soh_matrix: np.ndarray
    feature_frame_sha256: str
    soh_matrix_sha256: str


def _slope(values: np.ndarray, *, first_cycle: int) -> float:
    cycles = np.arange(
        first_cycle, first_cycle + len(values), dtype=np.float64
    )
    centered_cycle = cycles - float(np.mean(cycles))
    denominator = float(np.dot(centered_cycle, centered_cycle))
    if denominator <= 0:
        raise EarlyCycleFeatureError("slope denominator is not positive")
    centered_value = values - float(np.mean(values))
    return float(np.dot(centered_cycle, centered_value) / denominator)


def _canonical_soh(frame: pd.DataFrame) -> pd.Series:
    candidates = [name for name in ("soh", "soh_discharge") if name in frame]
    if not candidates:
        raise EarlyCycleFeatureError("prefix rows contain no supported SOH column")
    numeric = [pd.to_numeric(frame[name], errors="coerce") for name in candidates]
    present = sum(item.notna().astype(int) for item in numeric)
    if not bool((present == 1).all()):
        raise EarlyCycleFeatureError(
            "each prefix row must define exactly one supported SOH value"
        )
    result = numeric[0]
    for item in numeric[1:]:
        result = result.combine_first(item)
    values = result.to_numpy(dtype=float)
    if not np.isfinite(values).all() or (values <= 0).any():
        raise EarlyCycleFeatureError("SOH values must be finite and positive")
    return result.astype(float)


def extract_shared_landmark_features(
    prefix_rows: pd.DataFrame, *, prefix_p: int
) -> LandmarkFeatureBundle:
    if prefix_p not in {50, 100}:
        raise EarlyCycleFeatureError("primary landmark must be 50 or 100")
    required = {
        "source_family_id",
        "campaign_id",
        "snapshot_id",
        "physical_cell_id",
        "cycle_index",
        "prefix_p",
    }
    missing = sorted(required - set(prefix_rows))
    if missing:
        raise EarlyCycleFeatureError(f"prefix rows are missing columns: {missing}")
    forbidden = sorted(
        name for name in prefix_rows if FORBIDDEN_PREFIX_COLUMN.search(name)
    )
    if forbidden:
        raise EarlyCycleFeatureError(
            f"prefix rows contain outcome or future columns: {forbidden}"
        )
    if prefix_rows.empty:
        raise EarlyCycleFeatureError("prefix rows cannot be empty")

    frame = prefix_rows.copy()
    for column in ("source_family_id", "campaign_id", "snapshot_id", "physical_cell_id"):
        if frame[column].isna().any() or (frame[column].astype(str).str.strip() == "").any():
            raise EarlyCycleFeatureError(f"{column} must be non-empty")
        frame[column] = frame[column].astype(str)
    try:
        frame["cycle_index"] = pd.to_numeric(
            frame["cycle_index"], errors="raise"
        ).astype(int)
        frame["prefix_p"] = pd.to_numeric(
            frame["prefix_p"], errors="raise"
        ).astype(int)
    except (TypeError, ValueError) as exc:
        raise EarlyCycleFeatureError("cycle index and prefix must be integral") from exc
    if not bool((frame["prefix_p"] == prefix_p).all()):
        raise EarlyCycleFeatureError("prefix declaration changed")
    frame["_canonical_soh"] = _canonical_soh(frame)

    alias_counts = (
        frame.groupby(["source_family_id", "physical_cell_id"], sort=False)[
            ["campaign_id", "snapshot_id"]
        ]
        .nunique()
        .max(axis=1)
    )
    if bool((alias_counts > 1).any()):
        raise EarlyCycleFeatureError(
            "a physical cell appears under multiple campaign or snapshot aliases"
        )

    rows: list[dict[str, object]] = []
    sequences: list[list[float]] = []
    expected_cycles = list(range(1, prefix_p + 1))
    grouping = ["source_family_id", "campaign_id", "snapshot_id", "physical_cell_id"]
    for identity, cell in frame.groupby(grouping, sort=True):
        cell = cell.sort_values("cycle_index", kind="mergesort")
        cycles = cell["cycle_index"].tolist()
        if cycles != expected_cycles:
            raise EarlyCycleFeatureError("physical-cell prefix grid is not exact 1..p")
        soh = cell["_canonical_soh"].to_numpy(dtype=np.float64)
        if not math.isfinite(float(soh[-1])) or soh[-1] <= 0.8:
            raise EarlyCycleFeatureError("physical cell is not at risk at landmark")
        differences = np.diff(soh)
        delta_from_cycle_10 = soh[9:] - soh[9]
        variance_delta = float(np.var(delta_from_cycle_10, ddof=0))
        source_family_id, campaign_id, snapshot_id, physical_cell_id = identity
        rows.append(
            {
                "source_family_id": source_family_id,
                "campaign_id": campaign_id,
                "snapshot_id": snapshot_id,
                "physical_cell_id": physical_cell_id,
                "prefix_p": prefix_p,
                "soh_cycle_1": float(soh[0]),
                "soh_cycle_10": float(soh[9]),
                "soh_cycle_p": float(soh[-1]),
                "delta_soh_cycle_1_to_p": float(soh[-1] - soh[0]),
                "least_squares_slope_cycles_1_to_p": _slope(
                    soh, first_cycle=1
                ),
                "least_squares_slope_last_10_cycles": _slope(
                    soh[-10:], first_cycle=prefix_p - 9
                ),
                "mean_first_difference": float(np.mean(differences)),
                "variance_first_difference_ddof_0": float(
                    np.var(differences, ddof=0)
                ),
                (
                    "natural_log_variance_delta_soh_cycle_10_to_p_"
                    "with_floor_1e-12"
                ): math.log(max(variance_delta, 1e-12)),
                "minimum_soh_1_to_p": float(np.min(soh)),
                "maximum_soh_1_to_p": float(np.max(soh)),
                "mean_soh_1_to_p": float(np.mean(soh)),
                "standard_deviation_soh_1_to_p_ddof_0": float(
                    np.std(soh, ddof=0)
                ),
            }
        )
        sequences.append(soh.tolist())

    columns = (*LANDMARK_ID_COLUMNS, *SHARED_FEATURE_COLUMNS)
    feature_frame = pd.DataFrame.from_records(rows, columns=columns)
    if feature_frame.empty or not np.isfinite(
        feature_frame.loc[:, list(SHARED_FEATURE_COLUMNS)].to_numpy(dtype=float)
    ).all():
        raise EarlyCycleFeatureError("derived shared features are empty or non-finite")
    soh_matrix = np.asarray(sequences, dtype=np.float64)
    if soh_matrix.shape != (len(feature_frame), prefix_p):
        raise EarlyCycleFeatureError("SOH sequence matrix shape changed")
    frame_hash = canonical_frame_sha256(
        feature_frame,
        columns=columns,
        sort_by=LANDMARK_ID_COLUMNS,
    )
    matrix_hash = canonical_json_sha256(
        {
            "identity_rows": feature_frame.loc[
                :, list(LANDMARK_ID_COLUMNS)
            ].to_dict(orient="records"),
            "soh_matrix": soh_matrix.tolist(),
        }
    )
    return LandmarkFeatureBundle(
        prefix_p=prefix_p,
        feature_frame=feature_frame,
        soh_matrix=soh_matrix,
        feature_frame_sha256=frame_hash,
        soh_matrix_sha256=matrix_hash,
    )
