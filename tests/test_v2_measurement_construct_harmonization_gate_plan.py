from __future__ import annotations

import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
PLAN_JSON = (
    ROOT
    / "research"
    / "early_cycle_shift"
    / "V2_MEASUREMENT_CONSTRUCT_HARMONIZATION_GATE_PLAN_20260824.json"
)
PLAN_MD = PLAN_JSON.with_suffix(".md")


def _plan() -> dict[str, object]:
    return json.loads(PLAN_JSON.read_text(encoding="utf-8"))


def test_plan_is_non_effective_and_does_not_change_scientific_counts() -> None:
    plan = _plan()
    assert plan["classification"] == (
        "planning_only_not_effective_not_training_authorization"
    )
    assert plan["current_counts"] == {
        "corrected_model_ready_development_families": 0,
        "interval_holdout_families": 0,
    }
    assert plan["training_authorized"] is False
    assert plan["holdout_access_or_scoring_authorized"] is False
    assert plan["source_count_increment"] == 0


def test_support_comparability_and_performance_are_separate_gates() -> None:
    plan = _plan()
    assert plan["gate_layers"] == [
        "support_qualified",
        "measurement_construct_documented_or_observation_modelled",
        "model_ready",
    ]
    assert plan["support_pass_equals_comparability"] is False
    assert plan["comparability_equals_model_performance"] is False


def test_delayed_entry_contract_is_end_to_end_and_conditioned() -> None:
    entry = _plan()["delayed_entry_contract"]
    assert set(entry["required_fields"]) == {
        "entry_absolute",
        "entry_remaining",
        "landmark_left_anchor_absolute",
        "landmark_right_anchor_absolute",
        "entry_mode",
    }
    assert entry["interval_log_likelihood"] == "log(S(L)-S(R))-log(S(E))"
    assert entry["right_censor_log_likelihood"] == "log(S(C))-log(S(E))"
    assert entry["ordering"] == "0<=E<=L<R_or_0<=E<=C"
    assert entry[
        "risk_set_correction_and_delayed_entry_must_be_reported_separately"
    ] is True


def test_sparse_inspection_assumptions_and_sensitivities_are_explicit() -> None:
    inspection = _plan()["inspection_process_contract"]
    assert inspection[
        "coarsening_or_inspection_at_random_assumption_must_be_stated"
    ] is True
    assert set(inspection["frozen_sensitivities"]) == {
        "common_sparse_schedule",
        "synthetic_entry_and_schedule_shift",
        "leave_one_measurement_class",
    }


def test_source_roles_do_not_promote_stanford_sdu_or_isu() -> None:
    rows = {row["source_family_id"]: row for row in _plan()["source_roles_at_plan_creation"]}
    assert rows["UCONN_ISU_ILCC_AGING"]["status"] == (
        "pending_delayed_entry_and_inspection_schedule_audit"
    )
    assert "comparable_increment_zero" in rows[
        "STANFORD_PROCESSED_SELECTED_181"
    ]["status"]
    assert rows["SDU_OPERATIONAL_ROUTINE_CAPACITY"]["status"] == (
        "support_only_analysis_contribution_zero"
    )
    text = PLAN_MD.read_text(encoding="utf-8")
    for source in ("Michigan", "MATR", "ISU-ILCC", "Stanford-181", "SDU"):
        assert source in text
    assert "log[S(L)-S(R)] - log S(E)" in text
