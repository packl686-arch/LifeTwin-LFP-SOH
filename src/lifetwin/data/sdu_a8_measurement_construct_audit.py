"""Post-close aggregate audit of the SDU A8 measurement construct."""

from __future__ import annotations

from collections import Counter, defaultdict
from dataclasses import dataclass, field
import hashlib
import json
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


EXPECTED_ENDPOINT_ROWS_SHA256 = (
    "2b65b7263e05dda58848f0cf6c94175e76a869aad476eba07a9e7fdd31452b25"
)
READ_COLUMNS = (
    "Cycle_Index",
    "Step_Index",
    "Current(A)",
    "Discharge_Capacity(Ah)",
    "Battery_ID",
    "Protocol_ID",
)
VARIANTS = ("primary_80", "persistence_80", "threshold_79", "threshold_81")
RPT_LOW_A = -0.51
RPT_HIGH_A = -0.45
MIXED_CURRENT_RANGE_A = 0.10


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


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


def _weighted_quantile(counter: Counter[float], q: float) -> float | None:
    total = sum(counter.values())
    if total == 0:
        return None
    position = q * (total - 1)
    lower = math.floor(position)
    upper = math.ceil(position)

    def kth(index: int) -> float:
        cumulative = 0
        for value, count in sorted(counter.items()):
            cumulative += count
            if cumulative > index:
                return float(value)
        raise RuntimeError("weighted quantile index overflow")

    low = kth(lower)
    high = kth(upper)
    return low + (position - lower) * (high - low)


@dataclass
class _CycleConstruct:
    row_count: int = 0
    finite_capacity_count: int = 0
    maximum_capacity_Ah: float = -math.inf
    last_max_capacity_step: int | None = None
    last_max_capacity_row_current_A: float | None = None
    negative_count: int = 0
    negative_sum: float = 0.0
    negative_min: float = math.inf
    negative_max: float = -math.inf
    rounded_negative_current: Counter[float] = field(default_factory=Counter)
    step_negative_count: Counter[int] = field(default_factory=Counter)
    step_negative_sum: defaultdict[int, float] = field(
        default_factory=lambda: defaultdict(float)
    )

    def add(self, step: np.ndarray, current: np.ndarray, capacity: np.ndarray) -> None:
        self.row_count += len(step)
        negative = np.isfinite(current) & (current < 0)
        negative_values = current[negative]
        if negative_values.size:
            self.negative_count += int(negative_values.size)
            self.negative_sum += float(negative_values.sum())
            self.negative_min = min(self.negative_min, float(negative_values.min()))
            self.negative_max = max(self.negative_max, float(negative_values.max()))
            rounded, counts = np.unique(np.round(negative_values, 2), return_counts=True)
            self.rounded_negative_current.update(
                {float(value): int(count) for value, count in zip(rounded, counts, strict=True)}
            )
            negative_steps = step[negative]
            for step_value in np.unique(negative_steps):
                mask = negative_steps == step_value
                self.step_negative_count[int(step_value)] += int(mask.sum())
                self.step_negative_sum[int(step_value)] += float(negative_values[mask].sum())

        finite_capacity = np.isfinite(capacity) & (capacity >= 0)
        self.finite_capacity_count += int(finite_capacity.sum())
        if finite_capacity.any():
            eligible_indices = np.flatnonzero(finite_capacity)
            local_values = capacity[eligible_indices]
            local_max = float(local_values.max())
            last_local = int(eligible_indices[np.flatnonzero(local_values == local_max)[-1]])
            if local_max >= self.maximum_capacity_Ah:
                self.maximum_capacity_Ah = local_max
                self.last_max_capacity_step = int(step[last_local])
                self.last_max_capacity_row_current_A = float(current[last_local])


