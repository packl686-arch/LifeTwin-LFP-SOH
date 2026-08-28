"""Forward R1 audit wrapper for the low-dimensional discrete-time candidate.

The original v0.1 candidate is intentionally preserved.  R1 treats it as an
engineering sensitivity implementation and adds fail-closed gates before a
fitted model can become predictable.  This module remains synthetic-only and
does not authorize development or holdout endpoint access.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass
import hashlib
import json
import math
from pathlib import Path
from typing import Any, Mapping, Sequence

import numpy as np

from lifetwin.models.interval_discrete_time_lowdim_candidate import (
    BASELINE_PARAMETER_COUNT,
    CANDIDATE_PATH as V0_CANDIDATE_PATH,
    COORDINATE_SUPPORT_LAST,
    LOWDIM_BASIS_SHA256,
    MAX_FEATURE_COUNT,
    MAX_TOTAL_PARAMETER_COUNT,
    SEGMENT_ENDS,
    LowDimensionalDiscreteTimeCandidateError,
    LowDimensionalIntervalDiscreteTimeCandidate,
    _event_vector,
    _exposure_counts,
    _family_equal_weights,
    _feature_matrix,
    _outcome_coordinates,
    validate_outcome_free_basis,
)


CANDIDATE_ID = "LIFETWIN_V2_LOWDIM_INTERVAL_DISCRETE_BASELINE_CANDIDATE_R1_20260825"
CANDIDATE_PATH = Path(
    "research/early_cycle_shift/q1_protocol_v2/"
    "V2_LOWDIM_INTERVAL_DISCRETE_BASELINE_CANDIDATE_R1_20260825.json"
)
CREATED_AT = "2026-08-25T02:54:00+08:00"
EVIDENCE_ROLE = "synthetic_validation_only"
MIN_SOURCE_FAMILY_COUNT = 2
MIN_WEIGHTED_FEATURE_VARIANCE = 1e-8
MAX_WEIGHTED_FEATURE_CONDITION_NUMBER = 1e8
MIN_SEGMENT_AT_RISK_ROW_COUNT = 1
MIN_SEGMENT_EXPOSURE_UNITS = 1.0
MIN_SEGMENT_EVENT_INTERVAL_OVERLAP_COUNT = 1

V0_AUTHENTICATED_SHA256 = {
    "research/early_cycle_shift/q1_protocol_v2/"
    "V2_LOWDIM_INTERVAL_DISCRETE_BASELINE_CANDIDATE_20260825.json": (
        "8c5e9404b14b8a75a6193a6828ab6c658c130892d65edb242fd30e1e3e0003d0"
    ),
    "research/early_cycle_shift/q1_protocol_v2/"
    "V2_LOWDIM_INTERVAL_DISCRETE_BASELINE_CANDIDATE_20260825.md": (
        "848ab18a5ae55a1728ca626eae9052491f23b0c87fea5ca4f0e45377e95b46a0"
    ),
    "src/lifetwin/models/interval_discrete_time_lowdim_candidate.py": (
        "e6f377a190f8282d1dd00c82adcb84ec426bc96b7740d78eb16c9a7c2ef23073"
    ),
    "tests/test_interval_discrete_time_lowdim_candidate.py": (
        "ecb78714c7f1e9e6ce6958ba126d30440b2bf9181fd61f227acd537c59bf8614"
    ),
}


class LowDimensionalDiscreteTimeR1Error(LowDimensionalDiscreteTimeCandidateError):
    """Raised when the R1 synthetic-only contract fails closed."""


class LowDimensionalDiscreteTimeR1GateRejected(LowDimensionalDiscreteTimeR1Error):
    """Raised when a fit finishes internally but cannot be published."""


def _sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


@dataclass(frozen=True)
class SegmentSupportDiagnostic:
    segment_index: int
    start_exclusive: int
    end_inclusive: int
    at_risk_row_count: int
    exposure_units: float
    event_interval_overlap_count: int
    empirically_supported: bool

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(frozen=True)
class LowDimensionalR1GateDiagnostic:
    candidate_only: bool
    synthetic_validation_only: bool
    primary_analysis_eligible: bool
    engineering_sensitivity_only: bool
    gate_passed: bool
    source_family_count: int
    source_family_gate_passed: bool
    feature_count: int
    weighted_feature_variances: tuple[float, ...]
    weighted_feature_design_rank: int
    weighted_feature_condition_number: float
    feature_design_gate_passed: bool
    segment_support: tuple[SegmentSupportDiagnostic, ...]
    full_coordinate_support_empirically_supported: bool
    estimable_support_end: int
    unpenalized_information_rank: int
    total_parameter_count: int
    unpenalized_information_full_rank: bool
    penalized_numerical_gate_passed: bool
    accepted_start_count: int
    maximum_multistart_survival_difference: float
    fitted_state_published: bool
    failure_reasons: tuple[str, ...]

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def _feature_design_diagnostic(
    matrix: np.ndarray,
    weights: np.ndarray,
) -> tuple[tuple[float, ...], int, float, bool]:
    mean = np.average(matrix, axis=0, weights=weights)
    centered = matrix - mean
    variance = np.average(centered**2, axis=0, weights=weights)
    scale = np.sqrt(np.maximum(variance, 0.0))
    standardized = centered / np.where(scale > 1e-12, scale, 1.0)
    weighted_design = np.sqrt(weights / float(weights.sum()))[:, None] * standardized
    singular_values = np.linalg.svd(weighted_design, compute_uv=False)
    if len(singular_values) == 0 or float(singular_values[0]) == 0.0:
        rank = 0
        condition = math.inf
    else:
        tolerance = max(1e-10, float(singular_values[0]) * 1e-8)
        rank = int(np.sum(singular_values > tolerance))
        condition = (
            float(singular_values[0] / singular_values[-1])
            if singular_values[-1] > tolerance
            else math.inf
        )
    passed = bool(
        np.all(variance >= MIN_WEIGHTED_FEATURE_VARIANCE)
        and rank == matrix.shape[1]
        and condition <= MAX_WEIGHTED_FEATURE_CONDITION_NUMBER
    )
    return tuple(float(value) for value in variance), rank, condition, passed


def _segment_support_diagnostics(
    *,
    entry: np.ndarray,
    left: np.ndarray,
    right: np.ndarray,
    event: np.ndarray,
) -> tuple[tuple[SegmentSupportDiagnostic, ...], int]:
    observation_end = left.copy()
    observation_end[event] = right[event]
    exposure = _exposure_counts(observation_end) - _exposure_counts(entry)
    starts = np.concatenate((np.asarray([0]), SEGMENT_ENDS[:-1]))
    diagnostics: list[SegmentSupportDiagnostic] = []
    contiguous_end = 0
    contiguous = True
    for index, (start, end) in enumerate(zip(starts, SEGMENT_ENDS, strict=True)):
        at_risk_rows = int(np.sum(exposure[:, index] > 0))
        exposure_units = float(exposure[:, index].sum())
        event_overlap = int(
            np.sum(
                event
                & (np.maximum(left, int(start)) < np.minimum(right, int(end)))
            )
        )
        supported = bool(
            at_risk_rows >= MIN_SEGMENT_AT_RISK_ROW_COUNT
            and exposure_units >= MIN_SEGMENT_EXPOSURE_UNITS
            and event_overlap >= MIN_SEGMENT_EVENT_INTERVAL_OVERLAP_COUNT
        )
        diagnostics.append(
            SegmentSupportDiagnostic(
                segment_index=index,
                start_exclusive=int(start),
                end_inclusive=int(end),
                at_risk_row_count=at_risk_rows,
                exposure_units=exposure_units,
                event_interval_overlap_count=event_overlap,
                empirically_supported=supported,
            )
        )
        if contiguous and supported:
            contiguous_end = int(end)
        else:
            contiguous = False
    return tuple(diagnostics), contiguous_end


def validate_prediction_support(
    times: Sequence[float] | np.ndarray,
    *,
    estimable_support_end: int,
) -> np.ndarray:
    """Validate prediction coordinates against empirically estimable support."""

    raw = np.asarray(times, dtype=object)
    if raw.ndim != 1 or len(raw) == 0:
        raise LowDimensionalDiscreteTimeR1Error(
            "times must be a non-empty one-dimensional vector"
        )
    coordinates: list[int] = []
    for value in raw:
        if isinstance(value, (bool, np.bool_)):
            raise LowDimensionalDiscreteTimeR1Error(
                "prediction coordinates cannot be Boolean"
            )
        try:
            numeric = float(value)
        except (TypeError, ValueError) as error:
            raise LowDimensionalDiscreteTimeR1Error(
                "prediction coordinates must be numeric"
            ) from error
        if (
            not math.isfinite(numeric)
            or numeric != math.floor(numeric)
            or numeric < 0
            or numeric > COORDINATE_SUPPORT_LAST
        ):
            raise LowDimensionalDiscreteTimeR1Error(
                "prediction coordinate lies outside the fixed support"
            )
        coordinate = int(numeric)
        if coordinate > estimable_support_end:
            raise LowDimensionalDiscreteTimeR1Error(
                "prediction coordinate exceeds empirically estimable training support"
            )
        coordinates.append(coordinate)
    return np.asarray(coordinates, dtype=int)


class LowDimensionalIntervalDiscreteTimeCandidateR1:
    """Strict R1 wrapper; no predictable state is published on gate failure."""

    def __init__(self, *, smoothness_penalty: float) -> None:
        self.smoothness_penalty = float(smoothness_penalty)
        self._candidate = LowDimensionalIntervalDiscreteTimeCandidate(
            smoothness_penalty=smoothness_penalty
        )

    def fit(
        self,
        features: Sequence[Sequence[float]] | np.ndarray,
        left: Sequence[float] | np.ndarray,
        right: Sequence[float | None] | np.ndarray,
        event: Sequence[bool] | np.ndarray,
        *,
        entry: Sequence[float] | np.ndarray,
        source_ids: Sequence[object],
        evidence_role: str,
    ) -> LowDimensionalIntervalDiscreteTimeCandidateR1:
        if type(evidence_role) is not str or evidence_role != EVIDENCE_ROLE:
            raise LowDimensionalDiscreteTimeR1Error(
                "R1 is synthetic-validation-only and rejects every other role"
            )
        matrix = _feature_matrix(features)
        observed = _event_vector(event, len(matrix))
        entry_coordinate, left_coordinate, right_coordinate = _outcome_coordinates(
            left, right, observed, entry
        )
        weights = _family_equal_weights(source_ids, len(matrix))
        source_family_count = len(set(str(value) for value in source_ids))
        variances, feature_rank, feature_condition, feature_passed = (
            _feature_design_diagnostic(matrix, weights)
        )
        segment_support, estimable_support_end = _segment_support_diagnostics(
            entry=entry_coordinate,
            left=left_coordinate,
            right=right_coordinate,
            event=observed,
        )

        internal = LowDimensionalIntervalDiscreteTimeCandidate(
            smoothness_penalty=self.smoothness_penalty
        ).fit(
            matrix,
            left,
            right,
            observed,
            entry=entry_coordinate,
            source_ids=source_ids,
            evidence_role=EVIDENCE_ROLE,
        )
        base = internal.fit_diagnostic_
        support_passed = all(item.empirically_supported for item in segment_support)
        information_full_rank = bool(
            base.unpenalized_information_rank == base.total_parameter_count
        )
        source_passed = source_family_count >= MIN_SOURCE_FAMILY_COUNT
        penalized_gate = bool(base.identifiability_gate_passed)
        failure_reasons: list[str] = []
        if not source_passed:
            failure_reasons.append("fewer_than_two_source_families")
        if not feature_passed:
            failure_reasons.append("feature_design_not_full_rank_or_well_scaled")
        if not support_passed:
            failure_reasons.append("not_all_baseline_segments_empirically_supported")
        if not information_full_rank:
            failure_reasons.append("unpenalized_information_not_full_rank")
        if not penalized_gate:
            failure_reasons.append("penalized_numerical_gate_failed")
        gate_passed = not failure_reasons
        diagnostic = LowDimensionalR1GateDiagnostic(
            candidate_only=True,
            synthetic_validation_only=True,
            primary_analysis_eligible=False,
            engineering_sensitivity_only=True,
            gate_passed=gate_passed,
            source_family_count=source_family_count,
            source_family_gate_passed=source_passed,
            feature_count=matrix.shape[1],
            weighted_feature_variances=variances,
            weighted_feature_design_rank=feature_rank,
            weighted_feature_condition_number=feature_condition,
            feature_design_gate_passed=feature_passed,
            segment_support=segment_support,
            full_coordinate_support_empirically_supported=support_passed,
            estimable_support_end=estimable_support_end,
            unpenalized_information_rank=base.unpenalized_information_rank,
            total_parameter_count=base.total_parameter_count,
            unpenalized_information_full_rank=information_full_rank,
            penalized_numerical_gate_passed=penalized_gate,
            accepted_start_count=base.accepted_start_count,
            maximum_multistart_survival_difference=(
                base.maximum_multistart_survival_difference
            ),
            fitted_state_published=gate_passed,
            failure_reasons=tuple(failure_reasons),
        )
        self.last_gate_diagnostic_ = diagnostic
        if not gate_passed:
            raise LowDimensionalDiscreteTimeR1GateRejected(
                "R1 refused to publish a fitted model: " + ", ".join(failure_reasons)
            )

        self._model = internal
        self.fit_diagnostic_ = diagnostic
        self.baseline_logit_ = internal.baseline_logit_.copy()
        self.coef_ = internal.coef_.copy()
        self.feature_mean_ = internal.feature_mean_.copy()
        self.feature_scale_ = internal.feature_scale_.copy()
        self.estimable_support_end_ = estimable_support_end
        return self

    def predict_survival(
        self,
        features: Sequence[Sequence[float]] | np.ndarray,
        times: Sequence[float] | np.ndarray,
    ) -> np.ndarray:
        if not hasattr(self, "_model") or not self.fit_diagnostic_.gate_passed:
            raise RuntimeError("R1 has no gate-passed predictable fitted state")
        coordinates = validate_prediction_support(
            times,
            estimable_support_end=self.estimable_support_end_,
        )
        return self._model.predict_survival(features, coordinates)


def validate_v0_preserved(workspace_root: Path) -> dict[str, str]:
    """Verify that the rejected v0.1 artifacts remain byte-identical."""

    root = workspace_root.resolve()
    actual = {
        relative: _sha256_file(root / relative)
        for relative in V0_AUTHENTICATED_SHA256
    }
    if actual != V0_AUTHENTICATED_SHA256:
        raise LowDimensionalDiscreteTimeR1Error(
            "The preserved v0.1 candidate changed after R1 forward correction"
        )
    return actual


def validate_r1_candidate_payload(payload: Mapping[str, Any]) -> None:
    """Fail closed on decision-bearing R1 protocol drift."""

    expected = {
        "schema_version": "lifetwin.v2.lowdim_interval_discrete_candidate_r1.v0.2",
        "candidate_id": CANDIDATE_ID,
        "created_at": CREATED_AT,
        "status": "forward_candidate_r1_synthetic_validation_only_not_effective",
        "v0_1_disposition": {
            "candidate_path": V0_CANDIDATE_PATH.as_posix(),
            "decision": "rejected_for_identifiable_baseline",
            "preserved_not_rewritten": True,
            "authenticated_sha256": V0_AUTHENTICATED_SHA256,
        },
        "scientific_role": {
            "discrete_candidate_role": "engineering_sensitivity_only",
            "primary_models_remain": ["interval_weibull_aft", "interval_lognormal_aft"],
            "real_endpoint_fit_or_score_authorized": False,
            "training_holdout_or_count_changes_authorized": False,
        },
        "hard_gate": {
            "evidence_role_exact_type_and_value": EVIDENCE_ROLE,
            "minimum_source_family_count": MIN_SOURCE_FAMILY_COUNT,
            "minimum_weighted_feature_variance": MIN_WEIGHTED_FEATURE_VARIANCE,
            "maximum_weighted_feature_condition_number": (
                MAX_WEIGHTED_FEATURE_CONDITION_NUMBER
            ),
            "weighted_feature_design_must_be_full_column_rank": True,
            "minimum_segment_at_risk_row_count": MIN_SEGMENT_AT_RISK_ROW_COUNT,
            "minimum_segment_exposure_units": MIN_SEGMENT_EXPOSURE_UNITS,
            "minimum_segment_event_interval_overlap_count": (
                MIN_SEGMENT_EVENT_INTERVAL_OVERLAP_COUNT
            ),
            "all_eight_segments_must_be_empirically_supported": True,
            "unpenalized_information_rank_must_equal_total_parameters": True,
            "penalized_hessian_and_multistart_gate_also_required": True,
            "gate_failure_publishes_fitted_or_predictable_state": False,
            "prediction_beyond_estimable_training_support": "fail_closed",
        },
        "fixed_basis": {
            "lowdim_basis_sha256": LOWDIM_BASIS_SHA256,
            "segment_end_coordinates": [int(value) for value in SEGMENT_ENDS],
            "baseline_parameter_count": BASELINE_PARAMETER_COUNT,
            "maximum_feature_count": MAX_FEATURE_COUNT,
            "maximum_total_parameter_count": MAX_TOTAL_PARAMETER_COUNT,
            "basis_uses_outer_or_holdout_endpoints": False,
        },
        "synthetic_validation": {
            "sample_sizes_with_recovery_checks": [40, 135],
            "constant_and_collinear_feature_negative_tests_required": True,
            "unsupported_tail_negative_test_required": True,
            "delayed_entry_likelihood_retained": "(S(L)-S(R))/S(E)",
            "source_family_equal_weighting_retained": True,
            "real_endpoint_rows_read": False,
        },
        "claim_boundary": {
            "candidate_is_effective": False,
            "candidate_is_battery_science_or_strong_baseline_result": False,
            "current_corrected_model_ready_development_family_count": 0,
            "current_interval_holdout_family_count": 0,
            "JCR_Q1_readiness_reached": False,
        },
    }
    if payload != expected:
        raise LowDimensionalDiscreteTimeR1Error("R1 candidate payload drifted")


def validate_r1_candidate_file(workspace_root: Path) -> dict[str, Any]:
    """Validate the R1 candidate, fixed basis, and preserved v0.1 lineage."""

    root = workspace_root.resolve()
    payload = json.loads((root / CANDIDATE_PATH).read_text(encoding="utf-8"))
    validate_r1_candidate_payload(payload)
    validate_outcome_free_basis()
    validate_v0_preserved(root)
    return {
        "candidate_id": CANDIDATE_ID,
        "validation_status": "r1_candidate_validated_synthetic_only_not_effective",
        "v0_1_decision": "rejected_for_identifiable_baseline",
        "discrete_candidate_role": "engineering_sensitivity_only",
        "primary_models": ["interval_weibull_aft", "interval_lognormal_aft"],
        "real_endpoint_rows_read": False,
        "training_or_scoring_authorized": False,
    }
