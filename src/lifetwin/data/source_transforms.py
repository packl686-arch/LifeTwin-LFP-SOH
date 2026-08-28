from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Sequence

import numpy as np
import pandas as pd

from lifetwin.data.integrity import canonical_frame_sha256, canonical_json_sha256


class SourceTransformError(ValueError):
    """Raised when a source-only transformation could leak target information."""


@dataclass(frozen=True)
class TrainingStandardizer:
    schema_version: str
    feature_columns: tuple[str, ...]
    identity_columns: tuple[str, ...]
    location: tuple[float, ...]
    scale: tuple[float, ...]
    fit_row_count: int
    fit_cell_count: int
    training_identity_sha256: str
    training_values_sha256: str
    split_column: str
    state_sha256: str


def fit_training_standardizer(
    frame: pd.DataFrame,
    *,
    feature_columns: Sequence[str],
    identity_columns: Sequence[str] = ("source_family_id", "physical_cell_id"),
    split_column: str = "split",
) -> TrainingStandardizer:
    """Fit mean/scale on rows explicitly marked ``train`` and nothing else."""

    if not feature_columns:
        raise SourceTransformError("At least one feature column is required")
    if len(set(feature_columns)) != len(feature_columns):
        raise SourceTransformError("feature_columns cannot contain duplicates")
    required = set([*feature_columns, *identity_columns, split_column])
    missing = sorted(required - set(frame.columns))
    if missing:
        raise SourceTransformError(f"Missing standardizer columns: {missing}")

    split = frame[split_column].astype("string")
    allowed = {"train", "validation", "test"}
    observed = set(split.dropna())
    if split.isna().any() or not observed <= allowed:
        raise SourceTransformError("split contains null or unsupported role labels")
    training = frame.loc[split == "train"].copy()
    if training.empty:
        raise SourceTransformError("No source-training rows are available for fitting")
    if training[list(identity_columns)].isna().any().any():
        raise SourceTransformError("Training identity columns cannot contain nulls")

    numeric = training.loc[:, list(feature_columns)].apply(
        pd.to_numeric, errors="coerce"
    )
    if numeric.isna().any().any() or (~np.isfinite(numeric.to_numpy())).any():
        raise SourceTransformError("Training features must be finite numeric values")
    location_values = numeric.mean(axis=0).to_numpy(dtype=float)
    scale_values = np.array(
        numeric.std(axis=0, ddof=0).to_numpy(dtype=float), copy=True
    )
    scale_values[np.isclose(scale_values, 0.0)] = 1.0

    identity_frame = training.loc[:, list(identity_columns)].drop_duplicates()
    identity_hash = canonical_frame_sha256(
        identity_frame,
        columns=tuple(identity_columns),
        sort_by=tuple(identity_columns),
    )
    value_hash_columns = [*identity_columns, *feature_columns]
    values_hash = canonical_frame_sha256(
        training,
        columns=value_hash_columns,
        sort_by=value_hash_columns,
    )
    payload = {
        "schema_version": "lifetwin.source_standardizer.v0.1",
        "feature_columns": list(feature_columns),
        "identity_columns": list(identity_columns),
        "location": [float(value) for value in location_values],
        "scale": [float(value) for value in scale_values],
        "fit_row_count": int(len(training)),
        "fit_cell_count": int(len(identity_frame)),
        "training_identity_sha256": identity_hash,
        "training_values_sha256": values_hash,
        "split_column": split_column,
    }
    return TrainingStandardizer(
        schema_version=str(payload["schema_version"]),
        feature_columns=tuple(payload["feature_columns"]),
        identity_columns=tuple(payload["identity_columns"]),
        location=tuple(payload["location"]),
        scale=tuple(payload["scale"]),
        fit_row_count=int(payload["fit_row_count"]),
        fit_cell_count=int(payload["fit_cell_count"]),
        training_identity_sha256=str(payload["training_identity_sha256"]),
        training_values_sha256=str(payload["training_values_sha256"]),
        split_column=str(payload["split_column"]),
        state_sha256=canonical_json_sha256(payload),
    )


def apply_training_standardizer(
    frame: pd.DataFrame, state: TrainingStandardizer
) -> pd.DataFrame:
    """Apply an immutable source-fitted state without inspecting split statistics."""

    missing = sorted(set(state.feature_columns) - set(frame.columns))
    if missing:
        raise SourceTransformError(f"Missing transform feature columns: {missing}")
    payload = asdict(state)
    recorded_hash = payload.pop("state_sha256")
    payload["feature_columns"] = list(payload["feature_columns"])
    payload["identity_columns"] = list(payload["identity_columns"])
    payload["location"] = list(payload["location"])
    payload["scale"] = list(payload["scale"])
    if canonical_json_sha256(payload) != recorded_hash:
        raise SourceTransformError("Standardizer state hash does not match its payload")

    numeric = frame.loc[:, list(state.feature_columns)].apply(
        pd.to_numeric, errors="coerce"
    )
    if numeric.isna().any().any() or (~np.isfinite(numeric.to_numpy())).any():
        raise SourceTransformError("Transform features must be finite numeric values")
    transformed = frame.copy()
    transformed.loc[:, list(state.feature_columns)] = (
        numeric.to_numpy(dtype=float) - np.asarray(state.location)
    ) / np.asarray(state.scale)
    return transformed
