"""Frozen XJTU interval-L80 qualification primitives for protocol V2.1/A4.

The first-party archive contains six nested campaigns from one laboratory.
Qualification uses only actually observed full/test-capacity cycles and keeps
the source-provided outer-cycle coordinate.  The author's interpolated
degradation trajectory and imported cycle-life field are never accessed by
these functions.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass
import gc
import hashlib
import io
from pathlib import Path, PurePosixPath
from typing import Callable, Iterable, Sequence
from zipfile import ZipFile, ZipInfo

import numpy as np
from scipy.io import loadmat


EXPECTED_SIZE = 2_438_769_934
EXPECTED_MD5 = "a635cef9678e0de21f9d5c1f78a4342c"
EXPECTED_SHA256 = "009deeda5ca935bf7b6230497aa492db12af120b6fc5211a9af05352affe55b1"
EXPECTED_MEMBER_IDENTITY = (
    "3bd63892e37064c0748ed0cf91c815f2e46c48c8e71c083dbae4a0fa833b20de"
)
ARCHIVE_PREFIX = "Battery Dataset"
EXPOSED_MEMBER = f"{ARCHIVE_PREFIX}/Batch-1/2C_battery-1.mat"


def _members(batch: str, stem: str, count: int) -> tuple[str, ...]:
    return tuple(
        f"{ARCHIVE_PREFIX}/{batch}/{stem}_battery-{index}.mat"
        for index in range(1, count + 1)
    )


EXPECTED_CELL_MEMBERS = (
    *_members("Batch-1", "2C", 8),
    *_members("Batch-2", "3C", 15),
    *_members("Batch-3", "R2.5", 8),
    *_members("Batch-4", "R3", 8),
    *_members("Batch-5", "RW", 8),
    *_members("Batch-6", "Sim_satellite", 8),
)
EXPECTED_OTHER_MEMBERS = (
    f"{ARCHIVE_PREFIX}/Data Introduction-Chinese.pdf",
    f"{ARCHIVE_PREFIX}/Data Introduction-English.pdf",
    f"{ARCHIVE_PREFIX}/Temperature_Compensation_Data.mat",
)
EXPECTED_ALL_MEMBERS = frozenset((*EXPECTED_CELL_MEMBERS, *EXPECTED_OTHER_MEMBERS))


class XJTUIntervalQualificationError(ValueError):
    """Raised when the first-party XJTU representation violates the lock."""


@dataclass(frozen=True)
class XJTUTestCapacityObservation:
    raw_outer_cycle_index: int
    capacity_Ah: float
    description_class: str
    voltage_min_V: float
    voltage_max_V: float
    negative_current_sample_count: int


@dataclass(frozen=True)
class XJTUCellQualification:
    source_family_id: str
    campaign_id: str
    member_name: str
    custody_excluded: bool
    raw_outer_cycle_count: int | None
    valid_test_capacity_count: int
    reference_observation_count: int
    reference_capacity_Ah: float | None
    threshold_capacity_Ah: float | None
    exact_p100_test_capacity_observed: bool
    p100_capacity_Ah: float | None
    post_p100_test_observation_count: int
    at_risk_p100: bool
    censor_type: str | None
    left_bound_coordinate: int | None
    right_bound_coordinate: int | None
    event_interval_width: int | None
    post_event_recovery_observed: bool
    inspection_gap_median: float | None
    inspection_gap_q90: float | None
    inspection_gap_max: float | None
    measurement_class: str
    coordinate_class: str
    inspection_schedule_class: str
    qualification_state: str
    source_rule_sha256: str

    def to_dict(self) -> dict[str, object]:
        return asdict(self)


def _hash_file(path: Path) -> tuple[str, str]:
    md5 = hashlib.md5()  # noqa: S324 - publisher checksum identity only
    sha256 = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(4 * 1024 * 1024), b""):
            md5.update(block)
            sha256.update(block)
    return md5.hexdigest(), sha256.hexdigest()


def _member_identity(infos: Iterable[ZipInfo]) -> str:
    rows = [
        f"{info.filename}\t{info.file_size}\t{info.compress_size}\t{info.CRC:08x}"
        for info in sorted(infos, key=lambda item: item.filename)
        if not info.is_dir()
    ]
    return hashlib.sha256(("\n".join(rows) + "\n").encode()).hexdigest()


def validate_xjtu_archive_identity(path: Path) -> dict[str, object]:
    archive_path = path.resolve()
    if archive_path.stat().st_size != EXPECTED_SIZE:
        raise XJTUIntervalQualificationError("XJTU archive size mismatch")
    md5, sha256 = _hash_file(archive_path)
    if md5 != EXPECTED_MD5 or sha256 != EXPECTED_SHA256:
        raise XJTUIntervalQualificationError("XJTU archive hash mismatch")
    with ZipFile(archive_path) as archive:
        infos = [info for info in archive.infolist() if not info.is_dir()]
    names = frozenset(info.filename for info in infos)
    if names != EXPECTED_ALL_MEMBERS:
        raise XJTUIntervalQualificationError("XJTU member set mismatch")
    identity = _member_identity(infos)
    if identity != EXPECTED_MEMBER_IDENTITY:
        raise XJTUIntervalQualificationError("XJTU member identity mismatch")
    return {
        "size_bytes": EXPECTED_SIZE,
        "md5": md5,
        "sha256": sha256,
        "member_count": len(infos),
        "cell_member_count": len(EXPECTED_CELL_MEMBERS),
        "member_identity_sha256": identity,
    }


def _field_by_position(value: np.void, position: int, *, structure: str) -> object:
    names = value.dtype.names
    if names is None or len(names) <= position:
        raise XJTUIntervalQualificationError(
            f"{structure} has fewer than {position + 1} fields"
        )
    return value[names[position]]


def _numeric_vector(value: object, *, field: str) -> np.ndarray:
    try:
        array = np.asarray(value, dtype=float).reshape(-1)
    except (TypeError, ValueError) as exc:
        raise XJTUIntervalQualificationError(f"{field} is not numeric") from exc
    if array.size == 0 or not np.isfinite(array).all():
        raise XJTUIntervalQualificationError(f"{field} is empty or nonfinite")
    return array


def _matlab_text(value: object) -> str:
    array = np.asarray(value)
    while array.dtype == object and array.size == 1:
        array = np.asarray(array.reshape(-1)[0])
    if array.dtype.kind == "U":
        return "".join(str(item) for item in array.reshape(-1))
    if array.dtype.kind == "S":
        return b"".join(array.reshape(-1).tolist()).decode("utf-8", errors="strict")
    raise XJTUIntervalQualificationError("cycle description is not a MATLAB string")


def _normalise_description(value: object) -> str:
    return " ".join(_matlab_text(value).strip().lower().split())


def _is_test_capacity_description(description: str) -> bool:
    return "test capacity" in description


def parse_xjtu_member_bytes(payload: bytes) -> tuple[list[XJTUTestCapacityObservation], int]:
    """Parse one unexposed cell and return raw observed test-capacity visits.

    ``loadmat`` necessarily materialises the two source structs.  Only the
    second summary field (capacity) and per-cycle description/voltage/current
    fields are explicitly accessed.  The imported lifetime field is not read.
    """

    try:
        material = loadmat(
            io.BytesIO(payload),
            variable_names=("data", "summary"),
            struct_as_record=True,
            squeeze_me=False,
        )
    except Exception as exc:  # scipy emits several format-specific exceptions
        raise XJTUIntervalQualificationError("XJTU MAT parse failed") from exc
    if "data" not in material or "summary" not in material:
        raise XJTUIntervalQualificationError("XJTU MAT lacks data or summary")
    data = np.asarray(material["data"])
    summary = np.asarray(material["summary"])
    if data.ndim != 2 or data.shape[0] != 1 or data.shape[1] < 1:
        raise XJTUIntervalQualificationError("XJTU data shape changed")
    if summary.shape != (1, 1):
        raise XJTUIntervalQualificationError("XJTU summary shape changed")
    if data.dtype.names is None or len(data.dtype.names) != 8:
        raise XJTUIntervalQualificationError("XJTU data field count changed")
    if summary.dtype.names is None or len(summary.dtype.names) < 10:
        raise XJTUIntervalQualificationError("XJTU summary field count changed")

    capacity_source = _field_by_position(
        summary[0, 0], 1, structure="summary"
    )
    capacities = _numeric_vector(capacity_source, field="summary capacity")
    raw_cycle_count = int(data.shape[1])
    if capacities.size != raw_cycle_count:
        raise XJTUIntervalQualificationError(
            "summary capacity length differs from outer-cycle count"
        )

    observations: list[XJTUTestCapacityObservation] = []
    for offset in range(raw_cycle_count):
        cycle = data[0, offset]
        description = _normalise_description(
            _field_by_position(cycle, 7, structure="data cycle")
        )
        if not _is_test_capacity_description(description):
            continue
        voltage = _numeric_vector(
            _field_by_position(cycle, 2, structure="data cycle"),
            field="cycle voltage",
        )
        current = _numeric_vector(
            _field_by_position(cycle, 3, structure="data cycle"),
            field="cycle current",
        )
        if voltage.size != current.size or voltage.size < 10:
            continue
        negative_count = int(np.count_nonzero(current < -0.05))
        voltage_min = float(np.min(voltage))
        voltage_max = float(np.max(voltage))
        capacity = float(capacities[offset])
        trace_eligible = (
            negative_count >= 2
            and voltage_min <= 2.55
            and voltage_max >= 4.15
            and 0.0 < capacity <= 3.0
        )
        if not trace_eligible:
            continue
        observations.append(
            XJTUTestCapacityObservation(
                raw_outer_cycle_index=offset + 1,
                capacity_Ah=capacity,
                description_class="observed_full_test_capacity",
                voltage_min_V=voltage_min,
                voltage_max_V=voltage_max,
                negative_current_sample_count=negative_count,
            )
        )
    del material, data, summary, capacity_source, capacities
    gc.collect()
    return observations, raw_cycle_count


def _batch_from_member(member_name: str) -> str:
    parts = PurePosixPath(member_name).parts
    if len(parts) != 3 or parts[0] != ARCHIVE_PREFIX:
        raise XJTUIntervalQualificationError("unexpected XJTU member path")
    batch = parts[1]
    if batch not in {f"Batch-{index}" for index in range(1, 7)}:
        raise XJTUIntervalQualificationError("unexpected XJTU batch")
    return batch


def _inspection_schedule(batch: str) -> str:
    return {
        "Batch-1": "full_discharge_every_outer_cycle",
        "Batch-2": "full_discharge_every_outer_cycle",
        "Batch-3": "full_discharge_every_outer_cycle",
        "Batch-4": "capacity_test_after_each_outer_cycle",
        "Batch-5": "capacity_test_after_cycle20_then_approximately_every11",
        "Batch-6": "capacity_test_approximately_every5",
    }[batch]


def _empty_qualification(
    *,
    member_name: str,
    source_rule_sha256: str,
    custody_excluded: bool,
    state: str,
    raw_outer_cycle_count: int | None,
    valid_test_capacity_count: int,
    reference_observation_count: int,
    exact_p100: bool,
    p100_capacity: float | None,
    post_count: int,
    reference_capacity: float | None,
    threshold: float | None,
    gaps: tuple[float | None, float | None, float | None],
) -> XJTUCellQualification:
    batch = _batch_from_member(member_name)
    return XJTUCellQualification(
        source_family_id="XJTU_NMC",
        campaign_id=f"XJTU_{batch.upper().replace('-', '_')}",
        member_name=member_name,
        custody_excluded=custody_excluded,
        raw_outer_cycle_count=raw_outer_cycle_count,
        valid_test_capacity_count=valid_test_capacity_count,
        reference_observation_count=reference_observation_count,
        reference_capacity_Ah=reference_capacity,
        threshold_capacity_Ah=threshold,
        exact_p100_test_capacity_observed=exact_p100,
        p100_capacity_Ah=p100_capacity,
        post_p100_test_observation_count=post_count,
        at_risk_p100=False,
        censor_type=None,
        left_bound_coordinate=None,
        right_bound_coordinate=None,
        event_interval_width=None,
        post_event_recovery_observed=False,
        inspection_gap_median=gaps[0],
        inspection_gap_q90=gaps[1],
        inspection_gap_max=gaps[2],
        measurement_class="xjtu_observed_full_test_discharge_capacity",
        coordinate_class="xjtu_source_outer_cycle_index",
        inspection_schedule_class=_inspection_schedule(batch),
        qualification_state=state,
        source_rule_sha256=source_rule_sha256,
    )


def excluded_xjtu_cell(
    member_name: str, *, source_rule_sha256: str
) -> XJTUCellQualification:
    if member_name != EXPOSED_MEMBER:
        raise XJTUIntervalQualificationError("only the recorded exposed member may be excluded")
    return _empty_qualification(
        member_name=member_name,
        source_rule_sha256=source_rule_sha256,
        custody_excluded=True,
        state="custody_excluded_pre_numeric_after_length_exposure",
        raw_outer_cycle_count=None,
        valid_test_capacity_count=0,
        reference_observation_count=0,
        exact_p100=False,
        p100_capacity=None,
        post_count=0,
        reference_capacity=None,
        threshold=None,
        gaps=(None, None, None),
    )


def qualify_xjtu_cell(
    observations: Sequence[XJTUTestCapacityObservation],
    *,
    member_name: str,
    raw_outer_cycle_count: int,
    source_rule_sha256: str,
) -> XJTUCellQualification:
    ordered = sorted(observations, key=lambda item: item.raw_outer_cycle_index)
    coordinates = [item.raw_outer_cycle_index for item in ordered]
    if len(coordinates) != len(set(coordinates)) or any(
        current <= previous
        for previous, current in zip(coordinates, coordinates[1:])
    ):
        raise XJTUIntervalQualificationError("test-capacity coordinates are not unique")
    if any(index < 1 or index > raw_outer_cycle_count for index in coordinates):
        raise XJTUIntervalQualificationError("test-capacity coordinate out of range")
    by_cycle = {item.raw_outer_cycle_index: item for item in ordered}
    reference = [
        by_cycle[index].capacity_Ah for index in range(1, 11) if index in by_cycle
    ]
    gap_values = np.diff(coordinates).astype(float)
    gaps = (
        float(np.median(gap_values)) if gap_values.size else None,
        float(np.quantile(gap_values, 0.9)) if gap_values.size else None,
        float(np.max(gap_values)) if gap_values.size else None,
    )
    p100 = by_cycle.get(100)
    post = [item for item in ordered if item.raw_outer_cycle_index > 100]
    if len(reference) < 5:
        return _empty_qualification(
            member_name=member_name,
            source_rule_sha256=source_rule_sha256,
            custody_excluded=False,
            state="reference_observations_below_5",
            raw_outer_cycle_count=raw_outer_cycle_count,
            valid_test_capacity_count=len(ordered),
            reference_observation_count=len(reference),
            exact_p100=p100 is not None,
            p100_capacity=p100.capacity_Ah if p100 is not None else None,
            post_count=len(post),
            reference_capacity=None,
            threshold=None,
            gaps=gaps,
        )
    reference_capacity = float(np.median(reference))
    threshold = 0.8 * reference_capacity
    if p100 is None or not post or p100.capacity_Ah <= threshold:
        state = (
            "exact_p100_test_capacity_missing"
            if p100 is None
            else (
                "no_test_capacity_followup_after_p100"
                if not post
                else "not_at_risk_at_p100"
            )
        )
        return _empty_qualification(
            member_name=member_name,
            source_rule_sha256=source_rule_sha256,
            custody_excluded=False,
            state=state,
            raw_outer_cycle_count=raw_outer_cycle_count,
            valid_test_capacity_count=len(ordered),
            reference_observation_count=len(reference),
            exact_p100=p100 is not None,
            p100_capacity=p100.capacity_Ah if p100 is not None else None,
            post_count=len(post),
            reference_capacity=reference_capacity,
            threshold=threshold,
            gaps=gaps,
        )

    base = _empty_qualification(
        member_name=member_name,
        source_rule_sha256=source_rule_sha256,
        custody_excluded=False,
        state="placeholder",
        raw_outer_cycle_count=raw_outer_cycle_count,
        valid_test_capacity_count=len(ordered),
        reference_observation_count=len(reference),
        exact_p100=True,
        p100_capacity=p100.capacity_Ah,
        post_count=len(post),
        reference_capacity=reference_capacity,
        threshold=threshold,
        gaps=gaps,
    ).to_dict()
    sequence = [p100, *post]
    event_position = next(
        (
            index
            for index, item in enumerate(sequence[1:], start=1)
            if item.capacity_Ah <= threshold
        ),
        None,
    )
    base["at_risk_p100"] = True
    if event_position is None:
        base.update(
            censor_type="right",
            left_bound_coordinate=sequence[-1].raw_outer_cycle_index,
            qualification_state="right_censored",
        )
        return XJTUCellQualification(**base)
    left = sequence[event_position - 1]
    right = sequence[event_position]
    recovery = any(
        item.capacity_Ah > threshold for item in sequence[event_position + 1 :]
    )
    base.update(
        censor_type="interval",
        left_bound_coordinate=left.raw_outer_cycle_index,
        right_bound_coordinate=right.raw_outer_cycle_index,
        event_interval_width=right.raw_outer_cycle_index - left.raw_outer_cycle_index,
        post_event_recovery_observed=recovery,
        qualification_state="interval_event_observed",
    )
    return XJTUCellQualification(**base)


def aggregate_xjtu_qualification(
    qualifications: Sequence[XJTUCellQualification],
    *,
    archive_identity: dict[str, object],
    source_rule_sha256: str,
) -> dict[str, object]:
    if len(qualifications) != 55:
        raise XJTUIntervalQualificationError("XJTU qualification must retain 55 rows")
    exposed = [row for row in qualifications if row.custody_excluded]
    if len(exposed) != 1 or exposed[0].member_name != EXPOSED_MEMBER:
        raise XJTUIntervalQualificationError("XJTU custody exclusion changed")
    at_risk = [row for row in qualifications if row.at_risk_p100]
    events = [row for row in at_risk if row.censor_type == "interval"]
    censored = [row for row in at_risk if row.censor_type == "right"]
    widths = np.asarray(
        [row.event_interval_width for row in events], dtype=float
    )
    gaps = np.asarray(
        [row.inspection_gap_median for row in at_risk if row.inspection_gap_median is not None],
        dtype=float,
    )
    gate = len(at_risk) >= 25 and len(events) >= 25
    return {
        "run_id": "XJTU_INTERVAL_QUALIFICATION_V2_1_A4_A1",
        "execution_status": "completed",
        "computation_status": "completed",
        "scientific_gate_status": "passed" if gate else "failed_support_gate",
        "support_status": "sufficient_25_25" if gate else "insufficient_25_25",
        "source_family_id": "XJTU_NMC",
        "evidence_role": "process_sealed_internal_holdout_with_aggregate_qualification_exposure",
        "archive_identity": archive_identity,
        "source_rule_sha256": source_rule_sha256,
        "physical_cell_file_count": 55,
        "custody_excluded_cell_count": 1,
        "numerically_qualified_cell_count": 54,
        "p100_at_risk_count": len(at_risk),
        "p100_interval_event_count": len(events),
        "p100_right_censor_count": len(censored),
        "interval_width_median": float(np.median(widths)) if widths.size else None,
        "interval_width_q90": float(np.quantile(widths, 0.9)) if widths.size else None,
        "interval_width_max": float(np.max(widths)) if widths.size else None,
        "cell_median_inspection_gap_median": float(np.median(gaps)) if gaps.size else None,
        "cell_median_inspection_gap_q90": float(np.quantile(gaps, 0.9)) if gaps.size else None,
        "post_event_recovery_cell_count": sum(
            row.post_event_recovery_observed for row in events
        ),
        "imported_cycle_life_used": False,
        "interpolation_used": False,
        "extrapolation_used": False,
        "individual_truth_released_to_modeling_path": False,
        "training_authorized": False,
        "holdout_scoring_authorized": False,
    }


def qualify_xjtu_archive(
    path: Path,
    *,
    source_rule_sha256: str,
    progress: Callable[[int, int], None] | None = None,
) -> tuple[list[XJTUCellQualification], dict[str, object]]:
    identity = validate_xjtu_archive_identity(path)
    results: list[XJTUCellQualification] = []
    total = len(EXPECTED_CELL_MEMBERS)
    with ZipFile(path) as archive:
        for position, member in enumerate(EXPECTED_CELL_MEMBERS, start=1):
            if member == EXPOSED_MEMBER:
                result = excluded_xjtu_cell(
                    member, source_rule_sha256=source_rule_sha256
                )
            else:
                payload = archive.read(member)
                try:
                    observations, raw_count = parse_xjtu_member_bytes(payload)
                finally:
                    del payload
                    gc.collect()
                result = qualify_xjtu_cell(
                    observations,
                    member_name=member,
                    raw_outer_cycle_count=raw_count,
                    source_rule_sha256=source_rule_sha256,
                )
            results.append(result)
            if progress is not None:
                progress(position, total)
    aggregate = aggregate_xjtu_qualification(
        results,
        archive_identity=identity,
        source_rule_sha256=source_rule_sha256,
    )
    return results, aggregate


def custody_truth_rows(
    qualifications: Sequence[XJTUCellQualification],
    *,
    opaque_id: Callable[[str], str],
) -> list[dict[str, object]]:
    rows: list[dict[str, object]] = []
    for item in qualifications:
        rows.append(
            {
                "opaque_cell_id": opaque_id(item.member_name),
                "member_name": item.member_name,
                "source_family_id": item.source_family_id,
                "campaign_id": item.campaign_id,
                "custody_excluded": item.custody_excluded,
                "at_risk_p100": item.at_risk_p100,
                "censor_type": item.censor_type,
                "left_bound_coordinate": item.left_bound_coordinate,
                "right_bound_coordinate": item.right_bound_coordinate,
                "measurement_class": item.measurement_class,
                "coordinate_class": item.coordinate_class,
                "inspection_schedule_class": item.inspection_schedule_class,
                "qualification_state": item.qualification_state,
                "source_rule_sha256": item.source_rule_sha256,
            }
        )
    return rows
