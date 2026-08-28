"""A45R3 outcome-free feature, identity, fold, and selection lock."""

from __future__ import annotations

from dataclasses import dataclass
import hashlib
import json
import math
from collections.abc import Iterable, Mapping, Sequence
from typing import Any


class A45R3ModelLockError(ValueError):
    pass


PREFIX_FEATURE_COLUMNS = tuple(
    [f"prefix_capacity_norm_pos_{index:02d}" for index in range(1, 11)]
    + [f"prefix_capacity_missing_pos_{index:02d}" for index in range(1, 11)]
    + [
        "prefix_capacity_delta_pos_01_to_10",
        "prefix_capacity_slope_pos_01_to_10",
        "prefix_capacity_mean_pos_01_to_10",
        "prefix_capacity_iqr_pos_01_to_10",
        "prefix_capacity_valid_count_pos_01_to_10",
        "prefix_coordinate_span_pos_01_to_10",
        "prefix_delta_missing",
        "prefix_slope_missing",
        "prefix_distribution_missing",
        "prefix_coordinate_span_missing",
    ]
)
FALLBACK_FEATURE_COLUMNS = (
    "prefix_capacity_norm_pos_10",
    "prefix_capacity_delta_pos_01_to_10",
    "prefix_capacity_slope_pos_01_to_10",
    "prefix_capacity_mean_pos_01_to_10",
    "prefix_capacity_valid_count_pos_01_to_10",
)
FORBIDDEN_COLUMN_TOKENS = (
    "suffix",
    "event",
    "censor",
    "l80",
    "label",
    "outcome",
    "split",
    "right_bound",
    "left_bound",
    "inspection_gap",
)


@dataclass(frozen=True)
class BoundPrefixRecord:
    source_family_id: str
    anonymous_cell_key: str
    features: Mapping[str, Any]


@dataclass(frozen=True)
class NestedGroupedFold:
    outer_fold: int
    outer_train_indices: tuple[int, ...]
    outer_test_indices: tuple[int, ...]
    inner_folds: tuple[tuple[tuple[int, ...], tuple[int, ...]], ...]


def select_penalty(
    inner_nll_by_penalty: Mapping[float, float],
    parameter_digest_by_penalty: Mapping[float, str],
    *,
    tolerance: float = 1e-12,
) -> float:
    """Select by NLL first; penalty is only a deterministic tie-break."""

    if not inner_nll_by_penalty or set(inner_nll_by_penalty) != set(parameter_digest_by_penalty):
        raise A45R3ModelLockError("penalty scores and parameter digests must have the same non-empty keys")
    if not math.isfinite(tolerance) or tolerance < 0.0:
        raise A45R3ModelLockError("tolerance must be finite and non-negative")
    if any(not math.isfinite(value) for value in inner_nll_by_penalty.values()):
        raise A45R3ModelLockError("inner NLL values must be finite")
    best_nll = min(inner_nll_by_penalty.values())
    candidates = [
        penalty
        for penalty, nll in inner_nll_by_penalty.items()
        if abs(nll - best_nll) <= tolerance
    ]
    return min(candidates, key=lambda penalty: (penalty, parameter_digest_by_penalty[penalty]))


def _identifier(value: object, *, name: str) -> str:
    if not isinstance(value, str) or not value.strip() or value != value.strip():
        raise A45R3ModelLockError(f"{name} must be a non-empty trimmed string")
    return value


def _finite_or_none(value: object, *, name: str) -> float | None:
    if value is None:
        return None
    if isinstance(value, bool):
        raise A45R3ModelLockError(f"{name} must be numeric or null")
    try:
        result = float(value)
    except (TypeError, ValueError) as exc:
        raise A45R3ModelLockError(f"{name} must be numeric or null") from exc
    if not math.isfinite(result):
        raise A45R3ModelLockError(f"{name} must be finite")
    return result


def validate_feature_columns(columns: Sequence[object]) -> tuple[str, ...]:
    normalized = tuple(columns)
    if normalized != PREFIX_FEATURE_COLUMNS:
        unknown = [value for value in normalized if value not in PREFIX_FEATURE_COLUMNS]
        missing = [value for value in PREFIX_FEATURE_COLUMNS if value not in normalized]
        raise A45R3ModelLockError(
            f"prefix feature schema mismatch; unknown={unknown}, missing={missing}"
        )
    if any(any(token in column.lower() for token in FORBIDDEN_COLUMN_TOKENS) for column in normalized):
        raise A45R3ModelLockError("forbidden feature column")
    return normalized


def _binary(value: object, *, name: str) -> int:
    if isinstance(value, bool):
        return int(value)
    if value in (0, 1):
        return int(value)
    raise A45R3ModelLockError(f"{name} must be binary")