@dataclass(frozen=True)
class MemberConstructAudit:
    raw_row_count: int
    raw_cycle_count: int
    eligible_capacity_cycle_count: int
    a8_routine_cycle_count: int
    a8_rpt_cycle_count: int
    linked_routine_cycle_count: int
    linked_rpt_cycle_count: int
    linked_unresolved_cycle_count: int
    mixed_negative_current_cycle_count: int
    classification_cross_counts: dict[str, int]
    cycle_negative_mean_A: tuple[float, ...]
    cycle_negative_range_A: tuple[float, ...]
    cycle_negative_iqr_A: tuple[float, ...]
    cycle_unique_rounded_current_count: tuple[int, ...]
    max_capacity_row_current_A: tuple[float, ...]
    capacity_step_negative_mean_A: tuple[float, ...]


def audit_sdu_member_measurement_construct(
    stream: BinaryIO,
    *,
    expected_cell_id: int,
    chunksize: int = 250_000,
) -> tuple[MemberConstructAudit, str]:
    if chunksize < 1:
        raise ValueError("chunksize must be positive")
    cycles: dict[int, _CycleConstruct] = {}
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
        raw_cycle = _numeric_column(
            chunk["Cycle_Index"], name="Cycle_Index", missing_allowed=False
        )
        raw_step = _numeric_column(
            chunk["Step_Index"], name="Step_Index", missing_allowed=False
        )
        cycle = _integral(raw_cycle, name="Cycle_Index", positive=True)
        step = _integral(raw_step, name="Step_Index", positive=False)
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
            cycles.setdefault(int(cycle_value), _CycleConstruct()).add(
                group["step"].to_numpy(dtype=np.int64),
                group["current"].to_numpy(dtype=float),
                group["capacity"].to_numpy(dtype=float),
            )
        previous_cycle = int(cycle[-1])
        row_total += len(chunk)
    if row_total == 0 or protocol_id is None:
        raise SDUIntervalQualificationError("SDU member has no numeric rows")

    a8_routine = 0
    a8_rpt = 0
    linked_routine = 0
    linked_rpt = 0
    linked_unresolved = 0
    mixed = 0
    cross: Counter[str] = Counter()
    mean_values: list[float] = []
    range_values: list[float] = []
    iqr_values: list[float] = []
    unique_values: list[int] = []
    max_row_currents: list[float] = []
    linked_currents: list[float] = []
    eligible_count = 0
    for item in cycles.values():
        if (
            item.finite_capacity_count < 1
            or item.negative_count < 1
            or not 0 < item.maximum_capacity_Ah <= 3.6
        ):
            continue
        eligible_count += 1
        negative_mean = item.negative_sum / item.negative_count
        mean_class = "rpt" if _is_rpt_current(negative_mean) else "routine"
        if mean_class == "rpt":
            a8_rpt += 1
        else:
            a8_routine += 1
        linked_step = item.last_max_capacity_step
        if linked_step is None or item.step_negative_count[linked_step] == 0:
            linked_class = "unresolved"
            linked_unresolved += 1
        else:
            linked_mean = (
                item.step_negative_sum[linked_step] / item.step_negative_count[linked_step]
            )
            linked_currents.append(linked_mean)
            if _is_rpt_current(linked_mean):
                linked_class = "rpt"
                linked_rpt += 1
            else:
                linked_class = "routine"
                linked_routine += 1
        cross[f"{mean_class}_to_{linked_class}"] += 1
        current_range = item.negative_max - item.negative_min
        q25 = _weighted_quantile(item.rounded_negative_current, 0.25)
        q75 = _weighted_quantile(item.rounded_negative_current, 0.75)
        if q25 is None or q75 is None:
            raise RuntimeError("eligible cycle lost negative-current quantiles")
        current_iqr = q75 - q25
        unique_count = len(item.rounded_negative_current)
        if current_range > MIXED_CURRENT_RANGE_A and unique_count >= 2:
            mixed += 1
        mean_values.append(negative_mean)
        range_values.append(current_range)
        iqr_values.append(current_iqr)
        unique_values.append(unique_count)
        if item.last_max_capacity_row_current_A is not None:
            max_row_currents.append(item.last_max_capacity_row_current_A)
    return (
        MemberConstructAudit(
            raw_row_count=row_total,
            raw_cycle_count=len(cycles),
            eligible_capacity_cycle_count=eligible_count,
            a8_routine_cycle_count=a8_routine,
            a8_rpt_cycle_count=a8_rpt,
            linked_routine_cycle_count=linked_routine,
            linked_rpt_cycle_count=linked_rpt,
            linked_unresolved_cycle_count=linked_unresolved,
            mixed_negative_current_cycle_count=mixed,
            classification_cross_counts=dict(sorted(cross.items())),
            cycle_negative_mean_A=tuple(mean_values),
            cycle_negative_range_A=tuple(range_values),
            cycle_negative_iqr_A=tuple(iqr_values),
            cycle_unique_rounded_current_count=tuple(unique_values),
            max_capacity_row_current_A=tuple(max_row_currents),
            capacity_step_negative_mean_A=tuple(linked_currents),
        ),
        protocol_id,
    )


