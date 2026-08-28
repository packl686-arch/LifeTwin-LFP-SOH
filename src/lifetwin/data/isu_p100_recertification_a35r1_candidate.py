"""ISU-ILCC A35R1 sparse-RPT delayed-entry recertification adapter.

This module is development-only.  It deliberately reuses the effective
observation-defined endpoint contract rather than the historical A6 helper:
the sparse two-sided confirmation anchor is a delayed-entry time origin and
the interval/right-censor likelihood must therefore be conditioned on that
entry.  Prefix rows contain positions 1..100 only; no follow-up value is
exported as a model feature.
"""

from __future__ import annotations

from dataclasses import dataclass
import hashlib
import hmac
import json
from pathlib import Path
from statistics import median
from typing import Any, Callable, Mapping
import zipfile

from lifetwin.data.isu_ilcc_member_probe import (
    CYCLING_REQUIRED_FIELDS,
    CYCLING_SELECTED_FIELDS,
    RPT_REQUIRED_FIELDS,
    RPT_SELECTED_FIELDS,
)
from lifetwin.data.isu_ilcc_qualification import (
    ISU_ILCC_QREF_AH,
    _cycle_timeline,
    _mapped_rpt_observations,
    _require_mapping,
)
from lifetwin.data.isu_ilcc_qualification_run import _json_member_map, _project_member
from lifetwin.data.multi_source_left_truncation import (
    SPARSE_RPT_EXACT_OR_BRACKET,
    CapacityObservation,
    LeftTruncatedEndpoint,
    aggregate_standard_variant_flows,
    derive_standard_variants,
)


SOURCE_FAMILY_ID = "UCONN_ISU_ILCC_AGING"
RUN_ID = "ISU_P100_DELAYED_ENTRY_RECERTIFICATION_V2_1_A35R1_A1"
RUN_BASENAME = "isu35r1a1"
EXPECTED_ITT_CELL_COUNT = 251
LANDMARK_COORDINATE = 100
MEASUREMENT_CLASS = "raw_sparse_RPT_C5_discharge_capacity_Ah"
COORDINATE_CLASS = "RPT_timestamp_mapped_to_documented_raw_cycling_position"
VARIANT_IDS = ("primary_80", "persistence_80", "threshold_79", "threshold_81")


class IsuA35R1CandidateError(ValueError):
    """Raised when the fixed ISU A35R1 adapter contract is violated."""


@dataclass(frozen=True)
class IsuCellSeries:
    physical_cell_id: str
    observations: tuple[CapacityObservation, ...]
    prefix_rows: tuple[dict[str, Any], ...]
    prefix_complete: bool
    reference_complete: bool
    reference_capacity_Ah: float | None
    skipped_rpt_count: int
    prefix_failure_codes: tuple[str, ...] = ()


@dataclass(frozen=True)
class IsuDevelopmentInput:
    cells: tuple[IsuCellSeries, ...]
    stream_counts: Mapping[str, int]


@dataclass(frozen=True)
class IsuRecertificationResult:
    prefix_records: tuple[dict[str, Any], ...]
    endpoint_records: tuple[dict[str, Any], ...]
    endpoint_objects_by_cell: tuple[dict[str, LeftTruncatedEndpoint], ...]
    aggregate: dict[str, Any]


def _canonical(value: object) -> bytes:
    return (json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n").encode("utf-8")


def derive_reproducible_pseudonym_key(*, protocol_chain_sha256: str, snapshot_manifest_sha256: str, inventory_sha256: str) -> bytes:
    values = (protocol_chain_sha256, snapshot_manifest_sha256, inventory_sha256)
    if any(not isinstance(item, str) or len(item) != 64 or any(char not in "0123456789abcdef" for char in item) for item in values):
        raise IsuA35R1CandidateError("pseudonym inputs must be lowercase SHA-256 values")
    return hashlib.sha256(_canonical({"domain": "lifetwin.isu.a35r1.reproducible_pseudonym.v1", "run_id": RUN_ID, "source_family_id": SOURCE_FAMILY_ID, "protocol": protocol_chain_sha256, "snapshot": snapshot_manifest_sha256, "inventory": inventory_sha256})).digest()


def _pseudonym(key: bytes, physical_id: str) -> str:
    if not isinstance(key, bytes) or len(key) != 32:
        raise IsuA35R1CandidateError("pseudonym key must be 32 bytes")
    return hmac.new(key, _canonical({"source_family_id": SOURCE_FAMILY_ID, "physical_cell_id": physical_id}), hashlib.sha256).hexdigest()


def _positive(value: object) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool) and float(value) > 0.0


