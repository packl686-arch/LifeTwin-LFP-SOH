"""Post-A72R2 same-pair attribution and margin-sensitivity analysis.

This module never fits a model and never opens raw Tongji or RWTH archives.  It
uses only the immutable development OOF rows, the pre-truth RWTH commitment,
the frozen RWTH endpoint ledger, and aggregate Tongji/development diagnostics
listed in the A74 protocol.
"""

from __future__ import annotations

import hashlib
import json
import math
from collections import Counter
from pathlib import Path
from typing import Any, Iterable


EXPECTED_PROTOCOL_ID = "LIFETWIN_Q1_V2_1_A74_ATTRIBUTION_ABLATION_20260828"
MODEL_FIELDS = {
    "primary": "primary_probability",
    "pooled_logistic": "pooled_logistic_probability",
    "direct_pos5": "direct_pos5_probability",
    "random_forest": "random_forest_probability",
}


class A74ContractError(ValueError):
    """Raised when a frozen input or analysis invariant is violated."""


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def _load_json(path: Path) -> dict[str, Any]:
    value = json.loads(path.read_text(encoding="utf-8"), parse_constant=_reject_constant)
    if not isinstance(value, dict):
        raise A74ContractError(f"expected JSON object: {path}")
    return value


def _load_jsonl(path: Path) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for line_number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        if not line.strip():
            continue
        value = json.loads(line, parse_constant=_reject_constant)
        if not isinstance(value, dict):
            raise A74ContractError(f"non-object JSONL row: {path}:{line_number}")
        rows.append(value)
    if not rows:
        raise A74ContractError(f"empty JSONL input: {path}")
    return rows


def _reject_constant(value: str) -> None:
    raise A74ContractError(f"non-finite JSON constant: {value}")


def _number(value: Any, *, name: str) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise A74ContractError(f"{name} must be numeric")
    result = float(value)
    if not math.isfinite(result):
        raise A74ContractError(f"{name} must be finite")
    return result


def _probability(value: Any, *, name: str) -> float:
    result = _number(value, name=name)
    if not 0.0 < result < 1.0:
        raise A74ContractError(f"{name} must be inside (0,1)")
    return result


def _label(value: Any) -> int:
    if isinstance(value, bool) or not isinstance(value, int) or value not in (0, 1):
        raise A74ContractError("truth label must be integer 0 or 1")
    return value


def _auc(labels: list[int], probabilities: list[float]) -> float | None:
    positives = sum(labels)
    negatives = len(labels) - positives
    if positives == 0 or negatives == 0:
        return None
    order = sorted(range(len(probabilities)), key=probabilities.__getitem__)
    rank_sum = 0.0
    index = 0
    while index < len(order):
        end = index + 1
        while end < len(order) and probabilities[order[end]] == probabilities[order[index]]:
            end += 1
        average_rank = (index + 1 + end) / 2.0
        rank_sum += average_rank * sum(labels[order[position]] for position in range(index, end))
        index = end
    return (rank_sum - positives * (positives + 1) / 2.0) / (positives * negatives)


def _metrics(rows: list[dict[str, Any]], field: str) -> dict[str, Any]:
    if not rows:
        return {
            "status": "no_pairs",
            "pair_count": 0,
            "positive_label_count": 0,
            "accuracy": None,
            "auc": None,
            "auc_reason": "no_pairs",
            "log_loss": None,
            "brier_score": None,
        }
    labels = [_label(row["label_first_later"]) for row in rows]
    probabilities = [_probability(row[field], name=field) for row in rows]
    predicted = [int(probability >= 0.5) for probability in probabilities]
    accuracy = sum(left == right for left, right in zip(predicted, labels)) / len(rows)
    clipped = [min(max(probability, 1e-15), 1.0 - 1e-15) for probability in probabilities]
    log_loss = -sum(
        label * math.log(probability) + (1 - label) * math.log(1.0 - probability)
        for label, probability in zip(labels, clipped)
    ) / len(rows)
    brier = sum((probability - label) ** 2 for probability, label in zip(probabilities, labels))
    brier /= len(rows)
    auc = _auc(labels, probabilities)
    return {
        "status": "scored",
        "pair_count": len(rows),
        "positive_label_count": sum(labels),
        "accuracy": accuracy,
        "auc": auc,
        "auc_reason": None if auc is not None else "one_class_stratum",
        "log_loss": log_loss,
        "brier_score": brier,
    }