def load_a8_endpoint_records(path: str | Path) -> dict[str, dict[str, object]]:
    source = Path(path)
    if _sha256(source) != EXPECTED_ENDPOINT_ROWS_SHA256:
        raise ValueError("SDU A8 endpoint-row hash drifted")
    records: dict[str, dict[str, object]] = {}
    with source.open(encoding="utf-8") as stream:
        for line in stream:
            value = json.loads(line)
            member = str(value["member_name"])
            if member in records:
                raise ValueError("SDU A8 endpoint member duplicated")
            records[member] = value
    if set(records) != set(EXPECTED_MEMBERS):
        raise ValueError("SDU A8 endpoint member set drifted")
    return records


def _numeric_summary(values: Sequence[float]) -> dict[str, float | int | None]:
    array = np.asarray(values, dtype=float)
    if not array.size:
        return {"count": 0, "min": None, "q25": None, "median": None, "q75": None, "max": None}
    return {
        "count": int(array.size),
        "min": float(array.min()),
        "q25": float(np.quantile(array, 0.25)),
        "median": float(np.median(array)),
        "q75": float(np.quantile(array, 0.75)),
        "max": float(array.max()),
    }


def _new_protocol_bucket() -> dict[str, object]:
    return {
        "member_count": 0,
        "raw_row_count": 0,
        "raw_cycle_count": 0,
        "eligible_capacity_cycle_count": 0,
        "a8_routine_cycle_count": 0,
        "a8_rpt_cycle_count": 0,
        "linked_routine_cycle_count": 0,
        "linked_rpt_cycle_count": 0,
        "linked_unresolved_cycle_count": 0,
        "mixed_negative_current_cycle_count": 0,
        "classification_cross_counts": Counter(),
        "cycle_negative_mean_A": [],
        "cycle_negative_range_A": [],
        "cycle_negative_iqr_A": [],
        "cycle_unique_rounded_current_count": [],
        "max_capacity_row_current_A": [],
        "capacity_step_negative_mean_A": [],
        "reference_capacity_Ah": [],
        "p100_capacity_Ah": [],
        "variants": {
            name: {
                "at_risk": 0,
                "interval_events": 0,
                "right_censored": 0,
                "first_crossing_recovery": 0,
                "states": Counter(),
            }
            for name in VARIANTS
        },
    }


