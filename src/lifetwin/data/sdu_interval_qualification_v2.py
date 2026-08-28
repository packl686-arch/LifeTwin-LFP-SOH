from __future__ import annotations

import csv
from dataclasses import asdict, dataclass
import hashlib
import math
from pathlib import Path
from typing import BinaryIO, Iterable
from zipfile import ZipFile, ZipInfo

import numpy as np
import pandas as pd


EXPECTED_SIZE = 2_694_002_794
EXPECTED_MD5 = "15d94a62d47dd9036899889b3f36992d"
EXPECTED_SHA256 = "1424a2e3ce551ad79a44679e827f99ef13fa5fdb5f6eec4c4b65d5d0caa56c20"
EXPECTED_MEMBER_IDENTITY = (
    "0e678620b3166691cf917833b9eb0c9be458a8d2d1bf7df69df81f39a0a8cfcd"
)
EXPECTED_CELL_IDS = tuple(index for index in range(1, 89) if index not in {61, 62})
EXPECTED_MEMBERS = tuple(f"{index}.csv" for index in EXPECTED_CELL_IDS)
EXPECTED_HEADER = (
    "Unnamed: 0",
    "Test_Time(s)",
    "Step_Time(s)",
    "Cycle_Index",
    "Step_Index",
    "Current(A)",
    "Voltage(V)",
    "Charge_Capacity(Ah)",
    "Discharge_Capacity(Ah)",
    "Charge_Energy(Wh)",
    "Discharge_Energy(Wh)",
    "Internal_Resistance(Ohm)",
    "Aux_Temperature_1(C)",
    "Battery_ID",
    "Protocol_ID",
)
READ_COLUMNS = (
    "Test_Time(s)",
    "Cycle_Index",
    "Current(A)",
    "Discharge_Capacity(Ah)",
    "Battery_ID",
    "Protocol_ID",
)


class SDUIntervalQualificationError(ValueError):
    """Raised when the first-party SDU representation violates the frozen rule."""


@dataclass(frozen=True)
class SDUCycleObservation:
    raw_cycle_index: int
    discharge_capacity_Ah: float
    mean_negative_current_A: float
    measurement_class: str
    row_count: int
    finite_capacity_row_count: int
    negative_current_row_count: int


@dataclass(frozen=True)
class SDUCellQualification:
    source_family_id: str
    campaign_id: str
    internal_cell_key: str
    member_name: str
    protocol_id: str
    raw_cycle_count: int
    valid_capacity_cycle_count: int
    routine_cycle_count: int
    diagnostic_cycle_count: int
    invalid_capacity_cycle_count: int
    reference_observation_count: int
    reference_capacity_Ah: float | None
    threshold_capacity_Ah: float | None
    exact_p100_routine_observed: bool
    p100_routine_capacity_Ah: float | None
    post_p100_routine_observation_count: int
    at_risk_p100: bool
    censor_type: str | None
    left_bound_coordinate: int | None
    right_bound_coordinate: int | None
    event_interval_width: int | None
    post_event_recovery_observed: bool
    routine_inspection_gap_median: float | None
    routine_inspection_gap_q90: float | None
    routine_inspection_gap_max: float | None
    qualification_state: str
    source_rule_sha256: str

    def to_dict(self) -> dict[str, object]:
        return asdict(self)


@dataclass
class _CycleAccumulator:
    row_count: int = 0
    finite_capacity_count: int = 0
    maximum_capacity: float = -math.inf
    negative_current_count: int = 0
    negative_current_sum: float = 0.0

    def add(
        self,
        *,
        row_count: int,
        finite_capacity_count: int,
        maximum_capacity: float,
        negative_current_count: int,
        negative_current_sum: float,
    ) -> None:
        self.row_count += int(row_count)
        self.finite_capacity_count += int(finite_capacity_count)
        if finite_capacity_count:
            self.maximum_capacity = max(self.maximum_capacity, float(maximum_capacity))
        self.negative_current_count += int(negative_current_count)
        self.negative_current_sum += float(negative_current_sum)


def _hash_file(path: Path) -> tuple[str, str]:
    md5 = hashlib.md5()  # noqa: S324 - required only to match the publisher checksum
    sha256 = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(4 * 1024 * 1024), b""):
            md5.update(chunk)
            sha256.update(chunk)
    return md5.hexdigest(), sha256.hexdigest()


