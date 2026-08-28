from __future__ import annotations

from dataclasses import asdict, dataclass
import math
from typing import Any, Sequence

import numpy as np
from scipy.optimize import minimize
from scipy.special import expit, log_expit, logsumexp


DETERMINISTIC_START_COUNT = 5


@dataclass(frozen=True)
class StartDiagnostic:
    start_index: int
    optimizer_success: bool
    accepted: bool
    iterations: int
    objective: float | None
    gradient_infinity_norm: float | None
    message: str

    def to_dict(self) -> dict[str, bool | int | float | str | None]:
        return asdict(self)


@dataclass(frozen=True)
class IntervalDiscreteTimeFitDiagnostic:
    success: bool
    selected_start_index: int
    attempted_start_count: int
    accepted_start_count: int
    iterations: int
    objective: float
    weighted_negative_log_likelihood: float
    gradient_infinity_norm: float
    boundary_parameter_count: int
    boundary_hit: bool
    maximum_absolute_parameter: float
    event_count: int
    right_censored_count: int
    left_zero_event_count: int
    right_censor_at_zero_count: int
    delayed_entry_count: int
    maximum_entry_coordinate: float
    start_diagnostics: tuple[StartDiagnostic, ...]

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def discrete_time_observation_log_likelihood(
    hazards: Sequence[float] | np.ndarray,
    *,
    left_bin_index: int,
    right_bin_index: int | None,
    event: bool,
    entry_bin_index: int = 0,
) -> float:
    """Return one interval-event or right-censor log likelihood.

    Bin indexes are coordinates on ``{0, 1, ..., len(hazards)}``. An event in
    ``(L, R]`` sums the discrete event masses for bins ``L + 1`` through ``R``.
    A right-censored row returns log survival through coordinate ``L``.
    """

    probability = np.asarray(hazards, dtype=float)
    if probability.ndim != 1 or len(probability) == 0:
        raise ValueError("hazards must be a non-empty one-dimensional array")
    if (
        not np.isfinite(probability).all()
        or ((probability <= 0) | (probability >= 1)).any()
    ):
        raise ValueError("hazards must be finite and strictly between zero and one")
    if isinstance(left_bin_index, (bool, np.bool_)) or not isinstance(
        left_bin_index, (int, np.integer)
    ):
        raise ValueError("left_bin_index must be an integer")
    left = int(left_bin_index)
    if left < 0 or left > len(probability):
        raise ValueError("left_bin_index is outside the hazard grid")
    if isinstance(entry_bin_index, (bool, np.bool_)) or not isinstance(
        entry_bin_index, (int, np.integer)
    ):
        raise ValueError("entry_bin_index must be an integer")
    entry = int(entry_bin_index)
    if entry < 0 or entry > left:
        raise ValueError("entry_bin_index must satisfy 0 <= entry <= left")

    log_hazard = np.log(probability)
    log_no_event = np.log1p(-probability)
    if not event:
        if right_bin_index is not None:
            raise ValueError("A right-censored row cannot have right_bin_index")
        return float(log_no_event[entry:left].sum())

    if isinstance(right_bin_index, (bool, np.bool_)) or not isinstance(
        right_bin_index, (int, np.integer)
    ):
        raise ValueError("An event row requires an integer right_bin_index")
    right = int(right_bin_index)
    if right <= left or right > len(probability):
        raise ValueError("Event indexes must satisfy 0 <= L < R <= bin count")
    survival_before = np.concatenate(([0.0], np.cumsum(log_no_event[:-1])))
    log_event_mass = survival_before + log_hazard
    log_survival_entry = float(log_no_event[:entry].sum())
    return float(logsumexp(log_event_mass[left:right]) - log_survival_entry)


def _as_grid(values: Sequence[float] | np.ndarray) -> np.ndarray:
    grid = np.asarray(values, dtype=float)
    if grid.ndim != 1 or len(grid) == 0:
        raise ValueError("bin_end_grid must be a non-empty one-dimensional array")
    if not np.isfinite(grid).all() or (grid <= 0).any() or (np.diff(grid) <= 0).any():
        raise ValueError(
            "bin_end_grid must contain strictly increasing positive values"
        )
    return grid.copy()


