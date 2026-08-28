"""Final three-expert model and outcome-free Tongji pair commitment."""

from __future__ import annotations

import csv
from dataclasses import dataclass
import hashlib
import json
import math
from pathlib import Path
from typing import Any

import numpy as np

from lifetwin.experiments import a61_interval_pairwise_lodo as a61
from lifetwin.experiments import a61r1_interval_pairwise_lodo as a61r1
from lifetwin.experiments import a62_selective_pairwise_lodo as a62


TONGJI_SOURCE = "TONGJI_COMMERCIAL_18650"
PREFIX_COLUMNS = (
    "opaque_cell_id",
    "cycle_index",
    "prefix_p",
    "discharge_capacity_ah",
    "q_ref_ah",
    "soh",
    "chemistry_domain",
)
SOH_TOLERANCE = 1e-9


@dataclass(frozen=True)
class TongjiPrefix:
    cell: str
    chemistry: str
    early_features: tuple[float, ...]


@dataclass(frozen=True)
class TargetPair:
    first_cell: str
    second_cell: str
    first_index: int
    second_index: int


def _number(value: str, *, name: str) -> float:
    try:
        result = float(value)
    except (TypeError, ValueError) as error:
        raise a61.A61ContractError(f"{name} must be numeric") from error
    if not math.isfinite(result):
        raise a61.A61ContractError(f"{name} must be finite")
    return result


def _integer(value: str, *, name: str) -> int:
    numeric = _number(value, name=name)
    if not numeric.is_integer():
        raise a61.A61ContractError(f"{name} must be an integer")
    return int(numeric)


def _slope(values: np.ndarray) -> float:
    result = float(np.polyfit(np.arange(1, 11, dtype=float), values, 1)[0])
    if not math.isfinite(result):
        raise a61.A61ContractError("Tongji early10 slope is non-finite")
    return result


def load_tongji_prefix(
    path: Path, *, expected_rows: int, expected_cells: int
) -> tuple[list[TongjiPrefix], dict[str, Any]]:
    grouped: dict[str, list[dict[str, str]]] = {}
    with path.open("r", encoding="utf-8", newline="") as stream:
        reader = csv.DictReader(stream)
        if tuple(reader.fieldnames or ()) != PREFIX_COLUMNS:
            raise a61.A61ContractError("Tongji prefix columns changed")
        row_count = 0
        for row in reader:
            row_count += 1
            cell = row.get("opaque_cell_id", "")
            if not isinstance(cell, str) or not cell.strip():
                raise a61.A61ContractError("Tongji opaque_cell_id is missing")
            grouped.setdefault(cell, []).append(row)
    if row_count != expected_rows or len(grouped) != expected_cells:
        raise a61.A61ContractError("Tongji prefix row or cell count changed")

    prefixes: list[TongjiPrefix] = []
    chemistry_counts: dict[str, int] = {}
    for cell in sorted(grouped):
        rows = grouped[cell]
        if len(rows) != 100:
            raise a61.A61ContractError("Tongji cell does not have exactly 100 rows")
        parsed = []
        for row in rows:
            cycle = _integer(row["cycle_index"], name="cycle_index")
            prefix = _integer(row["prefix_p"], name="prefix_p")
            capacity = _number(
                row["discharge_capacity_ah"], name="discharge_capacity_ah"
            )
            reference = _number(row["q_ref_ah"], name="q_ref_ah")
            soh = _number(row["soh"], name="soh")
            chemistry = row["chemistry_domain"]
            if capacity <= 0.0 or reference <= 0.0 or soh <= 0.0:
                raise a61.A61ContractError("Tongji capacity/reference/SOH must be positive")
            if not isinstance(chemistry, str) or not chemistry.strip():
                raise a61.A61ContractError("Tongji chemistry_domain is missing")
            if prefix != 100:
                raise a61.A61ContractError("Tongji prefix_p must equal 100")
            if not math.isclose(
                capacity / reference, soh, rel_tol=0.0, abs_tol=SOH_TOLERANCE
            ):
                raise a61.A61ContractError("Tongji SOH does not match capacity/q_ref")
            parsed.append((cycle, capacity, reference, chemistry))
        parsed.sort(key=lambda item: item[0])
        if [item[0] for item in parsed] != list(range(1, 101)):
            raise a61.A61ContractError("Tongji cycle_index is not exactly 1..100")
        references = {item[2] for item in parsed}
        chemistries = {item[3] for item in parsed}
        if len(references) != 1 or len(chemistries) != 1:
            raise a61.A61ContractError(
                "Tongji q_ref or chemistry is not cell-constant"
            )
        reference = next(iter(references))
        chemistry = next(iter(chemistries))
        normalized = np.asarray([item[1] / reference for item in parsed[:10]])
        early = (
            float(normalized[9]),
            float(normalized[9] - normalized[0]),
            _slope(normalized),
            float(np.mean(normalized)),
            10.0,
        )
        if not np.isfinite(np.asarray(early)).all():
            raise a61.A61ContractError("Tongji early10 features are non-finite")
        prefixes.append(TongjiPrefix(cell, chemistry, early))
        chemistry_counts[chemistry] = chemistry_counts.get(chemistry, 0) + 1
    return prefixes, {
        "prefix_row_count": row_count,
        "prefix_cell_count": len(prefixes),
        "chemistry_cell_counts": chemistry_counts,
        "cycles_per_cell": 100,
        "outcome_columns_read": False,
    }


