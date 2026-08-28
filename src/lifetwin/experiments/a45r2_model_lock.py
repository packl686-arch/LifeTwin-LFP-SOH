"""Outcome-free A45R2 feature and nested-CV lock.

The functions here operate only on the frozen prefix package.  They do not
read endpoint labels and they intentionally reject unknown columns, suffix
fields, and third-party split labels.  The nested fold helper groups by the
physical-cell key so repeated observations from one cell cannot cross an
outer scoring boundary.
"""

from __future__ import annotations

from dataclasses import dataclass
import hashlib
import json
import math
from collections.abc import Iterable, Mapping, Sequence
from typing import Any


class A45R2ModelLockError(ValueError):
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
    ]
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
class NestedGroupedFold:
    outer_fold: int
    outer_train_indices: tuple[int, ...]
    outer_test_indices: tuple[int, ...]
    inner_folds: tuple[tuple[tuple[int, ...], tuple[int, ...]], ...]


def validate_feature_columns(columns: Sequence[object]) -> tuple[str, ...]:
    normalized = tuple(columns)
    if normalized != PREFIX_FEATURE_COLUMNS:
        unknown = [value for value in normalized if value not in PREFIX_FEATURE_COLUMNS]
        missing = [value for value in PREFIX_FEATURE_COLUMNS if value not in normalized]
        raise A45R2ModelLockError(
            f"prefix feature schema mismatch; unknown={unknown}, missing={missing}"
        )
    for column in normalized:
        if any(token in column.lower() for token in FORBIDDEN_COLUMN_TOKENS):
            raise A45R2ModelLockError(f"forbidden feature column: {column}")
    return normalized


def _finite_or_none(value: object, *, name: str) -> float | None:
    if value is None:
        return None
    if isinstance(value, bool):
        raise A45R2ModelLockError(f"{name} must be numeric or null")
    try:
        result = float(value)
    except (TypeError, ValueError) as exc:
        raise A45R2ModelLockError(f"{name} must be numeric or null") from exc
    if not math.isfinite(result):
        raise A45R2ModelLockError(f"{name} must be finite")
    return result


def validate_prefix_row(row: Mapping[str, Any]) -> dict[str, Any]:
    """Validate one already-derived prefix row and return a canonical copy."""

    if not isinstance(row, Mapping):
        raise A45R2ModelLockError("prefix row must be a mapping")
    keys = tuple(row.keys())
    validate_feature_columns(keys)
    result: dict[str, Any] = {}
    for index in range(1, 11):
        name = f"prefix_capacity_norm_pos_{index:02d}"
        missing_name = f"prefix_capacity_missing_pos_{index:02d}"
        value = _finite_or_none(row[name], name=name)
        missing = row[missing_name]
        if isinstance(missing, bool):
            missing_value = int(missing)
        elif missing in (0, 1):
            missing_value = int(missing)
        else:
            raise A45R2ModelLockError(f"{missing_name} must be binary")
        if (value is None) != bool(missing_value):
            raise A45R2ModelLockError(f"{name} and {missing_name} disagree")
        result[name] = value
        result[missing_name] = missing_value
    for name in PREFIX_FEATURE_COLUMNS[20:]:
        value = _finite_or_none(row[name], name=name)
        if value is None:
            raise A45R2ModelLockError(f"{name} cannot be null")
        result[name] = value
    return result


def prefix_matrix_digest(rows: Iterable[Mapping[str, Any]]) -> str:
    """Hash only the validated, outcome-free prefix matrix in fixed column order."""

    materialized = [validate_prefix_row(row) for row in rows]
    if not materialized:
        raise A45R2ModelLockError("prefix matrix must not be empty")
    payload = {
        "schema": list(PREFIX_FEATURE_COLUMNS),
        "rows": [[row[column] for column in PREFIX_FEATURE_COLUMNS] for row in materialized],
    }
    encoded = json.dumps(payload, sort_keys=False, separators=(",", ":"), allow_nan=False).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


def _fold_for_key(cell_key: str, *, salt: str, fold_count: int, purpose: str) -> int:
    digest = hashlib.sha256(f"{salt}|{purpose}|{cell_key}".encode("utf-8")).digest()
    return int.from_bytes(digest[:8], "big") % fold_count


def _balanced_assignments(
    keys: Sequence[str], *, salt: str, fold_count: int, purpose: str
) -> dict[str, int]:
    ordered = sorted(
        keys,
        key=lambda key: hashlib.sha256(
            f"{salt}|{purpose}|{key}".encode("utf-8")
        ).digest(),
    )
    return {key: index % fold_count for index, key in enumerate(ordered)}


def nested_grouped_folds(
    cell_keys: Sequence[object],
    *,
    outer_fold_count: int = 5,
    inner_fold_count: int = 5,
    salt: str = "LIFETWIN_Q1_V2_1_A45R2",
) -> tuple[NestedGroupedFold, ...]:
    """Return deterministic outer scoring and inner tuning folds.

    Cell keys, not rows or seeds, determine group membership.  The target
    endpoint and any model output are intentionally absent from this API.
    """

    if outer_fold_count < 2 or inner_fold_count < 2:
        raise A45R2ModelLockError("fold counts must be at least two")
    normalized = tuple(str(value).strip() for value in cell_keys)
    if not normalized or any(not value for value in normalized):
        raise A45R2ModelLockError("cell_keys must be non-empty")
    unique = tuple(sorted(set(normalized)))
    if len(unique) < outer_fold_count:
        raise A45R2ModelLockError("not enough unique cells for outer folds")
    outer_assignments = _balanced_assignments(
        unique, salt=salt, fold_count=outer_fold_count, purpose="outer"
    )
    folds: list[NestedGroupedFold] = []
    all_indices = set(range(len(normalized)))
    for outer_fold in range(outer_fold_count):
        test = tuple(index for index, key in enumerate(normalized) if outer_assignments[key] == outer_fold)
        train = tuple(sorted(all_indices - set(test)))
        train_keys = tuple(sorted({normalized[index] for index in train}))
        if len(train_keys) < inner_fold_count:
            raise A45R2ModelLockError("outer training fold lacks inner groups")
        inner_assignments = _balanced_assignments(
            train_keys,
            salt=salt,
            fold_count=inner_fold_count,
            purpose=f"inner:{outer_fold}",
        )
        inner: list[tuple[tuple[int, ...], tuple[int, ...]]] = []
        train_set = set(train)
        for inner_fold in range(inner_fold_count):
            validation = tuple(
                index for index in train if inner_assignments[normalized[index]] == inner_fold
            )
            inner_train = tuple(sorted(train_set - set(validation)))
            if not validation or not inner_train:
                raise A45R2ModelLockError("inner fold is empty")
            inner.append((inner_train, validation))
        folds.append(NestedGroupedFold(outer_fold, train, test, tuple(inner)))
    if set().union(*(set(fold.outer_test_indices) for fold in folds)) != all_indices:
        raise A45R2ModelLockError("outer folds do not cover all rows")
    return tuple(folds)
