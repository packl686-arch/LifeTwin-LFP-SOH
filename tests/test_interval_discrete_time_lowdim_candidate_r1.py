from __future__ import annotations

import copy
import json
from pathlib import Path

import numpy as np
import pytest
from scipy.special import expit, logit

from lifetwin.models.interval_discrete_time_lowdim_candidate_r1 import (
    CANDIDATE_PATH,
    SEGMENT_ENDS,
    LowDimensionalDiscreteTimeR1Error,
    LowDimensionalDiscreteTimeR1GateRejected,
    LowDimensionalIntervalDiscreteTimeCandidateR1,
    validate_prediction_support,
    validate_r1_candidate_file,
    validate_r1_candidate_payload,
    validate_v0_preserved,
)


ROOT = Path(__file__).resolve().parents[1]


def _full_support_synthetic_rows(
    row_count: int,
    *,
    seed: int,
) -> tuple[
    np.ndarray,
    np.ndarray,
    list[int | None],
    np.ndarray,
    np.ndarray,
    list[str],
    np.ndarray,
    float,
]:
    """Generate a deterministic, delayed-entry, full-support fixture."""

    rng = np.random.default_rng(seed)
    feature = np.linspace(-1.5, 1.5, row_count)
    rng.shuffle(feature)
    quantile = (np.arange(row_count) + 0.5) / row_count
    rng.shuffle(quantile)
    widths = np.diff(np.concatenate((np.asarray([0]), SEGMENT_ENDS)))
    conditional_segment_event_probability = 0.18
    true_hazard = 1.0 - (1.0 - conditional_segment_event_probability) ** (
        1.0 / widths
    )
    true_alpha = logit(true_hazard)
    true_beta = 0.2
    entry = np.where(np.arange(row_count) % 7 == 0, 25, 0).astype(int)
    left = np.empty(row_count, dtype=int)
    right: list[int | None] = []
    event = np.empty(row_count, dtype=bool)

    for row in range(row_count):
        survival = 1.0
        event_coordinate: int | None = None
        for coordinate in range(int(entry[row]) + 1, 10_001):
            segment = int(np.searchsorted(SEGMENT_ENDS, coordinate, side="left"))
            hazard = float(
                expit(true_alpha[segment] + true_beta * feature[row])
            )
            survival *= 1.0 - hazard
            if 1.0 - survival >= quantile[row]:
                event_coordinate = coordinate
                break
        if event_coordinate is None:
            event[row] = False
            left[row] = 10_000
            right.append(None)
        else:
            event[row] = True
            left[row] = event_coordinate - 1
            right.append(event_coordinate)
    families = ["family-a" if row % 2 == 0 else "family-b" for row in range(row_count)]
    return (
        feature[:, None],
        left,
        right,
        event,
        entry,
        families,
        true_alpha,
        true_beta,
    )


def _unsupported_tail_rows() -> tuple[
    np.ndarray,
    np.ndarray,
    list[int | None],
    np.ndarray,
    np.ndarray,
    list[str],
]:
    rng = np.random.default_rng(4881)
    row_count = 512
    feature = rng.normal(size=row_count)
    entry = np.zeros(row_count, dtype=int)
    hazard = 0.0013
    left = np.empty(row_count, dtype=int)
    right: list[int | None] = []
    event = np.empty(row_count, dtype=bool)
    for row in range(row_count):
        event_coordinate: int | None = None
        for coordinate in range(1, 101):
            if rng.random() < float(expit(logit(hazard) + 0.2 * feature[row])):
                event_coordinate = coordinate
                break
        if event_coordinate is None:
            event[row] = False
            left[row] = 100
            right.append(None)
        else:
            event[row] = True
            left[row] = event_coordinate - 1
            right.append(event_coordinate)
    families = ["family-a" if row % 2 == 0 else "family-b" for row in range(row_count)]
    return feature[:, None], left, right, event, entry, families


def test_r1_candidate_validates_and_preserves_rejected_v0_1() -> None:
    result = validate_r1_candidate_file(ROOT)
    assert result == {
        "candidate_id": (
            "LIFETWIN_V2_LOWDIM_INTERVAL_DISCRETE_BASELINE_CANDIDATE_R1_20260825"
        ),
        "validation_status": "r1_candidate_validated_synthetic_only_not_effective",
        "v0_1_decision": "rejected_for_identifiable_baseline",
        "discrete_candidate_role": "engineering_sensitivity_only",
        "primary_models": ["interval_weibull_aft", "interval_lognormal_aft"],
        "real_endpoint_rows_read": False,
        "training_or_scoring_authorized": False,
    }
    assert len(validate_v0_preserved(ROOT)) == 4


@pytest.mark.parametrize(
    ("section", "key", "value"),
    [
        ("v0_1_disposition", "decision", "approved"),
        ("scientific_role", "discrete_candidate_role", "primary"),
        ("hard_gate", "weighted_feature_design_must_be_full_column_rank", False),
        ("hard_gate", "all_eight_segments_must_be_empirically_supported", False),
        ("hard_gate", "unpenalized_information_rank_must_equal_total_parameters", False),
        ("hard_gate", "gate_failure_publishes_fitted_or_predictable_state", True),
        ("hard_gate", "prediction_beyond_estimable_training_support", "allow"),
        ("claim_boundary", "current_corrected_model_ready_development_family_count", 1),
    ],
)
def test_decision_bearing_r1_mutations_fail_closed(
    section: str,
    key: str,
    value: object,
) -> None:
    payload = json.loads((ROOT / CANDIDATE_PATH).read_text(encoding="utf-8"))
    mutated = copy.deepcopy(payload)
    mutated[section][key] = value
    with pytest.raises(LowDimensionalDiscreteTimeR1Error):
        validate_r1_candidate_payload(mutated)


