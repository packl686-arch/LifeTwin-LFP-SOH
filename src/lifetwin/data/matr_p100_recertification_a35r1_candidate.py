"""MATR A35R1 source adapter.

This module is intentionally source-specific and development-only.  It reads
only the BEEP summary prefix (the large ``cycles_interpolated`` payload is never
parsed), preserves the full 135-cell ITT population, and derives the same four
observation-defined delayed-entry endpoint variants used by the effective
A35R1 protocol.  It does not authorize training or holdout scoring.
"""

from __future__ import annotations

from dataclasses import dataclass
import hashlib
import hmac
import json
from pathlib import Path
from statistics import median
from typing import Any, Mapping, Sequence

from lifetwin.data.beep import read_beep_summary
from lifetwin.data.matr_prefix_release import (
    MATR_NOMINAL_CAPACITY_AH,
    _capacities_from_segments,
    _load_expected_cells,
)
from lifetwin.data.multi_source_left_truncation import (
    DENSE_EXACT_P100,
    STANDARD_VARIANTS,
    CapacityObservation,
    LeftTruncatedEndpoint,
    aggregate_standard_variant_flows,
    derive_standard_variants,
)


SOURCE_FAMILY_ID = "MATR_A123_FASTCHARGE"
RUN_ID = "MATR_P100_DELAYED_ENTRY_RECERTIFICATION_V2_1_A35R1_A1"
RUN_BASENAME = "matr35r1a1"
LANDMARK_COORDINATE = 100
EVENT_SEARCH_START_COORDINATE = 1
EXPECTED_ITT_CELL_COUNT = 135
EXPECTED_VARIANT_IDS = tuple(name for name, _threshold, _flag in STANDARD_VARIANTS)
MEASUREMENT_CLASS = "BEEP_summary_discharge_capacity_per_recorded_cycle"
COORDINATE_CLASS = "one_based_concatenated_BEEP_summary_position"


class MatrA35R1CandidateError(ValueError):
    """Raised when the fixed MATR adapter contract is not met."""


@dataclass(frozen=True)
class MatrCellSeries:
    physical_cell_id: str
    observations: tuple[CapacityObservation, ...]
    prefix_failure_codes: tuple[str, ...] = ()
    endpoint_failure_codes: tuple[str, ...] = ()
    protocol_id: str = ""


@dataclass(frozen=True)
class MatrDevelopmentInput:
    cells: tuple[MatrCellSeries, ...]


@dataclass(frozen=True)
class MatrRecertificationResult:
    prefix_records: tuple[dict[str, Any], ...]
    endpoint_records: tuple[dict[str, Any], ...]
    endpoint_objects_by_cell: tuple[dict[str, LeftTruncatedEndpoint], ...]
    aggregate: dict[str, Any]


