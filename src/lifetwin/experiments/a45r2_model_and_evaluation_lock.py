from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from lifetwin.experiments.a45r2_model_lock import PREFIX_FEATURE_COLUMNS


class A45R2ProtocolError(ValueError):
    pass


PROTOCOL_ID = "LIFETWIN_Q1_V2_1_A45R2_20260826"
REQUIRED_TESTS = {
    "suffix_or_label_feature_injection_fails_closed",
    "outer_test_cell_never_enters_inner_selection",
    "prefix_matrix_digest_uses_fixed_columns_only",
    "interval_ph_full_likelihood_matches_analytic_weibull_shape_one",
    "discrete_interval_probability_sums_event_mass_not_survival_product",
    "partial_bin_interval_boundary_is_integrated",
    "entry_overlap_and_censor_before_entry_fail_closed",
    "remaining_coordinate_is_translation_invariant",
    "bootstrap_unit_is_cell_and_seed_is_not_domain",
    "risk_coverage_grid_and_cost_matrix_are_fixed",
}
REQUIRED_SOURCES = {
    "MATR_A123_FASTCHARGE",
    "MICHIGAN_BATTERY_LAB_NMC",
    "UCONN_ISU_ILCC_AGING",
}


def _require(condition: bool, message: str) -> None:
    if not condition:
        raise A45R2ProtocolError(message)


def validate_protocol(protocol: dict[str, Any]) -> dict[str, Any]:
    _require(protocol.get("protocol_id") == PROTOCOL_ID, "unexpected A45R2 protocol id")
    _require(
        protocol.get("status") == "post_result_forward_model_and_evaluation_lock_frozen_preexecution",
        "A45R2 must remain preexecution",
    )
    _require(
        protocol.get("supersedes_protocol_id") == "LIFETWIN_Q1_V2_1_A45R1_20260826",
        "A45R2 must supersede A45R1",
    )
    _require(protocol.get("current_pointer_effect", "").startswith("A45R2 is a non-current"), "A45R2 must not silently become current")
    status = protocol.get("scientific_status_at_freeze", {})
    for field in (
        "current_analysis_eligible_comparable_development_families",
        "corrected_model_ready_development_families",
        "interval_internal_holdout_families",
    ):
        _require(status.get(field) == 0, f"scientific count drifted: {field}")
    _require(status.get("training_authorized") is False, "training gate is open")

    coordinates = protocol.get("time_origin_contract", {})
    _require(coordinates.get("internal_coordinate_basis") == "remaining_after_frozen_landmark", "remaining coordinate is not fixed")
    _require(coordinates.get("transform") == "t = absolute_endpoint_coordinate - frozen_landmark_coordinate", "time transform drifted")
    _require(coordinates.get("translation_invariance_test"), "translation invariance test is missing")

    features = protocol.get("prefix_feature_contract", {})
    _require(tuple(features.get("columns_in_order", [])) == PREFIX_FEATURE_COLUMNS, "prefix feature schema drifted")
    _require(features.get("maximum_dimension") == 26, "prefix dimension drifted")
    _require(features.get("interaction_terms") == "none", "feature interactions must be fixed")
    _require(features.get("unknown_or_forbidden_column_action") == "fail closed", "unknown feature action is open")
    _require(len(features.get("column_definitions", {})) == 8, "feature definitions are incomplete")

    nested = protocol.get("nested_scoring_contract", {})
    _require(nested.get("outer_folds") == 5 and nested.get("inner_folds") == 5, "nested fold counts drifted")
    _require(nested.get("grouping_unit") == "anonymous physical-cell key", "fold grouping is not cell-level")
    _require("outer-test outcomes" in nested.get("outer_role", ""), "outer test role is not scoring-only")
    _require("hyperparameter selection" in nested.get("inner_role", ""), "inner tuning role is not fixed")
    _require(nested.get("source_family_lodo", "").startswith("disabled until"), "LODO gate is not closed")

    menu = protocol.get("model_menu", {})
    _require("interval_ph_full_likelihood" in menu, "interval PH baseline is missing")
    _require("ordinary Cox partial likelihood" in menu["interval_ph_full_likelihood"].get("legacy_name_blocked", ""), "ordinary Cox approximation was not blocked")
    discrete_formula = menu.get("piecewise_discrete_time", {}).get("formula", "")
    _require("S(L)-S(R)" in discrete_formula, "discrete interval event mass is not explicit")
    partial_rule = menu.get("piecewise_discrete_time", {}).get("partial_bin_rule", "").lower()
    _require("fractional" in partial_rule or "partial" in partial_rule, "partial-bin rule is missing")

    evaluation = protocol.get("evaluation_contract", {})
    _require("source_level_delayed_entry_interval_nll" == evaluation.get("primary_metric", {}).get("id"), "primary metric drifted")
    _require(set(evaluation.get("evaluation_horizons", {})) == REQUIRED_SOURCES, "evaluation horizon source set drifted")
    _require("IPCW" in evaluation.get("secondary_metrics", {}).get("horizon_brier", {}).get("formula", ""), "Brier estimator is not fixed")
    risk = evaluation.get("secondary_metrics", {}).get("risk_coverage", {})
    _require(risk.get("coverage_grid") == [0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 1.0], "coverage grid drifted")
    _require(set(risk.get("rejection_cost_matrix", {})) == {"correct_accept", "false_accept", "false_reject", "abstain"}, "rejection costs are incomplete")

    inference = protocol.get("inference_contract", {})
    _require(inference.get("sampling_unit") == "anonymous physical cell within each source family", "bootstrap unit drifted")
    _require(inference.get("bootstrap_replicates") == 2000, "bootstrap count drifted")
    _require(inference.get("bootstrap_seed") == 20260826, "bootstrap seed drifted")
    _require(inference.get("multiple_comparison", "").startswith("Holm step-down"), "Holm entry is missing")
    aggregation = protocol.get("chemistry_and_aggregation_boundary", {})
    _require(aggregation.get("source_first_reporting") is True, "source-first reporting is required")
    _require(aggregation.get("direct_cross_source_average") is False, "heterogeneous scores cannot be directly averaged")
    _require(aggregation.get("multi_lfp_generalization") is False, "multi-LFP claim is not blocked")
    _require(set(protocol.get("required_synthetic_tests", [])) == REQUIRED_TESTS, "A45R2 test contract drifted")
    return {
        "protocol_id": PROTOCOL_ID,
        "validation_status": "passed_engineering_contract_only",
        "current_pointer_effect": "non_current_preexecution",
        "prefix_feature_count": len(PREFIX_FEATURE_COLUMNS),
        "outer_fold_count": nested["outer_folds"],
        "inner_fold_count": nested["inner_folds"],
        "interval_censoring_aware_ph": True,
        "direct_cross_source_average": False,
        "scientific_evidence_increment": 0,
        "required_synthetic_test_count": len(REQUIRED_TESTS),
    }


def validate_file(path: Path) -> dict[str, Any]:
    return validate_protocol(json.loads(path.read_text(encoding="utf-8")))
