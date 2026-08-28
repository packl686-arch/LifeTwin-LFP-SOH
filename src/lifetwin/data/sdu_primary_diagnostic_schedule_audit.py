"""Aggregate-only audit of the SDU primary-use diagnostic-cycle schedule."""

from __future__ import annotations

from collections import Counter, defaultdict
from dataclasses import dataclass
import math
from pathlib import Path
from typing import BinaryIO, Callable, Sequence
from zipfile import ZipFile

import numpy as np
import pandas as pd

from lifetwin.data.sdu_interval_qualification_a6 import load_sdu_identity_crosswalk
from lifetwin.data.sdu_interval_qualification_v2 import (
    EXPECTED_MEMBERS,
    SDUIntervalQualificationError,
    _normalize_battery_id,
    _numeric_column,
    _read_header,
    validate_sdu_archive_identity,
)


READ_COLUMNS = (
    "Cycle_Index",
    "Step_Index",
    "Current(A)",
    "Discharge_Capacity(Ah)",
    "Battery_ID",
    "Protocol_ID",
)
RPT_LOW_A = -0.51
RPT_HIGH_A = -0.45
SCHEDULE_MODULUS = 5
OFFICIAL_SECOND_LIFE_RESIDUE = 1
OFFICIAL_SECOND_LIFE_CAPACITY_STEP = 15
DOMINANCE_MINIMUM = 0.90
STEP15_BINDING_MINIMUM = 0.90


def _is_rpt_current(value: float) -> bool:
    return RPT_LOW_A <= value <= RPT_HIGH_A


def _integral(values: np.ndarray, *, name: str, positive: bool) -> np.ndarray:
    rounded = np.rint(values)
    if not np.array_equal(values, rounded):
        raise SDUIntervalQualificationError(f"{name} is not integral")
    if positive and (rounded <= 0).any():
        raise SDUIntervalQualificationError(f"{name} is not positive")
    if not positive and (rounded < 0).any():
        raise SDUIntervalQualificationError(f"{name} is negative")
    return rounded.astype(np.int64)


@dataclass
class _CycleSchedule:
    row_count: int = 0
    negative_count: int = 0
    negative_sum: float = 0.0
    finite_capacity_count: int = 0
    maximum_capacity_Ah: float = -math.inf
    step15_row_count: int = 0
    step15_negative_count: int = 0
    step15_negative_sum: float = 0.0
    step15_last_capacity_Ah: float | None = None

    def add(self, step: np.ndarray, current: np.ndarray, capacity: np.ndarray) -> None:
        self.row_count += len(step)
        negative = np.isfinite(current) & (current < 0)
        if negative.any():
            values = current[negative]
            self.negative_count += int(values.size)
            self.negative_sum += float(values.sum())

        finite_capacity = np.isfinite(capacity) & (capacity >= 0)
        if finite_capacity.any():
            values = capacity[finite_capacity]
            self.finite_capacity_count += int(values.size)
            self.maximum_capacity_Ah = max(self.maximum_capacity_Ah, float(values.max()))

        step15 = step == OFFICIAL_SECOND_LIFE_CAPACITY_STEP
        self.step15_row_count += int(step15.sum())
        step15_negative = step15 & negative
        if step15_negative.any():
            values = current[step15_negative]
            self.step15_negative_count += int(values.size)
            self.step15_negative_sum += float(values.sum())
        step15_capacity = step15 & finite_capacity
        if step15_capacity.any():
            last_index = int(np.flatnonzero(step15_capacity)[-1])
            self.step15_last_capacity_Ah = float(capacity[last_index])


