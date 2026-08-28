"""Post-A30 Stanford numeric audit with position-level missing-capacity handling.

This module is intentionally a development-only correction.  It never uses the
third-party BatteryLife split labels and it does not deserialize Pickle objects.
The coordinate is the one-based index of valid discharge observations, not a
physical cycle number.  Invalid records are retained in the audit ledger but do
not silently erase an otherwise usable cell; the prefix is built from the first
100 valid observations only, while endpoint construction is kept separate.
"""

from __future__ import annotations

import math
from collections import Counter
from dataclasses import dataclass
from pathlib import Path, PurePosixPath
from statistics import median
from typing import Callable
from zipfile import BadZipFile, ZipFile

from lifetwin.data.interval_endpoint_left_truncation_a30 import (
    CapacityObservationA30,
    IntervalEndpointA30,
    aggregate_endpoint_flow_a30,
    derive_interval_endpoint_a30,
)
from lifetwin.data.stanford_numeric_interval_a30 import (
    ENDPOINT_VARIANTS_A30,
    EXPECTED_MEMBER_COUNT_A30,
    EXPECTED_NOMINAL_CAPACITY_AH,
    FEATURE_COLUMNS_A30,
    _container,
    _exact_integer,
    _exact_nonnegative_integer,
    _list_summary,
    _ParsedPickleA30,
    _RefA30,
    _prefix_features,
    _anonymous_hash,
    parse_pickle_numeric_stream_a30,
)


SOURCE_FAMILY_ID_A50 = "STANFORD_PROCESSED_SELECTED_181"
EVIDENCE_ROLE_A50 = "post_a30_development_only_optional_missingness_sensitivity"
COORDINATE_CLASS_A50 = "BatteryLife_v11_processed_valid_discharge_observation_index"
MEASUREMENT_CLASS_A50 = (
    "BatteryLife_v11_processed_standardized_aging_discharge_capacity_per_valid_"
    "recorded_observation"
)
ANONYMIZATION_SALT_A50 = "lifetwin-v2.1-a50-stanford-processed-181"
REQUIRED_ARRAY_KEYS_A50 = (
    "current_in_A",
    "voltage_in_V",
    "charge_capacity_in_Ah",
    "discharge_capacity_in_Ah",
    "time_in_s",
)
OPTIONAL_ARRAY_KEYS_A50 = (
    "temperature_in_C",
    "internal_resistance_in_ohm",
)
ENDPOINT_VARIANTS_A50 = ENDPOINT_VARIANTS_A30


class StanfordNumericIntervalA50Error(ValueError):
    """Raised when the A50 contract cannot be interpreted fail closed."""


@dataclass(frozen=True, slots=True)
class _RecordA50:
    capacity_Ah: float | None
    cycle_number: int | None
    invalid_codes: tuple[str, ...]
    optional_missing_codes: tuple[str, ...]


@dataclass(frozen=True, slots=True)
class _MemberA50:
    raw_cell_id: str
    anonymous_cell_hash: str
    already_spent_cycles: int
    valid_capacities_Ah: tuple[float, ...]
    invalid_record_count: int
    invalid_record_code_counts: dict[str, int]
    optional_missing_count: int
    optional_missing_code_counts: dict[str, int]
    cycle_number_invalid_count: int
    cycle_number_duplicate_count: int
    cycle_number_decrease_count: int
    cycle_number_forward_gap_count: int
    reference_complete: bool
    reference_capacity_Ah: float | None
    prefix_row: dict[str, object] | None
    endpoint_row: dict[str, object]
    endpoint_outcomes: tuple[IntervalEndpointA30, ...]


def _finite_real_list(value: object, key: str, containers: dict[int, object]):
    summary = _list_summary(value, containers)
    if summary is None or not summary.finite_real_only:
        return None
    return summary


