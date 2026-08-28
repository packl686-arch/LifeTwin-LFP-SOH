"""A50R2 capacity-only Stanford observation qualification.

This is the forward correction after A50R1's strict complete-record
sensitivity.  Only the discharge-capacity field determines whether a recorded
observation enters the observation-index endpoint.  Other channels are
reported as QC metadata and cannot silently delete a capacity observation.
"""

from __future__ import annotations

import math
from collections import Counter
from pathlib import Path
from statistics import median
from typing import Callable
from zipfile import BadZipFile, ZipFile

from lifetwin.data.interval_endpoint_left_truncation_a30 import (
    CapacityObservationA30,
    aggregate_endpoint_flow_a30,
    derive_interval_endpoint_a30,
)
from lifetwin.data.stanford_numeric_interval_a30 import (
    ENDPOINT_VARIANTS_A30,
    EXPECTED_MEMBER_COUNT_A30,
    EXPECTED_NOMINAL_CAPACITY_AH,
    _anonymous_hash,
    _prefix_features,
)
from lifetwin.data.stanford_numeric_interval_a50r1 import (
    _restricted_load,
    _numeric_list,
)


SOURCE_FAMILY_ID_A50R2 = "STANFORD_PROCESSED_SELECTED_181"
EVIDENCE_ROLE_A50R2 = "post_a30_development_only_capacity_only_sensitivity"
COORDINATE_CLASS_A50R2 = "BatteryLife_v11_processed_valid_discharge_observation_index"
MEASUREMENT_CLASS_A50R2 = (
    "standardized_aging_discharge_capacity_per_valid_recorded_observation"
)
SALT_A50R2 = "lifetwin-v2.1-a50r2-stanford-processed-181"
NONCAPACITY_FIELDS_A50R2 = (
    "current_in_A",
    "voltage_in_V",
    "charge_capacity_in_Ah",
    "time_in_s",
    "temperature_in_C",
    "internal_resistance_in_ohm",
)


class StanfordNumericIntervalA50R2Error(ValueError):
    pass


def _capacity_observation(record: object) -> tuple[float | None, dict[str, int]]:
    if not isinstance(record, dict):
        raise StanfordNumericIntervalA50R2Error("cycle_data element is not a mapping")
    discharge, error = _numeric_list(record.get("discharge_capacity_in_Ah"))
    invalid = Counter()
    if error is not None:
        invalid[f"discharge_capacity_in_Ah::{error}"] += 1
        capacity = None
    else:
        assert discharge is not None
        capacity = max(discharge)
        if capacity <= 0.0:
            invalid["discharge_capacity_in_Ah::nonpositive_or_invalid_maximum"] += 1
            capacity = None
        elif capacity / EXPECTED_NOMINAL_CAPACITY_AH > 2.0:
            invalid["discharge_capacity_in_Ah::unit_scale_above_2x_nominal"] += 1
            capacity = None
    for key in NONCAPACITY_FIELDS_A50R2:
        if key not in record:
            invalid[f"noncapacity::{key}::missing"] += 1
            continue
        values, value_error = _numeric_list(record[key])
        if value_error is not None:
            invalid[f"noncapacity::{key}::{value_error}"] += 1
        elif values is not None and key == "time_in_s" and values[-1] <= values[0]:
            invalid["noncapacity::time_in_s::nonpositive_span"] += 1
    return capacity, dict(invalid)


