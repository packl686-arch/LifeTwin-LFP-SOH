from __future__ import annotations

import pandas as pd
import pytest

from lifetwin.features.early_cycle_landmark import (
    EarlyCycleFeatureError,
    SHARED_FEATURE_COLUMNS,
    extract_shared_landmark_features,
)


def _prefix_rows(prefix: int, *, isu_style: bool = False) -> pd.DataFrame:
    rows: list[dict[str, object]] = []
    for cell_index in range(2):
        for cycle in range(1, prefix + 1):
            soh = 1.0 - cell_index * 0.001 - cycle * 0.0005
            row: dict[str, object] = {
                "source_family_id": "ISU" if isu_style else "MATR",
                "campaign_id": "ISU_CAMPAIGN" if isu_style else "MATR_CAMPAIGN",
                "snapshot_id": "SNAPSHOT",
                "physical_cell_id": f"CELL_{cell_index}",
                "cycle_index": cycle,
                "prefix_p": prefix,
            }
            row["soh_discharge" if isu_style else "soh"] = soh
            rows.append(row)
    return pd.DataFrame(rows)


@pytest.mark.parametrize("isu_style", [False, True])
def test_extracts_same_shared_schema_from_both_source_soh_names(
    isu_style: bool,
) -> None:
    bundle = extract_shared_landmark_features(
        _prefix_rows(50, isu_style=isu_style), prefix_p=50
    )

    assert bundle.soh_matrix.shape == (2, 50)
    assert tuple(bundle.feature_frame.columns[-len(SHARED_FEATURE_COLUMNS) :]) == (
        SHARED_FEATURE_COLUMNS
    )
    assert bundle.feature_frame["soh_cycle_p"].max() < 1.0
    assert len(bundle.feature_frame_sha256) == 64
    assert len(bundle.soh_matrix_sha256) == 64


def test_row_order_does_not_change_features_or_hashes() -> None:
    frame = _prefix_rows(50)
    first = extract_shared_landmark_features(frame, prefix_p=50)
    second = extract_shared_landmark_features(
        frame.sample(frac=1.0, random_state=17), prefix_p=50
    )

    pd.testing.assert_frame_equal(first.feature_frame, second.feature_frame)
    assert first.feature_frame_sha256 == second.feature_frame_sha256
    assert first.soh_matrix_sha256 == second.soh_matrix_sha256


def test_missing_cycle_fails_closed() -> None:
    frame = _prefix_rows(50)
    attacked = frame.loc[
        ~((frame["physical_cell_id"] == "CELL_0") & (frame["cycle_index"] == 20))
    ]

    with pytest.raises(EarlyCycleFeatureError, match="grid"):
        extract_shared_landmark_features(attacked, prefix_p=50)


def test_outcome_side_channel_fails_closed() -> None:
    frame = _prefix_rows(50)
    frame["l80_cycle"] = 200

    with pytest.raises(EarlyCycleFeatureError, match="outcome or future"):
        extract_shared_landmark_features(frame, prefix_p=50)


def test_both_soh_aliases_on_one_row_fail_closed() -> None:
    frame = _prefix_rows(50)
    frame["soh_discharge"] = frame["soh"]

    with pytest.raises(EarlyCycleFeatureError, match="exactly one"):
        extract_shared_landmark_features(frame, prefix_p=50)


def test_cell_below_l80_at_landmark_is_rejected() -> None:
    frame = _prefix_rows(50)
    frame.loc[
        (frame["physical_cell_id"] == "CELL_0") & (frame["cycle_index"] == 50),
        "soh",
    ] = 0.8

    with pytest.raises(EarlyCycleFeatureError, match="not at risk"):
        extract_shared_landmark_features(frame, prefix_p=50)


def test_physical_cell_alias_across_campaigns_fails_closed() -> None:
    frame = _prefix_rows(50)
    frame.loc[
        (frame["physical_cell_id"] == "CELL_0") & (frame["cycle_index"] == 50),
        "campaign_id",
    ] = "ALIAS_CAMPAIGN"

    with pytest.raises(EarlyCycleFeatureError, match="aliases"):
        extract_shared_landmark_features(frame, prefix_p=50)
