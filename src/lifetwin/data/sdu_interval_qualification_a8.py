"""A8 SDU qualification with raw-order Cycle_Index and stage-reset Test_Time."""

from __future__ import annotations

from collections import Counter
from dataclasses import dataclass
import math
from pathlib import Path
from typing import BinaryIO, Callable, Sequence
from zipfile import ZipFile

import numpy as np
import pandas as pd

from lifetwin.data.sdu_interval_qualification_a6 import (
    aggregate_sdu_a6,
    derive_sdu_a6_record,
    load_sdu_identity_crosswalk,
)
from lifetwin.data.sdu_interval_qualification_v2 import (
    EXPECTED_MEMBERS,
    READ_COLUMNS,
    SDUCycleObservation,
    SDUIntervalQualificationError,
    _CycleAccumulator,
    _normalize_battery_id,
    _numeric_column,
    _read_header,
    validate_sdu_archive_identity,
)


EXPECTED_MEMBER_COUNT = 86
EXPECTED_MEMBERS_WITH_TEST_TIME_RESETS = 29
EXPECTED_TOTAL_TEST_TIME_RESET_BOUNDARIES = 59


@dataclass(frozen=True)
class SDUA8MemberAudit:
    raw_row_count: int
    raw_cycle_count: int
    test_time_reset_boundaries: int
    multiple_row_cycle_count: int
    maximum_rows_in_one_cycle: int