def feature_matrix_digest(prefixes: list[TongjiPrefix]) -> str:
    rows = [
        {
            "source_family_id": TONGJI_SOURCE,
            "opaque_cell_id": row.cell,
            "early10_features": list(row.early_features),
        }
        for row in sorted(prefixes, key=lambda item: item.cell)
    ]
    payload = (
        json.dumps(rows, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
        + "\n"
    ).encode("utf-8")
    return hashlib.sha256(payload).hexdigest()


def target_pairs(prefixes: list[TongjiPrefix]) -> list[TargetPair]:
    ordered = sorted(prefixes, key=lambda item: item.cell)
    pairs = []
    for first_index in range(len(ordered)):
        for second_index in range(first_index + 1, len(ordered)):
            first = ordered[first_index]
            second = ordered[second_index]
            digest = hashlib.sha256(
                f"A63|{TONGJI_SOURCE}|{first.cell}|{second.cell}".encode("utf-8")
            ).digest()
            if digest[0] & 1:
                pairs.append(
                    TargetPair(
                        second.cell, first.cell, second_index, first_index
                    )
                )
            else:
                pairs.append(
                    TargetPair(first.cell, second.cell, first_index, second_index)
                )
    return pairs


def fit_final_experts(
    rows_by_source: dict[str, list[a61.Row]],
) -> tuple[list[dict[str, Any]], list[tuple[a62.Expert, Any]]]:
    records = []
    fitted = []
    for source in sorted(rows_by_source):
        rows = sorted(rows_by_source[source], key=lambda row: row.cell)
        if not rows or any(row.source != source for row in rows):
            raise a61.A61ContractError("A63 development source identity mismatch")
        pairs = a61.comparable_pairs(rows)
        if len(pairs) < a61.MIN_IDENTIFIABLE_PAIRS:
            raise a61.A61ContractError("A63 development source has too few pairs")
        expert, model = a62._fit_expert(source, rows, pairs)
        records.append(
            {
                "source_family_id": source,
                "fixed_c": a62.FIXED_C,
                "training_cell_count": len(rows),
                "training_pair_count": expert.training_pair_count,
                "scaler": {
                    "mean": list(expert.scaler.mean),
                    "scale": list(expert.scaler.scale),
                },
                "coefficient": list(expert.coefficient),
            }
        )
        fitted.append((expert, model))
    if len(fitted) != 3:
        raise a61.A61ContractError("A63 requires exactly three final experts")
    return records, fitted


def create_commitment(
    prefixes: list[TongjiPrefix],
    fitted_experts: list[tuple[a62.Expert, Any]],
) -> tuple[dict[str, Any], list[dict[str, Any]], list[dict[str, Any]]]:
    ordered = sorted(prefixes, key=lambda item: item.cell)
    features = np.asarray([row.early_features for row in ordered], dtype=float)
    pairs = target_pairs(ordered)
    expert_cell_scores = []
    expert_sources = []
    for expert, model in fitted_experts:
        transformed = expert.scaler.transform(features)
        scores = np.asarray(model.decision_function(transformed), dtype=float)
        if scores.shape != (len(ordered),) or not np.isfinite(scores).all():
            raise a61.A61ContractError("A63 expert cell scores are malformed")
        expert_cell_scores.append(scores)
        expert_sources.append(expert.source)
    score_matrix = np.vstack(expert_cell_scores)
    ensemble_cell_score = score_matrix.mean(axis=0)
    cell_rows = [
        {
            "source_family_id": TONGJI_SOURCE,
            "opaque_cell_id": row.cell,
            "expert_sources": expert_sources,
            "expert_cell_scores": [float(value) for value in score_matrix[:, index]],
            "ensemble_cell_score_later_is_higher": float(ensemble_cell_score[index]),
            "outcome_or_followup_accessed": False,
        }
        for index, row in enumerate(ordered)
    ]

    pair_rows = []
    accepted_count = 0
    clipped_count = 0
    for pair in pairs:
        expert_differences = (
            score_matrix[:, pair.first_index] - score_matrix[:, pair.second_index]
        )
        expert_probability, clipped = a61r1.bounded_probability(
            a61._sigmoid(expert_differences), stage="A63/expert_pair"
        )
        clipped_count += clipped
        ensemble_probability, ensemble_clipped = a61r1.bounded_probability(
            a61._sigmoid(np.asarray([float(np.mean(expert_differences))])),
            stage="A63/ensemble_pair",
        )
        clipped_count += ensemble_clipped
        agreement = bool(
            np.all(expert_probability >= 0.5)
            or np.all(expert_probability < 0.5)
        )
        margin = float(np.min(np.abs(expert_probability - 0.5)))
        accepted = agreement and margin >= a62.PRIMARY_MARGIN
        accepted_count += int(accepted)
        pair_rows.append(
            {
                "source_family_id": TONGJI_SOURCE,
                "first_cell": pair.first_cell,
                "second_cell": pair.second_cell,
                "expert_sources": expert_sources,
                "expert_probability_first_later": [
                    float(value) for value in expert_probability
                ],
                "ensemble_probability_first_later": float(ensemble_probability[0]),
                "expert_agreement": agreement,
                "minimum_expert_margin": margin,
                "accepted_at_margin_0p10": accepted,
                "truth_label_accessed": False,
            }
        )
    coverage = float(accepted_count / len(pair_rows))
    family_decision = (
        "issue_selected_pairs"
        if coverage >= a62.MIN_FAMILY_COVERAGE_TO_ISSUE
        else "reject_entire_source_family"
    )
    summary = {
        "target_source_family_id": TONGJI_SOURCE,
        "target_cell_count": len(ordered),
        "all_unordered_pair_count": len(pair_rows),
        "accepted_pair_count": accepted_count,
        "prefix_only_pair_coverage": coverage,
        "minimum_pair_margin": a62.PRIMARY_MARGIN,
        "minimum_family_coverage_to_issue": a62.MIN_FAMILY_COVERAGE_TO_ISSUE,
        "source_family_decision": family_decision,
        "probability_clipped_count": clipped_count,
        "feature_matrix_sha256": feature_matrix_digest(ordered),
        "truth_or_followup_accessed": False,
        "prediction_commitment_created": True,
    }
    return summary, cell_rows, pair_rows


load_development_rows = a61.load_rows


__all__ = [
    "PREFIX_COLUMNS",
    "SOH_TOLERANCE",
    "TONGJI_SOURCE",
    "create_commitment",
    "feature_matrix_digest",
    "fit_final_experts",
    "load_development_rows",
    "load_tongji_prefix",
    "target_pairs",
]
