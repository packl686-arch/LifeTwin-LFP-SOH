"""A5 status-vocabulary wrapper for the frozen A4 interval likelihood.

The numerical likelihood remains exactly the A4 implementation.  This active
wrapper separates successful computation from any scientific/support gate.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Sequence

import numpy as np

from lifetwin.evaluation.interval_survival import (
    evaluate_interval_censored_log_loss,
)


@dataclass(frozen=True)
class IntervalCensoredLogLossComputationA5:
    computation_status: str
    row_count: int
    interval_event_count: int
    right_censored_count: int
    mean_negative_log_likelihood: float
    total_negative_log_likelihood: float
    mean_interval_event_negative_log_likelihood: float | None
    mean_right_censor_negative_log_likelihood: float | None
    minimum_unclipped_likelihood: float
    clipped_likelihood_count: int
    probability_clip_epsilon: float
    mean_event_interval_width: float | None
    median_event_interval_width: float | None
    q90_event_interval_width: float | None
    maximum_event_interval_width: float | None

    def to_dict(self) -> dict[str, object]:
        return asdict(self)


def evaluate_interval_censored_log_loss_a5(
    left_bound_coordinate: Sequence[float] | np.ndarray,
    right_bound_coordinate: Sequence[float | None] | np.ndarray,
    censor_type: Sequence[str] | np.ndarray,
    survival_at_left_bound: Sequence[float] | np.ndarray,
    survival_at_right_bound: Sequence[float | None] | np.ndarray,
    *,
    probability_clip_epsilon: float = 1e-12,
) -> IntervalCensoredLogLossComputationA5:
    historical = evaluate_interval_censored_log_loss(
        left_bound_coordinate,
        right_bound_coordinate,
        censor_type,
        survival_at_left_bound,
        survival_at_right_bound,
        probability_clip_epsilon=probability_clip_epsilon,
    )
    values = historical.to_dict()
    values.pop("status")
    return IntervalCensoredLogLossComputationA5(
        computation_status="completed",
        **values,
    )