def _record(record_ref: object, containers: dict[int, object]) -> _RecordA50:
    record_container = _container(record_ref, containers, kind="dict")
    record = record_container.mapping
    invalid: set[str] = set()
    optional_missing: set[str] = set()
    summaries = {}
    for key in REQUIRED_ARRAY_KEYS_A50:
        summary = _finite_real_list(record.get(key), key, containers)
        if summary is None:
            invalid.add(f"{key}::missing_or_nonfinite")
        else:
            summaries[key] = summary
    lengths = {item.item_count for item in summaries.values()}
    if len(summaries) != len(REQUIRED_ARRAY_KEYS_A50):
        invalid.add("required_arrays::invalid_or_missing")
    elif len(lengths) != 1:
        invalid.add("required_arrays::length_mismatch")
    elif next(iter(lengths)) < 2:
        invalid.add("required_arrays::length_below_2")
    time_summary = summaries.get("time_in_s")
    if time_summary is not None:
        if not time_summary.nondecreasing:
            invalid.add("time_in_s::decrease")
        if (
            time_summary.first is None
            or time_summary.last is None
            or time_summary.last <= time_summary.first
        ):
            invalid.add("time_in_s::nonpositive_span")
    for key in ("charge_capacity_in_Ah", "discharge_capacity_in_Ah"):
        summary = summaries.get(key)
        if summary is not None and summary.negative_count:
            invalid.add(f"{key}::negative_value")
    discharge = summaries.get("discharge_capacity_in_Ah")
    capacity = None
    if (
        discharge is not None
        and discharge.maximum is not None
        and discharge.maximum > 0.0
    ):
        capacity = float(discharge.maximum)
        if capacity / EXPECTED_NOMINAL_CAPACITY_AH > 2.0:
            invalid.add("discharge_capacity_in_Ah::unit_scale_above_2x_nominal")
    else:
        invalid.add("discharge_capacity_in_Ah::nonpositive_or_invalid_maximum")
    cycle_number = _exact_integer(record.get("cycle_number"))
    if cycle_number is None:
        optional_missing.add("cycle_number::invalid_or_missing")
    for key in OPTIONAL_ARRAY_KEYS_A50:
        value = record.get(key)
        if value is None:
            optional_missing.add(f"{key}::missing")
            continue
        summary = _list_summary(value, containers)
        if summary is None or not summary.finite_real_only:
            optional_missing.add(f"{key}::missing_or_nonfinite")
    return _RecordA50(
        capacity_Ah=capacity if not invalid else None,
        cycle_number=cycle_number,
        invalid_codes=tuple(sorted(invalid)),
        optional_missing_codes=tuple(sorted(optional_missing)),
    )


def _validate_prefix(row: dict[str, object]) -> None:
    if len(row.get("normalized_capacity_positions_1_to_100", [])) != 100:
        raise StanfordNumericIntervalA50Error("prefix length drifted")
    features = row.get("frozen_early_features")
    if not isinstance(features, dict) or tuple(features) != FEATURE_COLUMNS_A30:
        raise StanfordNumericIntervalA50Error("prefix feature schema drifted")
    if any(
        "event" in str(key).casefold() or "censor" in str(key).casefold() for key in row
    ):
        raise StanfordNumericIntervalA50Error("endpoint field leaked into prefix")