def _member_identity(infos: Iterable[ZipInfo]) -> str:
    rows = sorted(
        (
            info.filename.replace("\\", "/"),
            info.file_size,
            info.compress_size,
            info.CRC,
        )
        for info in infos
        if not info.is_dir()
    )
    digest = hashlib.sha256()
    for name, size, compressed, crc in rows:
        digest.update(f"{name}\0{size}\0{compressed}\0{crc:08x}\n".encode())
    return digest.hexdigest()


def validate_sdu_archive_identity(path: Path) -> dict[str, object]:
    archive_path = path.resolve()
    if archive_path.stat().st_size != EXPECTED_SIZE:
        raise SDUIntervalQualificationError("SDU archive size mismatch")
    md5, sha256 = _hash_file(archive_path)
    if md5 != EXPECTED_MD5 or sha256 != EXPECTED_SHA256:
        raise SDUIntervalQualificationError("SDU archive hash mismatch")
    with ZipFile(archive_path) as archive:
        infos = [info for info in archive.infolist() if not info.is_dir()]
    names = tuple(sorted((info.filename for info in infos), key=lambda value: int(Path(value).stem)))
    if names != EXPECTED_MEMBERS:
        raise SDUIntervalQualificationError("SDU member set mismatch")
    identity = _member_identity(infos)
    if identity != EXPECTED_MEMBER_IDENTITY:
        raise SDUIntervalQualificationError("SDU member identity mismatch")
    return {
        "size_bytes": EXPECTED_SIZE,
        "md5": md5,
        "sha256": sha256,
        "member_count": len(infos),
        "member_identity_sha256": identity,
    }


def _read_header(stream: BinaryIO) -> tuple[str, ...]:
    line = stream.readline(32_768)
    if len(line) >= 32_768 and not line.endswith((b"\n", b"\r")):
        raise SDUIntervalQualificationError("SDU CSV header exceeds bound")
    try:
        text = line.decode("utf-8-sig", errors="strict").strip("\r\n")
    except UnicodeDecodeError as exc:
        raise SDUIntervalQualificationError("SDU CSV header is not UTF-8") from exc
    fields = tuple(next(csv.reader([text])))
    if fields != EXPECTED_HEADER:
        raise SDUIntervalQualificationError("SDU CSV header mismatch")
    return fields


def _numeric_column(
    series: pd.Series,
    *,
    name: str,
    missing_allowed: bool,
) -> np.ndarray:
    numeric = pd.to_numeric(series, errors="coerce").to_numpy(dtype=float)
    original_missing = series.isna().to_numpy()
    if series.dtype == object:
        text = series.astype(str).str.strip().str.lower()
        original_missing |= text.isin({"", "nan", "na", "none", "null"}).to_numpy()
    invalid = ~np.isfinite(numeric) & ~original_missing
    if invalid.any():
        raise SDUIntervalQualificationError(f"{name} contains nonnumeric values")
    if not missing_allowed and (~np.isfinite(numeric)).any():
        raise SDUIntervalQualificationError(f"{name} contains missing values")
    return numeric


def _normalize_battery_id(value: object) -> int:
    try:
        numeric = float(value)
    except (TypeError, ValueError) as exc:
        raise SDUIntervalQualificationError("Battery_ID is not numeric") from exc
    if not math.isfinite(numeric) or not numeric.is_integer():
        raise SDUIntervalQualificationError("Battery_ID is not integral")
    return int(numeric)


def summarize_sdu_member(
    stream: BinaryIO,
    *,
    expected_cell_id: int,
    chunksize: int = 250_000,
) -> tuple[list[SDUCycleObservation], str, int]:
    if chunksize < 1:
        raise ValueError("chunksize must be positive")
    cycles: dict[int, _CycleAccumulator] = {}
    previous_time: float | None = None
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
        rounded_cycle = np.rint(raw_cycle)
        if not np.array_equal(raw_cycle, rounded_cycle) or (rounded_cycle <= 0).any():
            raise SDUIntervalQualificationError(
                "Cycle_Index is not positive integral"
            )
        cycle_integer = rounded_cycle.astype(np.int64)
        if previous_time is not None and test_time[0] < previous_time:
            raise SDUIntervalQualificationError("Test_Time(s) is not nondecreasing")
        if (np.diff(test_time) < 0).any():
            raise SDUIntervalQualificationError("Test_Time(s) is not nondecreasing")
        if previous_cycle is not None and cycle_integer[0] < previous_cycle:
            raise SDUIntervalQualificationError("Cycle_Index is not nondecreasing")
        if (np.diff(cycle_integer) < 0).any():
            raise SDUIntervalQualificationError("Cycle_Index is not nondecreasing")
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
            raise SDUIntervalQualificationError("Battery_ID does not match member")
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
    for cycle_index in sorted(cycles):
        item = cycles[cycle_index]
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
    return observations, protocol_id, len(cycles)