def _prefix_from_cycling(cycling: Mapping[str, object]) -> tuple[tuple[dict[str, Any], ...], bool, bool, tuple[str, ...]]:
    """Build a p100 prefix using only raw positions 1..100."""
    failures: list[str] = []
    try:
        discharge = cycling.get("capacity_discharge")
        charge = cycling.get("capacity_charge")
        cycle_stop_ns, starts, stops, raw_count = _cycle_timeline(cycling)
    except Exception:
        return (), False, False, ("cycle_timeline_invalid",)
    if not isinstance(discharge, (list, tuple)) or not isinstance(charge, (list, tuple)):
        return (), False, False, ("capacity_arrays_not_sequences",)
    if raw_count < LANDMARK_COORDINATE or len(cycle_stop_ns) < LANDMARK_COORDINATE:
        failures.append("prefix_positions_or_timestamps_incomplete")
    rows: list[dict[str, Any]] = []
    for index in range(min(LANDMARK_COORDINATE, raw_count, len(cycle_stop_ns))):
        if not _positive(discharge[index]):
            failures.append(f"discharge_capacity_invalid_at_{index + 1}")
            continue
        if not _positive(charge[index]):
            failures.append(f"charge_capacity_invalid_at_{index + 1}")
            continue
        if index >= len(starts) or index >= len(stops):
            failures.append(f"discharge_timestamp_missing_at_{index + 1}")
            continue
        rows.append({
            "coordinate": index + 1,
            "discharge_capacity_Ah": float(discharge[index]),
            "charge_capacity_Ah": float(charge[index]),
            "discharge_start": starts[index],
            "discharge_stop": stops[index],
        })
    complete = not failures and len(rows) == LANDMARK_COORDINATE
    reference_complete = complete and all(row["coordinate"] <= 10 for row in rows[:10])
    return tuple(rows), complete, reference_complete, tuple(failures)


def _collapse_mapped_observations(observations: tuple[Any, ...]) -> tuple[CapacityObservation, ...]:
    """Keep the chronologically last valid RPT at a duplicated mapped cycle.

    The raw rule maps by documented cycle position.  Multiple RPT records can
    share that position; keeping the last chronological observation prevents
    a non-unique coordinate from entering the interval scorer and is recorded
    as a source-process diagnostic, not a new endpoint definition.
    """
    by_coordinate: dict[int, Any] = {}
    for item in observations:
        if item.mapped_cycle <= 0:
            continue
        by_coordinate[int(item.mapped_cycle)] = item
    return tuple(CapacityObservation(coordinate=coordinate, capacity_Ah=float(by_coordinate[coordinate].capacity_ah)) for coordinate in sorted(by_coordinate))