def _paired(rows: list[dict[str, Any]], comparator: str) -> dict[str, Any]:
    primary = _metrics(rows, MODEL_FIELDS["primary"])
    other = _metrics(rows, MODEL_FIELDS[comparator])
    if not rows:
        return {
            "comparator": comparator,
            "same_pair_count": 0,
            "primary_minus_comparator_accuracy": None,
            "primary_minus_comparator_auc": None,
            "comparator_minus_primary_log_loss": None,
            "comparator_minus_primary_brier": None,
            "primary_only_correct_count": 0,
            "comparator_only_correct_count": 0,
            "both_correct_count": 0,
            "both_wrong_count": 0,
        }
    primary_correct: list[bool] = []
    comparator_correct: list[bool] = []
    for row in rows:
        label = _label(row["label_first_later"])
        primary_correct.append((row[MODEL_FIELDS["primary"]] >= 0.5) == bool(label))
        comparator_correct.append((row[MODEL_FIELDS[comparator]] >= 0.5) == bool(label))
    return {
        "comparator": comparator,
        "same_pair_count": len(rows),
        "primary_minus_comparator_accuracy": primary["accuracy"] - other["accuracy"],
        "primary_minus_comparator_auc": (
            primary["auc"] - other["auc"]
            if primary["auc"] is not None and other["auc"] is not None
            else None
        ),
        "comparator_minus_primary_log_loss": other["log_loss"] - primary["log_loss"],
        "comparator_minus_primary_brier": other["brier_score"] - primary["brier_score"],
        "primary_only_correct_count": sum(
            first and not second for first, second in zip(primary_correct, comparator_correct)
        ),
        "comparator_only_correct_count": sum(
            second and not first for first, second in zip(primary_correct, comparator_correct)
        ),
        "both_correct_count": sum(
            first and second for first, second in zip(primary_correct, comparator_correct)
        ),
        "both_wrong_count": sum(
            not first and not second for first, second in zip(primary_correct, comparator_correct)
        ),
    }


def _metric_bundle(rows: list[dict[str, Any]]) -> dict[str, Any]:
    identities = {(row["source_family_id"], row["first_cell"], row["second_cell"]) for row in rows}
    if len(identities) != len(rows):
        raise A74ContractError("duplicate pair identity in metric bundle")
    metrics = {model: _metrics(rows, field) for model, field in MODEL_FIELDS.items()}
    comparisons = {
        comparator: _paired(rows, comparator)
        for comparator in ("pooled_logistic", "direct_pos5", "random_forest")
    }
    return {
        "same_pair_identity_count": len(identities),
        "models": metrics,
        "primary_paired_comparisons": comparisons,
    }