def _new_residue_bucket() -> dict[str, object]:
    return {
        "raw_cycle_count": 0,
        "negative_current_classifiable_cycle_count": 0,
        "a8_eligible_capacity_cycle_count": 0,
        "a8_rpt_band_cycle_count": 0,
        "step15_present_cycle_count": 0,
        "step15_negative_current_cycle_count": 0,
        "step15_terminal_capacity_cycle_count": 0,
        "a8_rpt_step15_terminal_capacity_overlap_count": 0,
        "cycle_negative_mean_A": [],
        "step15_negative_mean_A": [],
        "step15_terminal_capacity_Ah": [],
        "cycle_maximum_capacity_Ah": [],
    }


@dataclass(frozen=True)
class MemberScheduleAudit:
    raw_row_count: int
    raw_cycle_count: int
    residues: dict[int, dict[str, object]]


def audit_sdu_member_primary_schedule(
    stream: BinaryIO,
    *,
    expected_cell_id: int,
    chunksize: int = 250_000,
) -> tuple[MemberScheduleAudit, str]:
    """Audit one member without emitting member- or cycle-level rows."""
    if chunksize < 1:
        raise ValueError("chunksize must be positive")
    cycles: dict[int, _CycleSchedule] = {}
    previous_cycle: int | None = None
    protocol_id: str | None = None
    row_total = 0
    for chunk in pd.read_csv(
        stream,
        usecols=list(READ_COLUMNS),
        chunksize=chunksize,
        low_memory=False,
    ):
        if chunk.empty:
            continue
        cycle = _integral(
            _numeric_column(
                chunk["Cycle_Index"], name="Cycle_Index", missing_allowed=False
            ),
            name="Cycle_Index",
            positive=True,
        )
        step = _integral(
            _numeric_column(chunk["Step_Index"], name="Step_Index", missing_allowed=False),
            name="Step_Index",
            positive=False,
        )
        if previous_cycle is not None and cycle[0] < previous_cycle:
            raise SDUIntervalQualificationError("Cycle_Index decreases in raw order")
        if (np.diff(cycle) < 0).any():
            raise SDUIntervalQualificationError("Cycle_Index decreases in raw order")
        current = _numeric_column(
            chunk["Current(A)"], name="Current(A)", missing_allowed=False
        )
        capacity = _numeric_column(
            chunk["Discharge_Capacity(Ah)"],
            name="Discharge_Capacity(Ah)",
            missing_allowed=True,
        )
        finite_capacity = np.isfinite(capacity)
        if (capacity[finite_capacity] < 0).any():
            raise SDUIntervalQualificationError("capacity channel contains negative values")
        battery_values = {
            _normalize_battery_id(value)
            for value in chunk["Battery_ID"].dropna().unique()
        }
        if chunk["Battery_ID"].isna().any() or battery_values != {expected_cell_id}:
            raise SDUIntervalQualificationError("Battery_ID does not match crosswalk")
        protocol_values = {
            str(value).strip()
            for value in chunk["Protocol_ID"].dropna().unique()
            if str(value).strip()
        }
        if chunk["Protocol_ID"].isna().any() or len(protocol_values) != 1:
            raise SDUIntervalQualificationError("Protocol_ID is not constant")
        current_protocol = next(iter(protocol_values))
        if protocol_id is None:
            protocol_id = current_protocol
        elif current_protocol != protocol_id:
            raise SDUIntervalQualificationError("Protocol_ID changes within member")

        working = pd.DataFrame(
            {"cycle": cycle, "step": step, "current": current, "capacity": capacity}
        )
        for cycle_value, group in working.groupby("cycle", sort=False):
            cycles.setdefault(int(cycle_value), _CycleSchedule()).add(
                group["step"].to_numpy(dtype=np.int64),
                group["current"].to_numpy(dtype=float),
                group["capacity"].to_numpy(dtype=float),
            )
        previous_cycle = int(cycle[-1])
        row_total += len(chunk)
    if row_total == 0 or protocol_id is None:
        raise SDUIntervalQualificationError("SDU member has no numeric rows")

    residues = {value: _new_residue_bucket() for value in range(SCHEDULE_MODULUS)}
    for cycle_index, item in cycles.items():
        bucket = residues[cycle_index % SCHEDULE_MODULUS]
        bucket["raw_cycle_count"] = int(bucket["raw_cycle_count"]) + 1
        if item.step15_row_count:
            bucket["step15_present_cycle_count"] = (
                int(bucket["step15_present_cycle_count"]) + 1
            )
        if item.step15_negative_count:
            bucket["step15_negative_current_cycle_count"] = (
                int(bucket["step15_negative_current_cycle_count"]) + 1
            )
            bucket["step15_negative_mean_A"].append(  # type: ignore[union-attr]
                item.step15_negative_sum / item.step15_negative_count
            )
        if item.step15_last_capacity_Ah is not None:
            bucket["step15_terminal_capacity_cycle_count"] = (
                int(bucket["step15_terminal_capacity_cycle_count"]) + 1
            )
            bucket["step15_terminal_capacity_Ah"].append(  # type: ignore[union-attr]
                item.step15_last_capacity_Ah
            )
        if item.negative_count < 1:
            continue
        bucket["negative_current_classifiable_cycle_count"] = (
            int(bucket["negative_current_classifiable_cycle_count"]) + 1
        )
        negative_mean = item.negative_sum / item.negative_count
        bucket["cycle_negative_mean_A"].append(negative_mean)  # type: ignore[union-attr]
        eligible = (
            item.finite_capacity_count >= 1
            and 0 < item.maximum_capacity_Ah <= 3.6
        )
        if not eligible:
            continue
        bucket["a8_eligible_capacity_cycle_count"] = (
            int(bucket["a8_eligible_capacity_cycle_count"]) + 1
        )
        bucket["cycle_maximum_capacity_Ah"].append(  # type: ignore[union-attr]
            item.maximum_capacity_Ah
        )
        if _is_rpt_current(negative_mean):
            bucket["a8_rpt_band_cycle_count"] = (
                int(bucket["a8_rpt_band_cycle_count"]) + 1
            )
            if item.step15_last_capacity_Ah is not None:
                bucket["a8_rpt_step15_terminal_capacity_overlap_count"] = (
                    int(bucket["a8_rpt_step15_terminal_capacity_overlap_count"]) + 1
                )
    return (
        MemberScheduleAudit(
            raw_row_count=row_total,
            raw_cycle_count=len(cycles),
            residues=residues,
        ),
        protocol_id,
    )


