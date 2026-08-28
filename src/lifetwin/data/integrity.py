from __future__ import annotations

import hashlib
import json
from collections.abc import Mapping, Sequence
from typing import Any

import numpy as np
import pandas as pd


class IntegrityError(ValueError):
    """Raised when an object cannot be hashed under the frozen canonical rules."""


def _json_scalar(value: Any) -> Any:
    if value is None or value is pd.NA:
        return None
    if isinstance(value, (np.bool_, bool)):
        return bool(value)
    if isinstance(value, (np.integer, int)):
        return int(value)
    if isinstance(value, (np.floating, float)):
        numeric = float(value)
        if not np.isfinite(numeric):
            raise IntegrityError("Canonical hashes do not accept non-finite numbers")
        return numeric
    if isinstance(value, pd.Timestamp):
        return value.isoformat()
    if isinstance(value, str):
        return value
    raise IntegrityError(f"Unsupported canonical value type: {type(value).__name__}")


def canonical_json_sha256(payload: Mapping[str, Any] | Sequence[Any]) -> str:
    """Hash JSON-compatible metadata with deterministic ordering and encoding."""

    encoded = json.dumps(
        payload,
        ensure_ascii=False,
        sort_keys=True,
        separators=(",", ":"),
        allow_nan=False,
    ).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


def canonical_frame_sha256(
    frame: pd.DataFrame,
    *,
    columns: Sequence[str],
    sort_by: Sequence[str],
) -> str:
    """Return a row-order-invariant hash for a selected tabular projection."""

    missing = sorted(set([*columns, *sort_by]) - set(frame.columns))
    if missing:
        raise IntegrityError(f"Missing columns required for canonical hash: {missing}")
    if not columns:
        raise IntegrityError("At least one hash column is required")
    if not sort_by:
        raise IntegrityError("At least one sort column is required")

    selected = frame.loc[:, list(columns)].copy()
    try:
        selected = selected.sort_values(list(sort_by), kind="mergesort")
    except TypeError as exc:
        raise IntegrityError("Canonical sort columns contain incomparable values") from exc

    records = [
        {column: _json_scalar(value) for column, value in zip(columns, row, strict=True)}
        for row in selected.itertuples(index=False, name=None)
    ]
    return canonical_json_sha256(records)
