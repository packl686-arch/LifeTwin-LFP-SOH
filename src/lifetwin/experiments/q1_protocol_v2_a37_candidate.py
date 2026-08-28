"""Validator for the non-effective Farasis A37 candidate protocol."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Mapping


PROTOCOL = Path("research/early_cycle_shift/q1_protocol_v2/PROTOCOL_V2_1_AMENDMENT_A37_FARASIS_INTERVAL_QUALIFICATION_CANDIDATE_20260826.json")


class ProtocolA37CandidateValidationError(ValueError):
    pass


def _mapping(value: Any, label: str) -> Mapping[str, Any]:
    if not isinstance(value, Mapping):
        raise ProtocolA37CandidateValidationError(f"{label} must be a mapping")
    return value


def validate_a37_payload(payload: Mapping[str, Any]) -> None:
    expected = {"schema_version", "protocol_candidate_id", "status", "created_at", "parent_effective_protocol_id", "parent_effective_protocol_chain_sha256", "source_role", "bound_custody_evidence", "numeric_access_contract", "identity_and_coverage_contract", "endpoint_contract", "observation_process_contract", "prefix_firewall", "qualification_and_claim_boundary", "scientific_evidence_increased_by_candidate_creation"}
    if set(payload) != expected:
        raise ProtocolA37CandidateValidationError("A37 top-level keys drifted")
    if payload.get("status") != "candidate_only_not_effective_no_numeric_access":
        raise ProtocolA37CandidateValidationError("A37 is not candidate-only")
    if payload.get("parent_effective_protocol_id") != "LIFETWIN_Q1_V2_1_A35R1_20260825":
        raise ProtocolA37CandidateValidationError("A37 parent protocol drifted")
    if payload.get("scientific_evidence_increased_by_candidate_creation") is not False:
        raise ProtocolA37CandidateValidationError("A37 overclaims evidence")
    role = _mapping(payload["source_role"], "source role")
    if role.get("source_family_id") != "FARASIS_COMMERCIAL_NMC" or role.get("role") != "development_only_candidate" or role.get("cannot_become_holdout") is not True:
        raise ProtocolA37CandidateValidationError("A37 role boundary drifted")
    access = _mapping(payload["numeric_access_contract"], "access contract")
    if access.get("access_only_after_effective_receipt_and_run_reservation") is not True or access.get("number_relationship_xlsx_allowed") is not False or access.get("imported_cycle_life_or_EFC_labels_allowed") is not False:
        raise ProtocolA37CandidateValidationError("A37 access firewall drifted")
    if access.get("primary_raw_archive_path") != "D:/LFPData/_lifetwin_custody/FARASIS_RAW_ACQUISITION_V2_1_A12_A1/raw_data.zip" or access.get("primary_raw_archive_sha256") != "12f5dbbc4c00196c23c3b5d1a3df58c9681b1918e1b04253d24f5c6c8811b2e0" or access.get("primary_raw_archive_size_bytes") != 8988222015:
        raise ProtocolA37CandidateValidationError("A37 primary raw archive identity drifted")
    if access.get("raw_member_paths_allowed") != ["raw_data.zip direct Parquet members only"]:
        raise ProtocolA37CandidateValidationError("A37 raw archive scope drifted")
    endpoint = _mapping(payload["endpoint_contract"], "endpoint contract")
    for key, expected_value in (
        ("threshold_fraction", 0.8),
        ("interpolation_allowed", False),
        ("reference_rule", "median_of_first_5_eligible_same_segment_C_over_3_RPT_capacities"),
        ("reference_observations_must_be_at_or_before_landmark", True),
        ("minimum_reference_observations", 5),
        ("reference_incomplete_action", "non_at_risk_terminal_reason_no_post_result_rescue"),
        ("post_landmark_reference_observations_forbidden", True),
    ):
        if endpoint.get(key) != expected_value:
            raise ProtocolA37CandidateValidationError(f"A37 endpoint {key} drifted")
    process = _mapping(payload["observation_process_contract"], "observation process")
    if process.get("cell_type_specific_rpt_cadence_must_be_reported") is not True or process.get("common_sparse_schedule_sensitivity") == "not_required":
        raise ProtocolA37CandidateValidationError("A37 observation process boundary drifted")
    claim = _mapping(payload["qualification_and_claim_boundary"], "claim boundary")
    if claim.get("support_pass_does_not_equal_measurement_comparability") is not True or claim.get("analysis_eligible_comparable_increment_before_harmonization") != 0 or claim.get("model_ready_increment_before_harmonization") != 0:
        raise ProtocolA37CandidateValidationError("A37 claim boundary drifted")


def validate_a37_file(root: Path = Path(".")) -> None:
    payload = json.loads((root / PROTOCOL).read_text(encoding="utf-8"))
    if not isinstance(payload, Mapping):
        raise ProtocolA37CandidateValidationError("A37 JSON must be an object")
    validate_a37_payload(payload)
