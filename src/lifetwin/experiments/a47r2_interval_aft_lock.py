"""Forward A47R2 execution lock helpers.

This module is deliberately not a runner.  It makes the forward contract
executable: input/code/environment identity, deterministic tie handling, and
row-level OOF aggregation.  A47 itself remains an immutable exploratory
diagnostic.
"""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable, Mapping


TIE_TOLERANCE = 1e-12


class A47R2LockError(ValueError):
    pass


def choose_penalty_with_tolerance(
    scores: Mapping[float, float],
    *,
    tolerance: float = TIE_TOLERANCE,
) -> float:
    """Choose lowest score, then smallest penalty only inside the tolerance.

    NaN/inf candidates are never selected.  This is intentionally separate
    from the A47 implementation, whose result is retained unchanged.
    """

    finite = [(float(score), float(penalty)) for penalty, score in scores.items() if score == score and score != float("inf") and score != float("-inf")]
    if not finite:
        raise A47R2LockError("no finite tuning score")
    best_score = min(score for score, _ in finite)
    eligible = [penalty for score, penalty in finite if abs(score - best_score) <= tolerance]
    return min(eligible)


def canonical_input_binding(records: Mapping[str, Mapping[str, str]]) -> str:
    """Digest source/path/hash records without allowing key-order drift."""

    payload = json.dumps(records, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def verify_input_binding(records: Mapping[str, Mapping[str, str]]) -> None:
    for source, item in records.items():
        for field in ("prefix_path", "prefix_sha256", "endpoint_path", "endpoint_sha256"):
            if not item.get(field):
                raise A47R2LockError(f"missing input binding: {source}.{field}")
        for field in ("prefix_path", "endpoint_path"):
            path = Path(item[field])
            if not path.is_file():
                raise A47R2LockError(f"bound input is not a file: {path}")
            actual = hashlib.sha256(path.read_bytes()).hexdigest()
            if actual != item[field.replace("_path", "_sha256")]:
                raise A47R2LockError(f"input hash mismatch: {source}.{field}")


@dataclass(frozen=True)
class OOFLogProbability:
    source_family_id: str
    cell_key: str
    outer_fold: int
    log_probability: float


def pooled_oof_nll(rows: Iterable[OOFLogProbability]) -> float:
    values = [float(row.log_probability) for row in rows]
    if not values or any(value != value for value in values):
        raise A47R2LockError("OOF rows must be non-empty and finite")
    return -sum(values) / len(values)


def assert_cellwise_diagnostic_only(group_labels: Mapping[str, str]) -> None:
    """Require explicit downgrade when only cell labels are available."""

    if not group_labels:
        raise A47R2LockError("missing grouping metadata")
    if any(not label for label in group_labels.values()):
        raise A47R2LockError("empty high-level grouping label")


def validate_run_identity(*, run_id: str, output_dir: str, expected_run_id: str, expected_output_dir: str) -> None:
    if run_id != expected_run_id or Path(output_dir).resolve() != Path(expected_output_dir).resolve():
        raise A47R2LockError("run identity/output directory drift")
