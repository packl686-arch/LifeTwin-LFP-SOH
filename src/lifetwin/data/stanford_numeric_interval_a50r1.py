"""A50R1 fast, restricted Stanford numeric audit.

The immutable A26 static audit established that the pinned archive contains no
object-reconstruction opcodes.  A50R1 therefore uses a restricted built-in
Pickle reader (``find_class`` always fails) for throughput, while retaining the
same outcome-free position-level missingness contract as A50.  It is not a
general Pickle deserializer and never reads third-party split labels.
"""

from __future__ import annotations

import io
import math
import pickle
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


SOURCE_FAMILY_ID_A50R1 = "STANFORD_PROCESSED_SELECTED_181"
EVIDENCE_ROLE_A50R1 = "post_a30_development_only_optional_missingness_sensitivity"
COORDINATE_CLASS_A50R1 = "BatteryLife_v11_processed_valid_discharge_observation_index"
MEASUREMENT_CLASS_A50R1 = (
    "standardized_aging_discharge_capacity_per_valid_recorded_observation"
)
SALT_A50R1 = "lifetwin-v2.1-a50r1-stanford-processed-181"
REQUIRED_ARRAY_KEYS_A50R1 = (
    "current_in_A",
    "voltage_in_V",
    "charge_capacity_in_Ah",
    "discharge_capacity_in_Ah",
    "time_in_s",
)
OPTIONAL_ARRAY_KEYS_A50R1 = ("temperature_in_C", "internal_resistance_in_ohm")


class StanfordNumericIntervalA50R1Error(ValueError):
    pass


class _RestrictedUnpickler(pickle.Unpickler):
    def find_class(self, module: str, name: str):
        raise StanfordNumericIntervalA50R1Error(
            f"GLOBAL/object reconstruction is forbidden: {module}.{name}"
        )


def _restricted_load(raw: bytes) -> dict[str, object]:
    try:
        value = _RestrictedUnpickler(io.BytesIO(raw)).load()
    except (pickle.UnpicklingError, EOFError, AttributeError) as exc:
        raise StanfordNumericIntervalA50R1Error(
            "restricted Pickle load failed"
        ) from exc
    if not isinstance(value, dict):
        raise StanfordNumericIntervalA50R1Error("root is not a mapping")
    return value


def _numeric_list(value: object) -> tuple[list[float] | None, str | None]:
    if not isinstance(value, list) or not value:
        return None, "missing_or_not_list"
    if any(
        isinstance(item, bool) or not isinstance(item, (int, float)) for item in value
    ):
        return None, "nonfinite_boolean_or_nonnumeric"
    values = [float(item) for item in value]
    if not all(math.isfinite(item) for item in values):
        return None, "nonfinite_boolean_or_nonnumeric"
    return values, None


