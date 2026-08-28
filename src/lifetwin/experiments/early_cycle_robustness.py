from __future__ import annotations

from dataclasses import dataclass
import hashlib
import math
from typing import Mapping

import numpy as np
import pandas as pd

from lifetwin.data.integrity import canonical_frame_sha256, canonical_json_sha256
from lifetwin.features.early_cycle_landmark import (
    LANDMARK_ID_COLUMNS,
    extract_shared_landmark_features,
)


ROBUSTNESS_SCHEMA_VERSION = "lifetwin.early_cycle_target_robustness.v0.1"
FROZEN_ROBUSTNESS_SEEDS = (
    2026082411,
    2026082412,
    2026082413,
    2026082414,
    2026082415,
)
ROBUSTNESS_SCENARIOS: Mapping[str, Mapping[str, float]] = {
    "baseline_unperturbed": {"noise_sigma_soh": 0.0, "missing_fraction": 0.0},
    "noise_sigma_soh_0p0025": {
        "noise_sigma_soh": 0.0025,
        "missing_fraction": 0.0,
    },
    "noise_sigma_soh_0p005": {
        "noise_sigma_soh": 0.005,
        "missing_fraction": 0.0,
    },
    "noise_sigma_soh_0p01": {
        "noise_sigma_soh": 0.01,
        "missing_fraction": 0.0,
    },
    "missing_internal_cycles_0p05": {
        "noise_sigma_soh": 0.0,
        "missing_fraction": 0.05,
    },
    "missing_internal_cycles_0p10": {
        "noise_sigma_soh": 0.0,
        "missing_fraction": 0.10,
    },
    "missing_internal_cycles_0p20": {
        "noise_sigma_soh": 0.0,
        "missing_fraction": 0.20,
    },
    "combined_noise_0p005_missing_0p10": {
        "noise_sigma_soh": 0.005,
        "missing_fraction": 0.10,
    },
}


class EarlyCycleRobustnessError(ValueError):
    """Raised when a result-free target-prefix perturbation is not reproducible."""


@dataclass(frozen=True)
class PerturbedTargetPrefixBundle:
    prefix_rows: pd.DataFrame
    receipt: dict[str, object]


def _cell_rng(
    identity: tuple[object, ...],
    *,
    robustness_seed: int,
    scenario_id: str,
    stream_id: str,
) -> np.random.Generator:
    text = "\0".join(
        [str(robustness_seed), scenario_id, stream_id, *(str(item) for item in identity)]
    )
    seed = int.from_bytes(hashlib.sha256(text.encode()).digest()[:8], "big")
    return np.random.default_rng(seed)