def qualify_sdu_cell(
    observations: list[SDUCycleObservation],
    *,
    cell_id: int,
    member_name: str,
    protocol_id: str,
    raw_cycle_count: int,
    source_rule_sha256: str,
) -> SDUCellQualification:
    routine = [
        item
        for item in observations
        if item.measurement_class == "routine_discharge_capacity"
    ]
    diagnostic_count = len(observations) - len(routine)
    by_cycle = {item.raw_cycle_index: item for item in routine}
    reference = [
        by_cycle[index].discharge_capacity_Ah
        for index in range(1, 11)
        if index in by_cycle
    ]
    gaps = np.diff([item.raw_cycle_index for item in routine]).astype(float)
    gap_median = float(np.median(gaps)) if len(gaps) else None
    gap_q90 = float(np.quantile(gaps, 0.9)) if len(gaps) else None
    gap_max = float(gaps.max()) if len(gaps) else None

    base = {
        "source_family_id": "SDU_MULTI_STAGE_NMC",
        "campaign_id": "SDU_PRIMARY_USE_PHASE_2025",
        "internal_cell_key": f"SDU_PRIMARY_{cell_id:03d}",
        "member_name": member_name,
        "protocol_id": protocol_id,
        "raw_cycle_count": raw_cycle_count,
        "valid_capacity_cycle_count": len(observations),
        "routine_cycle_count": len(routine),
        "diagnostic_cycle_count": diagnostic_count,
        "invalid_capacity_cycle_count": raw_cycle_count - len(observations),
        "reference_observation_count": len(reference),
        "routine_inspection_gap_median": gap_median,
        "routine_inspection_gap_q90": gap_q90,
        "routine_inspection_gap_max": gap_max,
        "source_rule_sha256": source_rule_sha256,
    }
    if len(reference) < 5:
        return SDUCellQualification(
            **base,
            reference_capacity_Ah=None,
            threshold_capacity_Ah=None,
            exact_p100_routine_observed=100 in by_cycle,
            p100_routine_capacity_Ah=(
                by_cycle[100].discharge_capacity_Ah if 100 in by_cycle else None
            ),
            post_p100_routine_observation_count=sum(
                item.raw_cycle_index > 100 for item in routine
            ),
            at_risk_p100=False,
            censor_type=None,
            left_bound_coordinate=None,
            right_bound_coordinate=None,
            event_interval_width=None,
            post_event_recovery_observed=False,
            qualification_state="reference_observations_below_5",
        )
    reference_capacity = float(np.median(reference))
    threshold = 0.8 * reference_capacity
    p100 = by_cycle.get(100)
    post = [item for item in routine if item.raw_cycle_index > 100]
    at_risk = (
        p100 is not None
        and p100.discharge_capacity_Ah > threshold
        and len(post) >= 1
    )
    if not at_risk:
        state = (
            "exact_p100_routine_missing"
            if p100 is None
            else (
                "no_primary_routine_followup_after_p100"
                if not post
                else "not_at_risk_at_p100"
            )
        )
        return SDUCellQualification(
            **base,
            reference_capacity_Ah=reference_capacity,
            threshold_capacity_Ah=threshold,
            exact_p100_routine_observed=p100 is not None,
            p100_routine_capacity_Ah=(
                p100.discharge_capacity_Ah if p100 is not None else None
            ),
            post_p100_routine_observation_count=len(post),
            at_risk_p100=False,
            censor_type=None,
            left_bound_coordinate=None,
            right_bound_coordinate=None,
            event_interval_width=None,
            post_event_recovery_observed=False,
            qualification_state=state,
        )

    sequence = [p100, *post]
    event_position = next(
        (
            index
            for index, item in enumerate(sequence[1:], start=1)
            if item.discharge_capacity_Ah <= threshold
        ),
        None,
    )
    if event_position is None:
        left_bound = sequence[-1].raw_cycle_index
        return SDUCellQualification(
            **base,
            reference_capacity_Ah=reference_capacity,
            threshold_capacity_Ah=threshold,
            exact_p100_routine_observed=True,
            p100_routine_capacity_Ah=p100.discharge_capacity_Ah,
            post_p100_routine_observation_count=len(post),
            at_risk_p100=True,
            censor_type="right",
            left_bound_coordinate=left_bound,
            right_bound_coordinate=None,
            event_interval_width=None,
            post_event_recovery_observed=False,
            qualification_state="right_censored",
        )
    left_item = sequence[event_position - 1]
    right_item = sequence[event_position]
    recovery = any(
        item.discharge_capacity_Ah > threshold
        for item in sequence[event_position + 1 :]
    )
    return SDUCellQualification(
        **base,
        reference_capacity_Ah=reference_capacity,
        threshold_capacity_Ah=threshold,
        exact_p100_routine_observed=True,
        p100_routine_capacity_Ah=p100.discharge_capacity_Ah,
        post_p100_routine_observation_count=len(post),
        at_risk_p100=True,
        censor_type="interval",
        left_bound_coordinate=left_item.raw_cycle_index,
        right_bound_coordinate=right_item.raw_cycle_index,
        event_interval_width=right_item.raw_cycle_index - left_item.raw_cycle_index,
        post_event_recovery_observed=recovery,
        qualification_state="interval_event_observed",
    )