def _numeric_summary(values: Sequence[float]) -> dict[str, float | int | None]:
    array = np.asarray(values, dtype=float)
    if not array.size:
        return {
            "count": 0,
            "min": None,
            "q25": None,
            "median": None,
            "q75": None,
            "max": None,
        }
    return {
        "count": int(array.size),
        "min": float(array.min()),
        "q25": float(np.quantile(array, 0.25)),
        "median": float(np.median(array)),
        "q75": float(np.quantile(array, 0.75)),
        "max": float(array.max()),
    }


def _merge_residue(target: dict[str, object], source: dict[str, object]) -> None:
    for key in (
        "raw_cycle_count",
        "negative_current_classifiable_cycle_count",
        "a8_eligible_capacity_cycle_count",
        "a8_rpt_band_cycle_count",
        "step15_present_cycle_count",
        "step15_negative_current_cycle_count",
        "step15_terminal_capacity_cycle_count",
        "a8_rpt_step15_terminal_capacity_overlap_count",
    ):
        target[key] = int(target[key]) + int(source[key])
    for key in (
        "cycle_negative_mean_A",
        "step15_negative_mean_A",
        "step15_terminal_capacity_Ah",
        "cycle_maximum_capacity_Ah",
    ):
        target[key].extend(source[key])  # type: ignore[union-attr]