def _load_development_rows(path: Path) -> list[dict[str, Any]]:
    result: list[dict[str, Any]] = []
    identities: set[tuple[str, str, str]] = set()
    for record in _load_jsonl(path):
        source = record.get("held_out_source")
        first = record.get("first_cell")
        second = record.get("second_cell")
        if not all(isinstance(value, str) and value for value in (source, first, second)):
            raise A74ContractError("invalid development pair identity")
        identity = (source, first, second)
        if identity in identities:
            raise A74ContractError("duplicate development pair")
        identities.add(identity)
        pooled = _probability(record.get("pooled_logistic_probability"), name="pooled")
        absolute_margin = _number(record.get("absolute_pooled_margin"), name="margin")
        if not math.isclose(absolute_margin, abs(pooled - 0.5), abs_tol=1e-15):
            raise A74ContractError("development margin does not match pooled probability")
        result.append(
            {
                "dataset_role": "development_OOF",
                "source_family_id": source,
                "first_cell": first,
                "second_cell": second,
                "label_first_later": _label(record.get("label_first_later")),
                "relation": record.get("relation"),
                "primary_probability": pooled,
                "pooled_logistic_probability": pooled,
                "direct_pos5_probability": _probability(
                    record.get("direct_pos5_probability"), name="direct_pos5"
                ),
                "random_forest_probability": _probability(
                    record.get("random_forest_probability"), name="random_forest"
                ),
                "primary_margin": absolute_margin,
                "truth_ordinal_separation": None,
                "pair_max_interval_width": None,
            }
        )
    return result


def _pair_label(first: dict[str, Any], second: dict[str, Any]) -> tuple[int | None, int | None]:
    if first["status"] == "interval_event" and second["status"] == "interval_event":
        if first["R"] <= second["L"]:
            return 0, int(second["L"] - first["R"])
        if second["R"] <= first["L"]:
            return 1, int(first["L"] - second["R"])
    if first["status"] == "interval_event" and second["status"] == "right_censored":
        if first["R"] <= second["C"]:
            return 0, int(second["C"] - first["R"])
    if first["status"] == "right_censored" and second["status"] == "interval_event":
        if second["R"] <= first["C"]:
            return 1, int(first["C"] - second["R"])
    return None, None


def _interval_width(row: dict[str, Any]) -> int:
    if row["status"] == "interval_event":
        return int(row["R"] - row["L"])
    return 0


def _load_rwth_rows(pair_path: Path, endpoint_path: Path) -> tuple[list[dict[str, Any]], dict[str, int]]:
    endpoint_rows = _load_jsonl(endpoint_path)
    endpoint_by_key: dict[str, dict[str, Any]] = {}
    for row in endpoint_rows:
        key = row.get("anonymous_cell_key")
        if not isinstance(key, str) or not key or key in endpoint_by_key:
            raise A74ContractError("invalid or duplicate RWTH endpoint identity")
        if row.get("source_family_id") != "RWTH_NMC":
            raise A74ContractError("RWTH endpoint source mismatch")
        endpoint_by_key[key] = row
    result: list[dict[str, Any]] = []
    unidentifiable = 0
    total_pairs = 0
    accepted_pairs = 0
    accepted_identifiable_pairs = 0
    accepted_unidentifiable_pairs = 0
    pair_identities: set[tuple[str, str]] = set()
    for record in _load_jsonl(pair_path):
        if record.get("source_family_id") != "RWTH_NMC":
            raise A74ContractError("RWTH pair source mismatch")
        first_key = record.get("first_cell")
        second_key = record.get("second_cell")
        identity = (first_key, second_key)
        if identity in pair_identities:
            raise A74ContractError("duplicate RWTH pair identity")
        pair_identities.add(identity)
        total_pairs += 1
        if first_key not in endpoint_by_key or second_key not in endpoint_by_key:
            raise A74ContractError("RWTH pair has orphan endpoint")
        first = endpoint_by_key[first_key]
        second = endpoint_by_key[second_key]
        label, separation = _pair_label(first, second)
        primary = _probability(
            record.get("primary_logistic_probability_first_later"), name="RWTH primary"
        )
        frozen_acceptance = record.get("accepted_primary_margin_0p10")
        if not isinstance(frozen_acceptance, bool):
            raise A74ContractError("RWTH acceptance flag must be boolean")
        if frozen_acceptance != (abs(primary - 0.5) >= 0.1):
            raise A74ContractError("RWTH frozen acceptance flag mismatch")
        accepted_pairs += int(frozen_acceptance)
        if frozen_acceptance:
            if label is None:
                accepted_unidentifiable_pairs += 1
            else:
                accepted_identifiable_pairs += 1
        if label is None:
            unidentifiable += 1
            continue
        result.append(
            {
                "dataset_role": "process_sealed_internal_holdout",
                "source_family_id": "RWTH_NMC",
                "first_cell": first_key,
                "second_cell": second_key,
                "label_first_later": label,
                "relation": f"{first['status']}_vs_{second['status']}",
                "primary_probability": primary,
                "pooled_logistic_probability": primary,
                "direct_pos5_probability": _probability(
                    record.get("direct_pos5_probability_first_later"), name="RWTH direct"
                ),
                "random_forest_probability": _probability(
                    record.get("random_forest_probability_first_later"), name="RWTH RF"
                ),
                "primary_margin": abs(primary - 0.5),
                "truth_ordinal_separation": separation,
                "pair_max_interval_width": max(_interval_width(first), _interval_width(second)),
            }
        )
    return result, {
        "endpoint_cell_count": len(endpoint_by_key),
        "committed_pair_count": total_pairs,
        "identifiable_pair_count": len(result),
        "unidentifiable_pair_count": unidentifiable,
        "fixed_margin_accepted_pair_count": accepted_pairs,
        "fixed_margin_accepted_identifiable_pair_count": accepted_identifiable_pairs,
        "fixed_margin_accepted_unidentifiable_pair_count": accepted_unidentifiable_pairs,
    }


