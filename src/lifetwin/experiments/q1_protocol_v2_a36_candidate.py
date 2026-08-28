"""Pure validator for the non-effective LifeTwin V2.1/A36 candidate.

The validator reads only the A36 candidate, the immutable A34 ``FAILED.json``
and runner, and the previously recorded outcome-free pinned-processor semantic
evidence. It deliberately does not read the A34 ledger/endpoint JSONL payloads,
the Stanford archive, a source release, or any current-state pointer. It writes
nothing and cannot make a protocol effective.
"""

from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path
from typing import Any, Mapping


PROTOCOL_DIRECTORY = Path("research/early_cycle_shift/q1_protocol_v2")
OUTPUT_DIRECTORY = Path("research/early_cycle_shift/q1_v2_outputs")

A36_CANDIDATE_JSON = PROTOCOL_DIRECTORY / (
    "PROTOCOL_V2_1_AMENDMENT_A36_STANFORD_SHORT_PATH_AND_CAPACITY_"
    "SEMANTICS_CANDIDATE_20260825.json"
)
A36_CANDIDATE_MD = PROTOCOL_DIRECTORY / (
    "PROTOCOL_V2_1_AMENDMENT_A36_STANFORD_SHORT_PATH_AND_CAPACITY_"
    "SEMANTICS_CANDIDATE_20260825.md"
)
A34_FAILED = OUTPUT_DIRECTORY / (
    "stanford_positional_prefix_suffix_firewall_interval_support_v2_1_a34_a1/"
    "FAILED.json"
)
A34_RUNNER = Path("scripts/audit_stanford_positional_prefix_suffix_firewall_a34.py")
PINNED_SEMANTIC_JSON = PROTOCOL_DIRECTORY / (
    "STANFORD_PINNED_PROCESSOR_SEMANTIC_EVIDENCE_POST_A30_PRE_A33_CLOSE_20260824.json"
)
PINNED_SEMANTIC_MD = PROTOCOL_DIRECTORY / (
    "STANFORD_PINNED_PROCESSOR_SEMANTIC_EVIDENCE_POST_A30_PRE_A33_CLOSE_20260824.md"
)

A36_CANDIDATE_JSON_SHA256 = (
    "5ff4b1b5e7084d6d1751735c98223bde57daccd95bc8b626b39413665e8caefa"
)
A36_CANDIDATE_MD_SHA256 = (
    "4c05d93c523c4a6c94c5bbe86ed5c32bb5889063d240c7ecccc2a82607a7c215"
)
A36_CANONICAL_PAYLOAD_SHA256 = (
    "9549c777ff83b196a1a3be3025bb4cd83eaa958993e832fae3c23f157fa62188"
)
A34_FAILED_SHA256 = "f36697a8c05ad3927ab3146fa8a5a7b8503d00a45d1b75bb5cb822d6e7b6e9c8"
A34_RUNNER_SHA256 = "3b15836ab6a223c39fd30a38d485ea94502e211d47b3f5dbade71bbc16cbb068"
PINNED_SEMANTIC_JSON_SHA256 = (
    "f3d8b0f345414b56c8f3734d4a672cddab34f39dfe36786421deec8dd435eb42"
)
PINNED_SEMANTIC_MD_SHA256 = (
    "cfdb43bedc87447cd8c216f19b8b49f6581f747ea968e748499b3ba66ad11903"
)

A34_RUN_ID = "STANFORD_POSITIONAL_PREFIX_SUFFIX_FIREWALL_INTERVAL_SUPPORT_V2_1_A34_A1"
A36_RUN_ID = "STANFORD_SHORT_PATH_CAPACITY_SEMANTICS_V2_1_A36_A1"
EXPECTED_FAILED_PATH_SUFFIX = (
    "research\\early_cycle_shift\\q1_v2_outputs\\"
    "stanford_positional_prefix_suffix_firewall_interval_support_v2_1_a34_a1."
    "inprogress-259452\\stanford_positional_prefix_suffix_interval_support_"
    "audit.json"
)


