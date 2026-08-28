from __future__ import annotations

import math

import pytest

from lifetwin.evaluation.a45_delayed_entry_contract import (
    DelayedEntryContractError,
    classify_interval_entry,
    score_interval_event,
    score_right_censor,
)


def _survival(time: float) -> float:
    return math.exp(-0.01 * time)


def test_entry_before_or_equal_left_is_scoreable_and_has_valid_probability() -> None:
    before = score_interval_event(5.0, 10.0, 20.0, _survival)
    equal = score_interval_event(10.0, 10.0, 20.0, _survival)
    assert before.status == "interval_scored"
    assert equal.likelihood == pytest.approx(1.0 - math.exp(-0.1))
    assert 0.0 <= before.likelihood <= 1.0


@pytest.mark.parametrize(
    ("entry", "expected"),
    [(5.0, "entry_at_or_before_left"), (10.0, "entry_at_or_before_left"), (15.0, "entry_inside_interval"), (20.0, "entry_at_or_after_right")],
)
def test_interval_entry_relation_is_explicit(entry: float, expected: str) -> None:
    assert classify_interval_entry(entry, 10.0, 20.0) == expected


def test_entry_inside_interval_and_at_or_after_right_fail_closed() -> None:
    with pytest.raises(DelayedEntryContractError, match="do not replace"):
        score_interval_event(15.0, 10.0, 20.0, _survival)
    with pytest.raises(DelayedEntryContractError, match="at_or_after_right"):
        score_interval_event(20.0, 10.0, 20.0, _survival)


def test_right_censor_before_entry_fails_and_valid_delayed_entry_scores() -> None:
    with pytest.raises(DelayedEntryContractError, match="censor_before_entry"):
        score_right_censor(20.0, 19.0, _survival)
    result = score_right_censor(10.0, 20.0, _survival)
    assert result.likelihood == pytest.approx(math.exp(-0.1))


def test_exact_origin_e_zero_reduces_to_unconditioned_term() -> None:
    result = score_interval_event(0.0, 10.0, 20.0, _survival)
    assert result.survival_at_entry == pytest.approx(1.0)
    assert result.likelihood == pytest.approx(math.exp(-0.1) - math.exp(-0.2))


@pytest.mark.parametrize("bad", [float("nan"), float("inf"), -1.0])
def test_nonfinite_or_negative_coordinates_fail_closed(bad: float) -> None:
    with pytest.raises(DelayedEntryContractError):
        score_interval_event(bad, 10.0, 20.0, _survival)
