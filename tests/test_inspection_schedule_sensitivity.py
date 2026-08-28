from __future__ import annotations

import math

import pytest

from lifetwin.evaluation.inspection_schedule_sensitivity import (
    InspectionSchedule,
    InspectionScheduleError,
    ObservedInterval,
    coarsen_interval_to_schedule,
    deterministic_exponential_quantiles,
    exponential_interval_nll,
    observe_latent_event,
    summarize_common_schedule_sensitivity,
)


def _dense() -> InspectionSchedule:
    return InspectionSchedule("dense_step_1", tuple(float(value) for value in range(1001)))


def _common() -> InspectionSchedule:
    return InspectionSchedule(
        "common_step_100", tuple(float(value) for value in range(0, 1001, 100))
    )


def test_same_latent_event_has_schedule_specific_interval() -> None:
    dense = observe_latent_event(145.2, _dense(), censor_time=1000.0)
    common = observe_latent_event(145.2, _common(), censor_time=1000.0)
    assert dense == ObservedInterval(True, 0.0, 145.0, 146.0)
    assert common == ObservedInterval(True, 0.0, 100.0, 200.0)
    assert coarsen_interval_to_schedule(dense, _common()) == common


def test_sparse_interval_has_lower_raw_nll_under_same_true_model() -> None:
    dense = observe_latent_event(145.2, _dense(), censor_time=1000.0)
    common = observe_latent_event(145.2, _common(), censor_time=1000.0)
    assert exponential_interval_nll(common, rate=0.003) < exponential_interval_nll(
        dense, rate=0.003
    )


def test_coarsened_dense_cohort_matches_direct_common_schedule_exactly() -> None:
    latent = deterministic_exponential_quantiles(rate=0.003, count=1000)
    result = summarize_common_schedule_sensitivity(
        latent,
        dense_schedule=_dense(),
        common_schedule=_common(),
        rate=0.003,
        censor_time=1000.0,
    )
    assert result["latent_cohort_count"] == 1000
    assert result["coarsened_dense_matches_direct_common"] is True
    assert result["coarsened_dense_nll_minus_direct_common_nll"] == pytest.approx(0.0)
    assert result["raw_common_minus_dense_nll"] < 0.0


def test_schedule_digest_is_outcome_free_and_bound_to_visit_times() -> None:
    digest = _common().digest()
    assert digest == _common().digest()
    assert digest != InspectionSchedule("common_step_100", (0.0, 100.0, 201.0)).digest()
    # Latent outcomes are not accepted by the digest API and cannot change it.
    assert digest == _common().digest()


def test_delayed_entry_overlap_uses_conditional_interval_mass() -> None:
    row = ObservedInterval(True, 150.0, 100.0, 200.0)
    expected = -math.log(1.0 - math.exp(-0.003 * 50.0))
    assert exponential_interval_nll(row, rate=0.003) == pytest.approx(expected)


@pytest.mark.parametrize(
    "row",
    [
        ObservedInterval(True, 0.0, 100.0, 200.0),
        ObservedInterval(False, 0.0, 200.0, 200.0),
    ],
)
def test_common_schedule_coarsening_preserves_event_or_censor_status(
    row: ObservedInterval,
) -> None:
    result = coarsen_interval_to_schedule(row, _common())
    assert result.event is row.event


def test_common_schedule_must_be_predeclared_refinement_subset() -> None:
    incompatible = InspectionSchedule("not_subset", (0.0, 99.5, 1000.0))
    with pytest.raises(InspectionScheduleError, match="exact subset"):
        summarize_common_schedule_sensitivity(
            [100.5, 200.5],
            dense_schedule=_dense(),
            common_schedule=incompatible,
            rate=0.003,
            censor_time=1000.0,
        )


@pytest.mark.parametrize("bad_event", ["false", 0, 1, None])
def test_observed_interval_requires_strict_boolean(bad_event: object) -> None:
    with pytest.raises(InspectionScheduleError, match="JSON boolean"):
        ObservedInterval(bad_event, 0.0, 1.0, 2.0)  # type: ignore[arg-type]