def _evaluate_member(parsed: _ParsedPickleA30) -> _MemberA50:
    root = _container(parsed.root, parsed.containers, kind="dict")
    raw_cell_id = root.mapping.get("cell_id")
    if not isinstance(raw_cell_id, str) or not raw_cell_id.strip():
        raise StanfordNumericIntervalA50Error("cell_id is invalid")
    nominal = root.mapping.get("nominal_capacity_in_Ah")
    if (
        not isinstance(nominal, (int, float))
        or isinstance(nominal, bool)
        or float(nominal) != EXPECTED_NOMINAL_CAPACITY_AH
    ):
        raise StanfordNumericIntervalA50Error("nominal capacity contract failed")
    already_spent = _exact_nonnegative_integer(root.mapping.get("already_spent_cycles"))
    if already_spent is None:
        raise StanfordNumericIntervalA50Error("already_spent_cycles contract failed")
    cycle_data_value = root.mapping.get("cycle_data")
    cycle_data = _container(cycle_data_value, parsed.containers, kind="list")
    if (
        not cycle_data.sequence_refs
        or cycle_data.sequence_numeric.item_count
        or cycle_data.sequence_noncontainer_nonnumeric_count
    ):
        raise StanfordNumericIntervalA50Error(
            "cycle_data is not a nonempty mapping list"
        )
    records = [
        _record(_RefA30(record_id), parsed.containers)
        for record_id in cycle_data.sequence_refs
    ]
    valid = [item.capacity_Ah for item in records if item.capacity_Ah is not None]
    valid_capacities = tuple(float(item) for item in valid)
    invalid_counts: Counter[str] = Counter(
        code for item in records for code in item.invalid_codes
    )
    optional_counts: Counter[str] = Counter(
        code for item in records for code in item.optional_missing_codes
    )
    cycle_numbers = [
        item.cycle_number for item in records if item.cycle_number is not None
    ]
    duplicates = len(cycle_numbers) - len(set(cycle_numbers))
    decreases = sum(
        right < left for left, right in zip(cycle_numbers, cycle_numbers[1:])
    )
    gaps = sum(
        right - left > 1 for left, right in zip(cycle_numbers, cycle_numbers[1:])
    )
    reference_complete = len(valid_capacities) >= 10
    reference = float(median(valid_capacities[:10])) if reference_complete else None
    prefix_row = None
    if reference is not None and len(valid_capacities) >= 100:
        normalized = [value / reference for value in valid_capacities[:100]]
        prefix_row = {
            "anonymous_cell_hash": _anonymous_hash(
                f"{ANONYMIZATION_SALT_A50}:{raw_cell_id}"
            ),
            "source_family_id": SOURCE_FAMILY_ID_A50,
            "evidence_role": EVIDENCE_ROLE_A50,
            "coordinate_class": COORDINATE_CLASS_A50,
            "landmark_position": 100,
            "reference_capacity_Ah": reference,
            "normalized_capacity_positions_1_to_100": normalized,
            "frozen_early_features": _prefix_features(normalized),
        }
        _validate_prefix(prefix_row)
    anonymous = (
        prefix_row["anonymous_cell_hash"]
        if prefix_row
        else _anonymous_hash(f"{ANONYMIZATION_SALT_A50}:{raw_cell_id}")
    )
    observations = [
        CapacityObservationA30(index, value)
        for index, value in enumerate(valid_capacities, start=1)
    ]
    outcomes = tuple(
        derive_interval_endpoint_a30(
            observations,
            endpoint_id=endpoint_id,
            semantic_qc_pass=True,
            reference_complete=reference_complete
            if reference_kind == "primary"
            else bool(valid_capacities),
            reference_capacity_Ah=reference
            if reference_kind == "primary"
            else EXPECTED_NOMINAL_CAPACITY_AH,
            landmark_coordinate=100,
            threshold_fraction=threshold,
            persistence_required=persistence,
        )
        for endpoint_id, threshold, persistence, reference_kind in ENDPOINT_VARIANTS_A50
    )
    endpoint_row = {
        "anonymous_cell_hash": anonymous,
        "source_family_id": SOURCE_FAMILY_ID_A50,
        "evidence_role": EVIDENCE_ROLE_A50,
        "coordinate_class": COORDINATE_CLASS_A50,
        "measurement_class": MEASUREMENT_CLASS_A50,
        "endpoint_variants": [outcome.to_dict() for outcome in outcomes],
    }
    return _MemberA50(
        raw_cell_id=raw_cell_id,
        anonymous_cell_hash=anonymous,
        already_spent_cycles=already_spent,
        valid_capacities_Ah=valid_capacities,
        invalid_record_count=len(records) - len(valid_capacities),
        invalid_record_code_counts=dict(sorted(invalid_counts.items())),
        optional_missing_count=sum(
            bool(item.optional_missing_codes) for item in records
        ),
        optional_missing_code_counts=dict(sorted(optional_counts.items())),
        cycle_number_invalid_count=len(records) - len(cycle_numbers),
        cycle_number_duplicate_count=duplicates,
        cycle_number_decrease_count=decreases,
        cycle_number_forward_gap_count=gaps,
        reference_complete=reference_complete,
        reference_capacity_Ah=reference,
        prefix_row=prefix_row,
        endpoint_row=endpoint_row,
        endpoint_outcomes=outcomes,
    )


def _quantile(values: list[int], q: float) -> float | None:
    if not values:
        return None
    ordered = sorted(values)
    index = (len(ordered) - 1) * q
    lo, hi = math.floor(index), math.ceil(index)
    if lo == hi:
        return float(ordered[lo])
    return float(ordered[lo] + (ordered[hi] - ordered[lo]) * (index - lo))