def perturb_synthetic_target_prefix(
    prefix_rows: pd.DataFrame,
    *,
    prefix_p: int,
    scenario_id: str,
    robustness_seed: int,
    execution_scope: str,
) -> PerturbedTargetPrefixBundle:
    """Apply frozen target-only perturbations; real execution remains locked."""
    if execution_scope != "synthetic_test":
        raise EarlyCycleRobustnessError(
            "real robustness execution requires a future supplemental code lock"
        )
    if prefix_p not in {50, 100}:
        raise EarlyCycleRobustnessError("robustness primary landmark changed")
    if scenario_id not in ROBUSTNESS_SCENARIOS:
        raise EarlyCycleRobustnessError("robustness scenario is not frozen")
    if robustness_seed not in FROZEN_ROBUSTNESS_SEEDS:
        raise EarlyCycleRobustnessError("robustness seed is not frozen")
    try:
        input_features = extract_shared_landmark_features(
            prefix_rows, prefix_p=prefix_p
        )
    except ValueError as exc:
        raise EarlyCycleRobustnessError(str(exc)) from exc
    for column in LANDMARK_ID_COLUMNS[:-1]:
        if not input_features.feature_frame[column].astype(str).str.startswith(
            "SYNTHETIC_"
        ).all():
            raise EarlyCycleRobustnessError(
                "synthetic robustness accepts only SYNTHETIC_ identities"
            )
    soh_columns = [name for name in ("soh", "soh_discharge") if name in prefix_rows]
    if len(soh_columns) != 1:
        raise EarlyCycleRobustnessError(
            "robustness input requires exactly one global SOH column"
        )
    soh_column = soh_columns[0]
    frame = prefix_rows.copy()
    sort_columns = [*LANDMARK_ID_COLUMNS[:-1], "cycle_index"]
    frame = frame.sort_values(sort_columns, kind="mergesort").reset_index(drop=True)
    frame[soh_column] = pd.to_numeric(frame[soh_column], errors="coerce")
    scenario = ROBUSTNESS_SCENARIOS[scenario_id]
    sigma = float(scenario["noise_sigma_soh"])
    missing_fraction = float(scenario["missing_fraction"])
    grouping = list(LANDMARK_ID_COLUMNS[:-1])
    total_masked = 0
    original = frame[soh_column].to_numpy(dtype=float).copy()
    for identity, indices in frame.groupby(grouping, sort=True).groups.items():
        positions = np.asarray(list(indices), dtype=int)
        values = frame.loc[positions, soh_column].to_numpy(dtype=float).copy()
        if sigma > 0:
            noise_rng = _cell_rng(
                identity,
                robustness_seed=robustness_seed,
                scenario_id=scenario_id,
                stream_id="additive_soh_noise",
            )
            values = values + noise_rng.normal(0.0, sigma, size=len(values))
        if missing_fraction > 0:
            internal = np.arange(1, len(values) - 1, dtype=int)
            missing_count = max(1, math.floor(missing_fraction * len(internal)))
            missing_rng = _cell_rng(
                identity,
                robustness_seed=robustness_seed,
                scenario_id=scenario_id,
                stream_id="internal_cycle_missingness",
            )
            masked = np.sort(
                missing_rng.choice(internal, size=missing_count, replace=False)
            )
            observed = np.ones(len(values), dtype=bool)
            observed[masked] = False
            values[masked] = np.interp(
                masked,
                np.flatnonzero(observed),
                values[observed],
            )
            total_masked += len(masked)
        frame.loc[positions, soh_column] = values
    if not np.isfinite(frame[soh_column].to_numpy(dtype=float)).all():
        raise EarlyCycleRobustnessError("perturbed SOH contains non-finite values")
    try:
        output_features = extract_shared_landmark_features(frame, prefix_p=prefix_p)
    except ValueError as exc:
        raise EarlyCycleRobustnessError(
            "frozen perturbation made the target prefix invalid: " + str(exc)
        ) from exc
    input_hash = canonical_frame_sha256(
        prefix_rows,
        columns=tuple(prefix_rows.columns),
        sort_by=sort_columns,
    )
    output_hash = canonical_frame_sha256(
        frame,
        columns=tuple(frame.columns),
        sort_by=sort_columns,
    )
    absolute_change = np.abs(frame[soh_column].to_numpy(dtype=float) - original)
    payload: dict[str, object] = {
        "schema_version": ROBUSTNESS_SCHEMA_VERSION,
        "execution_scope": execution_scope,
        "application_role": "held_out_target_prefix_only_fixed_pipeline_no_refit",
        "scenario_id": scenario_id,
        "scenario_parameters": dict(scenario),
        "robustness_seed": robustness_seed,
        "prefix_p": prefix_p,
        "physical_cell_count": len(output_features.feature_frame),
        "prefix_row_count": len(frame),
        "masked_internal_cycle_count_before_interpolation": total_masked,
        "changed_soh_row_count": int((absolute_change > 0).sum()),
        "maximum_absolute_soh_change": float(np.max(absolute_change)),
        "mean_absolute_soh_change": float(np.mean(absolute_change)),
        "input_prefix_content_sha256": input_hash,
        "output_prefix_content_sha256": output_hash,
        "output_feature_content_sha256": output_features.feature_frame_sha256,
        "assertions": {
            "target_labels_received": False,
            "source_training_rows_received": False,
            "model_or_score_configuration_reselected": False,
            "cycle_1_and_cycle_p_masked": False,
            "missing_values_interpolated_within_prefix_only": True,
            "post_landmark_rows_received": False,
            "physical_cell_identity_changed": False,
        },
    }
    receipt = {
        **payload,
        "receipt_content_sha256": canonical_json_sha256(payload),
    }
    return PerturbedTargetPrefixBundle(prefix_rows=frame, receipt=receipt)
