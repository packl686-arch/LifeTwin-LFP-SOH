from __future__ import annotations

import copy
import json
import shutil
from pathlib import Path

import pytest

from lifetwin.experiments.q1_protocol_v2_a36_candidate import (
    A34_FAILED,
    A34_RUNNER,
    A36_CANDIDATE_JSON,
    A36_CANDIDATE_MD,
    PINNED_SEMANTIC_JSON,
    PINNED_SEMANTIC_MD,
    ProtocolA36CandidateValidationError,
    validate_a36_candidate_payload,
    validate_protocol_a36_candidate,
)


ROOT = Path(__file__).resolve().parents[1]
READ_ONLY_EVIDENCE = (
    A36_CANDIDATE_JSON,
    A36_CANDIDATE_MD,
    A34_FAILED,
    A34_RUNNER,
    PINNED_SEMANTIC_JSON,
    PINNED_SEMANTIC_MD,
)


def _payload() -> dict[str, object]:
    return json.loads((ROOT / A36_CANDIDATE_JSON).read_text(encoding="utf-8"))


def _set_path(
    payload: dict[str, object], path: tuple[object, ...], value: object
) -> None:
    cursor: object = payload
    for part in path[:-1]:
        cursor = cursor[part]  # type: ignore[index]
    cursor[path[-1]] = value  # type: ignore[index]


def _copy_minimal_evidence(destination_root: Path) -> None:
    for relative_path in READ_ONLY_EVIDENCE:
        destination = destination_root / relative_path
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(ROOT / relative_path, destination)