class ProtocolA36CandidateValidationError(ValueError):
    """Raised when the non-effective A36 candidate or evidence drifts."""


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def _canonical_payload_sha256(payload: Mapping[str, Any]) -> str:
    encoded = json.dumps(
        payload,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
    ).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


def _equal(actual: Any, expected: Any, label: str) -> None:
    if actual != expected:
        raise ProtocolA36CandidateValidationError(f"A36 candidate {label} drifted")


def _mapping(value: Any, label: str) -> Mapping[str, Any]:
    if not isinstance(value, Mapping):
        raise ProtocolA36CandidateValidationError(
            f"A36 candidate {label} must be a mapping"
        )
    return value


def validate_a36_candidate_payload(payload: Mapping[str, Any]) -> None:
    """Validate every decision-bearing field without reading source data."""

    expected_top_level = {
        "schema_version",
        "protocol_candidate_id",
        "candidate_created_at",
        "classification",
        "status",
        "timing_and_access_boundary",
        "bound_read_only_evidence",
        "A34_terminal_interpretation",
        "short_path_and_run_reservation_contract",
        "Stanford_ITT_and_identity_contract",
        "capacity_semantics_contract",
        "prefix_endpoint_firewall_contract",
        "future_execution_and_output_contract",
        "support_comparability_and_claim_boundary",
        "candidate_only_boundary",
    }
    if set(payload) != expected_top_level:
        raise ProtocolA36CandidateValidationError(
            "A36 candidate top-level keys drifted"
        )
    _equal(
        payload.get("schema_version"),
        "lifetwin.q1_protocol_v2_1.a36_candidate.v0.1",
        "schema version",
    )
    _equal(
        payload.get("protocol_candidate_id"),
        "LIFETWIN_Q1_V2_1_A36_CANDIDATE_20260825",
        "candidate ID",
    )
    _equal(payload.get("candidate_created_at"), "2026-08-25T01:22:10+08:00", "time")
    _equal(
        payload.get("classification"),
        "post_A34_terminal_failure_forward_candidate_for_short_path_and_"
        "Stanford_capacity_semantics",
        "classification",
    )
    _equal(
        payload.get("status"),
        "candidate_only_not_effective_no_receipt_no_implementation_no_execution",
        "status",
    )

    timing = _mapping(payload.get("timing_and_access_boundary"), "timing boundary")
    _equal(
        timing.get("A34_terminal_FAILED_seen_before_candidate_creation"),
        True,
        "A34 timing",
    )
    _equal(
        timing.get("A34_prefix_ledger_or_endpoint_JSONL_content_read"),
        False,
        "payload access",
    )
    _equal(
        timing.get("Stanford_archive_or_member_payload_read_by_candidate_creation"),
        False,
        "archive access",
    )
    _equal(
        timing.get("A34_same_run_id_retried_resumed_or_modified"), False, "A34 reuse"
    )
    _equal(
        timing.get("candidate_is_post_result_development_only"), True, "evidence role"
    )

    terminal = _mapping(
        payload.get("A34_terminal_interpretation"), "A34 interpretation"
    )
    _equal(terminal.get("run_id"), A34_RUN_ID, "A34 run ID")
    _equal(terminal.get("computation_status"), "failed", "A34 computation")
    _equal(terminal.get("scientific_gate_status"), "not_evaluated", "A34 science")
    _equal(
        terminal.get("failed_absolute_path_character_count_after_unescaping"),
        268,
        "failed path length",
    )
    _equal(
        terminal.get("traditional_Windows_MAX_PATH_character_count"), 260, "MAX_PATH"
    )
    _equal(terminal.get("path_length_excess_character_count"), 8, "path excess")
    _equal(
        terminal.get("mechanical_failure_hypothesis"),
        "consistent_with_and_most_likely_traditional_Windows_path_length_failure_"
        "at_long_intermediate_result_filename_not_uniquely_proven",
        "mechanical failure hypothesis",
    )
    _equal(
        terminal.get("mechanical_causal_status"),
        "plausible_not_uniquely_proven_by_FileNotFoundError_and_path_length_alone",
        "mechanical causal status",
    )
    prefix_fact = _mapping(
        terminal.get("prefix_payload_metadata_fact"), "prefix metadata fact"
    )
    _equal(prefix_fact.get("size_bytes"), 0, "failed prefix size")
    _equal(
        prefix_fact.get("contents_read_by_candidate_creation"),
        False,
        "failed prefix content access",
    )
    _equal(
        prefix_fact.get("interpretation"),
        "failed_payload_fact_only_not_prefix_eligibility_support_endpoint_or_"
        "model_result",
        "failed prefix interpretation",
    )
    _equal(
        terminal.get(
            "partial_ledger_or_endpoint_payload_may_be_used_as_scientific_result"
        ),
        False,
        "partial science use",
    )
    _equal(
        terminal.get("partial_payload_may_be_loaded_or_reused_by_future_run"),
        False,
        "partial reuse",
    )
    _equal(terminal.get("source_support_increment"), 0, "A34 support increment")
    _equal(
        terminal.get("A34_may_be_described_as_zero_events_or_zero_support"),
        False,
        "zero-result claim",
    )

    mechanics = _mapping(
        payload.get("short_path_and_run_reservation_contract"), "mechanical contract"
    )
    _equal(mechanics.get("future_run_id"), A36_RUN_ID, "future run ID")
    _equal(mechanics.get("future_run_id_differs_from_A34"), True, "new run ID")
    _equal(
        mechanics.get("A34_run_id_retry_resume_or_reuse_forbidden"), True, "A34 retired"
    )
    _equal(
        mechanics.get("relative_output_directory"),
        "research/early_cycle_shift/q1_v2_outputs/s36a1",
        "short output",
    )
    _equal(
        mechanics.get("maximum_allowed_absolute_payload_path_characters"),
        240,
        "path ceiling",
    )
    _equal(
        mechanics.get(
            "maximum_planned_absolute_payload_path_characters_in_candidate_workspace"
        ),
        139,
        "planned path maximum",
    )
    _equal(
        mechanics.get(
            "RUN_STARTED_reservation_must_be_created_atomically_before_source_access"
        ),
        True,
        "reservation order",
    )
    _equal(
        mechanics.get(
            "reservation_must_reject_existing_same_run_ID_reservation_staging_final_FAILED_or_COMPLETE"
        ),
        True,
        "reservation reuse gate",
    )
    _equal(
        mechanics.get("terminal_marker_must_bind_payload_manifest_and_be_written_last"),
        True,
        "terminal order",
    )

    itt = _mapping(payload.get("Stanford_ITT_and_identity_contract"), "ITT contract")
    _equal(itt.get("ITT_physical_cell_count"), 181, "ITT count")
    _equal(itt.get("all_181_members_retained_in_flow_ledger"), True, "ITT retention")
    _equal(
        itt.get("third_party_BatteryLife_train_validation_test_split_used"),
        False,
        "third-party split",
    )
    _equal(
        itt.get("member_selection_based_on_A34_partial_payload_forbidden"),
        True,
        "partial selection",
    )

    semantics = _mapping(
        payload.get("capacity_semantics_contract"), "capacity semantics"
    )
    temperature = _mapping(semantics.get("temperature_in_C"), "temperature semantics")
    _equal(
        temperature.get(
            "missing_nonfinite_or_nonnumeric_temperature_invalidates_cell_or_capacity_endpoint"
        ),
        False,
        "temperature validity",
    )
    _equal(
        temperature.get("temperature_imputation_under_A36"),
        "none",
        "temperature imputation",
    )
    _equal(
        temperature.get("temperature_may_be_used_as_prefix_model_feature_under_A36"),
        False,
        "temperature feature",
    )
    discharge = _mapping(
        semantics.get("discharge_capacity_in_Ah"), "capacity array semantics"
    )
    _equal(
        discharge.get("zero_values_on_charge_or_rest_rows_are_expected"),
        True,
        "expected zero",
    )
    _equal(
        discharge.get("any_zero_value_invalidates_cycle"), False, "zero invalidation"
    )
    _equal(
        discharge.get("capacity_producing_cycle_requires_strictly_positive_maximum"),
        True,
        "positive maximum",
    )
    _equal(
        discharge.get("one_invalid_position_may_delete_the_entire_181_member_ITT_row"),
        False,
        "ITT deletion",
    )
    _equal(
        discharge.get("dropping_invalid_positions_and_compacting_coordinate_forbidden"),
        True,
        "coordinate compaction",
    )
    endpoint = _mapping(
        semantics.get("reference_and_endpoint_rules"), "endpoint semantics"
    )
    _equal(
        endpoint.get("reference_requires_10_of_10_qualified_capacity_positions"),
        True,
        "reference completeness",
    )
    _equal(
        endpoint.get(
            "post_p100_non_capacity_position_is_a_missing_inspection_not_a_zero_capacity_event"
        ),
        True,
        "post-p100 missing inspection",
    )
    _equal(
        endpoint.get(
            "interpolation_extrapolation_smoothing_monotonic_repair_or_backward_fill_allowed"
        ),
        False,
        "repair ban",
    )

    firewall = _mapping(payload.get("prefix_endpoint_firewall_contract"), "firewall")
    _equal(
        firewall.get(
            "prefix_eligibility_depends_only_on_identity_static_structure_and_positions_1_through_100"
        ),
        True,
        "prefix eligibility",
    )
    _equal(
        firewall.get(
            "suffix_position_or_endpoint_QC_may_delete_or_change_prefix_bytes"
        ),
        False,
        "suffix deletion",
    )
    _equal(
        firewall.get(
            "prefix_member_set_row_order_row_bytes_and_hash_must_be_suffix_invariant"
        ),
        True,
        "suffix invariance",
    )
    _equal(
        firewall.get("A34_partial_prefix_loaded_or_reused"), False, "A34 prefix reuse"
    )

    claims = _mapping(
        payload.get("support_comparability_and_claim_boundary"), "claim boundary"
    )
    _equal(claims.get("A34_scientific_gate_remains_not_evaluated"), True, "A34 gate")
    _equal(claims.get("A36_candidate_source_support_increment"), 0, "candidate support")
    _equal(
        claims.get("future_support_pass_would_not_equal_measurement_comparability"),
        True,
        "support/comparability",
    )
    _equal(
        claims.get("analysis_eligible_comparable_development_increment_under_A36"),
        0,
        "comparability increment",
    )
    _equal(
        claims.get(
            "training_prediction_commitment_and_holdout_scoring_No_Go_under_A36"
        ),
        True,
        "No-Go",
    )
    _equal(claims.get("JCR_Q1_readiness_reached"), False, "Q1 boundary")

    boundary = _mapping(
        payload.get("candidate_only_boundary"), "candidate-only boundary"
    )
    for key in (
        "effective_protocol_created",
        "protocol_receipt_created",
        "effective_manifest_created",
        "implementation_lock_created",
        "implementation_or_runner_modified",
        "data_or_payload_access_executed",
        "current_state_protocol_execution_endpoint_or_source_pointer_changed",
        "training_model_selection_prediction_commitment_or_scoring_authorized",
        "candidate_validation_is_scientific_evidence",
    ):
        _equal(boundary.get(key), False, key)

    _equal(
        _canonical_payload_sha256(payload),
        A36_CANONICAL_PAYLOAD_SHA256,
        "canonical decision payload",
    )


