from __future__ import annotations

import numpy as np
import pytest

from lifetwin.experiments import a61r1_interval_pairwise_lodo as a61r1


def test_probability_saturation_is_bounded_and_counted() -> None:
    bounded, count = a61r1.bounded_probability(
        np.asarray([0.0, 1.0, 0.25, 0.75]), stage="fixture"
    )

    assert count == 2
    assert bounded.tolist() == [
        a61r1.PROBABILITY_EPSILON,
        1.0 - a61r1.PROBABILITY_EPSILON,
        0.25,
        0.75,
    ]


@pytest.mark.parametrize(
    "bad", [np.asarray([np.nan]), np.asarray([np.inf]), np.asarray([[0.5]])]
)
def test_nonfinite_or_wrong_shape_probability_fails_closed(bad: np.ndarray) -> None:
    with pytest.raises(ValueError, match="malformed or non-finite"):
        a61r1.bounded_probability(bad, stage="fixture")
