"""A45R3 fixed-grid, uncertainty, IPCW, and cluster-inference helpers."""

from __future__ import annotations

import hashlib
import json
import math
from collections.abc import Mapping, Sequence


class A45R3InferenceError(ValueError):
    pass


FIXED_GRIDS: dict[str, tuple[float, ...]] = {
    "MATR_A123_FASTCHARGE": (0, 25, 50, 75, 100, 125, 150, 200, 300, 500, 800, 1200),
    "MICHIGAN_BATTERY_LAB_NMC": (0, 25, 50, 75, 100, 125, 150, 200, 300, 500, 800, 1200),
    "UCONN_ISU_ILCC_AGING": (0, 100, 200, 300, 500, 800, 1200, 1600, 2400),
}
GRID_VERSION = "A45R3_FIXED_GRID_V1_LAST_BIN_UNBOUNDED"


def fixed_grid_digest() -> str:
    payload = {"version": GRID_VERSION, "grids": FIXED_GRIDS, "overflow": "last_bin_unbounded"}
    encoded = json.dumps(payload, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


def cumulative_hazard_with_unbounded_overflow(
    rates: Sequence[float], edges: Sequence[float], time: float
) -> float:
    if len(edges) != len(rates) + 1 or not rates:
        raise A45R3InferenceError("edges must have one more item than rates")
    if not math.isfinite(time) or time < edges[0]:
        raise A45R3InferenceError("time must be finite and on or after grid origin")
    if any(not math.isfinite(rate) or rate <= 0 for rate in rates):
        raise A45R3InferenceError("rates must be finite and positive")
    if any(right <= left for left, right in zip(edges, edges[1:])):
        raise A45R3InferenceError("edges must be strictly increasing")
    total = 0.0
    for rate, lower, upper in zip(rates[:-1], edges[:-1], edges[1:]):
        total += rate * max(0.0, min(time, upper) - lower)
        if time <= upper:
            return total
    total += rates[-1] * max(0.0, time - edges[-2])
    return total


def ensemble_dispersion_score(
    event_probabilities: Sequence[Sequence[float]],
) -> float:
    """Return the frozen max-horizon five-seed standard deviation."""

    values = [tuple(float(value) for value in row) for row in event_probabilities]
    if len(values) != 5 or not values or len({len(row) for row in values}) != 1:
        raise A45R3InferenceError("uncertainty score requires five seed rows of equal width")
    if any(not math.isfinite(value) or not 0.0 <= value <= 1.0 for row in values for value in row):
        raise A45R3InferenceError("event probabilities must lie in [0, 1]")
    means = [sum(row[index] for row in values) / len(values) for index in range(len(values[0]))]
    deviations = [
        math.sqrt(sum((row[index] - means[index]) ** 2 for row in values) / len(values))
        for index in range(len(means))
    ]
    return max(deviations, default=0.0)


def accepted_indices(
    uncertainty_scores: Sequence[float], coverage: float, *, identity_keys: Sequence[str]
) -> tuple[int, ...]:
    if not 0.0 < coverage <= 1.0:
        raise A45R3InferenceError("coverage must lie in (0, 1]")
    if len(uncertainty_scores) != len(identity_keys) or not uncertainty_scores:
        raise A45R3InferenceError("scores and identities must be non-empty and aligned")
    if any(not math.isfinite(score) or score < 0.0 for score in uncertainty_scores):
        raise A45R3InferenceError("uncertainty scores must be finite and non-negative")
    ordered = sorted(
        range(len(uncertainty_scores)),
        key=lambda index: (
            uncertainty_scores[index],
            hashlib.sha256(f"A45R3|accept|{identity_keys[index]}".encode("utf-8")).hexdigest(),
        ),
    )
    count = max(1, math.ceil(len(ordered) * coverage))
    return tuple(sorted(ordered[:count]))


def ipcw_weight(
    censor_survival: float, *, positivity_threshold: float = 0.10, max_weight: float = 10.0
) -> float:
    if not math.isfinite(censor_survival) or not 0.0 < censor_survival <= 1.0:
        raise A45R3InferenceError("censoring survival must be in (0, 1]")
    if censor_survival < positivity_threshold:
        raise A45R3InferenceError("positivity gate failed")
    weight = 1.0 / censor_survival
    if weight > max_weight + 1e-12:
        raise A45R3InferenceError("weight exceeds fixed maximum")
    return weight


def select_bootstrap_cluster(
    cluster_levels: Mapping[str, Sequence[str]], *, minimum_clusters: int = 5
) -> str | None:
    """Select the first predeclared independent cluster level with support."""

    for level in ("campaign_id", "protocol_id", "batch_id", "anonymous_cell_key"):
        values = cluster_levels.get(level)
        if values is not None and len(set(values)) >= minimum_clusters:
            return level
    return None


def model_dimension_gate(
    *,
    event_count: int,
    design_rank: int,
    feature_dimension: int = 30,
    min_events_per_parameter: float = 5.0,
    fallback_dimension: int = 5,
) -> str:
    if event_count < 0 or design_rank < 0 or feature_dimension <= 0:
        raise A45R3InferenceError("counts and dimensions must be non-negative/positive")
    if design_rank <= feature_dimension and event_count / max(design_rank, 1) >= min_events_per_parameter:
        return "full_feature_model"
    if event_count / max(fallback_dimension, 1) >= min_events_per_parameter:
        return "fixed_low_dimensional_fallback"
    return "not_estimable"