def _canonical(value: object) -> bytes:
    return (json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n").encode("utf-8")


def derive_reproducible_pseudonym_key(*, protocol_chain_sha256: str, snapshot_manifest_sha256: str, assignment_sha256: str) -> bytes:
    values = (protocol_chain_sha256, snapshot_manifest_sha256, assignment_sha256)
    if any(not isinstance(item, str) or len(item) != 64 or any(c not in "0123456789abcdef" for c in item) for item in values):
        raise MatrA35R1CandidateError("pseudonym inputs must be lowercase SHA-256 values")
    return hashlib.sha256(_canonical({"domain": "lifetwin.matr.a35r1.reproducible_pseudonym.v1", "run_id": RUN_ID, "source_family_id": SOURCE_FAMILY_ID, "protocol": protocol_chain_sha256, "snapshot": snapshot_manifest_sha256, "assignment": assignment_sha256})).digest()


def _pseudonym(key: bytes, physical_id: str) -> str:
    if not isinstance(key, bytes) or len(key) != 32:
        raise MatrA35R1CandidateError("pseudonym key must be 32 bytes")
    if not isinstance(physical_id, str) or not physical_id.strip() or not physical_id.isprintable():
        raise MatrA35R1CandidateError("physical MATR ID is invalid")
    return hmac.new(key, _canonical({"source_family_id": SOURCE_FAMILY_ID, "physical_cell_id": physical_id}), hashlib.sha256).hexdigest()


def load_matr_development_input(source_root: Path, assignment_path: Path) -> MatrDevelopmentInput:
    """Read BEEP summary arrays after the caller has reserved the run."""
    expected = _load_expected_cells(assignment_path)
    if len(expected) != EXPECTED_ITT_CELL_COUNT:
        raise MatrA35R1CandidateError("MATR assignment must contain 135 cells")
    cells: list[MatrCellSeries] = []
    for item in expected:
        segments = []
        for filename in item.source_files:
            path = source_root / filename
            if path.is_symlink() or not path.is_file():
                raise MatrA35R1CandidateError(f"missing or unsafe MATR segment: {filename}")
            # read_beep_summary intentionally stops before cycles_interpolated.
            segments.append(read_beep_summary(path, hash_source=False))
        try:
            capacities = _capacities_from_segments(segments, expected=item)
        except Exception as error:
            raise MatrA35R1CandidateError(f"MATR summary contract failed for {item.physical_cell_id}") from error
        observations = tuple(CapacityObservation(index, float(value)) for index, value in enumerate(capacities, start=1))
        cells.append(MatrCellSeries(item.physical_cell_id, observations, protocol_id=item.protocol_id))
    return MatrDevelopmentInput(tuple(cells))


def _prefix_record(cell: MatrCellSeries, *, key: str) -> dict[str, Any]:
    observations = [item for item in cell.observations if item.coordinate <= LANDMARK_COORDINATE]
    by_position = {item.coordinate: float(item.capacity_Ah) for item in observations}
    complete = not cell.prefix_failure_codes and set(by_position) == set(range(1, LANDMARK_COORDINATE + 1))
    reference_complete = complete and all(position in by_position for position in range(1, 11))
    reference = median(by_position[position] for position in range(1, 11)) if reference_complete else None
    record = {
        "schema_version": "lifetwin.matr_a35r1.prefix.v0.1",
        "source_family_id": SOURCE_FAMILY_ID,
        "anonymous_cell_key": key,
        "landmark_coordinate": LANDMARK_COORDINATE,
        "measurement_class": MEASUREMENT_CLASS,
        "coordinate_class": COORDINATE_CLASS,
        "prefix_semantic_qc_pass": not cell.prefix_failure_codes,
        "prefix_semantic_failure_codes": list(cell.prefix_failure_codes),
        "prefix_exact_positions_1_through_100_complete": complete,
        "reference_exact_positions_1_through_10_complete": reference_complete,
        "reference_capacity_Ah": float(reference) if reference is not None else None,
        "prefix_observations": [{"coordinate": item.coordinate, "capacity_Ah": float(item.capacity_Ah)} for item in observations],
        "maximum_exported_coordinate": max(by_position, default=None),
        "plain_cell_identity_exported": False,
        "post_p100_fields_exported": False,
    }
    if any(item["coordinate"] > LANDMARK_COORDINATE for item in record["prefix_observations"]):
        raise MatrA35R1CandidateError("prefix contains a post-p100 observation")
    return record


def recertify_matr_development_input(source: MatrDevelopmentInput, *, pseudonym_key: bytes) -> MatrRecertificationResult:
    if len(source.cells) != EXPECTED_ITT_CELL_COUNT or len({cell.physical_cell_id for cell in source.cells}) != EXPECTED_ITT_CELL_COUNT:
        raise MatrA35R1CandidateError("MATR ITT identity conservation failed")
    prefixes: list[dict[str, Any]] = []
    endpoints: list[dict[str, LeftTruncatedEndpoint]] = []
    visits: list[int] = []
    gaps: list[int] = []
    for cell in source.cells:
        key = _pseudonym(pseudonym_key, cell.physical_cell_id)
        prefix = _prefix_record(cell, key=key)
        prefixes.append(prefix)
        prefix_complete = bool(prefix["prefix_exact_positions_1_through_100_complete"])
        reference_complete = bool(prefix["reference_exact_positions_1_through_10_complete"])
        variants = derive_standard_variants(cell.observations, source_family_id=SOURCE_FAMILY_ID, anonymous_cell_key=key, landmark_mode=DENSE_EXACT_P100, semantic_qc_pass=not cell.endpoint_failure_codes, prefix_complete=prefix_complete, reference_complete=reference_complete, reference_capacity_Ah=prefix["reference_capacity_Ah"], landmark_coordinate=LANDMARK_COORDINATE, event_search_start_coordinate=EVENT_SEARCH_START_COORDINATE)
        endpoints.append(variants)
        visits.append(len(cell.observations))
        coords = [item.coordinate for item in cell.observations if item.coordinate > LANDMARK_COORDINATE]
        gaps.extend(right - left for left, right in zip([LANDMARK_COORDINATE, *coords], [*coords]) if right > left)
    prefixes.sort(key=lambda item: item["anonymous_cell_key"])
    endpoints.sort(key=lambda row: next(iter(row.values())).anonymous_cell_key)
    flows = aggregate_standard_variant_flows(endpoints, expected_source_family_id=SOURCE_FAMILY_ID)
    endpoint_records = tuple(endpoint.to_dict() for row in endpoints for name in EXPECTED_VARIANT_IDS for endpoint in (row[name],))
    primary = flows["primary_80"]
    aggregate = {
        "schema_version": "lifetwin.matr_a35r1.aggregate.v0.1",
        "run_id": RUN_ID,
        "source_family_id": SOURCE_FAMILY_ID,
        "evidence_role": "post_result_mechanical_development_recertification_not_confirmation",
        "ITT_physical_cell_count": EXPECTED_ITT_CELL_COUNT,
        "endpoint_row_count": len(endpoint_records),
        "prefix_record_count": len(prefixes),
        "standard_variant_ids": list(EXPECTED_VARIANT_IDS),
        "variant_flows": flows,
        "primary_support_gate": {
            "minimum_at_risk": 25,
            "minimum_interval_events": 25,
            "observed_at_risk": int(primary["terminal_reason_counts"]["at_risk"]),
            "observed_interval_events": int(primary["interval_event"]),
            "scientific_support_gate_status": "passed_support_gate" if int(primary["terminal_reason_counts"]["at_risk"]) >= 25 and int(primary["interval_event"]) >= 25 else "failed_support_gate",
        },
        "measurement_class": MEASUREMENT_CLASS,
        "coordinate_class": COORDINATE_CLASS,
        "reference_capacity_Ah": MATR_NOMINAL_CAPACITY_AH,
        "reference_rule": "frozen_nominal_1p1_Ah",
        "inspection_process_diagnostics": {
            "planned_schedule_provenance": "not_established_by_candidate_adapter",
            "coarsening_at_random_assumption_empirically_proven": False,
            "qualified_visit_count_distribution": {"min": min(visits), "max": max(visits), "median": median(visits)},
            "post_p100_gap_distribution": {"min": min(gaps) if gaps else None, "max": max(gaps) if gaps else None, "median": median(gaps) if gaps else None},
            "common_schedule_sensitivity_executed": False,
            "post_p100_schedule_used_as_prediction_feature": False,
            "protocol_ids_are_within_one_source_family": True,
        },
        "pseudonymization_domain": "lifetwin.matr.a35r1.reproducible_pseudonym.v1",
        "pseudonym_key_sha256": hashlib.sha256(pseudonym_key).hexdigest(),
        "plain_cell_identity_exported": False,
        "support_pass_equals_measurement_comparability": False,
        "analysis_eligible_comparable_family_increment": 0,
        "model_ready_family_increment": 0,
        "training_authorized": False,
        "prediction_commitment_authorized": False,
        "holdout_scoring_authorized": False,
        "candidate_implementation_is_model_performance_evidence": False,
    }
    return MatrRecertificationResult(tuple(prefixes), endpoint_records, tuple(endpoints), aggregate)


def prefix_jsonl_bytes(records: Sequence[Mapping[str, Any]]) -> bytes:
    return b"".join(_canonical(record) for record in records)
