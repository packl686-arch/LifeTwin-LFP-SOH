"""A45R4 forward engineering fixes for overflow grids and fold-local imputation."""

from __future__ import annotations

import hashlib
import json
import math
from collections.abc import Iterable, Mapping, Sequence


class A45R4ContractError(ValueError):
    pass


def cumulative_hazard_with_explicit_overflow(
    t: float,
    edges: Sequence[float],
    finite_rates: Sequence[float],
    overflow_rate: float,
) -> float:
    """Integrate piecewise-constant hazard with an explicit final overflow rate."""

    if not math.isfinite(t) or t < 0:
        raise A45R4ContractError("time must be finite and non-negative")
    if len(edges) < 2 or len(finite_rates) != len(edges) - 1:
        raise A45R4ContractError("finite rates must have one value per finite interval")
    if any(not math.isfinite(x) or x < 0 for x in edges) or any(a >= b for a, b in zip(edges, edges[1:])):
        raise A45R4ContractError("edges must be strictly increasing and non-negative")
    if any(not math.isfinite(rate) or rate < 0 for rate in finite_rates) or not math.isfinite(overflow_rate) or overflow_rate < 0:
        raise A45R4ContractError("rates must be finite and non-negative")
    total = 0.0
    for left, right, rate in zip(edges, edges[1:], finite_rates):
        total += max(0.0, min(t, right) - left) * rate
        if t <= right:
            return total
    return total + max(0.0, t - edges[-1]) * overflow_rate


def fit_outer_train_median_imputer(rows: Iterable[Mapping[str, float | None]], columns: Sequence[str]) -> dict[str, object]:
    materialized = [dict(row) for row in rows]
    ordered_columns = list(columns)
    if not ordered_columns or len(set(ordered_columns)) != len(ordered_columns):
        raise A45R4ContractError("imputer columns must be a non-empty ordered unique list")
    medians: dict[str, float] = {}
    for column in ordered_columns:
        values = []
        for row in materialized:
            raw = row.get(column)
            if raw is None or isinstance(raw, bool):
                continue
            try:
                value = float(raw)
            except (TypeError, ValueError):
                continue
            if math.isfinite(value):
                values.append(value)
        values.sort()
        if not values:
            raise A45R4ContractError(f"no finite outer-training values for {column}")
        middle = len(values) // 2
        medians[column] = values[middle] if len(values) % 2 else (values[middle - 1] + values[middle]) / 2.0
    payload = json.dumps({"columns": ordered_columns, "medians": medians}, sort_keys=True, separators=(",", ":"))
    return {"columns": ordered_columns, "medians": medians, "missing_indicator_columns": [f"{column}__missing" for column in ordered_columns], "parameter_sha256": hashlib.sha256(payload.encode("utf-8")).hexdigest()}


def transform_with_outer_train_imputer(rows: Iterable[Mapping[str, float | None]], imputer: Mapping[str, object]) -> list[dict[str, object]]:
    columns = [str(column) for column in imputer["columns"]]  # type: ignore[index]
    medians = {str(key): float(value) for key, value in dict(imputer["medians"]).items()}  # type: ignore[arg-type]
    if set(columns) != set(medians):
        raise A45R4ContractError("imputer columns and medians disagree")
    transformed: list[dict[str, object]] = []
    for row in rows:
        output: dict[str, object] = dict(row)
        for column in columns:
            value = row.get(column)
            missing = value is None or isinstance(value, bool)
            if not missing:
                try:
                    numeric = float(value)
                except (TypeError, ValueError):
                    missing = True
                else:
                    missing = not math.isfinite(numeric)
            output[column] = medians[column] if missing else float(value)
            output[f"{column}__missing"] = 1.0 if missing else 0.0
        transformed.append(output)
    return transformed
