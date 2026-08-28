from __future__ import annotations

from bisect import bisect_right
from dataclasses import dataclass
import hashlib
import math
from pathlib import Path
from typing import Mapping, Sequence

import pandas as pd

from lifetwin.data.early_cycle_contract import MAIN_LANDMARK_CYCLES


ISU_ILCC_CAMPAIGN_ID = "ISU_ILCC_2024"
ISU_ILCC_SOURCE_FAMILY_ID = "UCONN_ISU_ILCC_AGING"
ISU_ILCC_SNAPSHOT_ID = "ISU_ILCC_FIGSHARE_V2_RAW_20260823"
ISU_ILCC_QREF_AH = 0.25
ISU_ILCC_L80_CAPACITY_AH = 0.20
ISU_ILCC_QREF_RULE_ID = "ISU_ILCC_PUBLISHED_RATED_0P25AH_V0"
ISU_ILCC_CAPACITY_RULE_ID = "ISU_ILCC_RAW_RPT_C5_DISCHARGE_CAPACITY_V0"
ISU_ILCC_CYCLE_INDEX_RULE_ID = "ISU_ILCC_DOCUMENTED_ONE_BASED_LIST_POSITION_V0"
ISU_ILCC_L80_RULE_ID = (
    "first_observed_raw_rpt_c5_soh_le_0p8_no_interpolation_v0"
)
ISU_ILCC_RULE_FILE_SHA256 = (
    "7810cb6377f5f3970bc69ab74d3d4c89d0dac237502d978a9a8984d6e0b127a8"
)
_REQUIRED_CYCLING_FIELDS = frozenset(
    {
        "capacity_discharge",
        "capacity_charge",
        "QV_discharge",
        "QV_charge",
        "start_stop_time",
        "time_series_discharge",
        "time_series_charge",
    }
)
_REQUIRED_RPT_FIELDS = frozenset(
    {
        "capacity_discharge_C_5",
        "capacity_charge_C_5",
        "capacity_discharge_C_2",
        "capacity_charge_C_2",
        "QV_discharge_C_5",
        "QV_charge_C_5",
        "QV_discharge_C_2",
        "QV_charge_C_2",
        "start_stop_time",
    }
)


class ISUILLCQualificationError(ValueError):
    """Raised when a cell cannot be evaluated under the frozen V0 rule."""


@dataclass(frozen=True)
class ISUILLCRPTObservation:
    source_position: int
    start_ns: int
    stop_ns: int
    mapped_cycle: int
    capacity_ah: float


@dataclass(frozen=True)
class ISUILLCCellEvaluation:
    physical_cell_id: str
    landmark_cycle: int
    prefix_complete: bool
    at_risk_at_landmark: bool
    outcome_status: str
    exclusion_reason: str
    l80_cycle: int | None
    followup_cycle: int | None
    released_prefix: tuple[tuple[int, float, float, str, str], ...]
    valid_mapped_rpt_count: int
    skipped_rpt_count: int


def verify_isu_ilcc_rule_artifact(path: str | Path) -> str:
    rule_path = Path(path)
    digest = hashlib.sha256(rule_path.read_bytes()).hexdigest()
    if digest != ISU_ILCC_RULE_FILE_SHA256:
        raise ISUILLCQualificationError("ISU-ILCC frozen rule artifact bytes changed")
    return digest


def _require_mapping(value: object, *, context: str) -> Mapping[str, object]:
    if not isinstance(value, Mapping):
        raise ISUILLCQualificationError(f"{context} must be an object")
    return value


def _require_sequence(value: object, *, context: str) -> Sequence[object]:
    if not isinstance(value, (list, tuple)):
        raise ISUILLCQualificationError(f"{context} must be a list")
    return value


def _positive_capacity(value: object, *, context: str) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ISUILLCQualificationError(f"{context} must be numeric")
    numeric = float(value)
    if not math.isfinite(numeric) or numeric <= 0.0:
        raise ISUILLCQualificationError(f"{context} must be finite and positive")
    return numeric


def _is_missing(value: object) -> bool:
    return value is None or value == [] or value == "[]" or value == ""


def _timestamp(value: object, *, context: str) -> tuple[int, str]:
    if _is_missing(value) or not isinstance(value, str):
        raise ISUILLCQualificationError(f"{context} must be a timestamp string")
    try:
        parsed = pd.Timestamp(value)
    except (TypeError, ValueError) as exc:
        raise ISUILLCQualificationError(f"{context} is not parseable") from exc
    if pd.isna(parsed):
        raise ISUILLCQualificationError(f"{context} is not parseable")
    if parsed.tzinfo is not None:
        parsed = parsed.tz_convert("UTC").tz_localize(None)
    try:
        timestamp_ns = int(parsed.value)
    except (OverflowError, ValueError) as exc:
        raise ISUILLCQualificationError(f"{context} is outside timestamp range") from exc
    normalized = parsed.to_pydatetime().isoformat(timespec="microseconds")
    return timestamp_ns, normalized