def _validate_rwth_fixed_score(
    rwth_rows: list[dict[str, Any]], score_path: Path, aggregate_path: Path
) -> None:
    frozen_rows = _load_jsonl(score_path)
    if len(frozen_rows) != 818:
        raise A74ContractError("A72R2 fixed-margin row count changed")
    frozen_identifiable = {
        (row.get("first_cell"), row.get("second_cell")): row
        for row in frozen_rows
        if row.get("truth_identifiable") is True
    }
    derived = {
        (row["first_cell"], row["second_cell"]): row
        for row in rwth_rows
        if row["primary_margin"] >= 0.1
    }
    if len(frozen_identifiable) != 603 or set(frozen_identifiable) != set(derived):
        raise A74ContractError("A74 RWTH identifiable accepted pairs differ from A72R2")
    for identity, before in frozen_identifiable.items():
        after = derived[identity]
        expected = {
            "truth_label_first_cell_later": after["label_first_later"],
            "primary_probability": after["primary_probability"],
            "direct_pos5_probability": after["direct_pos5_probability"],
            "random_forest_probability": after["random_forest_probability"],
        }
        for key, value in expected.items():
            if before.get(key) != value:
                raise A74ContractError(f"A72R2 fixed-score mismatch at {key}")
    aggregate = _load_json(aggregate_path)
    if aggregate["score_summary"]["accepted_pair_count"] != 818:
        raise A74ContractError("A72R2 aggregate accepted count changed")
    bundle = _metric_bundle(list(derived.values()))["models"]
    for model in ("primary", "direct_pos5", "random_forest"):
        expected = aggregate["score_summary"]["metrics"][model]
        actual = bundle[model]
        if expected["n"] != actual["pair_count"]:
            raise A74ContractError("A72R2 metric pair count mismatch")
        for key in ("accuracy", "auc"):
            if not math.isclose(expected[key], actual[key], rel_tol=0.0, abs_tol=1e-15):
                raise A74ContractError(f"A72R2 {model} {key} mismatch")


def _confidence_bin(margin: float) -> str:
    if margin < 0.05:
        return "[0.00,0.05)"
    if margin < 0.10:
        return "[0.05,0.10)"
    if margin < 0.20:
        return "[0.10,0.20)"
    if margin < 0.30:
        return "[0.20,0.30)"
    return "[0.30,0.50]"


def _separation_bin(value: int) -> str:
    if value == 0:
        return "0"
    if value == 1:
        return "1"
    if value <= 3:
        return "2-3"
    return ">=4"


def _width_bin(value: int) -> str:
    if value <= 1:
        return "1"
    if value <= 3:
        return "2-3"
    return ">=4"