def load_isu_development_input(
    cycling_archive_path: str | Path,
    rpt_archive_path: str | Path,
    *,
    expected_identity_count: int = EXPECTED_ITT_CELL_COUNT,
    raw_chunk_size: int = 8 * 1024 * 1024,
    max_projected_bytes: int = 64 * 1024 * 1024,
    progress: Callable[[int, int], None] | None = None,
) -> IsuDevelopmentInput:
    records: list[IsuCellSeries] = []
    cycling_bytes = 0
    rpt_bytes = 0
    duplicate_mapped_cycles = 0
    precycling_rpt_count = 0
    with zipfile.ZipFile(cycling_archive_path, mode="r") as cycling_archive, zipfile.ZipFile(rpt_archive_path, mode="r") as rpt_archive:
        cycling_members = _json_member_map(cycling_archive)
        rpt_members = _json_member_map(rpt_archive)
        if set(cycling_members) != set(rpt_members) or len(cycling_members) != expected_identity_count:
            raise IsuA35R1CandidateError("ISU paired identities drifted from the locked count")
        for ordinal, identity in enumerate(sorted(cycling_members), start=1):
            cycling, cycling_stats = _project_member(cycling_archive, cycling_members[identity], selected_fields=CYCLING_SELECTED_FIELDS, required_fields=CYCLING_REQUIRED_FIELDS, raw_chunk_size=raw_chunk_size, max_projected_bytes=max_projected_bytes)
            rpt, rpt_stats = _project_member(rpt_archive, rpt_members[identity], selected_fields=RPT_SELECTED_FIELDS, required_fields=RPT_REQUIRED_FIELDS, raw_chunk_size=raw_chunk_size, max_projected_bytes=max_projected_bytes)
            cycling_full = dict(cycling)
            rpt_full = dict(rpt)
            for field in CYCLING_REQUIRED_FIELDS - set(cycling_full):
                cycling_full[field] = None
            for field in RPT_REQUIRED_FIELDS - set(rpt_full):
                rpt_full[field] = None
            prefix_rows, prefix_complete, reference_complete, failures = _prefix_from_cycling(cycling_full)
            try:
                cycling_mapping = _require_mapping(cycling_full, context="cycling payload")
                rpt_mapping = _require_mapping(rpt_full, context="RPT payload")
                cycle_stop_ns, _, _, raw_cycle_count = _cycle_timeline(cycling_mapping)
                mapped, skipped = _mapped_rpt_observations(rpt_mapping, cycle_stop_ns=cycle_stop_ns, raw_cycle_count=raw_cycle_count)
                mapped_positive = tuple(item for item in mapped if item.mapped_cycle > 0)
                precycling_rpt_count += sum(item.mapped_cycle <= 0 for item in mapped)
                duplicate_mapped_cycles += len(mapped_positive) - len({item.mapped_cycle for item in mapped_positive})
                observations = _collapse_mapped_observations(mapped_positive)
            except Exception as error:
                raise IsuA35R1CandidateError(f"ISU deterministic member contract failed at ordinal {ordinal}") from error
            records.append(IsuCellSeries(identity, observations, prefix_rows, prefix_complete, reference_complete, ISU_ILCC_QREF_AH if reference_complete else None, skipped, failures))
            cycling_bytes += cycling_stats.raw_source_bytes_read
            rpt_bytes += rpt_stats.raw_source_bytes_read
            if progress is not None:
                progress(ordinal, expected_identity_count)
    return IsuDevelopmentInput(tuple(records), {"cycling_raw_member_bytes_read": cycling_bytes, "rpt_raw_member_bytes_read": rpt_bytes, "duplicate_mapped_cycle_count": duplicate_mapped_cycles, "precycling_rpt_count": precycling_rpt_count})