def _cycle_timeline(
    cycling: Mapping[str, object],
) -> tuple[list[int], list[str], list[str], int]:
    discharge = _require_mapping(
        cycling["time_series_discharge"], context="time_series_discharge"
    )
    starts = _require_sequence(
        discharge.get("start"), context="time_series_discharge.start"
    )
    stops = _require_sequence(
        discharge.get("stop"), context="time_series_discharge.stop"
    )
    raw_discharge_capacity = _require_sequence(
        cycling["capacity_discharge"], context="capacity_discharge"
    )
    cycle_count = len(raw_discharge_capacity)
    if len(starts) != cycle_count or len(stops) != cycle_count:
        raise ISUILLCQualificationError(
            "cycling discharge timestamps must align with capacity_discharge"
        )

    stop_ns: list[int] = []
    normalized_starts: list[str] = []
    normalized_stops: list[str] = []
    previous_stop: int | None = None
    for index, (start, stop) in enumerate(zip(starts, stops, strict=True), start=1):
        try:
            start_value, normalized_start = _timestamp(
                start, context=f"cycle {index} discharge start"
            )
            stop_value, normalized_stop = _timestamp(
                stop, context=f"cycle {index} discharge stop"
            )
        except ISUILLCQualificationError:
            break
        if start_value > stop_value or (
            previous_stop is not None and stop_value <= previous_stop
        ):
            break
        stop_ns.append(stop_value)
        normalized_starts.append(normalized_start)
        normalized_stops.append(normalized_stop)
        previous_stop = stop_value
    return stop_ns, normalized_starts, normalized_stops, cycle_count


def _mapped_rpt_observations(
    rpt: Mapping[str, object],
    *,
    cycle_stop_ns: Sequence[int],
    raw_cycle_count: int,
) -> tuple[tuple[ISUILLCRPTObservation, ...], int]:
    capacities = _require_sequence(
        rpt["capacity_discharge_C_5"], context="capacity_discharge_C_5"
    )
    times = _require_mapping(rpt["start_stop_time"], context="start_stop_time")
    starts = _require_sequence(times.get("start"), context="start_stop_time.start")
    stops = _require_sequence(times.get("stop"), context="start_stop_time.stop")
    if len(capacities) != len(starts) or len(capacities) != len(stops):
        raise ISUILLCQualificationError(
            "RPT capacity and start/stop arrays must have identical lengths"
        )

    observations: list[ISUILLCRPTObservation] = []
    skipped_count = 0
    previous_start: int | None = None
    timeline_complete = len(cycle_stop_ns) == raw_cycle_count
    for index, (capacity, start, stop) in enumerate(
        zip(capacities, starts, stops, strict=True), start=1
    ):
        try:
            capacity_ah = _positive_capacity(
                capacity, context=f"RPT C/5 discharge capacity at position {index}"
            )
            start_ns, _ = _timestamp(start, context=f"RPT start at position {index}")
            stop_ns, _ = _timestamp(stop, context=f"RPT stop at position {index}")
        except ISUILLCQualificationError:
            skipped_count += 1
            continue
        if start_ns > stop_ns:
            skipped_count += 1
            continue
        if previous_start is not None and start_ns <= previous_start:
            raise ISUILLCQualificationError(
                "valid RPT start timestamps are not strictly increasing"
            )
        previous_start = start_ns
        mapped_cycle = bisect_right(cycle_stop_ns, start_ns)
        if (
            not timeline_complete
            and cycle_stop_ns
            and start_ns > cycle_stop_ns[-1]
        ):
            skipped_count += 1
            continue
        if not timeline_complete and not cycle_stop_ns and raw_cycle_count > 0:
            skipped_count += 1
            continue
        observations.append(
            ISUILLCRPTObservation(
                source_position=index,
                start_ns=start_ns,
                stop_ns=stop_ns,
                mapped_cycle=mapped_cycle,
                capacity_ah=capacity_ah,
            )
        )
    return tuple(observations), skipped_count