def _margin_rows(
    rows: list[dict[str, Any]], margins: list[float], *, dataset: str, source: str
) -> list[dict[str, Any]]:
    output = []
    for margin in margins:
        accepted = [row for row in rows if row["primary_margin"] >= margin]
        output.append(
            {
                "record_type": "margin_sensitivity",
                "dataset": dataset,
                "source_family_id": source,
                "margin": margin,
                "margin_0p10_is_post_result": margin == 0.1,
                "identifiable_pair_count": len(rows),
                "accepted_pair_count": len(accepted),
                "coverage_of_identifiable_pairs": len(accepted) / len(rows) if rows else 0.0,
                **_metric_bundle(accepted),
            }
        )
    return output


def _stratified_record(
    rows: list[dict[str, Any]], *, dataset: str, source: str, kind: str, value: str
) -> dict[str, Any]:
    return {
        "record_type": "pair_difficulty",
        "dataset": dataset,
        "source_family_id": source,
        "fixed_margin": 0.1,
        "stratum_kind": kind,
        "stratum_value": value,
        **_metric_bundle(rows),
    }


def _same_pair_source_records(
    development: list[dict[str, Any]], rwth: list[dict[str, Any]]
) -> list[dict[str, Any]]:
    output = []
    for dataset, rows in (("development_OOF", development), ("RWTH_holdout", rwth)):
        for source in sorted({row["source_family_id"] for row in rows}):
            source_rows = [row for row in rows if row["source_family_id"] == source]
            accepted = [row for row in source_rows if row["primary_margin"] >= 0.1]
            output.append(
                {
                    "record_type": "same_pair_source_fixed_margin",
                    "dataset": dataset,
                    "source_family_id": source,
                    "fixed_margin": 0.1,
                    "fixed_margin_is_post_result": True,
                    "identifiable_pair_count": len(source_rows),
                    "accepted_pair_count": len(accepted),
                    "coverage_of_identifiable_pairs": len(accepted) / len(source_rows),
                    **_metric_bundle(accepted),
                }
            )
    return output


def _difficulty_records(
    development: list[dict[str, Any]], rwth: list[dict[str, Any]]
) -> list[dict[str, Any]]:
    output: list[dict[str, Any]] = []
    confidence_bins = ["[0.00,0.05)", "[0.05,0.10)", "[0.10,0.20)", "[0.20,0.30)", "[0.30,0.50]"]
    for dataset, rows in (("development_OOF", development), ("RWTH_holdout", rwth)):
        for source in sorted({row["source_family_id"] for row in rows}):
            source_rows = [row for row in rows if row["source_family_id"] == source]
            for value in confidence_bins:
                selected = [row for row in source_rows if _confidence_bin(row["primary_margin"]) == value]
                output.append(
                    _stratified_record(
                        selected,
                        dataset=dataset,
                        source=source,
                        kind="primary_confidence_margin",
                        value=value,
                    )
                )
    for source in sorted({row["source_family_id"] for row in development}):
        source_rows = [
            row
            for row in development
            if row["source_family_id"] == source and row["primary_margin"] >= 0.1
        ]
        relations = sorted({str(row["relation"]) for row in source_rows})
        for relation in relations:
            selected = [row for row in source_rows if str(row["relation"]) == relation]
            output.append(
                _stratified_record(
                    selected,
                    dataset="development_OOF",
                    source=source,
                    kind="endpoint_relation_at_fixed_margin",
                    value=relation,
                )
            )
    accepted_rwth = [row for row in rwth if row["primary_margin"] >= 0.1]
    for value in ("0", "1", "2-3", ">=4"):
        selected = [
            row
            for row in accepted_rwth
            if _separation_bin(int(row["truth_ordinal_separation"])) == value
        ]
        output.append(
            _stratified_record(
                selected,
                dataset="RWTH_holdout",
                source="RWTH_NMC",
                kind="truth_ordinal_separation_at_fixed_margin",
                value=value,
            )
        )
    for value in ("1", "2-3", ">=4"):
        selected = [
            row
            for row in accepted_rwth
            if _width_bin(int(row["pair_max_interval_width"])) == value
        ]
        output.append(
            _stratified_record(
                selected,
                dataset="RWTH_holdout",
                source="RWTH_NMC",
                kind="pair_max_interval_width_at_fixed_margin",
                value=value,
            )
        )
    return output