def summarize_sdu_member_a8(
    stream: BinaryIO,
    *,
    expected_cell_id: int,
    chunksize: int = 250_000,
) -> tuple[list[SDUCycleObservation], str, SDUA8MemberAudit]:
    """Summarize one member without treating Test_Time as a global clock.

    Raw CSV order is never changed. Positive integral Cycle_Index must be
    nondecreasing in that order. Adjacent Test_Time decreases are counted but
    do not sort, shift, segment, or repair records.
    """

    if chunksize < 1:
        raise ValueError("chunksize must be positive")
    cycles: dict[int, _CycleAccumulator] = {}
    previous_time: float | None = None
    previous_cycle: int | None = None
    protocol_id: str | None = None
    row_total = 0
    test_time_resets = 0
    for chunk in pd.read_csv(
        stream,
        usecols=list(READ_COLUMNS),
        chunksize=chunksize,
        low_memory=False,
    ):
        if chunk.empty:
            continue
        test_time = _numeric_column(
            chunk["Test_Time(s)"], name="Test_Time(s)", missing_allowed=False
        )
        raw_cycle = _numeric_column(
            chunk["Cycle_Index"], name="Cycle_Index", missing_allowed=False
        )
        current = _numeric_column(
            chunk["Current(A)"], name="Current(A)", missing_allowed=False
        )
        capacity = _numeric_column(
            chunk["Discharge_Capacity(Ah)"],
            name="Discharge_Capacity(Ah)",
            missing_allowed=True,
        )
        if (test_time < 0).any():
            raise SDUIntervalQualificationError("Test_Time(s) is negative")
        if previous_time is not None and test_time[0] < previous_time:
            test_time_resets += 1
        test_time_resets += int(np.sum(np.diff(test_time) < 0))

        rounded_cycle = np.rint(raw_cycle)
        if not np.array_equal(raw_cycle, rounded_cycle) or (rounded_cycle <= 0).any():
            raise SDUIntervalQualificationError("Cycle_Index is not positive integral")
        cycle_integer = rounded_cycle.astype(np.int64)
        if previous_cycle is not None and cycle_integer[0] < previous_cycle:
            raise SDUIntervalQualificationError(
                "Cycle_Index is not nondecreasing in raw record order"
            )
        if (np.diff(cycle_integer) < 0).any():
            raise SDUIntervalQualificationError(
                "Cycle_Index is not nondecreasing in raw record order"
            )

        finite_capacity = np.isfinite(capacity)
        if (capacity[finite_capacity] < 0).any():
            raise SDUIntervalQualificationError("capacity channel contains negative values")
        if chunk["Battery_ID"].isna().any():
            raise SDUIntervalQualificationError("Battery_ID contains missing values")
        battery_values = {
            _normalize_battery_id(value)
            for value in chunk["Battery_ID"].dropna().unique()
        }
        if battery_values != {expected_cell_id}:
            raise SDUIntervalQualificationError("Battery_ID does not match crosswalk")
        if chunk["Protocol_ID"].isna().any():
            raise SDUIntervalQualificationError("Protocol_ID contains missing values")
        protocol_values = {
            str(value).strip()
            for value in chunk["Protocol_ID"].dropna().unique()
            if str(value).strip()
        }
        if len(protocol_values) != 1:
            raise SDUIntervalQualificationError("Protocol_ID is not constant in chunk")
        current_protocol = next(iter(protocol_values))
        if protocol_id is None:
            protocol_id = current_protocol
        elif current_protocol != protocol_id:
            raise SDUIntervalQualificationError("Protocol_ID changes within member")

        working = pd.DataFrame(
            {
                "cycle": cycle_integer,
                "capacity": capacity,
                "negative_current": np.where(current < 0, current, np.nan),
            }
        )
        for cycle_value, group in working.groupby("cycle", sort=False):
            capacity_values = group["capacity"].to_numpy(dtype=float)
            capacity_mask = np.isfinite(capacity_values)
            negative_values = group["negative_current"].to_numpy(dtype=float)
            negative_mask = np.isfinite(negative_values)
            accumulator = cycles.setdefault(int(cycle_value), _CycleAccumulator())
            accumulator.add(
                row_count=len(group),
                finite_capacity_count=int(capacity_mask.sum()),
                maximum_capacity=(
                    float(capacity_values[capacity_mask].max())
                    if capacity_mask.any()
                    else -math.inf
                ),
                negative_current_count=int(negative_mask.sum()),
                negative_current_sum=(
                    float(negative_values[negative_mask].sum())
                    if negative_mask.any()
                    else 0.0
                ),
            )
        previous_time = float(test_time[-1])
        previous_cycle = int(cycle_integer[-1])
        row_total += len(chunk)
    if row_total == 0 or protocol_id is None:
        raise SDUIntervalQualificationError("SDU member has no numeric rows")

    observations: list[SDUCycleObservation] = []
    for cycle_index, item in cycles.items():
        if item.finite_capacity_count < 1 or item.negative_current_count < 1:
            continue
        capacity = item.maximum_capacity
        if not 0 < capacity <= 3.6:
            continue
        mean_negative = item.negative_current_sum / item.negative_current_count
        measurement = (
            "reference_performance_test_capacity"
            if abs(mean_negative - (-0.48)) <= 0.03
            else "routine_discharge_capacity"
        )
        observations.append(
            SDUCycleObservation(
                raw_cycle_index=cycle_index,
                discharge_capacity_Ah=capacity,
                mean_negative_current_A=mean_negative,
                measurement_class=measurement,
                row_count=item.row_count,
                finite_capacity_row_count=item.finite_capacity_count,
                negative_current_row_count=item.negative_current_count,
            )
        )
    audit = SDUA8MemberAudit(
        raw_row_count=row_total,
        raw_cycle_count=len(cycles),
        test_time_reset_boundaries=test_time_resets,
        multiple_row_cycle_count=sum(item.row_count > 1 for item in cycles.values()),
        maximum_rows_in_one_cycle=max(item.row_count for item in cycles.values()),
    )
    return observations, protocol_id, audit


def derive_sdu_a8_record(
    observations: Sequence[SDUCycleObservation],
    *,
    member_name: str,
    battery_id: int,
    protocol_id: str,
    audit: SDUA8MemberAudit,
) -> dict[str, object]:
    record = derive_sdu_a6_record(
        observations,
        member_name=member_name,
        battery_id=battery_id,
        protocol_id=protocol_id,
        raw_cycle_count=audit.raw_cycle_count,
    )
    record.update(
        {
            "raw_row_count": audit.raw_row_count,
            "test_time_reset_boundaries": audit.test_time_reset_boundaries,
            "multiple_row_cycle_count": audit.multiple_row_cycle_count,
            "maximum_rows_in_one_cycle": audit.maximum_rows_in_one_cycle,
            "identity_rule": "frozen_A5_crosswalk_Battery_ID_and_fullfile_constancy",
            "record_sequence_rule": "raw_CSV_row_order_no_sorting",
            "coordinate_rule": "positive_integral_nondecreasing_Cycle_Index",
            "test_time_role": "stage_reset_audit_only_not_endpoint_coordinate",
            "same_cycle_capacity_aggregation": "maximum_finite_nonnegative_discharge_capacity",
            "same_cycle_current_aggregation": "mean_all_finite_negative_current_rows",
        }
    )
    for endpoint in record["variants"].values():  # type: ignore[union-attr]
        if (
            endpoint["at_risk"]
            and endpoint["censor_type"] == "interval"
            and endpoint["left_bound_coordinate"] < 100
        ):
            raise SDUIntervalQualificationError(
                "A8 retained an interval crossing the p100 landmark"
            )
    return record