def _member(root: dict[str, object]) -> dict[str, object]:
    raw_cell_id = root.get("cell_id")
    if not isinstance(raw_cell_id, str) or not raw_cell_id.strip():
        raise StanfordNumericIntervalA50R2Error("cell_id invalid")
    nominal = root.get("nominal_capacity_in_Ah")
    if (
        isinstance(nominal, bool)
        or not isinstance(nominal, (int, float))
        or float(nominal) != EXPECTED_NOMINAL_CAPACITY_AH
    ):
        raise StanfordNumericIntervalA50R2Error("nominal capacity contract failed")
    spent = root.get("already_spent_cycles")
    if (
        isinstance(spent, bool)
        or not isinstance(spent, (int, float))
        or not math.isfinite(float(spent))
        or float(spent) < 0
        or float(spent) % 1
    ):
        raise StanfordNumericIntervalA50R2Error("already_spent_cycles contract failed")
    cycle_data = root.get("cycle_data")
    if not isinstance(cycle_data, list) or not cycle_data:
        raise StanfordNumericIntervalA50R2Error("cycle_data contract failed")
    observations: list[float] = []
    invalid_counts: Counter[str] = Counter()
    for record in cycle_data:
        capacity, codes = _capacity_observation(record)
        invalid_counts.update(codes)
        if capacity is not None:
            observations.append(capacity)
    reference_complete = len(observations) >= 10
    reference = float(median(observations[:10])) if reference_complete else None
    anonymous = _anonymous_hash(f"{SALT_A50R2}:{raw_cell_id}")
    prefix = None
    if reference is not None and len(observations) >= 100:
        normalized = [value / reference for value in observations[:100]]
        prefix = {
            "anonymous_cell_hash": anonymous,
            "source_family_id": SOURCE_FAMILY_ID_A50R2,
            "evidence_role": EVIDENCE_ROLE_A50R2,
            "coordinate_class": COORDINATE_CLASS_A50R2,
            "landmark_position": 100,
            "reference_capacity_Ah": reference,
            "normalized_capacity_positions_1_to_100": normalized,
            "frozen_early_features": _prefix_features(normalized),
        }
    endpoint_observations = [
        CapacityObservationA30(index, value)
        for index, value in enumerate(observations, start=1)
    ]
    outcomes = tuple(
        derive_interval_endpoint_a30(
            endpoint_observations,
            endpoint_id=endpoint_id,
            semantic_qc_pass=True,
            reference_complete=reference_complete
            if reference_kind == "primary"
            else bool(observations),
            reference_capacity_Ah=reference
            if reference_kind == "primary"
            else EXPECTED_NOMINAL_CAPACITY_AH,
            landmark_coordinate=100,
            threshold_fraction=threshold,
            persistence_required=persistence,
        )
        for endpoint_id, threshold, persistence, reference_kind in ENDPOINT_VARIANTS_A30
    )
    return {
        "anonymous_cell_hash": anonymous,
        "prefix_row": prefix,
        "endpoint_row": {
            "anonymous_cell_hash": anonymous,
            "source_family_id": SOURCE_FAMILY_ID_A50R2,
            "evidence_role": EVIDENCE_ROLE_A50R2,
            "coordinate_class": COORDINATE_CLASS_A50R2,
            "measurement_class": MEASUREMENT_CLASS_A50R2,
            "endpoint_variants": [outcome.to_dict() for outcome in outcomes],
        },
        "endpoint_outcomes": outcomes,
        "valid_count": len(observations),
        "invalid_capacity_record_count": sum(
            value
            for key, value in invalid_counts.items()
            if key.startswith("discharge_capacity")
        ),
        "invalid_or_missing_noncapacity_field_counts": dict(
            sorted(
                (key, value)
                for key, value in invalid_counts.items()
                if key.startswith("noncapacity")
            )
        ),
        "invalid_capacity_codes": dict(
            sorted(
                (key, value)
                for key, value in invalid_counts.items()
                if key.startswith("discharge_capacity")
            )
        ),
    }


def _quantile(values: list[int], q: float) -> float | None:
    if not values:
        return None
    ordered = sorted(values)
    index = (len(ordered) - 1) * q
    lower, upper = math.floor(index), math.ceil(index)
    if lower == upper:
        return float(ordered[lower])
    return float(ordered[lower] + (ordered[upper] - ordered[lower]) * (index - lower))