def _finalize_residue(residue: int, bucket: dict[str, object]) -> dict[str, object]:
    return {
        "cycle_modulo_5": residue,
        **{
            key: int(bucket[key])
            for key in (
                "raw_cycle_count",
                "negative_current_classifiable_cycle_count",
                "a8_eligible_capacity_cycle_count",
                "a8_rpt_band_cycle_count",
                "step15_present_cycle_count",
                "step15_negative_current_cycle_count",
                "step15_terminal_capacity_cycle_count",
                "a8_rpt_step15_terminal_capacity_overlap_count",
            )
        },
        "cycle_negative_mean_A": _numeric_summary(bucket["cycle_negative_mean_A"]),  # type: ignore[arg-type]
        "step15_negative_mean_A": _numeric_summary(bucket["step15_negative_mean_A"]),  # type: ignore[arg-type]
        "step15_terminal_capacity_Ah": _numeric_summary(
            bucket["step15_terminal_capacity_Ah"]  # type: ignore[arg-type]
        ),
        "cycle_maximum_capacity_Ah": _numeric_summary(
            bucket["cycle_maximum_capacity_Ah"]  # type: ignore[arg-type]
        ),
    }


def _finalize_scope(
    scope_id: str,
    member_count: int,
    raw_row_count: int,
    raw_cycle_count: int,
    residues: dict[int, dict[str, object]],
) -> dict[str, object]:
    rows = [_finalize_residue(value, residues[value]) for value in range(5)]
    rpt_by_residue = {
        int(row["cycle_modulo_5"]): int(row["a8_rpt_band_cycle_count"])
        for row in rows
    }
    total_rpt = sum(rpt_by_residue.values())
    dominant = max(rpt_by_residue, key=rpt_by_residue.get) if total_rpt else None
    dominant_count = rpt_by_residue[dominant] if dominant is not None else 0
    total_overlap = sum(
        int(row["a8_rpt_step15_terminal_capacity_overlap_count"]) for row in rows
    )
    return {
        "scope_id": scope_id,
        "member_count": member_count,
        "raw_row_count": raw_row_count,
        "raw_cycle_count": raw_cycle_count,
        "a8_eligible_capacity_cycle_count": sum(
            int(row["a8_eligible_capacity_cycle_count"]) for row in rows
        ),
        "a8_rpt_band_cycle_count": total_rpt,
        "dominant_a8_rpt_residue": dominant,
        "dominant_a8_rpt_residue_share": (
            dominant_count / total_rpt if total_rpt else None
        ),
        "a8_rpt_step15_terminal_capacity_overlap_count": total_overlap,
        "a8_rpt_step15_terminal_capacity_binding_rate": (
            total_overlap / total_rpt if total_rpt else None
        ),
        "residues": rows,
    }