def _finalize_bucket(protocol_id: str, bucket: dict[str, object]) -> dict[str, object]:
    eligible = int(bucket["eligible_capacity_cycle_count"])
    mixed = int(bucket["mixed_negative_current_cycle_count"])
    variants = bucket["variants"]
    finalized_variants: dict[str, object] = {}
    for name in VARIANTS:
        item = variants[name]  # type: ignore[index]
        finalized_variants[name] = {
            "at_risk": item["at_risk"],
            "interval_events": item["interval_events"],
            "right_censored": item["right_censored"],
            "first_crossing_recovery": item["first_crossing_recovery"],
            "states": dict(sorted(item["states"].items())),
        }
    return {
        "protocol_id": protocol_id,
        "member_count": bucket["member_count"],
        "raw_row_count": bucket["raw_row_count"],
        "raw_cycle_count": bucket["raw_cycle_count"],
        "eligible_capacity_cycle_count": eligible,
        "a8_routine_cycle_count": bucket["a8_routine_cycle_count"],
        "a8_rpt_cycle_count": bucket["a8_rpt_cycle_count"],
        "capacity_step_routine_cycle_count": bucket["linked_routine_cycle_count"],
        "capacity_step_rpt_cycle_count": bucket["linked_rpt_cycle_count"],
        "capacity_step_unresolved_cycle_count": bucket["linked_unresolved_cycle_count"],
        "mixed_negative_current_cycle_count": mixed,
        "mixed_negative_current_cycle_fraction": mixed / eligible if eligible else None,
        "classification_cross_counts": dict(
            sorted(bucket["classification_cross_counts"].items())  # type: ignore[union-attr]
        ),
        "cycle_negative_mean_A": _numeric_summary(bucket["cycle_negative_mean_A"]),  # type: ignore[arg-type]
        "cycle_negative_range_A": _numeric_summary(bucket["cycle_negative_range_A"]),  # type: ignore[arg-type]
        "cycle_negative_iqr_A": _numeric_summary(bucket["cycle_negative_iqr_A"]),  # type: ignore[arg-type]
        "cycle_unique_rounded_current_count": _numeric_summary(
            bucket["cycle_unique_rounded_current_count"]  # type: ignore[arg-type]
        ),
        "max_capacity_row_current_A": _numeric_summary(
            bucket["max_capacity_row_current_A"]  # type: ignore[arg-type]
        ),
        "capacity_step_negative_mean_A": _numeric_summary(
            bucket["capacity_step_negative_mean_A"]  # type: ignore[arg-type]
        ),
        "reference_capacity_Ah": _numeric_summary(bucket["reference_capacity_Ah"]),  # type: ignore[arg-type]
        "p100_capacity_Ah": _numeric_summary(bucket["p100_capacity_Ah"]),  # type: ignore[arg-type]
        "variants": finalized_variants,
    }


