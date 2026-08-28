"""Synthetic-validation-only low-dimensional interval-discrete baseline.

This module is a forward candidate that deliberately does *not* modify or
replace :mod:`lifetwin.models.interval_discrete_time`.  The fixed coordinates
1..10,000 are only a support grid here.  Eight outcome-free, pre-specified
piecewise-constant logit-hazard segments carry the baseline parameters.

The implementation is intentionally barred from real-data use.  ``fit``
requires the literal evidence role ``synthetic_validation_only``.  A later
effective protocol and implementation lock would be required before any
development or holdout endpoint could be supplied.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass
import hashlib
import json
import math
from pathlib import Path
from typing import Any, Mapping, Sequence

import numpy as np
from scipy.optimize import minimize
from scipy.special import expit, log_expit


CANDIDATE_ID = "LIFETWIN_V2_LOWDIM_INTERVAL_DISCRETE_BASELINE_CANDIDATE_20260825"
CANDIDATE_PATH = Path(
    "research/early_cycle_shift/q1_protocol_v2/"
    "V2_LOWDIM_INTERVAL_DISCRETE_BASELINE_CANDIDATE_20260825.json"
)
COORDINATE_SUPPORT_FIRST = 1
COORDINATE_SUPPORT_LAST = 10_000
COORDINATE_SUPPORT_STEP = 1
COORDINATE_SUPPORT_SHA256 = (
    "85f1f90be046454e18b31f61b1041c0d8c538de4d6994b7a2188827727d5ba14"
)
SEGMENT_ENDS = np.asarray(
    [50, 100, 200, 400, 800, 1_600, 3_200, 10_000], dtype=int
)
BASELINE_PARAMETER_COUNT = 8
MAX_FEATURE_COUNT = 4
MAX_TOTAL_PARAMETER_COUNT = 12
SMOOTHNESS_CANDIDATES = (0.01, 0.1, 1.0)
BASELINE_RIDGE_PENALTY = 1e-4
BASELINE_RIDGE_CENTER = -7.0
FEATURE_RIDGE_PENALTY = 0.01
DETERMINISTIC_START_COUNT = 5
MAX_ROWS = 512
MAX_ITERATIONS_PER_START = 500
MAX_FUNCTION_EVALUATIONS_PER_START = 2_000
PARAMETER_BOUND = 12.0
BOUNDARY_TOLERANCE = 1e-3
OPTIMIZER_GRADIENT_TOLERANCE = 1e-6
ACCEPTED_GRADIENT_INFINITY_NORM = 2e-3
MIN_ACCEPTED_START_COUNT = 3
MAX_MULTISTART_SURVIVAL_DIFFERENCE = 2e-3
MIN_EVENT_COUNT = 25
MIN_EVENT_TO_EFFECTIVE_DF_RATIO = 1.5
MIN_PENALIZED_HESSIAN_EIGENVALUE = 1e-7
MAX_PENALIZED_HESSIAN_CONDITION = 1e9


class LowDimensionalDiscreteTimeCandidateError(ValueError):
    """Raised when the forward candidate contract fails closed."""


def _canonical_json_bytes(payload: Mapping[str, Any]) -> bytes:
    return json.dumps(
        payload,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
    ).encode("utf-8")


def coordinate_support_payload() -> dict[str, list[int]]:
    """Return the frozen 1..10,000 support payload without outcome inputs."""

    return {
        "bin_end_grid": list(
            range(
                COORDINATE_SUPPORT_FIRST,
                COORDINATE_SUPPORT_LAST + COORDINATE_SUPPORT_STEP,
                COORDINATE_SUPPORT_STEP,
            )
        )
    }


def lowdim_basis_payload() -> dict[str, Any]:
    """Return the outcome-free parameterization payload used for hashing."""

    return {
        "coordinate_support_sha256": COORDINATE_SUPPORT_SHA256,
        "parameterization": "piecewise_constant_logit_hazard",
        "segment_end_coordinates": [int(value) for value in SEGMENT_ENDS],
        "baseline_parameter_count": BASELINE_PARAMETER_COUNT,
        "maximum_feature_count": MAX_FEATURE_COUNT,
        "maximum_total_parameter_count": MAX_TOTAL_PARAMETER_COUNT,
    }


LOWDIM_BASIS_SHA256 = hashlib.sha256(
    _canonical_json_bytes(lowdim_basis_payload())
).hexdigest()


def validate_outcome_free_basis() -> dict[str, Any]:
    """Validate the fixed support and low-dimensional basis without outcomes."""

    support_digest = hashlib.sha256(
        _canonical_json_bytes(coordinate_support_payload())
    ).hexdigest()
    if support_digest != COORDINATE_SUPPORT_SHA256:
        raise LowDimensionalDiscreteTimeCandidateError(
            "The coordinate support constants drifted"
        )
    if (
        SEGMENT_ENDS.ndim != 1
        or len(SEGMENT_ENDS) != BASELINE_PARAMETER_COUNT
        or SEGMENT_ENDS[-1] != COORDINATE_SUPPORT_LAST
        or (np.diff(SEGMENT_ENDS) <= 0).any()
    ):
        raise LowDimensionalDiscreteTimeCandidateError(
            "The low-dimensional segment contract drifted"
        )
    if BASELINE_PARAMETER_COUNT + MAX_FEATURE_COUNT > MAX_TOTAL_PARAMETER_COUNT:
        raise LowDimensionalDiscreteTimeCandidateError(
            "The parameter-count contract drifted"
        )
    digest = hashlib.sha256(_canonical_json_bytes(lowdim_basis_payload())).hexdigest()
    if digest != LOWDIM_BASIS_SHA256:
        raise LowDimensionalDiscreteTimeCandidateError(
            "The low-dimensional basis hash drifted"
        )
    return {
        "coordinate_support_sha256": support_digest,
        "lowdim_basis_sha256": digest,
        "baseline_parameter_count": BASELINE_PARAMETER_COUNT,
        "maximum_total_parameter_count": MAX_TOTAL_PARAMETER_COUNT,
        "outcome_values_used": False,
    }


def _validate_coordinate(value: object, *, name: str) -> int:
    if isinstance(value, (bool, np.bool_)):
        raise LowDimensionalDiscreteTimeCandidateError(
            f"{name} cannot contain Boolean coordinates"
        )
    try:
        coordinate = float(value)
    except (TypeError, ValueError) as error:
        raise LowDimensionalDiscreteTimeCandidateError(
            f"{name} must contain numeric coordinates"
        ) from error
    if not math.isfinite(coordinate) or coordinate != math.floor(coordinate):
        raise LowDimensionalDiscreteTimeCandidateError(
            f"{name} must contain finite integer coordinates"
        )
    integer = int(coordinate)
    if integer < 0 or integer > COORDINATE_SUPPORT_LAST:
        raise LowDimensionalDiscreteTimeCandidateError(
            f"{name} lies outside the fixed coordinate support"
        )
    return integer


def _exposure_counts(coordinates: np.ndarray) -> np.ndarray:
    """Return number of supported bins traversed in each fixed segment."""

    starts = np.concatenate((np.asarray([0]), SEGMENT_ENDS[:-1]))
    widths = SEGMENT_ENDS - starts
    counts = np.minimum(
        np.maximum(coordinates[:, None] - starts[None, :], 0),
        widths[None, :],
    )
    return counts.astype(float, copy=False)


def _feature_matrix(values: Sequence[Sequence[float]] | np.ndarray) -> np.ndarray:
    matrix = np.asarray(values, dtype=float)
    if matrix.ndim != 2 or matrix.shape[0] == 0 or matrix.shape[1] == 0:
        raise LowDimensionalDiscreteTimeCandidateError(
            "features must be a non-empty two-dimensional matrix"
        )
    if matrix.shape[0] > MAX_ROWS:
        raise LowDimensionalDiscreteTimeCandidateError(
            f"synthetic row count exceeds the fixed {MAX_ROWS}-row resource limit"
        )
    if matrix.shape[1] > MAX_FEATURE_COUNT:
        raise LowDimensionalDiscreteTimeCandidateError(
            f"feature count exceeds the fixed {MAX_FEATURE_COUNT}-feature limit"
        )
    if not np.isfinite(matrix).all():
        raise LowDimensionalDiscreteTimeCandidateError(
            "features must contain only finite values"
        )
    return matrix


def _event_vector(values: Sequence[bool] | np.ndarray, rows: int) -> np.ndarray:
    event = np.asarray(values)
    if event.ndim != 1 or len(event) != rows or event.dtype != np.bool_:
        raise LowDimensionalDiscreteTimeCandidateError(
            "event must be a Boolean vector matching feature rows"
        )
    return event.astype(bool, copy=False)


def _outcome_coordinates(
    left: Sequence[float] | np.ndarray,
    right: Sequence[float | None] | np.ndarray,
    event: np.ndarray,
    entry: Sequence[float] | np.ndarray,
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    rows = len(event)
    if len(left) != rows or len(right) != rows or len(entry) != rows:
        raise LowDimensionalDiscreteTimeCandidateError(
            "entry, left, right, and event must have matching rows"
        )
    entry_coordinate = np.asarray(
        [_validate_coordinate(value, name="entry") for value in entry], dtype=int
    )
    left_coordinate = np.asarray(
        [_validate_coordinate(value, name="left") for value in left], dtype=int
    )
    right_coordinate = np.full(rows, -1, dtype=int)
    for row, value in enumerate(right):
        if value is None or (isinstance(value, float) and math.isnan(value)):
            if event[row]:
                raise LowDimensionalDiscreteTimeCandidateError(
                    "event rows require a finite right endpoint"
                )
            continue
        if not event[row]:
            raise LowDimensionalDiscreteTimeCandidateError(
                "right-censored rows must use right=None"
            )
        right_coordinate[row] = _validate_coordinate(value, name="right")
    if (entry_coordinate > left_coordinate).any():
        raise LowDimensionalDiscreteTimeCandidateError(
            "delayed entry must satisfy 0 <= E <= L/C"
        )
    if (right_coordinate[event] <= left_coordinate[event]).any():
        raise LowDimensionalDiscreteTimeCandidateError(
            "event intervals must satisfy E <= L < R"
        )
    return entry_coordinate, left_coordinate, right_coordinate


def _family_equal_weights(source_ids: Sequence[object], rows: int) -> np.ndarray:
    sources = np.asarray(source_ids, dtype=object)
    if sources.ndim != 1 or len(sources) != rows:
        raise LowDimensionalDiscreteTimeCandidateError(
            "source_ids must be one-dimensional and match feature rows"
        )
    normalized: list[str] = []
    for source in sources:
        if (
            not isinstance(source, str)
            or not source
            or source != source.strip()
            or not source.isprintable()
        ):
            raise LowDimensionalDiscreteTimeCandidateError(
                "source_ids must be non-empty printable stripped strings"
            )
        normalized.append(source)
    counts: dict[str, int] = {}
    for source in normalized:
        counts[source] = counts.get(source, 0) + 1
    family_total = rows / len(counts)
    weight = np.asarray([family_total / counts[source] for source in normalized])
    return weight * (rows / float(weight.sum()))


def observation_log_likelihood_from_segment_hazards(
    hazards: Sequence[float] | np.ndarray,
    *,
    entry: int,
    left: int,
    right: int | None,
    event: bool,
) -> float:
    """Score ``[S(L)-S(R)]/S(E)`` or ``S(C)/S(E)`` exactly."""

    probability = np.asarray(hazards, dtype=float)
    if probability.shape != (BASELINE_PARAMETER_COUNT,):
        raise LowDimensionalDiscreteTimeCandidateError(
            "hazards must contain one probability per fixed segment"
        )
    if (
        not np.isfinite(probability).all()
        or (probability <= 0).any()
        or (probability >= 1).any()
    ):
        raise LowDimensionalDiscreteTimeCandidateError(
            "hazards must be finite and strictly between zero and one"
        )
    entry_value = _validate_coordinate(entry, name="entry")
    left_value = _validate_coordinate(left, name="left")
    if entry_value > left_value:
        raise LowDimensionalDiscreteTimeCandidateError("entry cannot exceed left")
    coordinates = [entry_value, left_value]
    if event:
        if right is None:
            raise LowDimensionalDiscreteTimeCandidateError(
                "event rows require right"
            )
        right_value = _validate_coordinate(right, name="right")
        if right_value <= left_value:
            raise LowDimensionalDiscreteTimeCandidateError(
                "event rows require left < right"
            )
        coordinates.append(right_value)
    elif right is not None:
        raise LowDimensionalDiscreteTimeCandidateError(
            "right-censored rows require right=None"
        )
    counts = _exposure_counts(np.asarray(coordinates, dtype=int))
    log_survival = counts @ np.log1p(-probability)
    if not event:
        return float(log_survival[1] - log_survival[0])
    delta = float(log_survival[2] - log_survival[1])
    return float(
        log_survival[1] + math.log(-math.expm1(delta)) - log_survival[0]
    )


@dataclass(frozen=True)
class CandidateStartDiagnostic:
    start_index: int
    optimizer_success: bool
    accepted: bool
    iterations: int
    function_evaluations: int
    objective: float | None
    gradient_infinity_norm: float | None
    boundary_parameter_count: int
    message: str

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(frozen=True)
class LowDimensionalFitDiagnostic:
    candidate_only: bool
    synthetic_validation_only: bool
    success: bool
    selected_start_index: int
    attempted_start_count: int
    accepted_start_count: int
    event_count: int
    right_censored_count: int
    delayed_entry_count: int
    baseline_parameter_count: int
    feature_count: int
    total_parameter_count: int
    effective_degrees_of_freedom: float
    event_to_effective_df_ratio: float
    unpenalized_information_rank: int
    penalized_hessian_minimum_eigenvalue: float
    penalized_hessian_maximum_eigenvalue: float
    penalized_hessian_condition_number: float
    penalized_hessian_positive_definite: bool
    objective: float
    weighted_negative_log_likelihood: float
    gradient_infinity_norm: float
    boundary_parameter_count: int
    boundary_hit: bool
    maximum_absolute_parameter: float
    maximum_multistart_survival_difference: float
    identifiability_gate_passed: bool
    source_family_count: int
    source_family_weight_totals: tuple[tuple[str, float], ...]
    smoothness_penalty: float
    basis_sha256: str
    start_diagnostics: tuple[CandidateStartDiagnostic, ...]

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


class LowDimensionalIntervalDiscreteTimeCandidate:
    """Eight-segment interval-discrete candidate for synthetic checks only."""

    def __init__(self, *, smoothness_penalty: float) -> None:
        if isinstance(smoothness_penalty, bool) or float(smoothness_penalty) not in (
            SMOOTHNESS_CANDIDATES
        ):
            raise LowDimensionalDiscreteTimeCandidateError(
                "smoothness_penalty must be one of the frozen inner-training "
                f"candidates {SMOOTHNESS_CANDIDATES}"
            )
        self.smoothness_penalty = float(smoothness_penalty)
        validate_outcome_free_basis()

    @staticmethod
    def _starts(feature_count: int) -> tuple[np.ndarray, ...]:
        alternating = np.where(np.arange(feature_count) % 2 == 0, 1.0, -1.0)
        return (
            np.concatenate((np.full(BASELINE_PARAMETER_COUNT, -7.0), np.zeros(feature_count))),
            np.concatenate((np.full(BASELINE_PARAMETER_COUNT, -8.0), np.zeros(feature_count))),
            np.concatenate((np.full(BASELINE_PARAMETER_COUNT, -6.0), np.zeros(feature_count))),
            np.concatenate(
                (
                    np.linspace(-7.6, -6.4, BASELINE_PARAMETER_COUNT),
                    0.05 * alternating,
                )
            ),
            np.concatenate(
                (
                    np.linspace(-6.4, -7.6, BASELINE_PARAMETER_COUNT),
                    -0.05 * alternating,
                )
            ),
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
    ) -> LowDimensionalIntervalDiscreteTimeCandidate:
        if evidence_role != "synthetic_validation_only":
            raise LowDimensionalDiscreteTimeCandidateError(
                "This forward candidate is barred from real endpoint use"
            )
        matrix = _feature_matrix(features)
        observed = _event_vector(event, len(matrix))
        if int(observed.sum()) < MIN_EVENT_COUNT:
            raise LowDimensionalDiscreteTimeCandidateError(
                f"At least {MIN_EVENT_COUNT} synthetic events are required"
            )
        entry_coordinate, left_coordinate, right_coordinate = _outcome_coordinates(
            left, right, observed, entry
        )
        weight = _family_equal_weights(source_ids, len(matrix))
        sources = np.asarray(source_ids, dtype=object)

        order = np.asarray(
            sorted(
                range(len(matrix)),
                key=lambda row: (
                    int(entry_coordinate[row]),
                    int(left_coordinate[row]),
                    int(right_coordinate[row]),
                    bool(observed[row]),
                    str(sources[row]),
                    *matrix[row].tolist(),
                ),
            ),
            dtype=int,
        )
        matrix = matrix[order]
        observed = observed[order]
        entry_coordinate = entry_coordinate[order]
        left_coordinate = left_coordinate[order]
        right_coordinate = right_coordinate[order]
        weight = weight[order]
        sources = sources[order]

        feature_mean = np.average(matrix, axis=0, weights=weight)
        feature_variance = np.average(
            (matrix - feature_mean) ** 2, axis=0, weights=weight
        )
        feature_scale = np.sqrt(np.maximum(feature_variance, 0.0))
        feature_scale = np.where(feature_scale > 1e-12, feature_scale, 1.0)
        standardized = (matrix - feature_mean) / feature_scale

        entry_count = _exposure_counts(entry_coordinate)
        left_count = _exposure_counts(left_coordinate)
        right_count = np.zeros_like(left_count)
        right_count[observed] = _exposure_counts(right_coordinate[observed])
        total_weight = float(weight.sum())
        feature_count = matrix.shape[1]
        parameter_count = BASELINE_PARAMETER_COUNT + feature_count

        if parameter_count > MAX_TOTAL_PARAMETER_COUNT:
            raise LowDimensionalDiscreteTimeCandidateError(
                "Total parameter count exceeds the frozen limit"
            )

        def objective_and_gradient(
            parameters: np.ndarray, *, include_penalty: bool
        ) -> tuple[float, np.ndarray]:
            alpha = parameters[:BASELINE_PARAMETER_COUNT]
            beta = parameters[BASELINE_PARAMETER_COUNT:]
            linear_predictor = alpha[None, :] + standardized @ beta[:, None]
            log_no_event = log_expit(-linear_predictor)
            hazard = expit(linear_predictor)

            log_survival_entry = np.sum(entry_count * log_no_event, axis=1)
            log_survival_left = np.sum(left_count * log_no_event, axis=1)
            derivative_entry = -entry_count * hazard
            derivative_left = -left_count * hazard
            row_log_likelihood = np.empty(len(matrix), dtype=float)
            derivative_eta = np.empty_like(linear_predictor)

            censored = ~observed
            row_log_likelihood[censored] = (
                log_survival_left[censored] - log_survival_entry[censored]
            )
            derivative_eta[censored] = (
                derivative_left[censored] - derivative_entry[censored]
            )

            if observed.any():
                event_rows = np.flatnonzero(observed)
                event_right_count = right_count[event_rows]
                event_log_no = log_no_event[event_rows]
                log_survival_right = np.sum(
                    event_right_count * event_log_no, axis=1
                )
                derivative_right = -event_right_count * hazard[event_rows]
                log_left = log_survival_left[event_rows]
                log_entry = log_survival_entry[event_rows]
                delta = log_survival_right - log_left
                denominator = -np.expm1(delta)
                if (
                    not np.isfinite(denominator).all()
                    or (denominator <= 0).any()
                ):
                    return 1e100, np.zeros_like(parameters)
                row_log_likelihood[event_rows] = (
                    log_left + np.log(denominator) - log_entry
                )
                right_ratio = np.exp(delta) / denominator
                left_ratio = 1.0 / denominator
                derivative_eta[event_rows] = (
                    left_ratio[:, None] * derivative_left[event_rows]
                    - right_ratio[:, None] * derivative_right
                    - derivative_entry[event_rows]
                )

            weighted_nll = -float(np.dot(weight, row_log_likelihood)) / total_weight
            weighted_derivative = weight[:, None] * derivative_eta / total_weight
            alpha_gradient = -weighted_derivative.sum(axis=0)
            beta_gradient = -(standardized.T @ weighted_derivative.sum(axis=1))
            objective = weighted_nll

            if include_penalty:
                alpha_centered = alpha - BASELINE_RIDGE_CENTER
                alpha_difference = np.diff(alpha)
                objective += 0.5 * BASELINE_RIDGE_PENALTY * float(
                    alpha_centered @ alpha_centered
                )
                objective += 0.5 * self.smoothness_penalty * float(
                    alpha_difference @ alpha_difference
                )
                objective += 0.5 * FEATURE_RIDGE_PENALTY * float(beta @ beta)
                alpha_gradient += BASELINE_RIDGE_PENALTY * alpha_centered
                smooth_gradient = np.zeros(BASELINE_PARAMETER_COUNT, dtype=float)
                smooth_gradient[:-1] -= self.smoothness_penalty * alpha_difference
                smooth_gradient[1:] += self.smoothness_penalty * alpha_difference
                alpha_gradient += smooth_gradient
                beta_gradient += FEATURE_RIDGE_PENALTY * beta

            gradient = np.concatenate((alpha_gradient, beta_gradient))
            if not math.isfinite(objective) or not np.isfinite(gradient).all():
                return 1e100, np.zeros_like(parameters)
            return objective, gradient

        bounds = [(-PARAMETER_BOUND, PARAMETER_BOUND)] * parameter_count
        accepted: list[tuple[float, int, Any, float]] = []
        starts: list[CandidateStartDiagnostic] = []
        all_finite: list[tuple[int, Any, float]] = []
        for start_index, initial in enumerate(self._starts(feature_count)):
            result = minimize(
                lambda parameters: objective_and_gradient(
                    parameters, include_penalty=True
                ),
                initial,
                method="L-BFGS-B",
                jac=True,
                bounds=bounds,
                options={
                    "maxiter": MAX_ITERATIONS_PER_START,
                    "maxfun": MAX_FUNCTION_EVALUATIONS_PER_START,
                    "gtol": OPTIMIZER_GRADIENT_TOLERANCE,
                    "ftol": 1e-12,
                    "maxls": 50,
                },
            )
            objective = float(result.fun) if math.isfinite(float(result.fun)) else None
            gradient_norm = (
                float(np.max(np.abs(result.jac)))
                if np.isfinite(result.jac).all()
                else None
            )
            boundary_count = int(
                np.sum(
                    np.abs(np.abs(result.x) - PARAMETER_BOUND)
                    <= BOUNDARY_TOLERANCE
                )
            )
            is_accepted = bool(
                objective is not None
                and gradient_norm is not None
                and gradient_norm <= ACCEPTED_GRADIENT_INFINITY_NORM
                and boundary_count == 0
            )
            if objective is not None and gradient_norm is not None:
                all_finite.append((start_index, result, gradient_norm))
            if is_accepted:
                accepted.append((objective, start_index, result, gradient_norm))
            starts.append(
                CandidateStartDiagnostic(
                    start_index=start_index,
                    optimizer_success=bool(result.success),
                    accepted=is_accepted,
                    iterations=int(getattr(result, "nit", 0)),
                    function_evaluations=int(getattr(result, "nfev", 0)),
                    objective=objective,
                    gradient_infinity_norm=gradient_norm,
                    boundary_parameter_count=boundary_count,
                    message=str(result.message),
                )
            )

        if not accepted:
            details = "; ".join(
                f"start {index}: grad={gradient:.3g}, objective={float(result.fun):.6g}"
                for index, result, gradient in all_finite
            )
            raise RuntimeError(
                "No deterministic synthetic-validation start passed the frozen "
                f"optimizer screen. {details}"
            )
        accepted.sort(key=lambda item: (item[0], item[1]))
        selected_objective, selected_start, selected_result, selected_gradient = (
            accepted[0]
        )
        parameters = np.asarray(selected_result.x, dtype=float)

        def numerical_hessian(*, include_penalty: bool) -> np.ndarray:
            step = 1e-4
            columns = []
            for column in range(parameter_count):
                delta = np.zeros(parameter_count, dtype=float)
                delta[column] = step
                plus = objective_and_gradient(
                    parameters + delta, include_penalty=include_penalty
                )[1]
                minus = objective_and_gradient(
                    parameters - delta, include_penalty=include_penalty
                )[1]
                columns.append((plus - minus) / (2.0 * step))
            hessian = np.column_stack(columns)
            return 0.5 * (hessian + hessian.T)

        data_hessian = numerical_hessian(include_penalty=False)
        penalized_hessian = numerical_hessian(include_penalty=True)
        penalized_eigenvalues = np.linalg.eigvalsh(penalized_hessian)
        minimum_eigenvalue = float(penalized_eigenvalues[0])
        maximum_eigenvalue = float(penalized_eigenvalues[-1])
        condition_number = (
            maximum_eigenvalue / minimum_eigenvalue
            if minimum_eigenvalue > 0
            else math.inf
        )
        data_singular_values = np.linalg.svd(data_hessian, compute_uv=False)
        rank_tolerance = max(
            1e-8,
            float(data_singular_values[0]) * 1e-7
            if len(data_singular_values)
            else 1e-8,
        )
        information_rank = int(np.sum(data_singular_values > rank_tolerance))
        effective_df = float(
            np.trace(np.linalg.pinv(penalized_hessian, rcond=1e-10) @ data_hessian)
        )
        effective_df = float(np.clip(effective_df, 0.0, parameter_count))
        event_to_df = int(observed.sum()) / max(effective_df, 1e-12)

        diagnostic_coordinates = np.asarray(
            [50, 100, 200, 400, 800, 1_600, 3_200, 10_000], dtype=int
        )
        diagnostic_counts = _exposure_counts(diagnostic_coordinates)

        def predictions_for(candidate_parameters: np.ndarray) -> np.ndarray:
            alpha = candidate_parameters[:BASELINE_PARAMETER_COUNT]
            beta = candidate_parameters[BASELINE_PARAMETER_COUNT:]
            candidate_eta = alpha[None, :] + standardized @ beta[:, None]
            candidate_log_no = log_expit(-candidate_eta)
            return np.exp(candidate_log_no @ diagnostic_counts.T)

        accepted_predictions = [
            predictions_for(np.asarray(result.x, dtype=float))
            for _, _, result, _ in accepted
        ]
        reference_prediction = accepted_predictions[0]
        maximum_prediction_difference = max(
            float(np.max(np.abs(prediction - reference_prediction)))
            for prediction in accepted_predictions
        )
        weighted_nll = objective_and_gradient(
            parameters, include_penalty=False
        )[0]
        boundary_count = int(
            np.sum(
                np.abs(np.abs(parameters) - PARAMETER_BOUND) <= BOUNDARY_TOLERANCE
            )
        )
        identifiability_gate = bool(
            len(accepted) >= MIN_ACCEPTED_START_COUNT
            and parameter_count <= MAX_TOTAL_PARAMETER_COUNT
            and event_to_df >= MIN_EVENT_TO_EFFECTIVE_DF_RATIO
            and minimum_eigenvalue >= MIN_PENALIZED_HESSIAN_EIGENVALUE
            and condition_number <= MAX_PENALIZED_HESSIAN_CONDITION
            and boundary_count == 0
            and maximum_prediction_difference
            <= MAX_MULTISTART_SURVIVAL_DIFFERENCE
        )
        family_weight_totals = tuple(
            (
                source,
                float(weight[np.asarray([str(value) == source for value in sources])].sum()),
            )
            for source in sorted(set(str(value) for value in sources))
        )

        self.baseline_logit_ = parameters[:BASELINE_PARAMETER_COUNT].copy()
        self.coef_ = parameters[BASELINE_PARAMETER_COUNT:].copy()
        self.feature_mean_ = feature_mean.copy()
        self.feature_scale_ = feature_scale.copy()
        self.fit_diagnostic_ = LowDimensionalFitDiagnostic(
            candidate_only=True,
            synthetic_validation_only=True,
            success=True,
            selected_start_index=selected_start,
            attempted_start_count=DETERMINISTIC_START_COUNT,
            accepted_start_count=len(accepted),
            event_count=int(observed.sum()),
            right_censored_count=int((~observed).sum()),
            delayed_entry_count=int(np.sum(entry_coordinate > 0)),
            baseline_parameter_count=BASELINE_PARAMETER_COUNT,
            feature_count=feature_count,
            total_parameter_count=parameter_count,
            effective_degrees_of_freedom=effective_df,
            event_to_effective_df_ratio=event_to_df,
            unpenalized_information_rank=information_rank,
            penalized_hessian_minimum_eigenvalue=minimum_eigenvalue,
            penalized_hessian_maximum_eigenvalue=maximum_eigenvalue,
            penalized_hessian_condition_number=condition_number,
            penalized_hessian_positive_definite=minimum_eigenvalue > 0,
            objective=selected_objective,
            weighted_negative_log_likelihood=weighted_nll,
            gradient_infinity_norm=selected_gradient,
            boundary_parameter_count=boundary_count,
            boundary_hit=boundary_count > 0,
            maximum_absolute_parameter=float(np.max(np.abs(parameters))),
            maximum_multistart_survival_difference=maximum_prediction_difference,
            identifiability_gate_passed=identifiability_gate,
            source_family_count=len(set(str(source) for source in sources)),
            source_family_weight_totals=family_weight_totals,
            smoothness_penalty=self.smoothness_penalty,
            basis_sha256=LOWDIM_BASIS_SHA256,
            start_diagnostics=tuple(starts),
        )
        return self

    def predict_survival(
        self,
        features: Sequence[Sequence[float]] | np.ndarray,
        times: Sequence[float] | np.ndarray,
    ) -> np.ndarray:
        if not hasattr(self, "baseline_logit_"):
            raise RuntimeError("The synthetic candidate has not been fitted")
        matrix = np.asarray(features, dtype=float)
        if (
            matrix.ndim != 2
            or matrix.shape[1] != len(self.coef_)
            or not np.isfinite(matrix).all()
        ):
            raise LowDimensionalDiscreteTimeCandidateError(
                "prediction features must be finite and match fitted columns"
            )
        raw_times = np.asarray(times, dtype=object)
        if raw_times.ndim != 1 or len(raw_times) == 0:
            raise LowDimensionalDiscreteTimeCandidateError(
                "times must be a non-empty one-dimensional vector"
            )
        coordinates = np.asarray(
            [_validate_coordinate(value, name="times") for value in raw_times],
            dtype=int,
        )
        standardized = (matrix - self.feature_mean_) / self.feature_scale_
        linear_predictor = (
            self.baseline_logit_[None, :] + standardized @ self.coef_[:, None]
        )
        log_no_event = log_expit(-linear_predictor)
        result = np.exp(log_no_event @ _exposure_counts(coordinates).T)
        result[:, coordinates == 0] = 1.0
        return result


def validate_candidate_payload(payload: Mapping[str, Any]) -> None:
    """Fail closed on drift in the forward, synthetic-only candidate."""

    expected = {
        "schema_version": "lifetwin.v2.lowdim_interval_discrete_candidate.v0.1",
        "candidate_id": CANDIDATE_ID,
        "created_at": "2026-08-25T02:38:24+08:00",
        "status": "forward_candidate_synthetic_validation_only_not_effective",
        "classification": (
            "model_engineering_and_synthetic_validation_not_endpoint_model_"
            "performance_or_Q1_evidence"
        ),
        "forward_scope": {
            "prior_coordinate_candidate_retained_unchanged": (
                "V2_OUTCOME_FREE_DISCRETE_TIME_GRID_CANDIDATE_20260825"
            ),
            "prior_10000_coordinates_are_support_only": True,
            "one_independent_alpha_per_coordinate_for_primary_analysis": False,
            "locked_interval_discrete_time_module_modified": False,
            "this_candidate_authorizes_real_endpoint_access_fit_or_score": False,
        },
        "outcome_free_basis": {
            **lowdim_basis_payload(),
            "lowdim_basis_sha256": LOWDIM_BASIS_SHA256,
            "basis_uses_outer_or_holdout_E_L_R_C_or_max_followup": False,
        },
        "regularization_and_selection": {
            "baseline_penalty": "first_difference_random_walk_plus_centered_ridge",
            "smoothness_candidates": list(SMOOTHNESS_CANDIDATES),
            "baseline_ridge_penalty": BASELINE_RIDGE_PENALTY,
            "baseline_ridge_center": BASELINE_RIDGE_CENTER,
            "feature_ridge_penalty": FEATURE_RIDGE_PENALTY,
            "penalty_selection_scope": "inner_training_source_families_only",
            "outer_family_or_holdout_may_select_penalty": False,
            "all_primary_comparators_share_coordinate_support_and_rows": True,
        },
        "likelihood_and_weighting": {
            "interval_event": "(S(L)-S(R))/S(E)",
            "right_censor": "S(C)/S(E)",
            "valid_event_order": "0<=E<=L<R<=10000",
            "valid_right_censor_order": "0<=E<=C<=10000",
            "training_weight_mode": "source_family_equal_then_mean_one",
            "source_family_id_is_not_a_feature": True,
        },
        "resource_limits": {
            "maximum_rows": MAX_ROWS,
            "maximum_features": MAX_FEATURE_COUNT,
            "maximum_total_parameters": MAX_TOTAL_PARAMETER_COUNT,
            "deterministic_start_count": DETERMINISTIC_START_COUNT,
            "maximum_iterations_per_start": MAX_ITERATIONS_PER_START,
            "maximum_function_evaluations_per_start": (
                MAX_FUNCTION_EVALUATIONS_PER_START
            ),
            "parameter_absolute_bound": PARAMETER_BOUND,
        },
        "identifiability_gate": {
            "minimum_event_count": MIN_EVENT_COUNT,
            "minimum_accepted_start_count": MIN_ACCEPTED_START_COUNT,
            "minimum_event_to_effective_df_ratio": (
                MIN_EVENT_TO_EFFECTIVE_DF_RATIO
            ),
            "minimum_penalized_hessian_eigenvalue": (
                MIN_PENALIZED_HESSIAN_EIGENVALUE
            ),
            "maximum_penalized_hessian_condition_number": (
                MAX_PENALIZED_HESSIAN_CONDITION
            ),
            "maximum_multistart_survival_difference": (
                MAX_MULTISTART_SURVIVAL_DIFFERENCE
            ),
            "boundary_parameter_count_required": 0,
            "penalized_hessian_is_not_unpenalized_data_identifiability": True,
            "unpenalized_information_rank_reported_separately": True,
        },
        "synthetic_validation_matrix": {
            "sample_sizes": [40, 135, 251],
            "parameter_and_prediction_recovery_required": True,
            "different_entry_schedules_no_spurious_feature_effect_required": True,
            "no_event_tail_segment_boundary_diagnostic_required": True,
            "outer_endpoint_perturbation_basis_hash_invariance_required": True,
            "real_endpoint_rows_read": False,
        },
        "claim_boundary": {
            "candidate_is_effective_protocol_or_model_lock": False,
            "candidate_is_battery_science_result": False,
            "candidate_is_strong_baseline_result": False,
            "candidate_changes_model_ready_or_holdout_counts": False,
            "current_corrected_model_ready_development_family_count": 0,
            "current_interval_holdout_family_count": 0,
            "JCR_Q1_readiness_reached": False,
        },
    }
    if payload != expected:
        raise LowDimensionalDiscreteTimeCandidateError(
            "Low-dimensional candidate payload drifted"
        )


def validate_candidate_file(workspace_root: Path) -> dict[str, Any]:
    """Validate only the candidate file and outcome-free basis constants."""

    payload = json.loads((workspace_root.resolve() / CANDIDATE_PATH).read_text("utf-8"))
    validate_candidate_payload(payload)
    basis = validate_outcome_free_basis()
    return {
        "candidate_id": CANDIDATE_ID,
        "validation_status": "candidate_validated_synthetic_only_not_effective",
        **basis,
        "real_endpoint_rows_read": False,
        "training_or_scoring_authorized": False,
    }
