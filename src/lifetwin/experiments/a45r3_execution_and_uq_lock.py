from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from lifetwin.experiments.a45r3_grid_and_inference import FIXED_GRIDS, GRID_VERSION, fixed_grid_digest
from lifetwin.experiments.a45r3_model_lock import FALLBACK_FEATURE_COLUMNS, PREFIX_FEATURE_COLUMNS


class A45R3ProtocolError(ValueError):
    pass


PROTOCOL_ID = "LIFETWIN_Q1_V2_1_A45R3_20260826"
REQUIRED_TESTS = {
    "hash_sort_round_robin_golden_assignment",
    "penalty_selection_uses_nll_before_tie_break",
    "missing_pos1_pos10_and_low_valid_count_branches",
    "identity_swap_changes_bound_digest",
    "outer_test_never_enters_imputation_or_tuning",
    "unbounded_last_grid_bin_is_unique",
    "uncertainty_tie_and_acceptance_set_are_reproducible",
    "ipcw_positivity_and_weight_cap_fail_closed",
    "cluster_precedence_and_epv_fallback_are_fixed",
    "cost_categories_are_mutually_exhaustive_for_identifiable_horizons",
}


def _require(condition: bool, message: str) -> None:
    if not condition:
        raise A45R3ProtocolError(message)


def validate_protocol(protocol: dict[str, Any]) -> dict[str, Any]:
    _require(protocol.get("protocol_id") == PROTOCOL_ID, "unexpected A45R3 protocol id")
    _require(protocol.get("status") == "post_result_forward_execution_and_uq_lock_frozen_preexecution", "A45R3 must remain preexecution")
    _require(protocol.get("supersedes_protocol_id") == "LIFETWIN_Q1_V2_1_A45R2_20260826", "A45R3 must supersede A45R2")
    _require(protocol.get("current_pointer_effect", "").startswith("A45R3 is non-current"), "A45R3 must not become current implicitly")
    status = protocol.get("scientific_status_at_freeze", {})
    for field in ("current_analysis_eligible_comparable_development_families", "corrected_model_ready_development_families", "interval_internal_holdout_families"):
        _require(status.get(field) == 0, f"scientific count drifted: {field}")
    _require(status.get("training_authorized") is False, "training gate is open")

    features = protocol.get("feature_matrix_lock", {})
    _require(tuple(features.get("columns_in_order", [])) == PREFIX_FEATURE_COLUMNS, "feature columns drifted")
    _require(features.get("maximum_dimension") == 30, "feature dimension drifted")
    _require("outer-training median" in json.dumps(features.get("missing_value_contract", {})), "outer-training missing rule is missing")
    _require("source_family_id" in features.get("row_binding", "") and "anonymous_cell_key" in features.get("row_binding", ""), "identity binding is missing")
    _require("duplicate" in features.get("digest", ""), "duplicate identity rule is missing")

    folds = protocol.get("fold_and_selection_lock", {})
    _require(folds.get("algorithm_name") == "hash_sort_round_robin_v1", "fold algorithm name drifted")
    _require("sort unique" in folds.get("algorithm", "") and "index modulo fold_count" in folds.get("algorithm", ""), "fold algorithm is not executable")
    _require(folds.get("outer_fold_count") == 5 and folds.get("inner_fold_count") == 5, "fold counts drifted")
    _require("minimum inner NLL" in folds.get("tie_break", "") and "<= 1e-12" in folds.get("tie_break", ""), "penalty tie-break order drifted")
    _require("score only" in folds.get("outer_role", "") and "tune only" in folds.get("inner_role", ""), "nested roles are not isolated")

    time_lock = protocol.get("time_and_grid_lock", {})
    _require(time_lock.get("grid_version") == GRID_VERSION, "grid version drifted")
    _require(time_lock.get("grid_sha256") == fixed_grid_digest(), "grid hash does not match implementation")
    _require(time_lock.get("overflow_rule", "").startswith("the last bin is unbounded"), "overflow is not fixed")
    _require(set(time_lock.get("grids", {})) == set(FIXED_GRIDS), "grid source set drifted")

    baseline = protocol.get("interval_censoring_baseline_lock", {})
    _require("S_i(L)-S_i(R)" in baseline.get("interval_ph", {}).get("formula", ""), "PH interval likelihood is missing")
    _require("forbidden" in baseline.get("interval_ph", {}).get("ordinary_cox_breslow", ""), "ordinary Cox approximation is not blocked")
    _require("sum of event masses" in baseline.get("piecewise_discrete", {}).get("event_probability", ""), "discrete event mass rule is missing")

    selective = protocol.get("uncertainty_and_selective_prediction_lock", {})
    _require(selective.get("uncertainty_score_id") == "five_seed_max_horizon_event_probability_sd_v1", "uncertainty score id drifted")
    _require(selective.get("seed_count") == 5, "uncertainty seed count drifted")
    _require(selective.get("coverage_grid") == [0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 1.0], "coverage grid drifted")
    costs = selective.get("cost_matrix", {})
    _require(set(costs) == {"correct_accept", "false_accept", "false_reject", "abstain"}, "cost categories are incomplete")
    _require("horizon-identifiable" in json.dumps(selective.get("cost_categories", {})), "cost outcome threshold is not fixed")

    ipcw = protocol.get("ipcw_and_inference_lock", {})
    _require(ipcw.get("positivity_threshold") == 0.10 and ipcw.get("maximum_weight") == 10.0, "IPCW positivity/cap drifted")
    _require(ipcw.get("bootstrap_replicates") == 2000 and ipcw.get("bootstrap_seed") == 20260826, "bootstrap contract drifted")
    _require(ipcw.get("primary_cluster_precedence") == ["campaign_id", "protocol_id", "batch_id", "anonymous_cell_key"], "cluster precedence drifted")
    _require("schedule-specific" in ipcw.get("car_boundary", ""), "CAR boundary is missing")

    dimension = protocol.get("dimension_and_power_lock", {})
    _require(dimension.get("full_feature_dimension") == 30, "full dimension drifted")
    _require(dimension.get("fixed_fallback_features") == list(FALLBACK_FEATURE_COLUMNS), "fallback features drifted")
    _require(dimension.get("minimum_events_per_effective_parameter") == 5.0, "EPV gate drifted")
    _require("fallback" in dimension.get("fallback_rule", "") and "NA" in dimension.get("fallback_rule", ""), "fallback rule is incomplete")
    _require(set(protocol.get("required_synthetic_tests", [])) == REQUIRED_TESTS, "A45R3 test contract drifted")
    return {
        "protocol_id": PROTOCOL_ID,
        "validation_status": "passed_engineering_contract_only",
        "current_pointer_effect": "non_current_preexecution",
        "feature_dimension": 30,
        "grid_sha256": fixed_grid_digest(),
        "fold_algorithm": folds["algorithm_name"],
        "primary_bootstrap_cluster_precedence": ipcw["primary_cluster_precedence"],
        "scientific_evidence_increment": 0,
        "required_synthetic_test_count": len(REQUIRED_TESTS),
    }


def validate_file(path: Path) -> dict[str, Any]:
    return validate_protocol(json.loads(path.read_text(encoding="utf-8")))