def _tongji_attribution(
    tongji: dict[str, Any], a63_model: dict[str, Any], a62: dict[str, Any], a49: dict[str, Any]
) -> dict[str, Any]:
    score = tongji["score"]
    development_decisions = {
        fold["held_out_source"]: fold["source_family_decision"] for fold in a62["folds"]
    }
    observation_classes = {
        source: {
            "measurement_classes": sorted(row["measurement_class_counts"]),
            "coordinate_classes": sorted(row["coordinate_class_counts"]),
            "interval_width_median": row["interval_width"]["median"],
            "delayed_entry_count": row["entry_mode_counts"].get(
                "sparse_two_sided_delayed_entry", 0
            ),
        }
        for source, row in a49["sources"].items()
    }
    return {
        "analysis_role": "aggregate_only_post_failure_attribution_without_Tongji_reopening",
        "tongji_individual_truth_or_pair_payload_read": False,
        "A63_model_id": a63_model["model_id"],
        "A63_training_sources": sorted(
            expert["source_family_id"] for expert in a63_model["experts"]
        ),
        "A64_observed_failure": {
            "committed_pair_count": score["committed_pair_count"],
            "truth_identifiable_pair_count": score["truth_identifiable_pair_count"],
            "accepted_truth_identifiable_pair_count": score[
                "accepted_truth_identifiable_pair_count"
            ],
            "selective_accuracy": score["selective_metrics"]["accuracy"],
            "selective_auc": score["selective_metrics"]["auc"],
            "unselective_accuracy": score["unselective_metrics"]["accuracy"],
            "unselective_auc": score["unselective_metrics"]["auc"],
            "risk_improvement": score["selective_risk_improvement_vs_unselective"],
        },
        "hypotheses": [
            {
                "hypothesis": "chemistry_mixture",
                "available_evidence": {
                    "Tongji_aggregate_chemistry_counts": tongji["truth_qc"][
                        "chemistry_cell_counts"
                    ],
                    "A63_training_sources": sorted(
                        expert["source_family_id"] for expert in a63_model["experts"]
                    ),
                    "chemistry_stratified_Tongji_score_available": False,
                },
                "assessment": "unresolved",
                "reason": "The target mixed NCA, NCM and blend cells, but the sealed aggregate has no chemistry-stratified pair score. Aggregate composition cannot identify chemistry as the cause.",
            },
            {
                "hypothesis": "endpoint_and_observation_coordinate_mismatch",
                "available_evidence": {
                    "development_observation_classes": observation_classes,
                    "planned_schedule_provenance_established": False,
                    "CAR_supported": False,
                    "common_schedule_sensitivity_executed": False,
                    "Tongji_observed_positive_cycle_gap_count": tongji["truth_qc"][
                        "observed_positive_cycle_gap_count"
                    ],
                },
                "assessment": "supported_as_plausible_mechanism_not_causally_identified",
                "reason": "A49 documents incompatible measurement classes, coordinate systems and inspection widths across development sources. A64 used a different dense cycle-based target process, so transport of the ranking score is not identified.",
            },
            {
                "hypothesis": "prefix_information_or_probability_extrapolation_failure",
                "available_evidence": {
                    "development_source_decisions_A62": development_decisions,
                    "Tongji_selective_accuracy": score["selective_metrics"]["accuracy"],
                    "Tongji_unselective_accuracy": score["unselective_metrics"]["accuracy"],
                    "Tongji_selective_log_loss": score["selective_metrics"]["log_loss"],
                    "Tongji_risk_improvement": score[
                        "selective_risk_improvement_vs_unselective"
                    ],
                },
                "assessment": "supported_as_plausible_mechanism_not_causally_identified",
                "reason": "A62 already rejected Michigan under the early-10 selector, while A64 was directionally worse than chance and selection increased risk. This supports an unsupported-transfer or extrapolation mechanism, but aggregate-only evidence cannot separate weak prefix information from scale or sign transport failure.",
            },
        ],
        "ruled_out_or_forbidden_interpretations": [
            "No prediction sign was reversed after truth.",
            "A67 and A72R2 cannot retroactively rehabilitate the different A63 model.",
            "No chemistry-specific causal claim is made.",
            "Tongji remains a consumed failed process-sealed internal holdout.",
        ],
    }