def aggregate_sdu_a8(records: Sequence[dict[str, object]]) -> dict[str, object]:
    if len(records) != EXPECTED_MEMBER_COUNT:
        raise ValueError("SDU A8 must conserve all 86 physical members")
    member_names = [str(record["member_name"]) for record in records]
    battery_ids = [int(record["battery_id"]) for record in records]
    if len(set(member_names)) != EXPECTED_MEMBER_COUNT:
        raise ValueError("SDU A8 member names are not unique")
    if len(set(battery_ids)) != EXPECTED_MEMBER_COUNT:
        raise ValueError("SDU A8 Battery_ID values are not unique")
    members_with_resets = sum(int(record["test_time_reset_boundaries"]) > 0 for record in records)
    reset_boundaries = sum(int(record["test_time_reset_boundaries"]) for record in records)
    if members_with_resets != EXPECTED_MEMBERS_WITH_TEST_TIME_RESETS:
        raise ValueError("SDU A8 members-with-Test_Time-resets drifted from structure audit")
    if reset_boundaries != EXPECTED_TOTAL_TEST_TIME_RESET_BOUNDARIES:
        raise ValueError("SDU A8 Test_Time reset count drifted from structure audit")
    protocol_counts = Counter(str(record["protocol_id"]) for record in records)
    if len(protocol_counts) != 16:
        raise ValueError("SDU A8 Protocol_ID count drifted")
    aggregate = aggregate_sdu_a6(records)
    aggregate.update(
        {
            "run_id": "SDU_INTERVAL_QUALIFICATION_V2_1_A8_A3",
            "classification": "post_A6_failure_forward_coordinate_correction_development_only",
            "historical_A1_execution_status": "failed_preserved",
            "historical_A6_execution_status": "failed_preserved_not_retried",
            "postclose_structure_audit_used_for_rule_only": True,
            "raw_record_order_preserved": True,
            "Cycle_Index_nondecreasing_required": True,
            "Test_Time_global_monotonicity_required": False,
            "Test_Time_role": "stage_reset_audit_only",
            "members_with_test_time_resets": members_with_resets,
            "total_test_time_reset_boundaries": reset_boundaries,
            "test_time_reset_counts_reconciled_to_structure_audit": True,
            "unique_Battery_ID_count": len(set(battery_ids)),
            "unique_Protocol_ID_count": len(protocol_counts),
            "protocol_member_counts": dict(sorted(protocol_counts.items())),
            "protocols_count_as_source_families": 1,
            "estimand": "observation_defined_capacity_threshold_crossing_interval",
            "latent_physical_L80_claim": False,
            "retained_crossing_landmark_interval_count": 0,
            "confirmatory_evidence": False,
            "model_performance_evidence": False,
        }
    )
    return aggregate


def qualify_sdu_archive_a8(
    archive_path: str | Path,
    crosswalk_path: str | Path,
    *,
    chunksize: int = 250_000,
    progress: Callable[[int, int], None] | None = None,
) -> tuple[list[dict[str, object]], dict[str, object]]:
    archive = Path(archive_path)
    validate_sdu_archive_identity(archive)
    crosswalk = load_sdu_identity_crosswalk(crosswalk_path)
    records: list[dict[str, object]] = []
    with ZipFile(archive) as source:
        for ordinal, member in enumerate(EXPECTED_MEMBERS, start=1):
            battery_id, expected_protocol = crosswalk[member]
            with source.open(member) as header_stream:
                _read_header(header_stream)
            with source.open(member) as data_stream:
                observations, protocol, audit = summarize_sdu_member_a8(
                    data_stream,
                    expected_cell_id=battery_id,
                    chunksize=chunksize,
                )
            if protocol != expected_protocol:
                raise SDUIntervalQualificationError(
                    "SDU A8 Protocol_ID differs from frozen crosswalk"
                )
            records.append(
                derive_sdu_a8_record(
                    observations,
                    member_name=member,
                    battery_id=battery_id,
                    protocol_id=protocol,
                    audit=audit,
                )
            )
            if progress is not None:
                progress(ordinal, len(EXPECTED_MEMBERS))
    return records, aggregate_sdu_a8(records)