def _aggregate(members: list[_MemberA50]) -> dict[str, object]:
    flows = {}
    for variant_index, (endpoint_id, *_rest) in enumerate(ENDPOINT_VARIANTS_A50):
        flows[endpoint_id] = aggregate_endpoint_flow_a30(
            member.endpoint_outcomes[variant_index] for member in members
        )
    valid_counts = [len(member.valid_capacities_Ah) for member in members]
    invalid = Counter(
        code
        for member in members
        for code, count in member.invalid_record_code_counts.items()
        for _ in range(count)
    )
    optional = Counter(
        code
        for member in members
        for code, count in member.optional_missing_code_counts.items()
        for _ in range(count)
    )
    primary = flows[ENDPOINT_VARIANTS_A50[0][0]]
    support = bool(
        primary["terminal_reason_counts"]["at_risk"] >= 25
        and primary["interval_event"] >= 25
    )
    return {
        "computation_status": "completed",
        "expected_member_count": EXPECTED_MEMBER_COUNT_A30,
        "completed_member_count": len(members),
        "prefix_release_row_count": sum(
            member.prefix_row is not None for member in members
        ),
        "endpoint_release_row_count": len(members),
        "valid_discharge_observation_count": {
            "min": min(valid_counts) if valid_counts else None,
            "median": float(median(valid_counts)) if valid_counts else None,
            "q10": _quantile(valid_counts, 0.10),
            "q90": _quantile(valid_counts, 0.90),
            "max": max(valid_counts) if valid_counts else None,
        },
        "invalid_record_code_counts": dict(sorted(invalid.items())),
        "optional_field_missing_or_invalid_record_code_counts": dict(
            sorted(optional.items())
        ),
        "members_with_invalid_capacity_records": sum(
            member.invalid_record_count > 0 for member in members
        ),
        "members_with_optional_field_missing_or_invalid": sum(
            member.optional_missing_count > 0 for member in members
        ),
        "reference_incomplete_member_count": sum(
            not member.reference_complete for member in members
        ),
        "cycle_number_diagnostics": {
            "invalid_count": sum(
                member.cycle_number_invalid_count for member in members
            ),
            "duplicate_count": sum(
                member.cycle_number_duplicate_count for member in members
            ),
            "decrease_count": sum(
                member.cycle_number_decrease_count for member in members
            ),
            "forward_gap_count": sum(
                member.cycle_number_forward_gap_count for member in members
            ),
            "used_to_sort_or_renumber": False,
        },
        "variant_flows": flows,
        "support_qualified_provisional_development_increment": int(support),
        "analysis_eligible_comparable_development_increment": 0,
        "model_ready_family_increment": 0,
        "holdout_family_increment": 0,
        "measurement_comparability_status": "blocked_observation_sequence_not_physical_cycle_and_schedule_unestablished",
        "coordinate_class": COORDINATE_CLASS_A50,
        "optional_temperature_is_covariate_missingness_not_member_failure": True,
        "third_party_split_labels_used": False,
        "training_or_model_selection_performed": False,
        "holdout_input_truth_or_score_accessed": False,
        "tests_or_hashes_equal_scientific_support": False,
    }


def audit_stanford_numeric_interval_a50(
    archive_path: str | Path,
    *,
    expected_member_count: int = EXPECTED_MEMBER_COUNT_A30,
    progress_callback: Callable[[int, int, bool], None] | None = None,
) -> dict[str, object]:
    members: list[_MemberA50] = []
    opcodes: Counter[str] = Counter()
    with ZipFile(Path(archive_path), "r") as archive:
        infos = sorted(
            [
                info
                for info in archive.infolist()
                if not info.is_dir()
                and PurePosixPath(info.filename).suffix.casefold() == ".pkl"
            ],
            key=lambda info: info.filename.casefold(),
        )
        if len(infos) != expected_member_count:
            raise StanfordNumericIntervalA50Error("frozen member count drifted")
        for ordinal, info in enumerate(infos, start=1):
            try:
                with archive.open(info, "r") as stream:
                    parsed = parse_pickle_numeric_stream_a30(stream)
                    if stream.read():
                        raise StanfordNumericIntervalA50Error("trailing Pickle bytes")
                member = _evaluate_member(parsed)
            except (BadZipFile, EOFError, OSError, StanfordNumericIntervalA50Error):
                if progress_callback:
                    progress_callback(ordinal, len(infos), False)
                raise
            members.append(member)
            opcodes.update(parsed.opcode_counts)
            if progress_callback:
                progress_callback(ordinal, len(infos), True)
    hashes = [member.anonymous_cell_hash for member in members]
    if len(hashes) != len(set(hashes)):
        raise StanfordNumericIntervalA50Error("anonymous hashes are not unique")
    return {
        "aggregate": {
            **_aggregate(members),
            "pickle_protocol_counts": {"4": len(members)},
            "aggregate_opcode_name_counts": dict(sorted(opcodes.items())),
        },
        "prefix_rows": [
            member.prefix_row for member in members if member.prefix_row is not None
        ],
        "endpoint_rows": [member.endpoint_row for member in members],
        "raw_member_paths_or_cell_ids_exported": False,
        "individual_capacity_or_endpoint_rows_exported": False,
        "prefix_and_endpoint_outputs_physically_separate_required": True,
    }
