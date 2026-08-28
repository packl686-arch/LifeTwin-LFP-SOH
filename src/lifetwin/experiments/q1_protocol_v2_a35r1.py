"""Fail-closed validator for the final, not-yet-effective LifeTwin A35R1 amendment.

The validator is deliberately read-only.  It authenticates protocol ancestry,
the A34 terminal transaction, the planning inputs, and the delayed-entry method
implementation.  Receipt/manifest creation is handled by a separate reviewed-
digest builder.
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any, Mapping

from lifetwin.experiments.q1_protocol_v2_a35r1_candidate import (
    validate_protocol_a35r1_candidate,
)


PROTOCOL_DIRECTORY = Path("research/early_cycle_shift/q1_protocol_v2")
OUTPUT_DIRECTORY = Path("research/early_cycle_shift/q1_v2_outputs")

A35R1_FINAL_JSON = PROTOCOL_DIRECTORY / (
    "PROTOCOL_V2_1_AMENDMENT_A35R1_DEVELOPMENT_P100_DELAYED_ENTRY_"
    "RECERTIFICATION_20260825.json"
)
A35R1_FINAL_MD = PROTOCOL_DIRECTORY / (
    "PROTOCOL_V2_1_AMENDMENT_A35R1_DEVELOPMENT_P100_DELAYED_ENTRY_"
    "RECERTIFICATION_20260825.md"
)
A35R1_RECEIPT = PROTOCOL_DIRECTORY / "PROTOCOL_V2_1_AMENDMENT_A35R1_RECEIPT.json"
A35R1_EFFECTIVE_MANIFEST = (
    PROTOCOL_DIRECTORY / "PROTOCOL_V2_1_A35R1_EFFECTIVE_MANIFEST.json"
)
A35R1_IMPLEMENTATION_LOCK = PROTOCOL_DIRECTORY / (
    "DEVELOPMENT_P100_DELAYED_ENTRY_RECERTIFICATION_IMPLEMENTATION_LOCK_"
    "A35R1_20260825.json"
)

A34_EFFECTIVE_MANIFEST = (
    PROTOCOL_DIRECTORY / "PROTOCOL_V2_1_A34_EFFECTIVE_MANIFEST.json"
)
A34_EFFECTIVE_MANIFEST_SHA256 = (
    "f394e308f84eb5997758a0da8a762bf9ff8c4e7752b71bd6b94cf863a6637052"
)
A34_EFFECTIVE_CHAIN_SHA256 = (
    "eb383af6f0b29304e9ca12912d45e4ade248919584bb141e15ff7db6553326f9"
)
A34_TERMINAL_MARKER = OUTPUT_DIRECTORY / (
    "stanford_positional_prefix_suffix_firewall_interval_support_v2_1_a34_a1/"
    "FAILED.json"
)
A34_TERMINAL_MARKER_SHA256 = (
    "f36697a8c05ad3927ab3146fa8a5a7b8503d00a45d1b75bb5cb822d6e7b6e9c8"
)
A34_CLOSEOUT_TRANSACTION = (
    OUTPUT_DIRECTORY / "A34_TERMINAL_CLOSEOUT_TRANSACTION_FAILED_20260824.json"
)
A34_CLOSEOUT_TRANSACTION_SHA256 = (
    "e6fb76392f9ee5f7bbb4e22174f80a4524c3849c2faeb7bdaf72a62f481f4b13"
)
A34_CURRENT_TRANSACTION_POINTER = (
    OUTPUT_DIRECTORY / "CURRENT_STATE_TRANSACTION_POINTER.json"
)
A34_CURRENT_TRANSACTION_POINTER_SHA256 = (
    "48a995808c8e1e7f6dba55914361f0dfc86d317ed5b3208f915983d4312b288c"
)
METHOD_RECEIPT_POINTER = (
    OUTPUT_DIRECTORY / "V2_METHOD_FOUNDATION_ENGINEERING_RECEIPT_CURRENT_POINTER.json"
)
METHOD_RECEIPT_POINTER_SHA256 = (
    "31a95d7609fcf640d4a27630f9a037090c3ef62e23cd59c3059af4c600c8deed"
)
METHOD_RECEIPT = (
    OUTPUT_DIRECTORY / "V2_METHOD_FOUNDATION_ENGINEERING_RECEIPT_V2_20260824.json"
)
METHOD_RECEIPT_SHA256 = (
    "9aeba4991da264030f0d95868ddeb707b41f90181bce53f36969ed5c06424b2a"
)
METHOD_RECEIPT_TRUST_ANCHOR = OUTPUT_DIRECTORY / (
    "V2_METHOD_FOUNDATION_ENGINEERING_RECEIPT_TRUST_ANCHOR_V2_20260824.json"
)
METHOD_RECEIPT_TRUST_ANCHOR_SHA256 = (
    "b7b132e8b3948164ab5cc549701bf41176db7eb46cd08d3663639d972815ebf1"
)

CURRENT_POINTER_PRECONDITIONS = {
    "research/early_cycle_shift/CURRENT_STATUS.md": (
        "3b78bc080ec5b6046c3b5d685bf0002cd93baadb4deef025d50aa032c0d537cb"
    ),
    "research/early_cycle_shift/q1_protocol_v2/PROTOCOL_CURRENT_POINTER.json": (
        "2a21fe4b0ba97ba58a07137f54832ec05dd9624941a567df419b3c318b9a6aeb"
    ),
    "research/early_cycle_shift/q1_v2_outputs/CURRENT_RESEARCH_STATE_POINTER.json": (
        "b10d705e05acc98a880da88c0af5c1b002a0b7bb246c0cd57fd14638e3201dc7"
    ),
    "research/early_cycle_shift/q1_v2_outputs/EXECUTION_STATUS_CURRENT_POINTER.json": (
        "9dc16bc932be2977c7b211c45c0d6317d87eac44352027a765069a21f0505d30"
    ),
    "research/early_cycle_shift/q1_v2_outputs/ENDPOINT_RECERTIFICATION_CURRENT_POINTER.json": (
        "d8158556cbb7afaadb10a24a6dacea20c648f92990a456c25f8668b703e9361a"
    ),
    "research/early_cycle_shift/q1_v2_outputs/SOURCE_GATE_CURRENT_POINTER.json": (
        "4ca312b6123536d020cd6b9f0b35554e5931d447443310cb51bd6fc2ed2c2e8b"
    ),
    "research/early_cycle_shift/q1_v2_outputs/CURRENT_STATE_TRANSACTION_POINTER.json": (
        A34_CURRENT_TRANSACTION_POINTER_SHA256
    ),
}

EXPECTED_SOURCE_ORDER = [
    "MICHIGAN_BATTERY_LAB_NMC",
    "MATR_A123_FASTCHARGE",
    "UCONN_ISU_ILCC_AGING",
]
EXPECTED_VARIANTS = [
    "primary_80",
    "persistence_80",
    "threshold_79",
    "threshold_81",
]
EXPECTED_ENTRY_FIELDS = [
    "entry_mode",
    "entry_absolute_coordinate",
    "entry_remaining_coordinate",
    "left_risk_confirmation_anchor_coordinate",
    "right_risk_confirmation_anchor_coordinate",
]
EXPECTED_COUNTS = {
    "support_qualified_development_families": 4,
    "historical_interval_analysis_eligible_comparable_development_families": 3,
    "corrected_endpoint_model_ready_development_families": 0,
    "interval_internal_holdout_families": 0,
    "source_count_increment_from_protocol_activation": 0,
}
EXPECTED_FINAL_PAYLOAD_CANONICAL_SHA256 = (
    "f406fb1c214feb0996710e39e5e8a1fb8c287f3f213df40848770f7f7dfc867c"
)
EXPECTED_FINAL_JSON_RAW_SHA256 = (
    "9545a0333feb2dba481d5528825e3eae54a842a9ccc17896610ed2e97027cfd6"
)
EXPECTED_FINAL_MD_RAW_SHA256 = (
    "50e8dc304c923fc325b042bc1381d74fa4e9691157f07449caa9463fea6ceb9d"
)
EXPECTED_SECTION_KEYS = {
    "parent_and_A34_terminal_boundary": {
        "parent_protocol_id",
        "parent_effective_protocol_chain_sha256",
        "A34_terminal_marker_path",
        "A34_terminal_marker_sha256",
        "A34_payload_manifest_sha256",
        "A34_closeout_transaction_path",
        "A34_closeout_transaction_sha256",
        "A34_committed_current_transaction_pointer_path",
        "A34_committed_current_transaction_pointer_sha256",
        "A34_computation_status",
        "A34_scientific_gate_status",
        "A34_support_comparable_model_ready_holdout_increment",
        "A34_partial_rows_or_failed_payload_may_be_reused_by_A35R1",
        "Stanford_or_A34_data_is_in_A35R1_execution_scope",
    },
    "candidate_ancestry_and_supersession": {
        "A35_candidate_json_path",
        "A35_candidate_json_sha256",
        "A35_candidate_md_path",
        "A35_candidate_md_sha256",
        "A35R1_candidate_erratum_json_path",
        "A35R1_candidate_erratum_json_sha256",
        "A35R1_candidate_erratum_md_path",
        "A35R1_candidate_erratum_md_sha256",
        "A35_original_candidate_status",
        "A35_original_candidate_may_receive_a_receipt_or_be_made_effective",
        "A35R1_candidate_was_created_before_A34_result_and_remains_preserved",
        "final_A35R1_amendment_frozen_after_A34_failed_result_was_known",
        "A34_failure_changed_source_order_variants_support_thresholds_or_endpoint_rules",
        "pre_effective_freeze_invalidated",
        "pre_effective_review_revision",
    },
    "bound_planning_evidence": {
        "input_plan_json_path",
        "input_plan_json_sha256",
        "input_plan_md_path",
        "input_plan_md_sha256",
        "measurement_plan_json_path",
        "measurement_plan_json_sha256",
        "measurement_plan_md_path",
        "measurement_plan_md_sha256",
        "planning_evidence_is_not_model_performance_or_source_qualification",
    },
    "bound_method_engineering_receipt": {
        "current_pointer_path",
        "current_pointer_sha256",
        "replacement_receipt_path",
        "replacement_receipt_sha256",
        "trust_anchor_path",
        "trust_anchor_sha256",
        "receipt_classification",
        "receipt_does_not_authorize_source_execution_training_or_scoring",
    },
    "locked_method_modules": {
        "src/lifetwin/data/multi_source_left_truncation.py",
        "src/lifetwin/evaluation/interval_time_origin.py",
        "src/lifetwin/evaluation/interval_survival_scoring.py",
        "src/lifetwin/models/survival_baselines_v2.py",
        "src/lifetwin/models/interval_discrete_time.py",
    },
    "locked_method_tests": {
        "tests/test_multi_source_left_truncation.py",
        "tests/test_interval_time_origin.py",
        "tests/test_interval_survival_scoring.py",
        "tests/test_survival_baselines_v2_a4.py",
        "tests/test_interval_discrete_time.py",
    },
    "statistical_estimand_contract": {
        "primary_landmark",
        "primary_time_basis",
        "landmark_risk_set_correction",
        "landmark_risk_set_correction_is_not_delayed_entry",
        "exact_p100_entry_mode",
        "sparse_two_sided_entry_mode",
        "required_entry_fields",
        "interval_event_probability",
        "right_censor_probability",
        "ordering",
        "post_p100_entry_or_inspection_information_may_be_used_as_prediction_feature",
        "unconditional_sparse_likelihood_for_delayed_entry",
    },
    "inspection_process_contract": {
        "primary_assumption",
        "assumption_is_empirically_proven",
        "planned_vs_realized_schedule_audit_required",
        "missing_visit_and_early_termination_reason_audit_required",
        "prior_capacity_or_condition_association_audit_required",
        "frozen_sensitivities",
        "failure_or_direction_change_action",
    },
    "fixed_development_execution_contract": {
        "source_family_order",
        "run_ids",
        "standard_variants",
        "ITT_physical_cell_counts",
        "attempt_each_source_once_in_fixed_order",
        "continue_after_scientific_failure_if_execution_is_safe",
        "same_run_id_retry_resume_or_overwrite",
        "earlier_results_may_change_later_rules_thresholds_variants_or_gates",
        "all_sources_are_previously_opened_development_sources",
        "holdout_sources",
        "Tongji_RWTH_Stanford_A34_or_A34_partial_rows_in_scope",
    },
    "endpoint_and_flow_contract": {
        "one_row_per_ITT_cell_per_variant",
        "anonymous_cell_key_only",
        "plain_identity_export",
        "anonymous_key_derivation",
        "new_random_salt_requirement_inherited_from_A35",
        "anonymous_key_is_reproducible_pseudonym_not_privacy_anonymization",
        "mutually_exclusive_terminal_reasons_and_nonincreasing_stage_denominators_required",
        "terminal_conservation",
        "risk_conservation",
        "entry_fields_complete_for_every_at_risk_row",
        "entry_fields_null_for_non_scoreable_rows",
        "payload_manifest_and_terminal_marker_last_required",
        "run_reservation_before_payload_access_required",
    },
    "current_counts_and_authorization": {
        "support_qualified_development_families",
        "historical_interval_analysis_eligible_comparable_development_families",
        "corrected_endpoint_model_ready_development_families",
        "interval_internal_holdout_families",
        "source_count_increment_from_protocol_activation",
        "training_authorized",
        "prediction_commitment_authorized",
        "holdout_numeric_access_authorized",
        "holdout_scoring_authorized",
        "JCR_Q1_readiness_reached",
    },
    "activation_and_transaction_contract": {
        "receipt_effective_manifest_and_implementation_lock_required",
        "default_builder_mode",
        "apply_requires_exact_reviewed_digest_from_main_agent",
        "dry_run_and_apply_payload_bytes_must_be_identical",
        "wall_clock_time_may_enter_deterministic_payloads",
        "protocol_frozen_at_is_the_only_embedded_time_basis",
        "protocol_research_execution_and_endpoint_current_updates_are_one_coordinated_transaction",
        "source_gate_pointer_content_changes",
        "current_counts_change_on_activation",
        "commit_pointer_written_last",
        "activation_is_training_or_scoring_authorization",
        "no_source_or_holdout_data_may_be_read_by_validator_or_builder",
        "windows_true_multi_file_atomic_transaction_available",
        "exclusive_activation_lock_required",
        "persistent_preimage_journal_written_before_current_updates",
        "failure_injection_requires_verified_old_state_rollback",
        "rollback_failure_retains_lock_and_journal_for_manual_review",
    },
}


class ProtocolA35R1ValidationError(ValueError):
    """Raised when the final A35R1 freeze or its authenticated evidence drifts."""


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def canonical_sha256(value: Any) -> str:
    return hashlib.sha256(
        json.dumps(value, sort_keys=True, separators=(",", ":")).encode("utf-8")
    ).hexdigest()


def _reject_duplicate_object_pairs(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise ProtocolA35R1ValidationError(
                f"A35R1 final JSON contains duplicate key: {key}"
            )
        result[key] = value
    return result


def _loads_json_without_duplicate_keys(text: str) -> Mapping[str, Any]:
    try:
        payload = json.loads(text, object_pairs_hook=_reject_duplicate_object_pairs)
    except json.JSONDecodeError as exc:
        raise ProtocolA35R1ValidationError("A35R1 final JSON is invalid") from exc
    return _mapping(payload, "final JSON payload")


def _load_exact_final_protocol_sources(root: Path) -> tuple[Mapping[str, Any], str]:
    json_path = root / A35R1_FINAL_JSON
    markdown_path = root / A35R1_FINAL_MD
    _equal(
        sha256_file(json_path),
        EXPECTED_FINAL_JSON_RAW_SHA256,
        "final JSON raw hash",
    )
    _equal(
        sha256_file(markdown_path),
        EXPECTED_FINAL_MD_RAW_SHA256,
        "final Markdown raw hash",
    )
    payload = _loads_json_without_duplicate_keys(json_path.read_text(encoding="utf-8"))
    markdown = markdown_path.read_text(encoding="utf-8")
    return payload, markdown


def _mapping(value: Any, label: str) -> Mapping[str, Any]:
    if not isinstance(value, Mapping):
        raise ProtocolA35R1ValidationError(f"A35R1 {label} must be a mapping")
    return value


def _exact_keys(mapping: Mapping[str, Any], expected: set[str], label: str) -> None:
    if set(mapping) != expected:
        raise ProtocolA35R1ValidationError(f"A35R1 {label} keys drifted")


def _equal(actual: Any, expected: Any, label: str) -> None:
    if actual != expected:
        raise ProtocolA35R1ValidationError(f"A35R1 {label} drifted")


def _false(mapping: Mapping[str, Any], keys: tuple[str, ...], label: str) -> None:
    for key in keys:
        if mapping.get(key) is not False:
            raise ProtocolA35R1ValidationError(f"A35R1 {label} drifted: {key}")


def _true(mapping: Mapping[str, Any], keys: tuple[str, ...], label: str) -> None:
    for key in keys:
        if mapping.get(key) is not True:
            raise ProtocolA35R1ValidationError(f"A35R1 {label} drifted: {key}")


def validate_a35r1_final_payload(payload: Mapping[str, Any]) -> None:
    """Validate all decision-bearing final A35R1 fields without filesystem access."""

    expected_top = {
        "schema_version",
        "protocol_id",
        "protocol_frozen_at",
        "classification",
        "status",
        "parent_and_A34_terminal_boundary",
        "candidate_ancestry_and_supersession",
        "bound_planning_evidence",
        "bound_method_engineering_receipt",
        "locked_method_modules",
        "locked_method_tests",
        "statistical_estimand_contract",
        "inspection_process_contract",
        "fixed_development_execution_contract",
        "endpoint_and_flow_contract",
        "current_counts_and_authorization",
        "activation_and_transaction_contract",
    }
    _equal(set(payload), expected_top, "top-level fields")
    for section, keys in EXPECTED_SECTION_KEYS.items():
        _exact_keys(_mapping(payload.get(section), section), keys, section)
    ancestry_for_schema = _mapping(
        payload.get("candidate_ancestry_and_supersession"), "ancestry"
    )
    invalidated = _mapping(
        ancestry_for_schema.get("pre_effective_freeze_invalidated"),
        "pre-effective invalidated freeze",
    )
    _exact_keys(
        invalidated,
        {
            "status",
            "prior_claimed_freeze_time",
            "reconstructed_prior_json_sha256",
            "reconstructed_prior_md_sha256",
            "invalidating_method_file_mtime_observed",
            "reason",
            "prior_receipt_effective_manifest_or_pointer_created",
            "prior_freeze_may_be_cited_as_effective_or_current",
            "superseded_by_review_revision_at",
        },
        "pre-effective invalidated freeze",
    )
    review_revision = _mapping(
        ancestry_for_schema.get("pre_effective_review_revision"),
        "pre-effective review revision",
    )
    _exact_keys(
        review_revision,
        {
            "status",
            "prior_claimed_freeze_time",
            "prior_json_sha256",
            "prior_md_sha256",
            "reason",
            "prior_receipt_effective_manifest_or_pointer_created",
            "prior_revision_may_be_cited_as_effective_or_current",
            "current_stable_freeze_time",
        },
        "pre-effective review revision",
    )
    execution_for_schema = _mapping(
        payload.get("fixed_development_execution_contract"), "execution"
    )
    _exact_keys(
        _mapping(execution_for_schema.get("run_ids"), "run IDs"),
        set(EXPECTED_SOURCE_ORDER),
        "run IDs",
    )
    _exact_keys(
        _mapping(execution_for_schema.get("ITT_physical_cell_counts"), "ITT counts"),
        set(EXPECTED_SOURCE_ORDER),
        "ITT counts",
    )
    if canonical_sha256(payload) != EXPECTED_FINAL_PAYLOAD_CANONICAL_SHA256:
        raise ProtocolA35R1ValidationError(
            "A35R1 canonical final payload drifted from the exact frozen contract"
        )
    _equal(
        payload.get("schema_version"),
        "lifetwin.q1_protocol_v2_1.a35r1.final_forward_amendment.v0.1",
        "schema version",
    )
    _equal(payload.get("protocol_id"), "LIFETWIN_Q1_V2_1_A35R1_20260825", "ID")
    _equal(
        payload.get("classification"),
        "forward_post_A34_failed_development_only_p100_risk_set_and_delayed_entry_recertification",
        "classification",
    )
    _equal(
        payload.get("protocol_frozen_at"),
        "2026-08-25T01:51:00+08:00",
        "frozen time",
    )
    _equal(
        payload.get("status"),
        "frozen_pending_reviewed_receipt_not_yet_effective",
        "status",
    )

    parent = _mapping(payload.get("parent_and_A34_terminal_boundary"), "parent")
    _equal(
        parent.get("parent_protocol_id"), "LIFETWIN_Q1_V2_1_A34_20260824", "parent ID"
    )
    _equal(
        parent.get("parent_effective_protocol_chain_sha256"),
        A34_EFFECTIVE_CHAIN_SHA256,
        "parent chain",
    )
    _equal(parent.get("A34_computation_status"), "failed", "A34 computation")
    _equal(
        parent.get("A34_scientific_gate_status"),
        "not_evaluated",
        "A34 science status",
    )
    _equal(
        parent.get("A34_support_comparable_model_ready_holdout_increment"),
        [0, 0, 0, 0],
        "A34 increments",
    )
    _false(
        parent,
        (
            "A34_partial_rows_or_failed_payload_may_be_reused_by_A35R1",
            "Stanford_or_A34_data_is_in_A35R1_execution_scope",
        ),
        "A34 exclusion",
    )

    ancestry = _mapping(payload.get("candidate_ancestry_and_supersession"), "ancestry")
    _equal(
        ancestry.get("A35_original_candidate_status"),
        "permanently_superseded_before_effective",
        "A35 supersession",
    )
    _false(
        ancestry,
        (
            "A35_original_candidate_may_receive_a_receipt_or_be_made_effective",
            "A34_failure_changed_source_order_variants_support_thresholds_or_endpoint_rules",
        ),
        "candidate boundary",
    )
    _true(
        ancestry,
        (
            "A35R1_candidate_was_created_before_A34_result_and_remains_preserved",
            "final_A35R1_amendment_frozen_after_A34_failed_result_was_known",
        ),
        "candidate chronology",
    )
    invalidated_record = _mapping(
        ancestry.get("pre_effective_freeze_invalidated"),
        "pre-effective invalidated freeze",
    )
    _equal(
        invalidated_record.get("status"),
        "invalidated_before_receipt_and_before_effective",
        "pre-effective invalidated status",
    )
    _equal(
        invalidated_record.get("prior_claimed_freeze_time"),
        "2026-08-25T01:26:30+08:00",
        "pre-effective invalidated time",
    )
    _equal(
        invalidated_record.get("superseded_by_review_revision_at"),
        "2026-08-25T01:29:30+08:00",
        "superseding review revision time",
    )
    _false(
        invalidated_record,
        (
            "prior_receipt_effective_manifest_or_pointer_created",
            "prior_freeze_may_be_cited_as_effective_or_current",
        ),
        "pre-effective invalidated boundary",
    )
    review_revision_record = _mapping(
        ancestry.get("pre_effective_review_revision"),
        "pre-effective review revision",
    )
    _equal(
        review_revision_record.get("status"),
        "revised_before_receipt_and_before_effective",
        "review revision status",
    )
    _false(
        review_revision_record,
        (
            "prior_receipt_effective_manifest_or_pointer_created",
            "prior_revision_may_be_cited_as_effective_or_current",
        ),
        "review revision boundary",
    )

    estimand = _mapping(payload.get("statistical_estimand_contract"), "estimand")
    _equal(estimand.get("required_entry_fields"), EXPECTED_ENTRY_FIELDS, "entry fields")
    _equal(
        estimand.get("interval_event_probability"),
        "(S(L)-S(R))/S(E)",
        "event likelihood",
    )
    _equal(
        estimand.get("right_censor_probability"),
        "S(C)/S(E)",
        "censor likelihood",
    )
    _true(
        estimand,
        ("landmark_risk_set_correction_is_not_delayed_entry",),
        "estimand distinction",
    )
    _false(
        estimand,
        (
            "post_p100_entry_or_inspection_information_may_be_used_as_prediction_feature",
            "unconditional_sparse_likelihood_for_delayed_entry",
        ),
        "future-information firewall",
    )

    inspection = _mapping(payload.get("inspection_process_contract"), "inspection")
    _false(inspection, ("assumption_is_empirically_proven",), "inspection assumption")
    _true(
        inspection,
        (
            "planned_vs_realized_schedule_audit_required",
            "missing_visit_and_early_termination_reason_audit_required",
            "prior_capacity_or_condition_association_audit_required",
        ),
        "inspection audits",
    )

    method_receipt = _mapping(
        payload.get("bound_method_engineering_receipt"), "method receipt"
    )
    _equal(
        method_receipt.get("current_pointer_sha256"),
        METHOD_RECEIPT_POINTER_SHA256,
        "method receipt pointer hash",
    )
    _equal(
        method_receipt.get("replacement_receipt_sha256"),
        METHOD_RECEIPT_SHA256,
        "method receipt hash",
    )
    _equal(
        method_receipt.get("trust_anchor_sha256"),
        METHOD_RECEIPT_TRUST_ANCHOR_SHA256,
        "method trust anchor hash",
    )
    _equal(
        method_receipt.get("receipt_classification"),
        "engineering_traceability_only_not_scientific_evidence",
        "method receipt classification",
    )
    _true(
        method_receipt,
        ("receipt_does_not_authorize_source_execution_training_or_scoring",),
        "method receipt boundary",
    )

    execution = _mapping(
        payload.get("fixed_development_execution_contract"), "execution"
    )
    _equal(execution.get("source_family_order"), EXPECTED_SOURCE_ORDER, "source order")
    _equal(execution.get("standard_variants"), EXPECTED_VARIANTS, "variants")
    _equal(execution.get("holdout_sources"), [], "holdout scope")
    _true(
        execution,
        (
            "attempt_each_source_once_in_fixed_order",
            "continue_after_scientific_failure_if_execution_is_safe",
            "all_sources_are_previously_opened_development_sources",
        ),
        "execution invariants",
    )
    _false(
        execution,
        (
            "same_run_id_retry_resume_or_overwrite",
            "earlier_results_may_change_later_rules_thresholds_variants_or_gates",
            "Tongji_RWTH_Stanford_A34_or_A34_partial_rows_in_scope",
        ),
        "execution prohibitions",
    )

    flow = _mapping(payload.get("endpoint_and_flow_contract"), "flow")
    _true(
        flow,
        (
            "one_row_per_ITT_cell_per_variant",
            "anonymous_cell_key_only",
            "mutually_exclusive_terminal_reasons_and_nonincreasing_stage_denominators_required",
            "entry_fields_complete_for_every_at_risk_row",
            "entry_fields_null_for_non_scoreable_rows",
            "payload_manifest_and_terminal_marker_last_required",
            "run_reservation_before_payload_access_required",
        ),
        "flow requirements",
    )
    _false(flow, ("plain_identity_export",), "identity boundary")

    counts = _mapping(payload.get("current_counts_and_authorization"), "counts")
    for key, expected in EXPECTED_COUNTS.items():
        _equal(counts.get(key), expected, f"count {key}")
    _false(
        counts,
        (
            "training_authorized",
            "prediction_commitment_authorized",
            "holdout_numeric_access_authorized",
            "holdout_scoring_authorized",
            "JCR_Q1_readiness_reached",
        ),
        "authorization",
    )

    activation = _mapping(
        payload.get("activation_and_transaction_contract"), "activation"
    )
    _equal(activation.get("default_builder_mode"), "dry_run_no_write", "default mode")
    _true(
        activation,
        (
            "receipt_effective_manifest_and_implementation_lock_required",
            "apply_requires_exact_reviewed_digest_from_main_agent",
            "dry_run_and_apply_payload_bytes_must_be_identical",
            "protocol_frozen_at_is_the_only_embedded_time_basis",
            "protocol_research_execution_and_endpoint_current_updates_are_one_coordinated_transaction",
            "commit_pointer_written_last",
            "no_source_or_holdout_data_may_be_read_by_validator_or_builder",
        ),
        "activation safeguards",
    )
    _false(
        activation,
        (
            "wall_clock_time_may_enter_deterministic_payloads",
            "source_gate_pointer_content_changes",
            "current_counts_change_on_activation",
            "activation_is_training_or_scoring_authorization",
        ),
        "activation prohibitions",
    )


def _verify_bound_hashes(
    root: Path, mapping: Mapping[str, Any], pairs: tuple[tuple[str, str], ...]
) -> dict[str, str]:
    verified: dict[str, str] = {}
    for path_key, hash_key in pairs:
        relative = str(mapping[path_key])
        expected = str(mapping[hash_key])
        actual = sha256_file(root / relative)
        _equal(actual, expected, f"bound hash {relative}")
        verified[relative] = actual
    return verified


def validate_protocol_a35r1_final(workspace_root: Path) -> dict[str, Any]:
    """Authenticate A35R1, returning only deterministic validation metadata."""

    root = workspace_root.resolve()
    payload, markdown = _load_exact_final_protocol_sources(root)
    candidate_result = validate_protocol_a35r1_candidate(root)
    validate_a35r1_final_payload(payload)

    _equal(
        sha256_file(root / A34_EFFECTIVE_MANIFEST),
        A34_EFFECTIVE_MANIFEST_SHA256,
        "A34 effective manifest hash",
    )
    _equal(
        sha256_file(root / A34_TERMINAL_MARKER),
        A34_TERMINAL_MARKER_SHA256,
        "A34 terminal marker hash",
    )
    _equal(
        sha256_file(root / A34_CLOSEOUT_TRANSACTION),
        A34_CLOSEOUT_TRANSACTION_SHA256,
        "A34 closeout transaction hash",
    )
    _equal(
        sha256_file(root / A34_CURRENT_TRANSACTION_POINTER),
        A34_CURRENT_TRANSACTION_POINTER_SHA256,
        "A34 transaction pointer hash",
    )
    terminal = json.loads((root / A34_TERMINAL_MARKER).read_text(encoding="utf-8"))
    if terminal.get("computation_status") not in {"failed", "failed_computation"}:
        raise ProtocolA35R1ValidationError(
            "A34 terminal marker is not a failed computation"
        )

    ancestry = _mapping(payload["candidate_ancestry_and_supersession"], "ancestry")
    ancestry_files = _verify_bound_hashes(
        root,
        ancestry,
        (
            ("A35_candidate_json_path", "A35_candidate_json_sha256"),
            ("A35_candidate_md_path", "A35_candidate_md_sha256"),
            (
                "A35R1_candidate_erratum_json_path",
                "A35R1_candidate_erratum_json_sha256",
            ),
            ("A35R1_candidate_erratum_md_path", "A35R1_candidate_erratum_md_sha256"),
        ),
    )
    planning = _mapping(payload["bound_planning_evidence"], "planning")
    planning_files = _verify_bound_hashes(
        root,
        planning,
        (
            ("input_plan_json_path", "input_plan_json_sha256"),
            ("input_plan_md_path", "input_plan_md_sha256"),
            ("measurement_plan_json_path", "measurement_plan_json_sha256"),
            ("measurement_plan_md_path", "measurement_plan_md_sha256"),
        ),
    )
    method_receipt_binding = _mapping(
        payload["bound_method_engineering_receipt"], "method receipt"
    )
    method_receipt_files = _verify_bound_hashes(
        root,
        method_receipt_binding,
        (
            ("current_pointer_path", "current_pointer_sha256"),
            ("replacement_receipt_path", "replacement_receipt_sha256"),
            ("trust_anchor_path", "trust_anchor_sha256"),
        ),
    )
    receipt_payload = json.loads((root / METHOD_RECEIPT).read_text(encoding="utf-8"))
    _equal(
        receipt_payload.get("classification"),
        "engineering_traceability_only_not_scientific_evidence",
        "method receipt on-disk classification",
    )

    method_files: dict[str, str] = {}
    for section in ("locked_method_modules", "locked_method_tests"):
        locked = _mapping(payload[section], section)
        for relative, expected in locked.items():
            actual = sha256_file(root / str(relative))
            _equal(actual, expected, f"method hash {relative}")
            method_files[str(relative)] = actual

    for relative, expected in CURRENT_POINTER_PRECONDITIONS.items():
        _equal(
            sha256_file(root / relative), expected, f"current precondition {relative}"
        )

    for required in (
        "superseded_before_effective",
        "landmark risk-set correction",
        "delayed entry",
        "(S(L)-S(R))/S(E)",
        "S(C)/S(E)",
        "Tongji、RWTH、Stanford/A34",
        "0 个校正后模型就绪来源",
        "dry-run",
        "reviewed digest",
        "不增加任何电池科学证据",
    ):
        if required not in markdown:
            raise ProtocolA35R1ValidationError(
                f"A35R1 markdown boundary missing: {required}"
            )

    protocol_files = {
        A35R1_FINAL_JSON.as_posix(): sha256_file(root / A35R1_FINAL_JSON),
        A35R1_FINAL_MD.as_posix(): sha256_file(root / A35R1_FINAL_MD),
        **ancestry_files,
        **planning_files,
        **method_receipt_files,
        A34_EFFECTIVE_MANIFEST.as_posix(): A34_EFFECTIVE_MANIFEST_SHA256,
        A34_TERMINAL_MARKER.as_posix(): A34_TERMINAL_MARKER_SHA256,
        A34_CLOSEOUT_TRANSACTION.as_posix(): A34_CLOSEOUT_TRANSACTION_SHA256,
        A34_CURRENT_TRANSACTION_POINTER.as_posix(): A34_CURRENT_TRANSACTION_POINTER_SHA256,
    }
    protocol_bundle = canonical_sha256(protocol_files)
    implementation_bundle = canonical_sha256(method_files)
    effective_chain = canonical_sha256(
        {
            "parent": A34_EFFECTIVE_CHAIN_SHA256,
            "A34_terminal_transaction": A34_CLOSEOUT_TRANSACTION_SHA256,
            "A35R1_protocol_bundle": protocol_bundle,
            "A35R1_method_implementation_bundle": implementation_bundle,
        }
    )
    return {
        "protocol_id": payload["protocol_id"],
        "validation_status": "final_freeze_validated_pending_reviewed_receipt",
        "protocol_frozen_at": payload["protocol_frozen_at"],
        "parent_effective_protocol_chain_sha256": A34_EFFECTIVE_CHAIN_SHA256,
        "A34_terminal_marker_sha256": A34_TERMINAL_MARKER_SHA256,
        "A34_closeout_transaction_sha256": A34_CLOSEOUT_TRANSACTION_SHA256,
        "candidate_validation_status": candidate_result["validation_status"],
        "protocol_files": dict(sorted(protocol_files.items())),
        "method_files": dict(sorted(method_files.items())),
        "a35r1_protocol_bundle_sha256": protocol_bundle,
        "a35r1_method_implementation_bundle_sha256": implementation_bundle,
        "effective_protocol_chain_sha256": effective_chain,
        "current_pointer_preconditions": dict(
            sorted(CURRENT_POINTER_PRECONDITIONS.items())
        ),
        "current_counts": dict(EXPECTED_COUNTS),
        "training_authorized": False,
        "holdout_access_or_scoring_authorized": False,
        "data_read_by_validator": False,
        "receipt_manifest_lock_or_pointer_written": False,
    }
