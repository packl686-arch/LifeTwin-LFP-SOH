from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from lifetwin.features.early_cycle_landmark import EarlyCycleFeatureError
from lifetwin.features.early_cycle_relative_retention import (
    extract_relative_retention_landmark_features,
)


def _prefix(*, prefix_p: int = 50, scale: float = 0.04) -> pd.DataFrame:
    rows = []
    for cell_index in range(2):
        for cycle_index in range(1, prefix_p + 1):
            rows.append(
                {
                    "source_family_id": "REAL_FAMILY",
                    "campaign_id": "REAL_CAMPAIGN",
                    "snapshot_id": "REAL_SNAPSHOT",
                    "physical_cell_id": f"REAL_CELL_{cell_index}",
                    "cycle_index": cycle_index,
                    "prefix_p": prefix_p,
                    "discharge_capacity_ah": scale
                    * (1.0 - 0.0045 * (cycle_index - 1)),
                }
            )
    return pd.DataFrame(rows)


def test_relative_retention_is_scale_invariant_and_keeps_fixed_cohort() -> None:
    low_capacity = extract_relative_retention_landmark_features(
        _prefix(scale=0.04), prefix_p=50
    )
    rated_capacity = extract_relative_retention_landmark_features(
        _prefix(scale=0.25), prefix_p=50
    )

    assert np.allclose(low_capacity.soh_matrix, rated_capacity.soh_matrix)
    assert np.allclose(low_capacity.soh_matrix[:, 0], 1.0)
    assert np.all(low_capacity.soh_matrix[:, -1] < 0.8)
    assert len(low_capacity.feature_frame) == 2


def test_relative_retention_rejects_outcome_columns() -> None:
    frame = _prefix()
    frame["l80_cycle"] = 500

    with pytest.raises(EarlyCycleFeatureError, match="outcome or future"):
        extract_relative_retention_landmark_features(frame, prefix_p=50)


def test_relative_retention_requires_exact_cycle_grid() -> None:
    frame = _prefix().iloc[1:].reset_index(drop=True)

    with pytest.raises(EarlyCycleFeatureError, match="exact 1..p"):
        extract_relative_retention_landmark_features(frame, prefix_p=50)