def _as_feature_matrix(
    values: Sequence[Sequence[float]] | np.ndarray,
    *,
    expected_columns: int | None = None,
) -> np.ndarray:
    matrix = np.asarray(values, dtype=float)
    if matrix.ndim != 2 or matrix.shape[0] == 0 or matrix.shape[1] == 0:
        raise ValueError("features must be a non-empty two-dimensional matrix")
    if not np.isfinite(matrix).all():
        raise ValueError("features must contain only finite values")
    if expected_columns is not None and matrix.shape[1] != expected_columns:
        raise ValueError(
            f"Expected {expected_columns} feature columns, found {matrix.shape[1]}"
        )
    return matrix


def _as_event(values: Sequence[bool] | np.ndarray, row_count: int) -> np.ndarray:
    event = np.asarray(values)
    if event.ndim != 1 or len(event) != row_count or event.dtype != np.bool_:
        raise ValueError("event must be a boolean vector matching feature rows")
    return event.astype(bool, copy=False)


def _coordinate_indexes(
    values: Sequence[float] | np.ndarray,
    *,
    name: str,
    row_count: int,
    coordinate_to_index: dict[float, int],
) -> tuple[np.ndarray, np.ndarray]:
    coordinates = np.asarray(values, dtype=float)
    if coordinates.ndim != 1 or len(coordinates) != row_count:
        raise ValueError(f"{name} must be one-dimensional and match feature rows")
    finite = np.isfinite(coordinates)
    indexes = np.full(row_count, -1, dtype=int)
    for row_index in np.flatnonzero(finite):
        coordinate = float(coordinates[row_index])
        if coordinate not in coordinate_to_index:
            raise ValueError(
                f"{name} values must align exactly to {{0}} + bin_end_grid; "
                f"found {coordinate}"
            )
        indexes[row_index] = coordinate_to_index[coordinate]
    return coordinates, indexes


def _as_right_coordinates(
    values: Sequence[float | None] | np.ndarray,
    row_count: int,
) -> np.ndarray:
    raw = np.asarray(values, dtype=object)
    if raw.ndim != 1 or len(raw) != row_count:
        raise ValueError("right must be one-dimensional and match feature rows")
    coordinates = np.full(row_count, np.nan, dtype=float)
    for row_index, value in enumerate(raw):
        if value is None:
            continue
        try:
            coordinates[row_index] = float(value)
        except (TypeError, ValueError) as error:
            raise ValueError(
                "right must contain numeric coordinates or None"
            ) from error
    return coordinates


def _observation_weights(
    row_count: int,
    *,
    sample_weight: Sequence[float] | np.ndarray | None,
    source_ids: Sequence[object] | np.ndarray | None,
) -> np.ndarray:
    if sample_weight is not None and source_ids is not None:
        raise ValueError("Provide either sample_weight or source_ids, not both")
    if sample_weight is not None:
        weight = np.asarray(sample_weight, dtype=float)
        if weight.ndim != 1 or len(weight) != row_count:
            raise ValueError("sample_weight must be one-dimensional and match rows")
        if not np.isfinite(weight).all() or (weight <= 0).any():
            raise ValueError("sample_weight must contain finite positive values")
    elif source_ids is not None:
        sources = np.asarray(source_ids, dtype=object)
        if sources.ndim != 1 or len(sources) != row_count:
            raise ValueError("source_ids must be one-dimensional and match rows")
        normalized_sources: list[str] = []
        for source in sources:
            if (
                not isinstance(source, str)
                or not source
                or source != source.strip()
                or not source.isprintable()
            ):
                raise ValueError(
                    "source_ids must be non-empty printable strings without "
                    "surrounding whitespace"
                )
            normalized_sources.append(source)
        sources = np.asarray(normalized_sources, dtype=object)
        counts: dict[str, int] = {}
        for source in sources:
            counts[source] = counts.get(source, 0) + 1
        family_total = row_count / len(counts)
        weight = np.asarray(
            [family_total / counts[source] for source in sources],
            dtype=float,
        )
    else:
        weight = np.ones(row_count, dtype=float)
    return weight * (row_count / float(weight.sum()))