def _record(
    record: object,
) -> tuple[float | None, int | None, tuple[str, ...], tuple[str, ...]]:
    if not isinstance(record, dict):
        return None, None, ("record::not_mapping",), ()
    invalid: set[str] = set()
    optional_missing: set[str] = set()
    arrays: dict[str, list[float]] = {}
    for key in REQUIRED_ARRAY_KEYS_A50R1:
        values, error = _numeric_list(record.get(key))
        if error is not None:
            invalid.add(f"{key}::{error}")
        else:
            assert values is not None
            arrays[key] = values
    lengths = {len(values) for values in arrays.values()}
    if len(arrays) != len(REQUIRED_ARRAY_KEYS_A50R1):
        invalid.add("required_arrays::invalid_or_missing")
    elif len(lengths) != 1:
        invalid.add("required_arrays::length_mismatch")
    elif next(iter(lengths)) < 2:
        invalid.add("required_arrays::length_below_2")
    time = arrays.get("time_in_s")
    if time is not None:
        if any(right < left for left, right in zip(time, time[1:])):
            invalid.add("time_in_s::decrease")
        if time[-1] <= time[0]:
            invalid.add("time_in_s::nonpositive_span")
    for key in ("charge_capacity_in_Ah", "discharge_capacity_in_Ah"):
        values = arrays.get(key)
        if values is not None and any(value < 0.0 for value in values):
            invalid.add(f"{key}::negative_value")
    discharge = arrays.get("discharge_capacity_in_Ah")
    capacity = None
    if discharge:
        capacity = max(discharge)
        if capacity <= 0.0:
            invalid.add("discharge_capacity_in_Ah::nonpositive_or_invalid_maximum")
        if capacity / EXPECTED_NOMINAL_CAPACITY_AH > 2.0:
            invalid.add("discharge_capacity_in_Ah::unit_scale_above_2x_nominal")
    else:
        invalid.add("discharge_capacity_in_Ah::nonpositive_or_invalid_maximum")
    cycle_number = record.get("cycle_number")
    if (
        isinstance(cycle_number, bool)
        or not isinstance(cycle_number, (int, float))
        or not math.isfinite(float(cycle_number))
        or float(cycle_number) % 1
    ):
        cycle_number_int = None
        optional_missing.add("cycle_number::invalid_or_missing")
    else:
        cycle_number_int = int(cycle_number)
    for key in OPTIONAL_ARRAY_KEYS_A50R1:
        values, error = _numeric_list(record.get(key))
        if error is not None:
            optional_missing.add(f"{key}::{error}")
        elif (
            values is not None
            and arrays
            and len(values) != next(iter(lengths), len(values))
        ):
            optional_missing.add(f"{key}::length_mismatch")
    return (
        (capacity if not invalid else None),
        cycle_number_int,
        tuple(sorted(invalid)),
        tuple(sorted(optional_missing)),
    )