def audit_sdu_primary_diagnostic_schedule(
    archive_path: str | Path,
    crosswalk_path: str | Path,
    *,
    chunksize: int = 250_000,
    progress: Callable[[int, int], None] | None = None,
) -> dict[str, object]:
    """Return protocol-by-residue aggregates without individual outputs."""
    archive = Path(archive_path)
    archive_identity = validate_sdu_archive_identity(archive)
    crosswalk = load_sdu_identity_crosswalk(crosswalk_path)
    protocol_members: Counter[str] = Counter()
    protocol_rows: Counter[str] = Counter()
    protocol_cycles: Counter[str] = Counter()
    protocol_residues: defaultdict[str, dict[int, dict[str, object]]] = defaultdict(
        lambda: {value: _new_residue_bucket() for value in range(5)}
    )
    global_residues = {value: _new_residue_bucket() for value in range(5)}
    total_rows = 0
    total_cycles = 0
    with ZipFile(archive) as source:
        for ordinal, member in enumerate(EXPECTED_MEMBERS, start=1):
            battery_id, expected_protocol = crosswalk[member]
            with source.open(member) as header_stream:
                _read_header(header_stream)
            with source.open(member) as data_stream:
                audit, protocol = audit_sdu_member_primary_schedule(
                    data_stream,
                    expected_cell_id=battery_id,
                    chunksize=chunksize,
                )
            if protocol != expected_protocol:
                raise SDUIntervalQualificationError(
                    "SDU schedule Protocol_ID differs from frozen crosswalk"
                )
            protocol_members[protocol] += 1
            protocol_rows[protocol] += audit.raw_row_count
            protocol_cycles[protocol] += audit.raw_cycle_count
            total_rows += audit.raw_row_count
            total_cycles += audit.raw_cycle_count
            for residue in range(5):
                _merge_residue(protocol_residues[protocol][residue], audit.residues[residue])
                _merge_residue(global_residues[residue], audit.residues[residue])
            if progress is not None:
                progress(ordinal, len(EXPECTED_MEMBERS))
    if sum(protocol_members.values()) != 86 or len(protocol_members) != 16:
        raise ValueError("SDU schedule audit did not conserve 86 members and 16 protocols")
    protocols = [
        _finalize_scope(
            protocol,
            protocol_members[protocol],
            protocol_rows[protocol],
            protocol_cycles[protocol],
            protocol_residues[protocol],
        )
        for protocol in sorted(protocol_members, key=lambda value: int(value))
    ]
    global_scope = _finalize_scope(
        "all_protocols",
        86,
        total_rows,
        total_cycles,
        global_residues,
    )
    protocol_dominance = all(
        row["dominant_a8_rpt_residue_share"] is not None
        and float(row["dominant_a8_rpt_residue_share"]) >= DOMINANCE_MINIMUM
        for row in protocols
    )
    common_residues = {row["dominant_a8_rpt_residue"] for row in protocols}
    common_residue = next(iter(common_residues)) if len(common_residues) == 1 else None
    step15_binding = all(
        row["a8_rpt_step15_terminal_capacity_binding_rate"] is not None
        and float(row["a8_rpt_step15_terminal_capacity_binding_rate"])
        >= STEP15_BINDING_MINIMUM
        for row in protocols
    )
    schedule_gate = protocol_dominance and common_residue is not None and step15_binding
    return {
        "run_id": "SDU_PRIMARY_DIAGNOSTIC_SCHEDULE_AUDIT_20260824",
        "execution_status": "completed",
        "computation_status": "completed",
        "timing": "post_A8_result_post_construct_audit",
        "classification": "post_result_aggregate_measurement_schedule_audit",
        "archive_identity": archive_identity,
        "physical_member_count": 86,
        "protocol_count": 16,
        "protocols_count_as_source_families": 1,
        "official_evidence_scope": {
            "primary_diagnostic_period": "one_after_four_operational_cycles",
            "second_life_code_residue": OFFICIAL_SECOND_LIFE_RESIDUE,
            "second_life_code_capacity_step": OFFICIAL_SECOND_LIFE_CAPACITY_STEP,
            "second_life_mapping_assumed_for_primary": False,
        },
        "frozen_schedule_gate": {
            "minimum_per_protocol_dominant_residue_share": DOMINANCE_MINIMUM,
            "minimum_per_protocol_step15_binding_rate": STEP15_BINDING_MINIMUM,
            "all_protocols_have_dominant_residue": protocol_dominance,
            "common_dominant_residue": common_residue,
            "all_protocols_meet_step15_binding": step15_binding,
            "passed": schedule_gate,
            "interpretation": (
                "sufficient_structure_to_design_post_result_A9_RPT_endpoint"
                if schedule_gate
                else "insufficient_structure_for_A9_RPT_endpoint"
            ),
        },
        "global": global_scope,
        "protocols": protocols,
        "individual_member_rows_exported": False,
        "individual_cycle_rows_exported": False,
        "A8_result_modified_or_overwritten": False,
        "A9_endpoint_created": False,
        "source_family_count_increment": 0,
        "training_authorized": False,
        "holdout_scoring_authorized": False,
    }