def audit_sdu_a8_archive_by_protocol(
    archive_path: str | Path,
    crosswalk_path: str | Path,
    endpoint_rows_path: str | Path,
    *,
    chunksize: int = 250_000,
    progress: Callable[[int, int], None] | None = None,
) -> dict[str, object]:
    archive = Path(archive_path)
    identity = validate_sdu_archive_identity(archive)
    crosswalk = load_sdu_identity_crosswalk(crosswalk_path)
    endpoint_records = load_a8_endpoint_records(endpoint_rows_path)
    buckets: defaultdict[str, dict[str, object]] = defaultdict(_new_protocol_bucket)
    with ZipFile(archive) as source:
        for ordinal, member in enumerate(EXPECTED_MEMBERS, start=1):
            battery_id, expected_protocol = crosswalk[member]
            endpoint = endpoint_records[member]
            if int(endpoint["battery_id"]) != battery_id:
                raise ValueError("SDU A8 endpoint Battery_ID differs from crosswalk")
            if str(endpoint["protocol_id"]) != expected_protocol:
                raise ValueError("SDU A8 endpoint Protocol_ID differs from crosswalk")
            with source.open(member) as header_stream:
                _read_header(header_stream)
            with source.open(member) as data_stream:
                member_audit, protocol = audit_sdu_member_measurement_construct(
                    data_stream,
                    expected_cell_id=battery_id,
                    chunksize=chunksize,
                )
            if protocol != expected_protocol:
                raise ValueError("SDU post-close Protocol_ID differs from crosswalk")
            if member_audit.a8_routine_cycle_count != endpoint["routine_capacity_cycle_count"]:
                raise ValueError("SDU post-close routine count differs from A8 endpoint row")
            if member_audit.a8_rpt_cycle_count != endpoint["diagnostic_capacity_cycle_count"]:
                raise ValueError("SDU post-close RPT count differs from A8 endpoint row")
            bucket = buckets[protocol]
            bucket["member_count"] = int(bucket["member_count"]) + 1
            for key in (
                "raw_row_count",
                "raw_cycle_count",
                "eligible_capacity_cycle_count",
                "a8_routine_cycle_count",
                "a8_rpt_cycle_count",
                "linked_routine_cycle_count",
                "linked_rpt_cycle_count",
                "linked_unresolved_cycle_count",
                "mixed_negative_current_cycle_count",
            ):
                bucket[key] = int(bucket[key]) + int(getattr(member_audit, key))
            bucket["classification_cross_counts"].update(  # type: ignore[union-attr]
                member_audit.classification_cross_counts
            )
            for key in (
                "cycle_negative_mean_A",
                "cycle_negative_range_A",
                "cycle_negative_iqr_A",
                "cycle_unique_rounded_current_count",
                "max_capacity_row_current_A",
                "capacity_step_negative_mean_A",
            ):
                bucket[key].extend(getattr(member_audit, key))  # type: ignore[union-attr]
            if endpoint["reference_capacity_Ah"] is not None:
                bucket["reference_capacity_Ah"].append(endpoint["reference_capacity_Ah"])  # type: ignore[union-attr]
            primary = endpoint["variants"]["primary_80"]
            if primary["landmark_capacity_Ah"] is not None:
                bucket["p100_capacity_Ah"].append(primary["landmark_capacity_Ah"])  # type: ignore[union-attr]
            for name in VARIANTS:
                variant = endpoint["variants"][name]
                target = bucket["variants"][name]  # type: ignore[index]
                target["states"][variant["state"]] += 1
                if variant["at_risk"]:
                    target["at_risk"] += 1
                    target["interval_events"] += int(variant["censor_type"] == "interval")
                    target["right_censored"] += int(variant["censor_type"] == "right")
                    target["first_crossing_recovery"] += int(
                        variant["first_crossing_recovery_observed"]
                    )
            if progress is not None:
                progress(ordinal, len(EXPECTED_MEMBERS))
    if len(buckets) != 16:
        raise ValueError("SDU post-close protocol count drifted")
    protocols = [_finalize_bucket(key, buckets[key]) for key in sorted(buckets)]
    if sum(int(item["member_count"]) for item in protocols) != 86:
        raise ValueError("SDU post-close member conservation failed")
    endpoint_totals: dict[str, dict[str, int]] = {}
    for name in VARIANTS:
        endpoint_totals[name] = {
            key: sum(int(item["variants"][name][key]) for item in protocols)  # type: ignore[index]
            for key in (
                "at_risk",
                "interval_events",
                "right_censored",
                "first_crossing_recovery",
            )
        }
    primary_events = endpoint_totals["primary_80"]["interval_events"]
    primary_by_protocol = [
        int(item["variants"]["primary_80"]["interval_events"])  # type: ignore[index]
        for item in protocols
    ]
    shares = [value / primary_events for value in primary_by_protocol] if primary_events else []
    return {
        "run_id": "SDU_A8_POSTCLOSE_MEASUREMENT_CONSTRUCT_AUDIT_20260824",
        "execution_status": "completed",
        "computation_status": "completed",
        "scientific_gate_status": "descriptive_measurement_comparability_audit_only",
        "timing": "post_A8_support_result",
        "archive_identity": identity,
        "physical_member_count": 86,
        "protocol_count": 16,
        "protocols_count_as_source_families": 1,
        "individual_rows_exported": False,
        "a8_result_modified_or_overwritten": False,
        "classification_methods": {
            "A8_mean_current": "all negative-current rows in a Cycle_Index arithmetic mean",
            "capacity_linked": "negative-current mean in the Step_Index of the last raw row attaining the maximum discharge capacity",
            "RPT_band_A": [RPT_LOW_A, RPT_HIGH_A],
            "mixed_cycle": "negative-current range > 0.10 A and at least two 0.01-A rounded platforms",
        },
        "endpoint_totals": endpoint_totals,
        "event_concentration": {
            "primary_event_count": primary_events,
            "maximum_protocol_share": max(shares) if shares else None,
            "herfindahl_index": sum(value * value for value in shares) if shares else None,
            "interpretation": "descriptive_only_no_sixteen_independent_tests",
        },
        "protocols": protocols,
        "measurement_comparability_status": "requires_interpretation_before_analysis_eligibility",
        "source_family_count_increment": 0,
        "training_authorized": False,
        "holdout_scoring_authorized": False,
    }