def audit_stanford_numeric_interval_a50r2(
    archive_path: str | Path,
    *,
    expected_member_count: int = EXPECTED_MEMBER_COUNT_A30,
    progress_callback: Callable[[int, int, bool], None] | None = None,
) -> dict[str, object]:
    members: list[dict[str, object]] = []
    with ZipFile(Path(archive_path), "r") as archive:
        infos = sorted(
            [
                info
                for info in archive.infolist()
                if not info.is_dir() and info.filename.casefold().endswith(".pkl")
            ],
            key=lambda info: info.filename.casefold(),
        )
        if len(infos) != expected_member_count:
            raise StanfordNumericIntervalA50R2Error("frozen member count drifted")
        for ordinal, info in enumerate(infos, start=1):
            try:
                with archive.open(info, "r") as stream:
                    member = _member(_restricted_load(stream.read()))
            except (BadZipFile, EOFError, OSError, StanfordNumericIntervalA50R2Error):
                if progress_callback:
                    progress_callback(ordinal, len(infos), False)
                raise
            members.append(member)
            if progress_callback:
                progress_callback(ordinal, len(infos), True)
    hashes = [str(member["anonymous_cell_hash"]) for member in members]
    if len(hashes) != len(set(hashes)):
        raise StanfordNumericIntervalA50R2Error("anonymous hashes are not unique")
    flows = {}
    for index, (endpoint_id, *_rest) in enumerate(ENDPOINT_VARIANTS_A30):
        flows[endpoint_id] = aggregate_endpoint_flow_a30(
            member["endpoint_outcomes"][index] for member in members
        )
    primary = flows[ENDPOINT_VARIANTS_A30[0][0]]
    valid_counts = [int(member["valid_count"]) for member in members]
    capacity_invalid = Counter(
        code
        for member in members
        for code, count in member["invalid_capacity_codes"].items()
        for _ in range(count)
    )
    noncapacity_invalid = Counter(
        code
        for member in members
        for code, count in member["invalid_or_missing_noncapacity_field_counts"].items()
        for _ in range(count)
    )
    return {
        "aggregate": {
            "computation_status": "completed",
            "expected_member_count": expected_member_count,
            "completed_member_count": len(members),
            "prefix_release_row_count": sum(
                member["prefix_row"] is not None for member in members
            ),
            "endpoint_release_row_count": len(members),
            "valid_discharge_observation_count": {
                "min": min(valid_counts),
                "median": float(median(valid_counts)),
                "q10": _quantile(valid_counts, 0.10),
                "q90": _quantile(valid_counts, 0.90),
                "max": max(valid_counts),
            },
            "invalid_capacity_record_code_counts": dict(
                sorted(capacity_invalid.items())
            ),
            "noncapacity_field_qc_issue_counts_not_used_for_capacity_exclusion": dict(
                sorted(noncapacity_invalid.items())
            ),
            "members_with_invalid_capacity_records": sum(
                member["invalid_capacity_record_count"] > 0 for member in members
            ),
            "reference_incomplete_member_count": sum(
                member["valid_count"] < 10 for member in members
            ),
            "variant_flows": flows,
            "support_qualified_provisional_development_increment": int(
                primary["terminal_reason_counts"]["at_risk"] >= 25
                and primary["interval_event"] >= 25
            ),
            "analysis_eligible_comparable_development_increment": 0,
            "model_ready_family_increment": 0,
            "holdout_family_increment": 0,
            "measurement_comparability_status": "blocked_observation_sequence_not_physical_cycle_and_schedule_unestablished",
            "optional_temperature_is_covariate_missingness_not_member_failure": True,
            "noncapacity_fields_do_not_change_valid_capacity_observation_sequence": True,
            "third_party_split_labels_used": False,
            "training_or_model_selection_performed": False,
            "holdout_input_truth_or_score_accessed": False,
            "tests_or_hashes_equal_scientific_support": False,
        },
        "prefix_rows": [
            member["prefix_row"]
            for member in members
            if member["prefix_row"] is not None
        ],
        "endpoint_rows": [member["endpoint_row"] for member in members],
        "raw_member_paths_or_cell_ids_exported": False,
        "individual_capacity_or_endpoint_rows_exported": True,
        "prefix_and_endpoint_outputs_physically_separate_required": True,
    }