def _extract_failed_absolute_path(exception_message: str) -> str:
    match = re.search(r"'([^']+)'$", exception_message)
    if match is None:
        raise ProtocolA36CandidateValidationError(
            "A34 failed exception path cannot be recovered"
        )
    return match.group(1).replace("\\\\", "\\")


def validate_protocol_a36_candidate(workspace_root: Path) -> dict[str, Any]:
    """Validate A36 and read-only evidence without touching source payloads."""

    root = workspace_root.resolve()
    candidate_json_path = root / A36_CANDIDATE_JSON
    candidate_md_path = root / A36_CANDIDATE_MD
    _equal(_sha256(candidate_json_path), A36_CANDIDATE_JSON_SHA256, "JSON hash")
    _equal(_sha256(candidate_md_path), A36_CANDIDATE_MD_SHA256, "Markdown hash")
    payload = json.loads(candidate_json_path.read_text(encoding="utf-8"))
    validate_a36_candidate_payload(payload)

    evidence_hashes = {
        A34_FAILED: A34_FAILED_SHA256,
        A34_RUNNER: A34_RUNNER_SHA256,
        PINNED_SEMANTIC_JSON: PINNED_SEMANTIC_JSON_SHA256,
        PINNED_SEMANTIC_MD: PINNED_SEMANTIC_MD_SHA256,
    }
    for relative_path, expected_hash in evidence_hashes.items():
        _equal(
            _sha256(root / relative_path), expected_hash, f"evidence {relative_path}"
        )

    failed = json.loads((root / A34_FAILED).read_text(encoding="utf-8"))
    for key, expected in {
        "run_id": A34_RUN_ID,
        "computation_status": "failed",
        "exception_type": "FileNotFoundError",
        "source_count_increment": 0,
        "training_or_model_selection_performed": False,
        "holdout_input_truth_or_score_accessed": False,
    }.items():
        _equal(failed.get(key), expected, f"A34 FAILED {key}")
    failed_path = _extract_failed_absolute_path(str(failed["exception_message"]))
    _equal(len(failed_path), 268, "A34 unescaped failed path length")
    if not failed_path.endswith(EXPECTED_FAILED_PATH_SUFFIX):
        raise ProtocolA36CandidateValidationError("A34 failed path target drifted")

    semantic = json.loads((root / PINNED_SEMANTIC_JSON).read_text(encoding="utf-8"))
    code_semantics = _mapping(semantic.get("code_semantics"), "pinned semantics")
    for key, expected in {
        "Stanford_temperature_is_copied_without_imputation": True,
        "BatteryLife_model_need_keys_exclude_temperature_in_C": True,
        "Stanford_preprocessor_sets_discharge_capacity_to_zero_on_nonnegative_current_rows": True,
        "BatteryLife_label_extractor_uses_per_cycle_maximum_discharge_capacity": True,
        "LifeTwin_may_silently_import_third_party_backward_fill_for_A34": False,
        "LifeTwin_may_import_BatteryLife_lifetime_labels": False,
    }.items():
        _equal(code_semantics.get(key), expected, f"pinned semantic {key}")
    access = _mapping(semantic.get("access_boundary"), "semantic access boundary")
    _equal(
        access.get("Stanford_archive_or_member_payload_read_by_this_audit"),
        False,
        "pinned archive access",
    )
    _equal(
        access.get("new_Stanford_scalar_value_or_endpoint_seen"),
        False,
        "pinned value access",
    )

    markdown = candidate_md_path.read_text(encoding="utf-8")
    for required_text in (
        "candidate only",
        "268 characters",
        "most likely reflects",
        "do not uniquely",
        "zero-byte",
        "scientific gate not evaluated",
        "run ID is permanently retired",
        "RUN_STARTED.json",
        "Missing or nonnumeric",
        "Zero entries",
        "All 181 processed members",
        "Training, prediction commitment, and holdout scoring remain No-Go",
    ):
        if required_text not in markdown:
            raise ProtocolA36CandidateValidationError(
                f"A36 candidate Markdown boundary missing: {required_text}"
            )

    return {
        "protocol_candidate_id": payload["protocol_candidate_id"],
        "validation_status": "candidate_validated_not_effective",
        "candidate_json_sha256": A36_CANDIDATE_JSON_SHA256,
        "candidate_md_sha256": A36_CANDIDATE_MD_SHA256,
        "A34_computation_status": "failed",
        "A34_scientific_gate_status": "not_evaluated",
        "A34_failed_path_character_count": 268,
        "A34_run_id_reusable": False,
        "Stanford_ITT_count": 181,
        "analysis_eligible_comparable_increment": 0,
        "training_authorized": False,
        "holdout_access_or_scoring_authorized": False,
        "A34_ledger_or_endpoint_JSONL_read": False,
        "Stanford_archive_or_member_payload_read": False,
        "receipt_effective_manifest_implementation_or_pointer_written": False,
    }