def test_a36_candidate_validates_without_becoming_effective() -> None:
    result = validate_protocol_a36_candidate(ROOT)
    assert result == {
        "protocol_candidate_id": "LIFETWIN_Q1_V2_1_A36_CANDIDATE_20260825",
        "validation_status": "candidate_validated_not_effective",
        "candidate_json_sha256": (
            "5ff4b1b5e7084d6d1751735c98223bde57daccd95bc8b626b39413665e8caefa"
        ),
        "candidate_md_sha256": (
            "4c05d93c523c4a6c94c5bbe86ed5c32bb5889063d240c7ecccc2a82607a7c215"
        ),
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


def test_a36_validator_needs_no_A34_payload_or_Stanford_archive(
    tmp_path: Path,
) -> None:
    _copy_minimal_evidence(tmp_path)
    result = validate_protocol_a36_candidate(tmp_path)
    assert result["validation_status"] == "candidate_validated_not_effective"
    assert result["A34_ledger_or_endpoint_JSONL_read"] is False
    assert result["Stanford_archive_or_member_payload_read"] is False


@pytest.mark.parametrize(
    "mutated_evidence",
    [A34_FAILED, A34_RUNNER, PINNED_SEMANTIC_JSON, PINNED_SEMANTIC_MD],
)
def test_a36_bound_evidence_mutations_fail_closed(
    tmp_path: Path, mutated_evidence: Path
) -> None:
    _copy_minimal_evidence(tmp_path)
    with (tmp_path / mutated_evidence).open("ab") as stream:
        stream.write(b"\n")
    with pytest.raises(ProtocolA36CandidateValidationError):
        validate_protocol_a36_candidate(tmp_path)


@pytest.mark.parametrize(
    ("path", "mutated_value"),
    [
        (("status",), "effective"),
        (
            (
                "timing_and_access_boundary",
                "A34_prefix_ledger_or_endpoint_JSONL_content_read",
            ),
            True,
        ),
        (
            (
                "timing_and_access_boundary",
                "Stanford_archive_or_member_payload_read_by_candidate_creation",
            ),
            True,
        ),
        (
            ("A34_terminal_interpretation", "scientific_gate_status"),
            "passed",
        ),
        (
            (
                "A34_terminal_interpretation",
                "failed_absolute_path_character_count_after_unescaping",
            ),
            259,
        ),
        (
            (
                "A34_terminal_interpretation",
                "mechanical_causal_status",
            ),
            "proven_root_cause",
        ),
        (
            (
                "A34_terminal_interpretation",
                "prefix_payload_metadata_fact",
                "interpretation",
            ),
            "zero_eligible_prefix_result",
        ),
        (
            (
                "A34_terminal_interpretation",
                "partial_payload_may_be_loaded_or_reused_by_future_run",
            ),
            True,
        ),
        (
            (
                "short_path_and_run_reservation_contract",
                "future_run_id",
            ),
            "STANFORD_POSITIONAL_PREFIX_SUFFIX_FIREWALL_INTERVAL_SUPPORT_V2_1_A34_A1",
        ),
        (
            (
                "short_path_and_run_reservation_contract",
                "relative_output_directory",
            ),
            "research/early_cycle_shift/q1_v2_outputs/"
            "stanford_very_long_future_directory",
        ),
        (
            (
                "short_path_and_run_reservation_contract",
                "maximum_allowed_absolute_payload_path_characters",
            ),
            300,
        ),
        (
            (
                "short_path_and_run_reservation_contract",
                "RUN_STARTED_reservation_must_be_created_atomically_before_source_access",
            ),
            False,
        ),
        (
            (
                "short_path_and_run_reservation_contract",
                "reservation_must_reject_existing_same_run_ID_reservation_staging_final_FAILED_or_COMPLETE",
            ),
            False,
        ),
        (
            ("Stanford_ITT_and_identity_contract", "ITT_physical_cell_count"),
            180,
        ),
        (
            (
                "capacity_semantics_contract",
                "temperature_in_C",
                "missing_nonfinite_or_nonnumeric_temperature_invalidates_cell_or_capacity_endpoint",
            ),
            True,
        ),
        (
            (
                "capacity_semantics_contract",
                "discharge_capacity_in_Ah",
                "any_zero_value_invalidates_cycle",
            ),
            True,
        ),
        (
            (
                "capacity_semantics_contract",
                "discharge_capacity_in_Ah",
                "capacity_producing_cycle_requires_strictly_positive_maximum",
            ),
            False,
        ),
        (
            (
                "capacity_semantics_contract",
                "discharge_capacity_in_Ah",
                "dropping_invalid_positions_and_compacting_coordinate_forbidden",
            ),
            False,
        ),
        (
            (
                "prefix_endpoint_firewall_contract",
                "suffix_position_or_endpoint_QC_may_delete_or_change_prefix_bytes",
            ),
            True,
        ),
        (
            (
                "support_comparability_and_claim_boundary",
                "analysis_eligible_comparable_development_increment_under_A36",
            ),
            1,
        ),
        (
            (
                "support_comparability_and_claim_boundary",
                "training_prediction_commitment_and_holdout_scoring_No_Go_under_A36",
            ),
            False,
        ),
        (
            (
                "candidate_only_boundary",
                "current_state_protocol_execution_endpoint_or_source_pointer_changed",
            ),
            True,
        ),
        (
            (
                "candidate_only_boundary",
                "training_model_selection_prediction_commitment_or_scoring_authorized",
            ),
            True,
        ),
    ],
)
def test_a36_candidate_mutations_fail_closed(
    path: tuple[object, ...], mutated_value: object
) -> None:
    payload = copy.deepcopy(_payload())
    _set_path(payload, path, mutated_value)
    with pytest.raises(ProtocolA36CandidateValidationError):
        validate_a36_candidate_payload(payload)


def test_a36_candidate_rejects_extra_permission() -> None:
    payload = copy.deepcopy(_payload())
    payload["candidate_only_boundary"]["source_access_allowed"] = True
    with pytest.raises(ProtocolA36CandidateValidationError):
        validate_a36_candidate_payload(payload)


def test_A34_failed_prefix_is_not_a_scientific_zero_result() -> None:
    payload = _payload()
    terminal = payload["A34_terminal_interpretation"]
    prefix = terminal["prefix_payload_metadata_fact"]
    assert prefix["size_bytes"] == 0
    assert prefix["contents_read_by_candidate_creation"] is False
    assert terminal["scientific_gate_status"] == "not_evaluated"
    assert terminal["A34_may_be_described_as_zero_events_or_zero_support"] is False
    assert terminal["source_support_increment"] == 0


def test_A36_semantics_distinguish_optional_temperature_zeros_and_capacity() -> None:
    payload = _payload()
    semantics = payload["capacity_semantics_contract"]
    temperature = semantics["temperature_in_C"]
    discharge = semantics["discharge_capacity_in_Ah"]
    assert (
        temperature[
            "missing_nonfinite_or_nonnumeric_temperature_invalidates_cell_or_capacity_endpoint"
        ]
        is False
    )
    assert discharge["zero_values_on_charge_or_rest_rows_are_expected"] is True
    assert discharge["any_zero_value_invalidates_cycle"] is False
    assert (
        discharge["capacity_producing_cycle_requires_strictly_positive_maximum"] is True
    )
    assert (
        discharge["empty_array_or_nonpositive_maximum_action"]
        == "position_not_a_qualified_capacity_observation"
    )


def test_A36_short_path_plan_and_reservation_are_fail_closed() -> None:
    payload = _payload()
    contract = payload["short_path_and_run_reservation_contract"]
    assert (
        contract[
            "maximum_planned_absolute_payload_path_characters_in_candidate_workspace"
        ]
        == 139
    )
    assert contract["maximum_allowed_absolute_payload_path_characters"] == 240
    assert (
        contract[
            "maximum_planned_absolute_payload_path_characters_in_candidate_workspace"
        ]
        < contract["maximum_allowed_absolute_payload_path_characters"]
    )
    assert contract["A34_run_id_retry_resume_or_reuse_forbidden"] is True
    assert (
        contract[
            "RUN_STARTED_reservation_must_be_created_atomically_before_source_access"
        ]
        is True
    )