def _holdout_conclusion(
    same_pair_records: list[dict[str, Any]], difficulty: list[dict[str, Any]]
) -> dict[str, Any]:
    rwth = next(
        row
        for row in same_pair_records
        if row["dataset"] == "RWTH_holdout" and row["source_family_id"] == "RWTH_NMC"
    )
    primary = rwth["models"]["primary"]
    direct = rwth["models"]["direct_pos5"]
    rf = rwth["models"]["random_forest"]
    pooled = rwth["models"]["pooled_logistic"]
    if primary != pooled:
        raise A74ContractError("primary and pooled logistic metrics must be identical")
    general = primary["accuracy"] > direct["accuracy"] and primary["auc"] > direct["auc"]
    conditional = []
    for row in difficulty:
        if row["dataset"] != "RWTH_holdout" or row["same_pair_identity_count"] < 25:
            continue
        candidate_primary = row["models"]["primary"]
        candidate_direct = row["models"]["direct_pos5"]
        if (
            candidate_primary["auc"] is not None
            and candidate_direct["auc"] is not None
            and candidate_primary["accuracy"] > candidate_direct["accuracy"]
            and candidate_primary["auc"] > candidate_direct["auc"]
        ):
            conditional.append(
                {
                    "stratum_kind": row["stratum_kind"],
                    "stratum_value": row["stratum_value"],
                    "pair_count": row["same_pair_identity_count"],
                    "accuracy_delta": candidate_primary["accuracy"]
                    - candidate_direct["accuracy"],
                    "auc_delta": candidate_primary["auc"] - candidate_direct["auc"],
                }
            )
    return {
        "machine_readable_conclusion": (
            "general_holdout_value_add_over_direct_pos5"
            if general
            else "no_clear_general_holdout_value_add_over_direct_pos5"
        ),
        "fixed_margin": 0.1,
        "fixed_margin_is_post_result": True,
        "same_accepted_pair_count": rwth["accepted_pair_count"],
        "primary_vs_pooled_logistic": "no_scoring_value_add_by_construction",
        "primary_vs_direct_pos5": {
            "accuracy_delta": primary["accuracy"] - direct["accuracy"],
            "auc_delta": primary["auc"] - direct["auc"],
            "direct_minus_primary_log_loss": direct["log_loss"] - primary["log_loss"],
            "direct_minus_primary_brier": direct["brier_score"] - primary["brier_score"],
        },
        "primary_vs_random_forest": {
            "accuracy_delta": primary["accuracy"] - rf["accuracy"],
            "auc_delta": primary["auc"] - rf["auc"],
            "rf_minus_primary_log_loss": rf["log_loss"] - primary["log_loss"],
            "rf_minus_primary_brier": rf["brier_score"] - primary["brier_score"],
        },
        "predeclared_conditional_strata_meeting_both_accuracy_and_auc_rule": conditional,
        "interpretation": "The fixed-margin holdout does not show a general accuracy-and-AUC gain over direct_pos5 unless machine_readable_conclusion says otherwise. Small component or subgroup differences are reported without upgrading the claim.",
    }