def evaluate_isu_ilcc_cell(
    cycling_value: object,
    rpt_value: object,
    *,
    physical_cell_id: str,
    landmark_cycle: int,
) -> ISUILLCCellEvaluation:
    if landmark_cycle not in MAIN_LANDMARK_CYCLES:
        raise ISUILLCQualificationError(
            f"landmark_cycle must be one of {MAIN_LANDMARK_CYCLES}"
        )
    cycling = _require_mapping(cycling_value, context="cycling payload")
    rpt = _require_mapping(rpt_value, context="RPT payload")
    missing_cycling = sorted(_REQUIRED_CYCLING_FIELDS - set(cycling))
    missing_rpt = sorted(_REQUIRED_RPT_FIELDS - set(rpt))
    if missing_cycling or missing_rpt:
        raise ISUILLCQualificationError(
            f"required raw fields are missing: cycling={missing_cycling}, RPT={missing_rpt}"
        )

    discharge_capacities = _require_sequence(
        cycling["capacity_discharge"], context="capacity_discharge"
    )
    charge_capacities = _require_sequence(
        cycling["capacity_charge"], context="capacity_charge"
    )
    if len(discharge_capacities) != len(charge_capacities):
        raise ISUILLCQualificationError(
            "cycling charge and discharge capacity arrays must align"
        )
    cycle_stop_ns, normalized_starts, normalized_stops, raw_cycle_count = (
        _cycle_timeline(cycling)
    )
    observations, skipped_rpt_count = _mapped_rpt_observations(
        rpt,
        cycle_stop_ns=cycle_stop_ns,
        raw_cycle_count=raw_cycle_count,
    )

    prefix_rows: list[tuple[int, float, float, str, str]] = []
    prefix_complete = (
        raw_cycle_count >= landmark_cycle
        and len(cycle_stop_ns) >= landmark_cycle
    )
    if prefix_complete:
        for index in range(landmark_cycle):
            try:
                discharge_capacity = _positive_capacity(
                    discharge_capacities[index],
                    context=f"cycle {index + 1} discharge capacity",
                )
                charge_capacity = _positive_capacity(
                    charge_capacities[index],
                    context=f"cycle {index + 1} charge capacity",
                )
            except ISUILLCQualificationError:
                prefix_complete = False
                prefix_rows.clear()
                break
            prefix_rows.append(
                (
                    index + 1,
                    discharge_capacity,
                    charge_capacity,
                    normalized_starts[index],
                    normalized_stops[index],
                )
            )

    if not prefix_complete:
        return ISUILLCCellEvaluation(
            physical_cell_id=physical_cell_id,
            landmark_cycle=landmark_cycle,
            prefix_complete=False,
            at_risk_at_landmark=False,
            outcome_status="prefix_incomplete",
            exclusion_reason="missing_or_invalid_required_prefix_value",
            l80_cycle=None,
            followup_cycle=None,
            released_prefix=(),
            valid_mapped_rpt_count=len(observations),
            skipped_rpt_count=skipped_rpt_count,
        )

    prior = [item for item in observations if item.mapped_cycle <= landmark_cycle]
    if not prior:
        return ISUILLCCellEvaluation(
            physical_cell_id=physical_cell_id,
            landmark_cycle=landmark_cycle,
            prefix_complete=True,
            at_risk_at_landmark=False,
            outcome_status="other_excluded_after_prefix",
            exclusion_reason="no_valid_rpt_mapped_at_or_before_landmark",
            l80_cycle=None,
            followup_cycle=None,
            released_prefix=(),
            valid_mapped_rpt_count=len(observations),
            skipped_rpt_count=skipped_rpt_count,
        )

    first_crossing = next(
        (
            item
            for item in observations
            if item.capacity_ah <= ISU_ILCC_L80_CAPACITY_AH
        ),
        None,
    )
    latest_prior = prior[-1]
    at_risk = latest_prior.capacity_ah > ISU_ILCC_L80_CAPACITY_AH and (
        first_crossing is None or first_crossing.mapped_cycle > landmark_cycle
    )
    if not at_risk:
        return ISUILLCCellEvaluation(
            physical_cell_id=physical_cell_id,
            landmark_cycle=landmark_cycle,
            prefix_complete=True,
            at_risk_at_landmark=False,
            outcome_status="not_at_risk_at_landmark",
            exclusion_reason="observed_l80_at_or_before_landmark",
            l80_cycle=(first_crossing.mapped_cycle if first_crossing else None),
            followup_cycle=latest_prior.mapped_cycle,
            released_prefix=(),
            valid_mapped_rpt_count=len(observations),
            skipped_rpt_count=skipped_rpt_count,
        )

    post_landmark = [
        item for item in observations if item.mapped_cycle > landmark_cycle
    ]
    if first_crossing is not None:
        outcome_status = "observed_l80_after_landmark"
        exclusion_reason = ""
        l80_cycle = first_crossing.mapped_cycle
        followup_cycle = first_crossing.mapped_cycle
    elif post_landmark:
        outcome_status = "right_censored"
        exclusion_reason = ""
        l80_cycle = None
        followup_cycle = post_landmark[-1].mapped_cycle
    else:
        outcome_status = "outcome_missing"
        exclusion_reason = "no_valid_rpt_mapped_after_landmark"
        l80_cycle = None
        followup_cycle = latest_prior.mapped_cycle

    release = (
        tuple(prefix_rows)
        if outcome_status in {"observed_l80_after_landmark", "right_censored"}
        else ()
    )
    return ISUILLCCellEvaluation(
        physical_cell_id=physical_cell_id,
        landmark_cycle=landmark_cycle,
        prefix_complete=True,
        at_risk_at_landmark=True,
        outcome_status=outcome_status,
        exclusion_reason=exclusion_reason,
        l80_cycle=l80_cycle,
        followup_cycle=followup_cycle,
        released_prefix=release,
        valid_mapped_rpt_count=len(observations),
        skipped_rpt_count=skipped_rpt_count,
    )
