"""Forward MATR A2 recertification with one explicit nominal reference rule.

The A1 output is preserved as an engineering terminal artifact but is not
used for current scientific claims because its code-level reference (early
1--10 median) disagreed with its declared nominal 1.1 Ah metadata.  A2 fixes
only that reference rule; endpoint thresholds, source assignment and prefix
boundary are otherwise unchanged.
"""

from __future__ import annotations

from typing import Any
import hashlib

from lifetwin.data.matr_p100_recertification_a35r1_candidate import (
    EXPECTED_ITT_CELL_COUNT,
    EXPECTED_VARIANT_IDS,
    LANDMARK_COORDINATE,
    MATR_NOMINAL_CAPACITY_AH,
    MatrDevelopmentInput,
    MatrRecertificationResult,
    _canonical,
    _pseudonym,
    _prefix_record,
    load_matr_development_input,
)
from lifetwin.data.multi_source_left_truncation import (
    DENSE_EXACT_P100,
    LeftTruncatedEndpoint,
    aggregate_standard_variant_flows,
    derive_standard_variants,
)


SOURCE_FAMILY_ID = "MATR_A123_FASTCHARGE"
RUN_ID = "MATR_P100_DELAYED_ENTRY_RECERTIFICATION_V2_1_A35R1_A2"
RUN_BASENAME = "matr35r1a2"


def derive_reproducible_pseudonym_key(*, protocol_chain_sha256: str, snapshot_manifest_sha256: str, assignment_sha256: str) -> bytes:
    values = (protocol_chain_sha256, snapshot_manifest_sha256, assignment_sha256)
    if any(not isinstance(item, str) or len(item) != 64 for item in values):
        raise ValueError("pseudonym inputs must be SHA-256 values")
    return hashlib.sha256(_canonical({"domain": "lifetwin.matr.a35r1.nominal_a2", "run_id": RUN_ID, "source_family_id": SOURCE_FAMILY_ID, "protocol": protocol_chain_sha256, "snapshot": snapshot_manifest_sha256, "assignment": assignment_sha256})).digest()


def recertify_matr_nominal(source: MatrDevelopmentInput, *, pseudonym_key: bytes) -> MatrRecertificationResult:
    if len(source.cells) != EXPECTED_ITT_CELL_COUNT or len({cell.physical_cell_id for cell in source.cells}) != EXPECTED_ITT_CELL_COUNT:
        raise ValueError("MATR A2 ITT identity conservation failed")
    prefixes: list[dict[str, Any]] = []
    endpoint_rows: list[dict[str, Any]] = []
    endpoint_objects: list[dict[str, LeftTruncatedEndpoint]] = []
    visits: list[int] = []
    gaps: list[int] = []
    for cell in source.cells:
        key = _pseudonym(pseudonym_key, cell.physical_cell_id)
        prefix = _prefix_record(cell, key=key)
        prefix["reference_capacity_Ah"] = float(MATR_NOMINAL_CAPACITY_AH)
        prefix["reference_rule"] = "frozen_nominal_1p1_Ah"
        prefixes.append(prefix)
        prefix_complete = bool(prefix["prefix_exact_positions_1_through_100_complete"])
        reference_complete = bool(prefix["reference_exact_positions_1_through_10_complete"])
        variants = derive_standard_variants(cell.observations, source_family_id=SOURCE_FAMILY_ID, anonymous_cell_key=key, landmark_mode=DENSE_EXACT_P100, semantic_qc_pass=not cell.endpoint_failure_codes, prefix_complete=prefix_complete, reference_complete=reference_complete, reference_capacity_Ah=MATR_NOMINAL_CAPACITY_AH, landmark_coordinate=LANDMARK_COORDINATE, event_search_start_coordinate=1)
        endpoint_objects.append(variants)
        for item in variants.values():
            endpoint_row = item.to_dict()
            # Keep the reference rule explicit at the endpoint layer too;
            # this prevents aggregate metadata from drifting away from the
            # actual threshold/interval construction.
            endpoint_row["reference_rule"] = "frozen_nominal_1p1_Ah"
            endpoint_rows.append(endpoint_row)
        visits.append(len(cell.observations))
        coordinates = [item.coordinate for item in cell.observations if item.coordinate > LANDMARK_COORDINATE]
        gaps.extend(right - left for left, right in zip([LANDMARK_COORDINATE, *coordinates], coordinates) if right > left)
    flows = aggregate_standard_variant_flows(endpoint_objects, expected_source_family_id=SOURCE_FAMILY_ID)
    primary = flows["primary_80"]
    aggregate = {"schema_version": "lifetwin.matr_a35r1_nominal_a2.aggregate.v0.1", "run_id": RUN_ID, "source_family_id": SOURCE_FAMILY_ID, "evidence_role": "forward_reference_rule_correction_development_only_not_confirmation", "ITT_physical_cell_count": EXPECTED_ITT_CELL_COUNT, "endpoint_row_count": len(endpoint_rows), "prefix_record_count": len(prefixes), "standard_variant_ids": list(EXPECTED_VARIANT_IDS), "variant_flows": flows, "primary_support_gate": {"minimum_at_risk": 25, "minimum_interval_events": 25, "observed_at_risk": int(primary["terminal_reason_counts"]["at_risk"]), "observed_interval_events": int(primary["interval_event"]), "observed_right_censored": int(primary["right_censored"]), "scientific_support_gate_status": "passed_support_gate" if int(primary["terminal_reason_counts"]["at_risk"]) >= 25 and int(primary["interval_event"]) >= 25 else "failed_support_gate"}, "reference_capacity_Ah": float(MATR_NOMINAL_CAPACITY_AH), "reference_rule": "frozen_nominal_1p1_Ah", "measurement_class": "BEEP_summary_discharge_capacity_per_recorded_cycle", "coordinate_class": "one_based_observation_order_pending_real_cycle_audit", "inspection_process_diagnostics": {"planned_schedule_provenance": "not_established_by_candidate_adapter", "coarsening_at_random_assumption_empirically_proven": False, "common_schedule_sensitivity_executed": False, "post_p100_gap_distribution": {"min": min(gaps) if gaps else None, "max": max(gaps) if gaps else None, "median": __import__("statistics").median(gaps) if gaps else None}, "qualified_visit_count_distribution": {"min": min(visits), "max": max(visits), "median": __import__("statistics").median(visits)}, "post_p100_schedule_used_as_prediction_feature": False}, "support_pass_equals_measurement_comparability": False, "analysis_eligible_comparable_family_increment": 0, "model_ready_family_increment": 0, "holdout_family_increment": 0, "model_performance_evidence": False, "training_authorized": False, "prediction_commitment_authorized": False, "holdout_scoring_authorized": False}
    return MatrRecertificationResult(tuple(prefixes), tuple(endpoint_rows), tuple(endpoint_objects), aggregate)