def validate_protocol_and_inputs(protocol_path: Path, root: Path) -> dict[str, Any]:
    protocol = _load_json(protocol_path)
    if protocol.get("protocol_id") != EXPECTED_PROTOCOL_ID:
        raise A74ContractError("unexpected protocol id")
    for item in protocol.get("frozen_inputs", []):
        path = root / item["path"]
        if not path.is_file():
            raise A74ContractError(f"missing frozen input: {path}")
        actual = sha256_file(path)
        if actual != item["sha256"]:
            raise A74ContractError(f"frozen input hash mismatch: {path}")
    return protocol


def run_analysis(protocol_path: Path, root: Path) -> dict[str, Any]:
    protocol = validate_protocol_and_inputs(protocol_path, root)
    by_role = {item["role"]: root / item["path"] for item in protocol["frozen_inputs"]}
    development = _load_development_rows(by_role["four_source_development_same_pair_rows"])
    rwth, rwth_flow = _load_rwth_rows(
        by_role["RWTH_all_pair_pretruth_scores"], by_role["RWTH_frozen_endpoint_ledger"]
    )
    if (
        rwth_flow["endpoint_cell_count"] != 48
        or rwth_flow["committed_pair_count"] != 1128
        or rwth_flow["identifiable_pair_count"] + rwth_flow["unidentifiable_pair_count"]
        != 1128
        or rwth_flow["fixed_margin_accepted_pair_count"] != 818
        or rwth_flow["fixed_margin_accepted_identifiable_pair_count"] != 603
        or rwth_flow["fixed_margin_accepted_unidentifiable_pair_count"] != 215
    ):
        raise A74ContractError(f"unexpected all-pair RWTH flow: {rwth_flow}")
    _validate_rwth_fixed_score(
        rwth,
        by_role["RWTH_A72R2_fixed_margin_same_pair_score"],
        by_role["RWTH_A72R2_aggregate"],
    )
    margins = [float(value) for value in protocol["margin_sensitivity"]["margins"]]
    same_pair = _same_pair_source_records(development, rwth)
    margin_rows = []
    for dataset, rows in (("development_OOF", development), ("RWTH_holdout", rwth)):
        for source in sorted({row["source_family_id"] for row in rows}):
            source_rows = [row for row in rows if row["source_family_id"] == source]
            margin_rows.extend(_margin_rows(source_rows, margins, dataset=dataset, source=source))
    difficulty = _difficulty_records(development, rwth)
    tongji = _tongji_attribution(
        _load_json(by_role["Tongji_consumed_holdout_aggregate_only"]),
        _load_json(by_role["Tongji_pretruth_model_definition"]),
        _load_json(by_role["three_source_development_selector_context"]),
        _load_json(by_role["development_observation_process_context"]),
    )
    conclusion = _holdout_conclusion(same_pair, difficulty)
    source_counts = Counter(row["source_family_id"] for row in development)
    return {
        "schema_version": "lifetwin.a74.attribution_ablation.result.v1",
        "protocol_id": protocol["protocol_id"],
        "run_id": protocol["run_id"],
        "analysis_status": "completed_post_result_attribution",
        "analysis_role": "post_A72R2_same_pair_attribution_not_new_validation",
        "development_pair_counts": dict(sorted(source_counts.items())),
        "RWTH_all_pair_flow": rwth_flow,
        "same_pair_source_records": same_pair,
        "margin_sensitivity_records": margin_rows,
        "pair_difficulty_records": difficulty,
        "tongji_failure_attribution": tongji,
        "holdout_value_add": conclusion,
        "scientific_evidence_increment": 0,
        "new_training_performed": False,
        "new_holdout_or_truth_access": False,
        "Tongji_reopened": False,
    }


def jsonl_text(rows: Iterable[dict[str, Any]]) -> str:
    return "".join(
        json.dumps(row, ensure_ascii=False, sort_keys=True, allow_nan=False) + "\n" for row in rows
    )