def recertify_isu_development_input(source: IsuDevelopmentInput, *, pseudonym_key: bytes) -> IsuRecertificationResult:
    if len(source.cells) != EXPECTED_ITT_CELL_COUNT or len({cell.physical_cell_id for cell in source.cells}) != EXPECTED_ITT_CELL_COUNT:
        raise IsuA35R1CandidateError("ISU ITT identity conservation failed")
    prefixes: list[dict[str, Any]] = []
    endpoint_rows: list[dict[str, Any]] = []
    endpoint_objects: list[dict[str, LeftTruncatedEndpoint]] = []
    all_rows: list[dict[str, LeftTruncatedEndpoint]] = []
    gaps: list[int] = []
    for cell in source.cells:
        key = _pseudonym(pseudonym_key, cell.physical_cell_id)
        prefix = {"schema_version": "lifetwin.isu_a35r1.prefix.v0.1", "source_family_id": SOURCE_FAMILY_ID, "anonymous_cell_key": key, "landmark_coordinate": LANDMARK_COORDINATE, "measurement_class": MEASUREMENT_CLASS, "coordinate_class": COORDINATE_CLASS, "prefix_semantic_qc_pass": not cell.prefix_failure_codes, "prefix_semantic_failure_codes": list(cell.prefix_failure_codes), "prefix_exact_positions_1_through_100_complete": cell.prefix_complete, "reference_exact_positions_1_through_10_complete": cell.reference_complete, "reference_capacity_Ah": cell.reference_capacity_Ah, "prefix_observations": list(cell.prefix_rows), "maximum_exported_coordinate": max((int(row["coordinate"]) for row in cell.prefix_rows), default=None), "post_p100_fields_exported": False, "plain_cell_identity_exported": False}
        prefixes.append(prefix)
        variants = derive_standard_variants(cell.observations, source_family_id=SOURCE_FAMILY_ID, anonymous_cell_key=key, landmark_mode=SPARSE_RPT_EXACT_OR_BRACKET, semantic_qc_pass=not cell.prefix_failure_codes, prefix_complete=cell.prefix_complete, reference_complete=cell.reference_complete, reference_capacity_Ah=cell.reference_capacity_Ah, landmark_coordinate=LANDMARK_COORDINATE, event_search_start_coordinate=1)
        endpoint_objects.append(variants)
        all_rows.extend(variants.values())
        endpoint_rows.extend(item.to_dict() for item in variants.values())
        coordinates = [item.coordinate for item in cell.observations]
        gaps.extend(right - left for left, right in zip(coordinates, coordinates[1:]) if right > left)
    flows = aggregate_standard_variant_flows(endpoint_objects, expected_source_family_id=SOURCE_FAMILY_ID)
    primary = flows["primary_80"]
    primary_support = primary["terminal_reason_counts"]["at_risk"] >= 25 and primary["interval_event"] >= 25
    widths = [row.event_interval_width for row in all_rows if row.endpoint_variant_id == "primary_80" and row.event_interval_width is not None]
    aggregate = {"schema_version": "lifetwin.isu_a35r1.aggregate.v0.1", "run_id": RUN_ID, "source_family_id": SOURCE_FAMILY_ID, "evidence_role": "post_result_mechanical_development_recertification_not_confirmation", "estimand": "observation_defined_capacity_threshold_crossing_interval_with_sparse_delayed_entry", "ITT_physical_cell_count": EXPECTED_ITT_CELL_COUNT, "endpoint_row_count": len(endpoint_rows), "prefix_record_count": len(prefixes), "standard_variant_ids": list(VARIANT_IDS), "variant_flows": flows, "primary_support_gate": {"minimum_at_risk": 25, "minimum_interval_events": 25, "observed_at_risk": int(primary["terminal_reason_counts"]["at_risk"]), "observed_interval_events": int(primary["interval_event"]), "observed_right_censored": int(primary["right_censored"]), "scientific_support_gate_status": "passed_support_gate" if primary_support else "failed_support_gate"}, "measurement_class": MEASUREMENT_CLASS, "coordinate_class": COORDINATE_CLASS, "reference_capacity_Ah": ISU_ILCC_QREF_AH, "reference_rule": "frozen_official_rated_0p25_Ah", "inspection_process_diagnostics": {"planned_schedule_provenance": "not_established_by_candidate_adapter", "coarsening_at_random_assumption_empirically_proven": False, "common_schedule_sensitivity_executed": False, "interval_width_median": float(median(widths)) if widths else None, "interval_width_q90": None, "interval_width_max": max(widths) if widths else None, "mapped_RPT_gap_diagnostic": {"median": float(median(gaps)) if gaps else None, "max": max(gaps) if gaps else None}, "duplicate_mapped_cycle_count": source.stream_counts["duplicate_mapped_cycle_count"], "precycling_rpt_count": source.stream_counts["precycling_rpt_count"], "post_p100_schedule_used_as_prediction_feature": False}, "support_pass_equals_measurement_comparability": False, "analysis_eligible_comparable_family_increment": 0, "model_ready_family_increment": 0, "holdout_family_increment": 0, "model_performance_evidence": False, "training_authorized": False, "prediction_commitment_authorized": False, "holdout_scoring_authorized": False}
    return IsuRecertificationResult(tuple(prefixes), tuple(endpoint_rows), tuple(endpoint_objects), aggregate)

