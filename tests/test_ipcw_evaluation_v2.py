from __future__ import annotations

import numpy as np
import pytest

from lifetwin.evaluation.ipcw import (
    IPCWUnavailableError,
    ReverseKaplanMeierCensoring,
    evaluate_ipcw_brier,
    freeze_ipcw_policy,
)


def _uncensored_reference(row_count: int = 40) -> ReverseKaplanMeierCensoring:
    return ReverseKaplanMeierCensoring.fit(
        np.arange(1, row_count + 1, dtype=float),
        np.zeros(row_count, dtype=bool),
        reference_ids=[f"train-{index}" for index in range(row_count)],
        source_splits=["train"] * row_count,
    )


def test_reverse_kaplan_meier_hash_is_row_order_invariant() -> None:
    time = np.array([2.0, 4.0, 3.0, 5.0])
    censored = np.array([False, True, False, True])
    identities = np.array(["a", "b", "c", "d"])
    splits = np.array(["train", "validation", "train", "validation"])
    first = ReverseKaplanMeierCensoring.fit(
        time,
        censored,
        reference_ids=identities,
        source_splits=splits,
    )
    order = np.array([3, 1, 0, 2])
    second = ReverseKaplanMeierCensoring.fit(
        time[order],
        censored[order],
        reference_ids=identities[order],
        source_splits=splits[order],
    )
    assert first.reference_sha256 == second.reference_sha256
    assert first.survival_at([0, 2, 4, 5]).tolist() == second.survival_at(
        [0, 2, 4, 5]
    ).tolist()


def test_censoring_reference_rejects_holdout_rows() -> None:
    with pytest.raises(ValueError, match="train/validation"):
        ReverseKaplanMeierCensoring.fit(
            [2, 3],
            np.array([False, True]),
            reference_ids=["train", "sealed"],
            source_splits=["train", "holdout"],
        )


def test_ipcw_brier_is_zero_for_perfect_survival_predictions() -> None:
    reference = _uncensored_reference()
    policy = freeze_ipcw_policy(
        reference,
        [2, 4, 6],
        min_effective_sample_size=5,
        min_effective_sample_fraction=0.5,
        min_event_count=1,
        min_alive_count=1,
    )
    observed_time = np.array([1, 3, 5, 7, 8, 9], dtype=float)
    censored = np.zeros(6, dtype=bool)
    survival = np.column_stack(
        [(observed_time > horizon).astype(float) for horizon in policy.evaluation_times]
    )
    result = evaluate_ipcw_brier(observed_time, censored, survival, policy)
    assert result.status == "passed"
    assert result.integrated_brier_score == pytest.approx(0.0)
    assert all(item.raw_brier_score == pytest.approx(0.0) for item in result.time_points)


def test_ipcw_brier_gives_early_censoring_zero_contribution() -> None:
    reference = _uncensored_reference()
    policy = freeze_ipcw_policy(
        reference,
        [2, 4, 6],
        min_effective_sample_size=1,
        min_effective_sample_fraction=0.1,
        min_event_count=1,
        min_alive_count=1,
    )
    result = evaluate_ipcw_brier(
        observed_time=[1, 3, 5, 7, 8, 9],
        is_censored=np.array([False, True, False, False, False, False]),
        survival_probabilities=np.full((6, 3), 0.5),
        policy=policy,
    )
    at_four = result.time_points[1]
    assert at_four.zero_contribution_censored_count == 1
    assert at_four.weight_sum_per_test_row == pytest.approx(5 / 6)


def test_ipcw_brier_rejects_nonmonotone_survival_curve() -> None:
    reference = _uncensored_reference()
    policy = freeze_ipcw_policy(
        reference,
        [2, 4],
        min_effective_sample_size=1,
        min_effective_sample_fraction=0.1,
        min_event_count=0,
        min_alive_count=0,
    )
    with pytest.raises(ValueError, match="cannot increase"):
        evaluate_ipcw_brier(
            observed_time=[1, 3],
            is_censored=np.zeros(2, dtype=bool),
            survival_probabilities=[[0.2, 0.3], [0.8, 0.7]],
            policy=policy,
        )


def test_policy_refuses_grid_beyond_development_followup() -> None:
    reference = _uncensored_reference(row_count=10)
    with pytest.raises(IPCWUnavailableError, match="follow-up support"):
        freeze_ipcw_policy(reference, [2, 11])