def qualify_sdu_archive(
    path: Path,
    *,
    source_rule_sha256: str,
    chunksize: int = 250_000,
) -> tuple[list[SDUCellQualification], dict[str, object]]:
    identity = validate_sdu_archive_identity(path)
    qualifications: list[SDUCellQualification] = []
    with ZipFile(path) as archive:
        for member, cell_id in zip(EXPECTED_MEMBERS, EXPECTED_CELL_IDS, strict=True):
            with archive.open(member) as header_stream:
                _read_header(header_stream)
            with archive.open(member) as data_stream:
                observations, protocol_id, raw_cycle_count = summarize_sdu_member(
                    data_stream,
                    expected_cell_id=cell_id,
                    chunksize=chunksize,
                )
            qualifications.append(
                qualify_sdu_cell(
                    observations,
                    cell_id=cell_id,
                    member_name=member,
                    protocol_id=protocol_id,
                    raw_cycle_count=raw_cycle_count,
                    source_rule_sha256=source_rule_sha256,
                )
            )
    at_risk = [item for item in qualifications if item.at_risk_p100]
    events = [item for item in at_risk if item.censor_type == "interval"]
    right_censored = [item for item in at_risk if item.censor_type == "right"]
    interval_widths = np.asarray(
        [item.event_interval_width for item in events], dtype=float
    )
    gaps = np.asarray(
        [
            value
            for item in qualifications
            for value in (
                [item.routine_inspection_gap_median]
                if item.routine_inspection_gap_median is not None
                else []
            )
        ],
        dtype=float,
    )
    gate_passed = len(at_risk) >= 25 and len(events) >= 25
    aggregate = {
        "execution_status": "completed",
        "scientific_gate_status": "passed" if gate_passed else "failed",
        "source_family_id": "SDU_MULTI_STAGE_NMC",
        "campaign_id": "SDU_PRIMARY_USE_PHASE_2025",
        "role": "development_only",
        "archive_identity": identity,
        "physical_cell_count": len(qualifications),
        "p100_at_risk_count": len(at_risk),
        "p100_interval_event_count": len(events),
        "p100_right_censor_count": len(right_censored),
        "interval_width_median": (
            float(np.median(interval_widths)) if len(interval_widths) else None
        ),
        "interval_width_q90": (
            float(np.quantile(interval_widths, 0.9)) if len(interval_widths) else None
        ),
        "interval_width_max": (
            float(interval_widths.max()) if len(interval_widths) else None
        ),
        "cell_median_routine_gap_median": (
            float(np.median(gaps)) if len(gaps) else None
        ),
        "cell_median_routine_gap_q90": (
            float(np.quantile(gaps, 0.9)) if len(gaps) else None
        ),
        "cell_median_routine_gap_max": float(gaps.max()) if len(gaps) else None,
        "post_event_recovery_cell_count": sum(
            item.post_event_recovery_observed for item in events
        ),
        "gate": {
            "minimum_p100_at_risk_cells": 25,
            "minimum_p100_interval_events": 25,
            "both_required": True,
            "sdu_family_interval_qualified": gate_passed,
            "threshold_lowered": False,
        },
        "source_rule_sha256": source_rule_sha256,
        "training_authorized": False,
        "holdout_scoring_authorized": False,
    }
    return qualifications, aggregate