@pytest.mark.parametrize(("row_count", "seed"), [(40, 7201), (135, 7202)])
def test_recovery_at_frozen_near_target_sample_sizes(
    row_count: int,
    seed: int,
) -> None:
    features, left, right, event, entry, families, true_alpha, true_beta = (
        _full_support_synthetic_rows(row_count, seed=seed)
    )
    model = LowDimensionalIntervalDiscreteTimeCandidateR1(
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
    diagnostic = model.fit_diagnostic_
    assert diagnostic.gate_passed is True
    assert diagnostic.fitted_state_published is True
    assert diagnostic.unpenalized_information_full_rank is True
    assert diagnostic.unpenalized_information_rank == diagnostic.total_parameter_count
    assert diagnostic.estimable_support_end == 10_000
    assert all(item.empirically_supported for item in diagnostic.segment_support)
    assert all(item.event_interval_overlap_count >= 1 for item in diagnostic.segment_support)
    recovered_raw_beta = float(model.coef_[0] / model.feature_scale_[0])
    beta_tolerance = 0.25 if row_count == 40 else 0.15
    assert recovered_raw_beta == pytest.approx(true_beta, abs=beta_tolerance)
    assert float(np.mean(np.abs(model.baseline_logit_ - true_alpha))) < 0.55
    prediction = model.predict_survival(
        np.asarray([[-1.0], [0.0], [1.0]]),
        np.asarray([50, 100, 400, 1_600, 3_200, 10_000]),
    )
    assert np.isfinite(prediction).all()
    assert (np.diff(prediction, axis=1) <= 1e-12).all()


def test_constant_feature_is_rejected_and_no_predictable_state_is_published() -> None:
    features, left, right, event, entry, families, _, _ = (
        _full_support_synthetic_rows(135, seed=7301)
    )
    features[:] = 0.0
    model = LowDimensionalIntervalDiscreteTimeCandidateR1(smoothness_penalty=0.1)
    with pytest.raises(
        LowDimensionalDiscreteTimeR1GateRejected,
        match="feature_design_not_full_rank_or_well_scaled",
    ):
        model.fit(
            features,
            left,
            right,
            event,
            entry=entry,
            source_ids=families,
            evidence_role="synthetic_validation_only",
        )
    diagnostic = model.last_gate_diagnostic_
    assert diagnostic.weighted_feature_design_rank == 0
    assert diagnostic.gate_passed is False
    assert diagnostic.fitted_state_published is False
    assert not hasattr(model, "_model")
    with pytest.raises(RuntimeError, match="no gate-passed predictable"):
        model.predict_survival(np.asarray([[0.0]]), np.asarray([100]))


def test_collinear_features_are_rejected() -> None:
    features, left, right, event, entry, families, _, _ = (
        _full_support_synthetic_rows(135, seed=7302)
    )
    features = np.column_stack((features[:, 0], features[:, 0]))
    model = LowDimensionalIntervalDiscreteTimeCandidateR1(smoothness_penalty=0.1)
    with pytest.raises(LowDimensionalDiscreteTimeR1GateRejected):
        model.fit(
            features,
            left,
            right,
            event,
            entry=entry,
            source_ids=families,
            evidence_role="synthetic_validation_only",
        )
    diagnostic = model.last_gate_diagnostic_
    assert diagnostic.weighted_feature_design_rank == 1
    assert diagnostic.feature_count == 2
    assert diagnostic.feature_design_gate_passed is False
    assert diagnostic.fitted_state_published is False


def test_unsupported_tail_is_rejected_despite_penalized_numerical_stability() -> None:
    features, left, right, event, entry, families = _unsupported_tail_rows()
    assert int(event.sum()) >= 25
    model = LowDimensionalIntervalDiscreteTimeCandidateR1(smoothness_penalty=0.1)
    with pytest.raises(
        LowDimensionalDiscreteTimeR1GateRejected,
        match="not_all_baseline_segments_empirically_supported",
    ):
        model.fit(
            features,
            left,
            right,
            event,
            entry=entry,
            source_ids=families,
            evidence_role="synthetic_validation_only",
        )
    diagnostic = model.last_gate_diagnostic_
    assert diagnostic.penalized_numerical_gate_passed is True
    assert diagnostic.unpenalized_information_rank < diagnostic.total_parameter_count
    assert diagnostic.estimable_support_end == 100
    assert diagnostic.full_coordinate_support_empirically_supported is False
    assert diagnostic.gate_passed is False
    assert diagnostic.fitted_state_published is False
    assert not hasattr(model, "_model")


def test_prediction_support_validation_fails_closed_beyond_estimable_training_end() -> None:
    assert validate_prediction_support(
        np.asarray([0, 50, 100]), estimable_support_end=100
    ).tolist() == [0, 50, 100]
    with pytest.raises(
        LowDimensionalDiscreteTimeR1Error,
        match="exceeds empirically estimable",
    ):
        validate_prediction_support(np.asarray([101]), estimable_support_end=100)


def test_evidence_role_requires_exact_string_type_and_value() -> None:
    features, left, right, event, entry, families, _, _ = (
        _full_support_synthetic_rows(40, seed=7303)
    )

    class EqualityMasquerade:
        def __eq__(self, other: object) -> bool:
            return other == "synthetic_validation_only"

    for role in ("development_endpoint", EqualityMasquerade(), None):
        with pytest.raises(LowDimensionalDiscreteTimeR1Error):
            LowDimensionalIntervalDiscreteTimeCandidateR1(
                smoothness_penalty=0.1
            ).fit(
                features,
                left,
                right,
                event,
                entry=entry,
                source_ids=families,
                evidence_role=role,  # type: ignore[arg-type]
            )
