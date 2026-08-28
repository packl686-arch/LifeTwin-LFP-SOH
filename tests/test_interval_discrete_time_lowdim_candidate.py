from __future__ import annotations

import copy
import json
import math
from pathlib import Path

import numpy as np
import pytest
from scipy.special import expit, logit

from lifetwin.models.interval_discrete_time_lowdim_candidate import (
    BASELINE_PARAMETER_COUNT,
    CANDIDATE_PATH,
    COORDINATE_SUPPORT_SHA256,
    LOWDIM_BASIS_SHA256,
    MAX_TOTAL_PARAMETER_COUNT,
    SEGMENT_ENDS,
    LowDimensionalDiscreteTimeCandidateError,
    LowDimensionalIntervalDiscreteTimeCandidate,
    lowdim_basis_payload,
    observation_log_likelihood_from_segment_hazards,
    validate_candidate_file,
    validate_candidate_payload,
    validate_outcome_free_basis,
)


ROOT = Path(__file__).resolve().parents[1]


def _segment_for_coordinate(coordinate: int) -> int:
    return int(np.searchsorted(SEGMENT_ENDS, coordinate, side="left"))


def _synthetic_interval_rows(
    row_count: int,
    *,
    seed: int,
    true_beta: float = 0.35,
    entry_by_row: np.ndarray | None = None,
    feature_by_row: np.ndarray | None = None,
    censor_coordinate: int = 3_200,
    inspection_cadence: int = 20,
) -> tuple[np.ndarray, np.ndarray, list[int | None], np.ndarray, np.ndarray, list[str]]:
    rng = np.random.default_rng(seed)
    if feature_by_row is None:
        feature = rng.normal(size=row_count)
    else:
        feature = np.asarray(feature_by_row, dtype=float)
    if entry_by_row is None:
        entry = np.where(np.arange(row_count) % 3 == 0, 200, 0)
    else:
        entry = np.asarray(entry_by_row, dtype=int)
    if feature.shape != (row_count,) or entry.shape != (row_count,):
        raise AssertionError("Synthetic fixture inputs have the wrong shape")

    true_alpha = logit(
        np.asarray(
            [0.00105, 0.00100, 0.00095, 0.00090, 0.00085, 0.00080, 0.00075, 0.00070]
        )
    )
    left = np.empty(row_count, dtype=int)
    right: list[int | None] = []
    event = np.empty(row_count, dtype=bool)
    for row in range(row_count):
        event_coordinate: int | None = None
        for coordinate in range(int(entry[row]) + 1, censor_coordinate + 1):
            segment = _segment_for_coordinate(coordinate)
            hazard = float(expit(true_alpha[segment] + true_beta * feature[row]))
            if rng.random() < hazard:
                event_coordinate = coordinate
                break
        if event_coordinate is None:
            event[row] = False
            left[row] = censor_coordinate
            right.append(None)
        else:
            event[row] = True
            lower = ((event_coordinate - 1) // inspection_cadence) * inspection_cadence
            upper = (
                (event_coordinate + inspection_cadence - 1) // inspection_cadence
            ) * inspection_cadence
            left[row] = max(int(entry[row]), lower)
            right.append(min(upper, censor_coordinate))
    family = ["family-a" if row % 5 else "family-b" for row in range(row_count)]
    return feature[:, None], left, right, event, entry, family


def _fit_fixture(
    row_count: int,
    *,
    seed: int,
    smoothness: float = 0.1,
    **kwargs: object,
) -> LowDimensionalIntervalDiscreteTimeCandidate:
    features, left, right, event, entry, families = _synthetic_interval_rows(
        row_count, seed=seed, **kwargs
    )
    return LowDimensionalIntervalDiscreteTimeCandidate(
        smoothness_penalty=smoothness
    ).fit(
        features,
        left,
        right,
        event,
        entry=entry,
        source_ids=families,
        evidence_role="synthetic_validation_only",
    )


def test_candidate_and_basis_validate_without_endpoint_access() -> None:
    assert validate_candidate_file(ROOT) == {
        "candidate_id": (
            "LIFETWIN_V2_LOWDIM_INTERVAL_DISCRETE_BASELINE_CANDIDATE_20260825"
        ),
        "validation_status": "candidate_validated_synthetic_only_not_effective",
        "coordinate_support_sha256": COORDINATE_SUPPORT_SHA256,
        "lowdim_basis_sha256": LOWDIM_BASIS_SHA256,
        "baseline_parameter_count": 8,
        "maximum_total_parameter_count": 12,
        "outcome_values_used": False,
        "real_endpoint_rows_read": False,
        "training_or_scoring_authorized": False,
    }
    assert validate_outcome_free_basis()["outcome_values_used"] is False
    assert BASELINE_PARAMETER_COUNT == 8
    assert MAX_TOTAL_PARAMETER_COUNT == 12


def test_forward_scope_makes_old_grid_support_only() -> None:
    payload = json.loads((ROOT / CANDIDATE_PATH).read_text(encoding="utf-8"))
    scope = payload["forward_scope"]
    assert scope["prior_10000_coordinates_are_support_only"] is True
    assert scope["one_independent_alpha_per_coordinate_for_primary_analysis"] is False
    assert scope["locked_interval_discrete_time_module_modified"] is False
    assert payload["outcome_free_basis"]["baseline_parameter_count"] == 8


@pytest.mark.parametrize(
    ("section", "key", "value"),
    [
        ("forward_scope", "prior_10000_coordinates_are_support_only", False),
        ("outcome_free_basis", "segment_end_coordinates", [10_000]),
        ("regularization_and_selection", "smoothness_candidates", [0.0]),
        (
            "regularization_and_selection",
            "outer_family_or_holdout_may_select_penalty",
            True,
        ),
        ("likelihood_and_weighting", "interval_event", "S(R)-S(L)"),
        ("resource_limits", "maximum_total_parameters", 10_008),
        ("identifiability_gate", "boundary_parameter_count_required", 1),
        ("claim_boundary", "current_corrected_model_ready_development_family_count", 1),
    ],
)
def test_decision_bearing_candidate_mutations_fail_closed(
    section: str, key: str, value: object
) -> None:
    payload = json.loads((ROOT / CANDIDATE_PATH).read_text(encoding="utf-8"))
    mutated = copy.deepcopy(payload)
    mutated[section][key] = value
    with pytest.raises(LowDimensionalDiscreteTimeCandidateError):
        validate_candidate_payload(mutated)


def test_delayed_entry_likelihood_is_exact_conditional_ratio() -> None:
    hazards = np.asarray([0.003] * BASELINE_PARAMETER_COUNT)
    event_log_likelihood = observation_log_likelihood_from_segment_hazards(
        hazards, entry=100, left=150, right=175, event=True
    )
    expected_event = math.log(
        ((1.0 - 0.003) ** 150 - (1.0 - 0.003) ** 175)
        / ((1.0 - 0.003) ** 100)
    )
    assert event_log_likelihood == pytest.approx(expected_event, abs=1e-12)

    censor_log_likelihood = observation_log_likelihood_from_segment_hazards(
        hazards, entry=100, left=175, right=None, event=False
    )
    expected_censor = math.log(
        (1.0 - 0.003) ** 175 / (1.0 - 0.003) ** 100
    )
    assert censor_log_likelihood == pytest.approx(expected_censor, abs=1e-12)


@pytest.mark.parametrize(("row_count", "seed"), [(40, 401), (135, 402), (251, 403)])
def test_near_target_sample_sizes_fit_under_fixed_resource_and_identifiability_gates(
    row_count: int, seed: int
) -> None:
    model = _fit_fixture(row_count, seed=seed)
    diagnostic = model.fit_diagnostic_
    assert diagnostic.synthetic_validation_only is True
    assert diagnostic.event_count >= 25
    assert diagnostic.total_parameter_count == 9
    assert diagnostic.total_parameter_count <= 12
    assert diagnostic.accepted_start_count >= 3
    assert diagnostic.penalized_hessian_positive_definite is True
    assert diagnostic.penalized_hessian_condition_number < 1e9
    assert diagnostic.boundary_hit is False
    assert diagnostic.maximum_multistart_survival_difference <= 2e-3
    assert diagnostic.identifiability_gate_passed is True
    family_totals = dict(diagnostic.source_family_weight_totals)
    assert family_totals["family-a"] == pytest.approx(family_totals["family-b"])


def test_synthetic_parameter_and_prediction_recovery() -> None:
    model = _fit_fixture(
        251,
        seed=1401,
        true_beta=0.35,
        censor_coordinate=5_000,
        inspection_cadence=1,
    )
    # The feature is standardized internally; compare the fitted raw-scale effect.
    recovered_raw_beta = float(model.coef_[0] / model.feature_scale_[0])
    assert recovered_raw_beta == pytest.approx(0.35, abs=0.22)
    true_alpha = logit(
        np.asarray(
            [0.00105, 0.00100, 0.00095, 0.00090, 0.00085, 0.00080, 0.00075, 0.00070]
        )
    )
    assert float(np.mean(np.abs(model.baseline_logit_ - true_alpha))) < 0.8

    probes = np.asarray([[-1.0], [0.0], [1.0]])
    times = np.asarray([100, 400, 1_600, 3_200])
    predicted = model.predict_survival(probes, times)
    true_survival = np.empty_like(predicted)
    starts = np.concatenate((np.asarray([0]), SEGMENT_ENDS[:-1]))
    widths = SEGMENT_ENDS - starts
    for row, feature in enumerate(probes[:, 0]):
        hazards = expit(true_alpha + 0.35 * feature)
        for column, coordinate in enumerate(times):
            counts = np.minimum(np.maximum(coordinate - starts, 0), widths)
            true_survival[row, column] = np.exp(
                float(counts @ np.log1p(-hazards))
            )
    assert float(np.max(np.abs(predicted - true_survival))) < 0.16


def test_delayed_entry_schedule_does_not_create_spurious_feature_effect() -> None:
    row_count = 251
    group = np.asarray([row % 2 for row in range(row_count)], dtype=float)
    entry = np.where(group == 0, 0, 800)
    features, left, right, event, entry, families = _synthetic_interval_rows(
        row_count,
        seed=765,
        true_beta=0.0,
        entry_by_row=entry,
        feature_by_row=group,
        censor_coordinate=4_000,
        inspection_cadence=20,
    )
    model = LowDimensionalIntervalDiscreteTimeCandidate(
        smoothness_penalty=0.1
    ).fit(
        features,
        left,
        right,
        event,
        entry=entry,
        source_ids=families,
        evidence_role="synthetic_validation_only",
    )
    recovered_raw_beta = float(model.coef_[0] / model.feature_scale_[0])
    assert abs(recovered_raw_beta) < 0.28
    assert model.fit_diagnostic_.delayed_entry_count == int(np.sum(entry > 0))
    assert model.fit_diagnostic_.identifiability_gate_passed is True


def test_no_event_tail_segments_are_smoothed_without_boundary_collision() -> None:
    model = _fit_fixture(
        135,
        seed=1881,
        censor_coordinate=1_600,
        inspection_cadence=20,
        smoothness=1.0,
    )
    diagnostic = model.fit_diagnostic_
    assert diagnostic.event_count >= 25
    assert diagnostic.boundary_parameter_count == 0
    assert diagnostic.penalized_hessian_positive_definite is True
    assert np.isfinite(model.baseline_logit_).all()
    assert abs(float(model.baseline_logit_[-1] - model.baseline_logit_[-2])) < 1.0


def test_outer_endpoint_perturbations_cannot_change_lowdim_basis_hash() -> None:
    perturbations = [
        {"E": 0, "L": 1, "R": 2, "max_followup": 2},
        {"E": 800, "L": 9_999, "R": 10_000, "max_followup": 10_000},
        {"E": 0, "L": 3, "R": 7, "max_followup": 999_999_999},
    ]
    hashes = []
    for deliberately_unused_outer_endpoint in perturbations:
        assert deliberately_unused_outer_endpoint
        hashes.append(validate_outcome_free_basis()["lowdim_basis_sha256"])
        assert lowdim_basis_payload()["segment_end_coordinates"] == [
            50,
            100,
            200,
            400,
            800,
            1_600,
            3_200,
            10_000,
        ]
    assert hashes == [LOWDIM_BASIS_SHA256] * len(perturbations)


def test_synthetic_only_role_and_frozen_penalty_set_fail_closed() -> None:
    with pytest.raises(LowDimensionalDiscreteTimeCandidateError):
        LowDimensionalIntervalDiscreteTimeCandidate(smoothness_penalty=0.0)

    features, left, right, event, entry, families = _synthetic_interval_rows(
        40, seed=991
    )
    with pytest.raises(
        LowDimensionalDiscreteTimeCandidateError, match="barred from real endpoint"
    ):
        LowDimensionalIntervalDiscreteTimeCandidate(
            smoothness_penalty=0.1
        ).fit(
            features,
            left,
            right,
            event,
            entry=entry,
            source_ids=families,
            evidence_role="development_endpoint",
        )


def test_prediction_is_row_order_invariant_and_monotone() -> None:
    features, left, right, event, entry, families = _synthetic_interval_rows(
        135, seed=411
    )
    model_a = LowDimensionalIntervalDiscreteTimeCandidate(
        smoothness_penalty=0.1
    ).fit(
        features,
        left,
        right,
        event,
        entry=entry,
        source_ids=families,
        evidence_role="synthetic_validation_only",
    )
    order = np.random.default_rng(9).permutation(len(features))
    model_b = LowDimensionalIntervalDiscreteTimeCandidate(
        smoothness_penalty=0.1
    ).fit(
        features[order],
        left[order],
        [right[index] for index in order],
        event[order],
        entry=entry[order],
        source_ids=[families[index] for index in order],
        evidence_role="synthetic_validation_only",
    )
    probes = np.asarray([[-1.0], [0.0], [1.0]])
    times = np.asarray([0, 50, 100, 400, 1_600, 10_000])
    prediction_a = model_a.predict_survival(probes, times)
    prediction_b = model_b.predict_survival(probes, times)
    assert prediction_a == pytest.approx(prediction_b, abs=1e-8)
    assert np.all(prediction_a[:, 0] == 1.0)
    assert (np.diff(prediction_a, axis=1) <= 1e-12).all()