def _canonical_row_order(
    matrix: np.ndarray,
    entry_index: np.ndarray,
    left_index: np.ndarray,
    right_index: np.ndarray,
    event: np.ndarray,
    weight: np.ndarray,
) -> np.ndarray:
    return np.asarray(
        sorted(
            range(len(matrix)),
            key=lambda row: (
                int(entry_index[row]),
                int(left_index[row]),
                int(right_index[row]),
                bool(event[row]),
                float(weight[row]),
                *matrix[row].tolist(),
            ),
        ),
        dtype=int,
    )


class IntervalDiscreteTimeLinearSurvival:
    """LifeTwin interval-discrete linear survival engineering baseline.

    This is a bin-specific-intercept, shared-linear-coefficient baseline. It is
    not a survival tree, ensemble, neural network, or deep survival method.
    """

    def __init__(
        self,
        bin_end_grid: Sequence[float] | np.ndarray,
        *,
        l2_penalty: float = 1e-3,
        max_iterations: int = 2000,
        gradient_tolerance: float = 1e-5,
        parameter_bound: float = 25.0,
        boundary_tolerance: float = 1e-4,
    ) -> None:
        self.bin_end_grid = _as_grid(bin_end_grid)
        if not math.isfinite(l2_penalty) or l2_penalty < 0:
            raise ValueError("l2_penalty must be finite and non-negative")
        if not isinstance(max_iterations, int) or max_iterations < 1:
            raise ValueError("max_iterations must be a positive integer")
        if not math.isfinite(gradient_tolerance) or gradient_tolerance <= 0:
            raise ValueError("gradient_tolerance must be finite and positive")
        if not math.isfinite(parameter_bound) or parameter_bound <= 1:
            raise ValueError("parameter_bound must be finite and greater than one")
        if (
            not math.isfinite(boundary_tolerance)
            or boundary_tolerance <= 0
            or boundary_tolerance >= parameter_bound
        ):
            raise ValueError(
                "boundary_tolerance must be positive and below parameter_bound"
            )
        self.l2_penalty = float(l2_penalty)
        self.max_iterations = max_iterations
        self.gradient_tolerance = float(gradient_tolerance)
        self.parameter_bound = float(parameter_bound)
        self.boundary_tolerance = float(boundary_tolerance)

    def _validate_outcomes(
        self,
        left: Sequence[float] | np.ndarray,
        right: Sequence[float | None] | np.ndarray,
        event: Sequence[bool] | np.ndarray,
        row_count: int,
        entry: Sequence[float] | np.ndarray | None = None,
    ) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
        observed = _as_event(event, row_count)
        coordinate_to_index = {0.0: 0}
        coordinate_to_index.update(
            {float(value): index + 1 for index, value in enumerate(self.bin_end_grid)}
        )
        left_coordinate, left_index = _coordinate_indexes(
            left,
            name="left",
            row_count=row_count,
            coordinate_to_index=coordinate_to_index,
        )
        if not np.isfinite(left_coordinate).all():
            raise ValueError("left must contain only finite aligned coordinates")
        right_coordinate = _as_right_coordinates(right, row_count)
        if np.isinf(right_coordinate).any():
            raise ValueError("right must contain finite coordinates or missing values")
        _, right_index = _coordinate_indexes(
            right_coordinate,
            name="right",
            row_count=row_count,
            coordinate_to_index=coordinate_to_index,
        )
        if (~observed & np.isfinite(right_coordinate)).any():
            raise ValueError("Right-censored rows must carry right=None or NaN")
        if (observed & ~np.isfinite(right_coordinate)).any():
            raise ValueError("Event rows must carry a finite aligned right endpoint")
        if (right_index[observed] <= left_index[observed]).any():
            raise ValueError("Event intervals must satisfy R > L")
        if entry is None:
            entry_coordinate = np.zeros(row_count, dtype=float)
        else:
            entry_coordinate = np.asarray(entry, dtype=float)
            if entry_coordinate.ndim != 1 or len(entry_coordinate) != row_count:
                raise ValueError("entry must be one-dimensional and match feature rows")
            if not np.isfinite(entry_coordinate).all():
                raise ValueError("entry must contain only finite aligned coordinates")
        _, entry_index = _coordinate_indexes(
            entry_coordinate,
            name="entry",
            row_count=row_count,
            coordinate_to_index=coordinate_to_index,
        )
        if (entry_index > left_index).any():
            raise ValueError("entry must satisfy 0 <= entry <= L/C")
        return left_index, right_index, observed, entry_index

    @staticmethod
    def _deterministic_starts(bin_count: int, feature_count: int) -> list[np.ndarray]:
        alternating = np.where(np.arange(feature_count) % 2 == 0, 1.0, -1.0)
        return [
            np.zeros(bin_count + feature_count, dtype=float),
            np.concatenate((np.full(bin_count, -2.0), np.zeros(feature_count))),
            np.concatenate((np.full(bin_count, -1.0), 0.1 * alternating)),
            np.concatenate((np.full(bin_count, -3.0), -0.1 * alternating)),
            np.concatenate(
                (
                    np.linspace(-2.5, -1.0, bin_count),
                    np.zeros(feature_count),
                )
            ),
        ]

    def fit(
        self,
        features: Sequence[Sequence[float]] | np.ndarray,
        left: Sequence[float] | np.ndarray,
        right: Sequence[float | None] | np.ndarray,
        event: Sequence[bool] | np.ndarray,
        *,
        entry: Sequence[float] | np.ndarray | None = None,
        sample_weight: Sequence[float] | np.ndarray | None = None,
        source_ids: Sequence[object] | np.ndarray | None = None,
    ) -> IntervalDiscreteTimeLinearSurvival:
        matrix = _as_feature_matrix(features)
        left_index, right_index, observed, entry_index = self._validate_outcomes(
            left, right, event, len(matrix), entry
        )
        weight = _observation_weights(
            len(matrix),
            sample_weight=sample_weight,
            source_ids=source_ids,
        )
        input_order_weight = weight.copy()
        order = _canonical_row_order(
            matrix,
            entry_index,
            left_index,
            right_index,
            observed,
            weight,
        )
        matrix = matrix[order]
        entry_index = entry_index[order]
        left_index = left_index[order]
        right_index = right_index[order]
        observed = observed[order]
        weight = weight[order]

        feature_mean = np.average(matrix, axis=0, weights=weight)
        feature_variance = np.average(
            (matrix - feature_mean) ** 2,
            axis=0,
            weights=weight,
        )
        feature_scale = np.sqrt(np.maximum(feature_variance, 0.0))
        feature_scale = np.where(feature_scale > 1e-12, feature_scale, 1.0)
        standardized = (matrix - feature_mean) / feature_scale
        bin_count = len(self.bin_end_grid)
        feature_count = matrix.shape[1]

        def objective_and_gradient(
            parameters: np.ndarray,
        ) -> tuple[float, np.ndarray]:
            alpha = parameters[:bin_count]
            beta = parameters[bin_count:]
            linear_predictor = alpha[None, :] + standardized @ beta[:, None]
            log_hazard = log_expit(linear_predictor)
            log_no_event = log_expit(-linear_predictor)
            survival_before = np.column_stack(
                (
                    np.zeros(len(matrix)),
                    np.cumsum(log_no_event[:, :-1], axis=1),
                )
            )
            log_mass = survival_before + log_hazard
            hazard = expit(linear_predictor)
            row_log_likelihood = np.empty(len(matrix), dtype=float)
            log_likelihood_gradient = np.zeros_like(linear_predictor)

            for row in range(len(matrix)):
                left_bin = int(left_index[row])
                entry_bin = int(entry_index[row])
                if observed[row]:
                    right_bin = int(right_index[row])
                    interval_log_mass = log_mass[row, left_bin:right_bin]
                    log_survival_entry = float(log_no_event[row, :entry_bin].sum())
                    interval_log_numerator = float(logsumexp(interval_log_mass))
                    row_log_likelihood[row] = float(
                        interval_log_numerator - log_survival_entry
                    )
                    posterior = np.zeros(bin_count, dtype=float)
                    posterior[left_bin:right_bin] = np.exp(
                        interval_log_mass - interval_log_numerator
                    )
                    probability_after = np.cumsum(posterior[::-1])[::-1] - posterior
                    log_likelihood_gradient[row] = (
                        posterior * (1.0 - hazard[row])
                        - hazard[row] * probability_after
                    )
                    # Conditioning on survival through entry cancels all
                    # pre-entry hazard contributions from the numerator.
                    log_likelihood_gradient[row, :entry_bin] += hazard[row, :entry_bin]
                else:
                    row_log_likelihood[row] = float(
                        log_no_event[row, entry_bin:left_bin].sum()
                    )
                    log_likelihood_gradient[row, entry_bin:left_bin] = -hazard[
                        row, entry_bin:left_bin
                    ]

            weighted_nll = -float(np.dot(weight, row_log_likelihood)) / float(
                weight.sum()
            )
            penalty = 0.5 * self.l2_penalty * float(np.dot(beta, beta))
            objective = weighted_nll + penalty
            negative_gradient_eta = -(
                weight[:, None] * log_likelihood_gradient
            ) / float(weight.sum())
            alpha_gradient = negative_gradient_eta.sum(axis=0)
            beta_gradient = standardized.T @ negative_gradient_eta.sum(axis=1)
            beta_gradient += self.l2_penalty * beta
            gradient = np.concatenate((alpha_gradient, beta_gradient))
            if not math.isfinite(objective) or not np.isfinite(gradient).all():
                return 1e100, np.zeros_like(parameters)
            return objective, gradient

        bounds = [(-self.parameter_bound, self.parameter_bound)] * (
            bin_count + feature_count
        )
        accepted: list[tuple[float, int, Any, float]] = []
        start_diagnostics: list[StartDiagnostic] = []
        for start_index, initial in enumerate(
            self._deterministic_starts(bin_count, feature_count)
        ):
            try:
                result = minimize(
                    objective_and_gradient,
                    initial,
                    method="L-BFGS-B",
                    jac=True,
                    bounds=bounds,
                    options={
                        "maxiter": self.max_iterations,
                        "maxls": 100,
                        "ftol": 1e-12,
                        "gtol": min(self.gradient_tolerance / 10.0, 1e-8),
                    },
                )
                objective, gradient = objective_and_gradient(result.x)
                gradient_norm = float(np.max(np.abs(gradient)))
                valid = bool(
                    result.success
                    and np.isfinite(result.x).all()
                    and math.isfinite(objective)
                    and math.isfinite(gradient_norm)
                    and gradient_norm <= self.gradient_tolerance
                )
                if valid:
                    accepted.append((objective, start_index, result, gradient_norm))
                start_diagnostics.append(
                    StartDiagnostic(
                        start_index=start_index,
                        optimizer_success=bool(result.success),
                        accepted=valid,
                        iterations=int(getattr(result, "nit", 0)),
                        objective=objective if math.isfinite(objective) else None,
                        gradient_infinity_norm=(
                            gradient_norm if math.isfinite(gradient_norm) else None
                        ),
                        message=str(result.message),
                    )
                )
            except Exception as error:
                start_diagnostics.append(
                    StartDiagnostic(
                        start_index=start_index,
                        optimizer_success=False,
                        accepted=False,
                        iterations=0,
                        objective=None,
                        gradient_infinity_norm=None,
                        message=f"{type(error).__name__}: {error}",
                    )
                )

        if not accepted:
            messages = "; ".join(
                f"start {item.start_index}: {item.message}"
                for item in start_diagnostics
            )
            raise RuntimeError(
                "All deterministic multistart optimizations failed acceptance; "
                f"{messages}"
            )
        objective, selected_start, result, gradient_norm = min(
            accepted,
            key=lambda item: (item[0], item[1]),
        )
        parameters = np.asarray(result.x, dtype=float)
        scaled_alpha = parameters[:bin_count]
        scaled_beta = parameters[bin_count:]
        coef = scaled_beta / feature_scale
        intercept = scaled_alpha - float(np.dot(feature_mean, coef))
        _, final_gradient = objective_and_gradient(parameters)
        penalty = 0.5 * self.l2_penalty * float(np.dot(scaled_beta, scaled_beta))
        boundary_count = int(
            (np.abs(parameters) >= self.parameter_bound - self.boundary_tolerance).sum()
        )

        self.n_features_in_ = feature_count
        self.feature_mean_ = feature_mean.copy()
        self.feature_scale_ = feature_scale.copy()
        self.scaled_intercept_ = scaled_alpha.copy()
        self.scaled_coef_ = scaled_beta.copy()
        self.intercept_ = intercept
        self.coef_ = coef
        self.sample_weight_ = input_order_weight
        entry_coordinate_grid = np.concatenate(([0.0], self.bin_end_grid))
        self.fit_diagnostic_ = IntervalDiscreteTimeFitDiagnostic(
            success=True,
            selected_start_index=selected_start,
            attempted_start_count=DETERMINISTIC_START_COUNT,
            accepted_start_count=len(accepted),
            iterations=int(getattr(result, "nit", 0)),
            objective=float(objective),
            weighted_negative_log_likelihood=float(objective - penalty),
            gradient_infinity_norm=float(np.max(np.abs(final_gradient))),
            boundary_parameter_count=boundary_count,
            boundary_hit=boundary_count > 0,
            maximum_absolute_parameter=float(np.max(np.abs(parameters))),
            event_count=int(observed.sum()),
            right_censored_count=int((~observed).sum()),
            left_zero_event_count=int(((left_index == 0) & observed).sum()),
            right_censor_at_zero_count=int(((left_index == 0) & ~observed).sum()),
            delayed_entry_count=int(np.sum(entry_index > 0)),
            maximum_entry_coordinate=float(np.max(entry_coordinate_grid[entry_index])),
            start_diagnostics=tuple(start_diagnostics),
        )
        return self

    def _check_fitted(self) -> None:
        if not hasattr(self, "coef_"):
            raise RuntimeError(
                "IntervalDiscreteTimeLinearSurvival must be fitted before prediction"
            )

    def predict_survival(
        self,
        features: Sequence[Sequence[float]] | np.ndarray,
        times: Sequence[float] | np.ndarray,
    ) -> np.ndarray:
        self._check_fitted()
        matrix = _as_feature_matrix(features, expected_columns=self.n_features_in_)
        requested = np.asarray(times, dtype=float)
        if requested.ndim != 1 or len(requested) == 0:
            raise ValueError("times must be a non-empty one-dimensional array")
        if not np.isfinite(requested).all() or (np.diff(requested) <= 0).any():
            raise ValueError("times must be finite and strictly increasing")
        grid_to_index = {
            float(value): index for index, value in enumerate(self.bin_end_grid)
        }
        indexes: list[int] = []
        for value in requested:
            coordinate = float(value)
            if coordinate not in grid_to_index:
                raise ValueError("Prediction times must align exactly to training grid")
            indexes.append(grid_to_index[coordinate])

        linear_predictor = self.intercept_[None, :] + matrix @ self.coef_[:, None]
        log_survival = np.cumsum(log_expit(-linear_predictor), axis=1)
        prediction = np.exp(log_survival[:, indexes])
        prediction = np.clip(prediction, 0.0, 1.0)
        if (np.diff(prediction, axis=1) > 1e-12).any():
            raise RuntimeError("Internal error: predicted survival is not monotone")
        return prediction
