from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from lifetwin.experiments.early_cycle_intervals import (
    EarlyCycleIntervalError,
    calibrate_source_log_residual_interval,
)
from lifetwin.features.early_cycle_landmark import LANDMARK_ID_COLUMNS


def _predictions(family: str, campaign: str, *, cells: int) -> pd.DataFrame:
    rows = []
    for index in range(cells):
        rows.append(
            {
                "source_family_id": family,
                "campaign_id": campaign,
                "snapshot_id": f"SYNTHETIC_{campaign}_SNAPSHOT",
                "physical_cell_id": f"SYNTHETIC_{campaign}_CELL_{index:03d}",
                "prefix_p": 50,
                "predicted_l80_cycle": 100.0 + index,
            }
        )
    return pd.DataFrame(rows)


def _labels(predictions: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for index, identity in enumerate(
        predictions.loc[:, list(LANDMARK_ID_COLUMNS)].to_dict(orient="records")
    ):
        rows.append(
            {
                **identity,
                "event_observed": True,
                "l80_cycle": (100.0 + index) * (1.1 if index % 2 else 0.9),
            }
        )
    return pd.DataFrame(rows)


def test_source_log_residual_interval_is_symmetric_on_log_scale() -> None:
    source = _predictions("SYNTHETIC_SOURCE", "SYNTHETIC_SOURCE", cells=20)
    target = _predictions("SYNTHETIC_TARGET", "SYNTHETIC_TARGET", cells=3)
    bundle = calibrate_source_log_residual_interval(
        source,
        _labels(source),
        target,
        execution_scope="synthetic_test",
    )

    ratio_upper = (
        bundle.intervals["upper_l80_cycle"]
        / bundle.intervals["predicted_l80_cycle"]
    )
    ratio_lower = (
        bundle.intervals["predicted_l80_cycle"]
        / bundle.intervals["lower_l80_cycle"]
    )
    assert np.allclose(ratio_upper, ratio_lower)
    assert bundle.receipt["source_observed_calibration_count"] == 20
    assert bundle.receipt["target_label_count_received"] == 0
    assert bundle.receipt["formal_cross_domain_coverage_claim_allowed"] is False


def test_censored_source_rows_do_not_calibrate_residual_quantile() -> None:
    source = _predictions("SYNTHETIC_SOURCE", "SYNTHETIC_SOURCE", cells=12)
    labels = _labels(source)
    labels.loc[labels.index[-2:], "event_observed"] = False
    labels.loc[labels.index[-2:], "l80_cycle"] = np.nan
    target = _predictions("SYNTHETIC_TARGET", "SYNTHETIC_TARGET", cells=2)
    bundle = calibrate_source_log_residual_interval(
        source,
        labels,
        target,
        execution_scope="synthetic_test",
    )

    assert bundle.receipt["source_observed_calibration_count"] == 10


def test_fewer_than_ten_observed_calibration_events_fails_closed() -> None:
    source = _predictions("SYNTHETIC_SOURCE", "SYNTHETIC_SOURCE", cells=9)
    target = _predictions("SYNTHETIC_TARGET", "SYNTHETIC_TARGET", cells=2)

    with pytest.raises(EarlyCycleIntervalError, match="at least 10"):
        calibrate_source_log_residual_interval(
            source,
            _labels(source),
            target,
            execution_scope="synthetic_test",
        )


def test_non_primary_nominal_coverage_fails_closed() -> None:
    source = _predictions("SYNTHETIC_SOURCE", "SYNTHETIC_SOURCE", cells=20)
    target = _predictions("SYNTHETIC_TARGET", "SYNTHETIC_TARGET", cells=2)

    with pytest.raises(EarlyCycleIntervalError, match="frozen at 0.9"):
        calibrate_source_log_residual_interval(
            source,
            _labels(source),
            target,
            nominal_coverage=0.8,
            execution_scope="synthetic_test",
        )


def test_source_target_family_overlap_fails_closed() -> None:
    source = _predictions("SYNTHETIC_SHARED", "SYNTHETIC_SOURCE", cells=20)
    target = _predictions("SYNTHETIC_SHARED", "SYNTHETIC_TARGET", cells=2)

    with pytest.raises(EarlyCycleIntervalError, match="overlap"):
        calibrate_source_log_residual_interval(
            source,
            _labels(source),
            target,
            execution_scope="synthetic_test",
        )