def _member(root: dict[str, object]) -> dict[str, object]:
    raw_cell_id = root.get("cell_id")
    if not isinstance(raw_cell_id, str) or not raw_cell_id.strip():
        raise StanfordNumericIntervalA50R1Error("cell_id invalid")
    nominal = root.get("nominal_capacity_in_Ah")
    if (
        isinstance(nominal, bool)
        or not isinstance(nominal, (int, float))
        or float(nominal) != EXPECTED_NOMINAL_CAPACITY_AH
    ):
        raise StanfordNumericIntervalA50R1Error("nominal capacity contract failed")
    spent = root.get("already_spent_cycles")
    if (
        isinstance(spent, bool)
        or not isinstance(spent, (int, float))
        or not math.isfinite(float(spent))
        or float(spent) < 0
        or float(spent) % 1
    ):
        raise StanfordNumericIntervalA50R1Error("already_spent_cycles contract failed")
    cycle_data = root.get("cycle_data")
    if (
        not isinstance(cycle_data, list)
        or not cycle_data
        or any(not isinstance(record, dict) for record in cycle_data)
    ):
        raise StanfordNumericIntervalA50R1Error("cycle_data contract failed")
    records = [_record(record) for record in cycle_data]
    capacities = tuple(float(item[0]) for item in records if item[0] is not None)
    invalid = Counter(code for item in records for code in item[2])
    optional = Counter(code for item in records for code in item[3])
    cycle_numbers = [item[1] for item in records if item[1] is not None]
    reference_complete = len(capacities) >= 10
    reference = float(median(capacities[:10])) if reference_complete else None
    anonymous = _anonymous_hash(f"{SALT_A50R1}:{raw_cell_id}")
    prefix = None
    if reference is not None and len(capacities) >= 100:
        normalized = [value / reference for value in capacities[:100]]
        prefix = {
            "anonymous_cell_hash": anonymous,
            "source_family_id": SOURCE_FAMILY_ID_A50R1,
            "evidence_role": EVIDENCE_ROLE_A50R1,
            "coordinate_class": COORDINATE_CLASS_A50R1,
            "landmark_position": 100,
            "reference_capacity_Ah": reference,
            "normalized_capacity_positions_1_to_100": normalized,
            "frozen_early_features": _prefix_features(normalized),
        }
    observations = [
        CapacityObservationA30(index, value)
        for index, value in enumerate(capacities, start=1)
    ]
    outcomes = tuple(
        derive_interval_endpoint_a30(
            observations,
            endpoint_id=endpoint_id,
            semantic_qc_pass=True,
            reference_complete=reference_complete
            if reference_kind == "primary"
            else bool(capacities),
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
            "source_family_id": SOURCE_FAMILY_ID_A50R1,
            "evidence_role": EVIDENCE_ROLE_A50R1,
            "coordinate_class": COORDINATE_CLASS_A50R1,
            "measurement_class": MEASUREMENT_CLASS_A50R1,
            "endpoint_variants": [outcome.to_dict() for outcome in outcomes],
        },
        "endpoint_outcomes": outcomes,
        "valid_count": len(capacities),
        "invalid_count": len(records) - len(capacities),
        "invalid_codes": dict(sorted(invalid.items())),
        "optional_missing_count": sum(bool(item[3]) for item in records),
        "optional_codes": dict(sorted(optional.items())),
        "cycle_invalid_count": len(records) - len(cycle_numbers),
        "cycle_duplicate_count": len(cycle_numbers) - len(set(cycle_numbers)),
        "cycle_decrease_count": sum(
            right < left for left, right in zip(cycle_numbers, cycle_numbers[1:])
        ),
        "cycle_gap_count": sum(
            right - left > 1 for left, right in zip(cycle_numbers, cycle_numbers[1:])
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


def audit_stanford_numeric_interval_a50r1(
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
            raise StanfordNumericIntervalA50R1Error("frozen member count drifted")
        for ordinal, info in enumerate(infos, start=1):
            try:
                with archive.open(info, "r") as stream:
                    member = _member(_restricted_load(stream.read()))
            except (BadZipFile, EOFError, OSError, StanfordNumericIntervalA50R1Error):
                if progress_callback:
                    progress_callback(ordinal, len(infos), False)
                raise
            members.append(member)
            if progress_callback:
                progress_callback(ordinal, len(infos), True)
    hashes = [str(member["anonymous_cell_hash"]) for member in members]
    if len(hashes) != len(set(hashes)):
        raise StanfordNumericIntervalA50R1Error("anonymous hashes are not unique")
    flows = {}
    for index, (endpoint_id, *_rest) in enumerate(ENDPOINT_VARIANTS_A30):
        flows[endpoint_id] = aggregate_endpoint_flow_a30(
            member["endpoint_outcomes"][index] for member in members
        )
    primary = flows[ENDPOINT_VARIANTS_A30[0][0]]
    valid_counts = [int(member["valid_count"]) for member in members]
    aggregate = {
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
        "invalid_record_code_counts": dict(
            sorted(
                Counter(
                    code
                    for member in members
                    for code, count in member["invalid_codes"].items()
                    for _ in range(count)
                ).items()
            )
        ),
        "optional_field_missing_or_invalid_record_code_counts": dict(
            sorted(
                Counter(
                    code
                    for member in members
                    for code, count in member["optional_codes"].items()
                    for _ in range(count)
                ).items()
            )
        ),
        "members_with_invalid_capacity_records": sum(
            member["invalid_count"] > 0 for member in members
        ),
        "members_with_optional_field_missing_or_invalid": sum(
            member["optional_missing_count"] > 0 for member in members
        ),
        "reference_incomplete_member_count": sum(
            member["valid_count"] < 10 for member in members
        ),
        "cycle_number_diagnostics": {
            "invalid_count": sum(member["cycle_invalid_count"] for member in members),
            "duplicate_count": sum(
                member["cycle_duplicate_count"] for member in members
            ),
            "decrease_count": sum(member["cycle_decrease_count"] for member in members),
            "forward_gap_count": sum(member["cycle_gap_count"] for member in members),
            "used_to_sort_or_renumber": False,
        },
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
        "third_party_split_labels_used": False,
        "training_or_model_selection_performed": False,
        "holdout_input_truth_or_score_accessed": False,
        "tests_or_hashes_equal_scientific_support": False,
    }
    return {
        "aggregate": aggregate,
        "prefix_rows": [
            member["prefix_row"]
            for member in members
            if member["prefix_row"] is not None
        ],
        "endpoint_rows": [member["endpoint_row"] for member in members],
        "raw_member_paths_or_cell_ids_exported": False,
        "individual_capacity_or_endpoint_rows_exported": False,
        "prefix_and_endpoint_outputs_physically_separate_required": True,
    }