def validate_feature_row(row: Mapping[str, Any]) -> dict[str, Any]:
    if not isinstance(row, Mapping):
        raise A45R3ModelLockError("feature row must be a mapping")
    validate_feature_columns(tuple(row.keys()))
    result: dict[str, Any] = {}
    for index in range(1, 11):
        value_name = f"prefix_capacity_norm_pos_{index:02d}"
        missing_name = f"prefix_capacity_missing_pos_{index:02d}"
        value = _finite_or_none(row[value_name], name=value_name)
        missing = _binary(row[missing_name], name=missing_name)
        if (value is None) != bool(missing):
            raise A45R3ModelLockError(f"{value_name} and {missing_name} disagree")
        result[value_name] = value
        result[missing_name] = missing
    for name in PREFIX_FEATURE_COLUMNS[20:26]:
        result[name] = _finite_or_none(row[name], name=name)
        if result[name] is None:
            raise A45R3ModelLockError(f"{name} must be numeric; use its fixed missing flag")
    for name in PREFIX_FEATURE_COLUMNS[26:]:
        result[name] = _binary(row[name], name=name)
    return result


def validate_bound_record(record: BoundPrefixRecord) -> BoundPrefixRecord:
    if not isinstance(record, BoundPrefixRecord):
        raise A45R3ModelLockError("record must be a BoundPrefixRecord")
    source = _identifier(record.source_family_id, name="source_family_id")
    cell = _identifier(record.anonymous_cell_key, name="anonymous_cell_key")
    return BoundPrefixRecord(source, cell, validate_feature_row(record.features))


def bound_matrix_digest(records: Iterable[BoundPrefixRecord]) -> str:
    materialized = [validate_bound_record(record) for record in records]
    if not materialized:
        raise A45R3ModelLockError("bound records must not be empty")
    identities = [(record.source_family_id, record.anonymous_cell_key) for record in materialized]
    if len(identities) != len(set(identities)):
        raise A45R3ModelLockError("duplicate source/cell identity")
    payload = {
        "schema": list(PREFIX_FEATURE_COLUMNS),
        "records": [
            {
                "source_family_id": record.source_family_id,
                "anonymous_cell_key": record.anonymous_cell_key,
                "features": [record.features[column] for column in PREFIX_FEATURE_COLUMNS],
            }
            for record in materialized
        ],
    }
    encoded = json.dumps(payload, ensure_ascii=False, separators=(",", ":"), allow_nan=False).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


def _digest_key(value: str, *, salt: str, purpose: str) -> bytes:
    return hashlib.sha256(f"{salt}|{purpose}|{value}".encode("utf-8")).digest()


def _balanced_hash_assignments(
    keys: Sequence[str], *, salt: str, purpose: str, fold_count: int
) -> dict[str, int]:
    ordered = sorted(keys, key=lambda value: _digest_key(value, salt=salt, purpose=purpose))
    return {key: index % fold_count for index, key in enumerate(ordered)}


def nested_grouped_folds(
    records: Sequence[BoundPrefixRecord],
    *,
    outer_fold_count: int = 5,
    inner_fold_count: int = 5,
    salt: str = "LIFETWIN_Q1_V2_1_A45R3",
) -> tuple[NestedGroupedFold, ...]:
    """Apply the protocol's hash-sort + round-robin rule exactly."""

    if outer_fold_count < 2 or inner_fold_count < 2:
        raise A45R3ModelLockError("fold counts must be at least two")
    validated = [validate_bound_record(record) for record in records]
    identities = [(record.source_family_id, record.anonymous_cell_key) for record in validated]
    if not validated or len(identities) != len(set(identities)):
        raise A45R3ModelLockError("one row per source/cell is required")
    groups = [f"{source}|{cell}" for source, cell in identities]
    if len(groups) < outer_fold_count:
        raise A45R3ModelLockError("not enough unique cells for outer folds")
    outer = _balanced_hash_assignments(groups, salt=salt, purpose="outer", fold_count=outer_fold_count)
    all_indices = set(range(len(validated)))
    folds: list[NestedGroupedFold] = []
    for outer_fold in range(outer_fold_count):
        test = tuple(index for index, group in enumerate(groups) if outer[group] == outer_fold)
        train = tuple(sorted(all_indices - set(test)))
        train_groups = tuple(sorted({groups[index] for index in train}))
        if len(train_groups) < inner_fold_count:
            raise A45R3ModelLockError("outer training fold lacks inner groups")
        inner = _balanced_hash_assignments(train_groups, salt=salt, purpose=f"inner:{outer_fold}", fold_count=inner_fold_count)
        inner_folds: list[tuple[tuple[int, ...], tuple[int, ...]]] = []
        for inner_fold in range(inner_fold_count):
            validation = tuple(index for index in train if inner[groups[index]] == inner_fold)
            inner_train = tuple(sorted(set(train) - set(validation)))
            if not validation or not inner_train:
                raise A45R3ModelLockError("inner fold is empty")
            inner_folds.append((inner_train, validation))
        folds.append(NestedGroupedFold(outer_fold, train, test, tuple(inner_folds)))
    if set().union(*(set(fold.outer_test_indices) for fold in folds)) != all_indices:
        raise A45R3ModelLockError("outer folds do not cover all rows")
    return tuple(folds)
