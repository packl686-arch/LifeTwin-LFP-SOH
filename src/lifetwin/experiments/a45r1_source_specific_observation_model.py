from __future__ import annotations

import json
from pathlib import Path
from typing import Any


class A45R1ProtocolError(ValueError):
    pass


PROTOCOL_ID = "LIFETWIN_Q1_V2_1_A45R1_20260826"
REQUIRED_SOURCES = {
    "MATR_A123_FASTCHARGE",
    "UCONN_ISU_ILCC_AGING",
    "MICHIGAN_BATTERY_LAB_NMC",
}
REQUIRED_TESTS = {
    "entry_before_left_scores_interval_probability",
    "entry_equal_left_scores_interval_probability",
    "entry_inside_interval_rejects_without_max_substitution",
    "entry_at_or_after_right_rejects",
    "right_censor_before_entry_rejects",
    "exact_origin_E_zero_degenerates_to_unconditioned_term",
    "probability_nonnegative_and_at_most_one",
    "fixed_grid_is_unchanged_by_outer_endpoint_values",
    "source_first_aggregation_never_averages_heterogeneous_time_units",
    "chemistry_scope_blocks_multi_lfp_claim",
}


def _require(condition: bool, message: str) -> None:
    if not condition:
        raise A45R1ProtocolError(message)


def validate_protocol(protocol: dict[str, Any]) -> dict[str, Any]:
    _require(protocol.get("protocol_id") == PROTOCOL_ID, "unexpected A45R1 protocol id")
    _require(
        protocol.get("status") == "post_result_forward_statistical_lock_frozen_preexecution",
        "A45R1 must remain preexecution",
    )
    _require(
        protocol.get("supersedes_protocol_id") == "LIFETWIN_Q1_V2_1_A45_20260826",
        "A45R1 must supersede the original A45 candidate",
    )
    _require(protocol.get("training_authorized") is False, "training gate is open")
    counts = protocol.get("current_counts_at_freeze")
    _require(isinstance(counts, dict), "current counts are required")
    _require(counts.get("current_analysis_eligible_comparable_development_families") == 0, "current comparable count drifted")
    _require(counts.get("corrected_endpoint_model_ready_development_families") == 0, "model-ready count drifted")
    _require(counts.get("interval_internal_holdout_families") == 0, "holdout count drifted")
    source_estimands = protocol.get("source_specific_estimands")
    _require(isinstance(source_estimands, dict), "source-specific estimands are required")
    _require(set(source_estimands) == REQUIRED_SOURCES, "source-specific estimand set is not exact")
    for source_id, estimand in source_estimands.items():
        _require(isinstance(estimand, dict), f"estimand must be an object: {source_id}")
        for field in ("measurement_construct", "coordinate_class", "reference_rule", "entry_mode", "chemistry_claim"):
            _require(isinstance(estimand.get(field), str), f"missing {field}: {source_id}")

    models = protocol.get("source_specific_models")
    _require(isinstance(models, dict), "source-specific model menu is required")
    for model_id in ("primary", "secondary", "cox_ph", "discrete_time", "naive_source_median"):
        _require(model_id in models, f"missing deterministic model rule: {model_id}")
        _require(isinstance(models[model_id].get("formula"), str), f"missing formula: {model_id}")
        _require(isinstance(models[model_id].get("run_rule"), str), f"missing run rule: {model_id}")

    _require(set(protocol.get("feature_and_split_contract", {}).get("random_seeds", [])) == {0, 1, 2, 3, 4}, "seed contract drifted")
    _require(isinstance(protocol.get("fixed_time_and_evaluation_contract", {}).get("evaluation_times"), dict), "evaluation times are required")
    _require(set(protocol["fixed_time_and_evaluation_contract"]["evaluation_times"]) == REQUIRED_SOURCES, "evaluation time source set is not exact")

    delayed = protocol.get("delayed_entry_contract", {})
    for key in ("admissible_interval_branch", "entry_inside_interval_branch", "entry_at_or_after_right_branch", "right_censor_branch", "censor_before_entry_branch"):
        _require(isinstance(delayed.get(key), dict), f"missing delayed-entry branch: {key}")
        _require(isinstance(delayed[key].get("condition"), str), f"missing branch condition: {key}")
        _require(isinstance(delayed[key].get("action"), str), f"missing branch action: {key}")
    _require("S(E)" in json.dumps(delayed, ensure_ascii=False), "delayed-entry denominator is not frozen")
    _require("do not replace L by max(E,L)" in json.dumps(delayed, ensure_ascii=False), "unsafe overlap substitution is not blocked")

    aggregation = protocol.get("aggregation_contract", {})
    _require(aggregation.get("source_family_equal_aggregation") is False, "heterogeneous source scores may not be directly averaged")
    _require(aggregation.get("source_family_equal_reporting") is True, "source-first reporting is required")
    _require(aggregation.get("no_multi_lfp_claim") is True, "chemistry scope is not locked")
    _require(protocol.get("comparison_and_multiplicity", {}).get("alpha") == 0.05, "alpha is not frozen")
    _require(protocol.get("comparison_and_multiplicity", {}).get("familywise_correction") == "Holm across the three predeclared source-level primary comparisons; no correction after seeing which source is favorable", "multiplicity rule drifted")
    _require(set(protocol.get("required_synthetic_tests", [])) == REQUIRED_TESTS, "A45R1 synthetic-test contract is not exact")
    return {
        "protocol_id": PROTOCOL_ID,
        "validation_status": "passed_engineering_contract_only",
        "original_a45_superseded": True,
        "current_analysis_eligible_comparable_development_families": 0,
        "model_ready_development_families": 0,
        "interval_internal_holdout_families": 0,
        "training_authorized": False,
        "source_first_reporting": True,
        "required_synthetic_test_count": len(REQUIRED_TESTS),
    }


def validate_file(path: Path) -> dict[str, Any]:
    return validate_protocol(json.loads(path.read_text(encoding="utf-8")))
