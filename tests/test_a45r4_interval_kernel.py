from __future__ import annotations

import math

import pytest

from lifetwin.evaluation.a45r4_interval_kernel import (
    A45R4IntervalKernelError,
    cumulative_hazard_with_explicit_overflow,
    delayed_entry_interval_log_likelihood,
    delayed_entry_interval_probability,
    grid_contract_digest,
    piecewise_exponential_delayed_entry_log_likelihood,
)


def _exponential_hazard(time: float) -> float:
    return 0.01 * time


def test_explicit_overflow_has_exact_final_edge_boundary() -> None:
    edges = [0.0, 10.0, 20.0]
    rates = [1.0, 2.0]
    assert cumulative_hazard_with_explicit_overflow(0.0, edges, rates, 3.0) == 0.0
    assert cumulative_hazard_with_explicit_overflow(10.0, edges, rates, 3.0) == 10.0
    assert cumulative_hazard_with_explicit_overflow(20.0, edges, rates, 3.0) == 30.0
    assert cumulative_hazard_with_explicit_overflow(21.0, edges, rates, 3.0) == 33.0
    assert cumulative_hazard_with_explicit_overflow(19.999999, edges, rates, 3.0) == pytest.approx(29.999998)


@pytest.mark.parametrize(
    ("edges", "rates", "overflow", "time", "message"),
    [
        ([0.0, 1.0], [1.0, 2.0], 3.0, 1.0, "finite_rates"),
        ([0.0, 1.0], [1.0], -1.0, 1.0, "overflow_rate"),
        ([0.0, 1.0], [1.0], 1.0, -0.1, "before the grid origin"),
        ([0.0, 1.0, 1.0], [1.0, 1.0], 1.0, 1.0, "strictly increasing"),
    ],
)
def test_explicit_overflow_grid_fails_closed(
    edges: list[float],
    rates: list[float],
    overflow: float,
    time: float,
    message: str,
) -> None:
    with pytest.raises(A45R4IntervalKernelError, match=message):
        cumulative_hazard_with_explicit_overflow(time, edges, rates, overflow)


def test_delayed_entry_event_uses_max_of_left_and_entry() -> None:
    # L<E<R is a valid delayed-entry event interval.  The numerator starts at E.
    probability = delayed_entry_interval_probability(
        _exponential_hazard,
        linear_predictor=0.0,
        entry=15.0,
        left=10.0,
        right_or_censor=20.0,
        event=True,
    )
    assert probability == pytest.approx(1.0 - math.exp(-0.05))
    assert delayed_entry_interval_log_likelihood(
        _exponential_hazard,
        linear_predictor=0.0,
        entry=15.0,
        left=10.0,
        right_or_censor=20.0,
        event=True,
    ) == pytest.approx(math.log(probability))


def test_delayed_entry_event_with_left_after_entry_is_unchanged() -> None:
    probability = delayed_entry_interval_probability(
        _exponential_hazard,
        linear_predictor=0.0,
        entry=10.0,
        left=15.0,
        right_or_censor=20.0,
        event=True,
    )
    assert probability == pytest.approx(
        (math.exp(-0.15) - math.exp(-0.20)) / math.exp(-0.10)
    )


def test_delayed_entry_right_censor_requires_post_entry_followup() -> None:
    probability = delayed_entry_interval_probability(
        _exponential_hazard,
        linear_predictor=0.0,
        entry=15.0,
        left=20.0,
        right_or_censor=20.0,
        event=False,
    )
    assert probability == pytest.approx(math.exp(-0.05))
    with pytest.raises(A45R4IntervalKernelError, match="C >= E"):
        delayed_entry_interval_probability(
            _exponential_hazard,
            linear_predictor=0.0,
            entry=15.0,
            left=10.0,
            right_or_censor=10.0,
            event=False,
        )


@pytest.mark.parametrize(
    ("entry", "left", "right", "message"),
    [(20.0, 10.0, 20.0, "E >= R"), (10.0, 20.0, 15.0, "L < R")],
)
def test_unobservable_or_invalid_event_interval_fails_closed(
    entry: float, left: float, right: float, message: str
) -> None:
    with pytest.raises(A45R4IntervalKernelError, match=message):
        delayed_entry_interval_probability(
            _exponential_hazard,
            linear_predictor=0.0,
            entry=entry,
            left=left,
            right_or_censor=right,
            event=True,
        )


@pytest.mark.parametrize("event", ["false", 0, 1, None])
def test_event_status_must_be_a_strict_boolean(event: object) -> None:
    with pytest.raises(A45R4IntervalKernelError, match="JSON boolean"):
        delayed_entry_interval_probability(
            _exponential_hazard,
            linear_predictor=0.0,
            entry=10.0,
            left=10.0,
            right_or_censor=20.0,
            event=event,  # type: ignore[arg-type]
        )


def test_piecewise_delayed_entry_matches_hand_calculated_partial_bins() -> None:
    result = piecewise_exponential_delayed_entry_log_likelihood(
        [0.01, 0.02],
        [0.0, 10.0, 20.0],
        0.03,
        linear_predictor=0.0,
        entry=15.0,
        left=12.0,
        right_or_censor=25.0,
        event=True,
    )
    # H(15)=0.1+0.02*5=0.2, H(25)=0.3+0.03*5=0.45.
    expected = math.log((math.exp(-0.2) - math.exp(-0.45)) / math.exp(-0.2))
    assert result == pytest.approx(expected)


def test_grid_digest_binds_overflow_convention_and_source() -> None:
    first = grid_contract_digest([0.0, 10.0, 20.0], source_family="family-a")
    assert first == grid_contract_digest([0.0, 10.0, 20.0], source_family="family-a")
    assert first != grid_contract_digest([0.0, 10.0, 21.0], source_family="family-a")
    assert first != grid_contract_digest([0.0, 10.0, 20.0], source_family="family-b")
