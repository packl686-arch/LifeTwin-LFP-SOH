from __future__ import annotations

import csv
from dataclasses import dataclass
import io
import math
from typing import BinaryIO, Sequence


TONGJI_CAMPAIGN_ID = "TONGJI_MULTI_CHEM_2022"
TONGJI_SOURCE_FAMILY_ID = "TONGJI_COMMERCIAL_18650"
TONGJI_SNAPSHOT_ID = "TONGJI_ZENODO_6405084_REVISION_2_RAW_20260823"
TONGJI_QREF_RULE_ID = "TONGJI_PUBLISHED_NOMINAL_CAPACITY_BY_STRATUM_V0"
TONGJI_L80_RULE_ID = (
    "first_observed_raw_cycle_max_q_discharge_le_0p8_qref_no_interpolation_v0"
)
TONGJI_EXPECTED_HEADER = (
    "time/s",
    "control/V/mA",
    "Ecell/V",
    "<I>/mA",
    "Q discharge/mA.h",
    "Q charge/mA.h",
    "control/V",
    "control/mA",
    "cycle number",
)


class TongjiQualificationError(ValueError):
    """Raised when a Tongji CSV cannot be evaluated under the frozen rule."""


@dataclass(frozen=True)
class TongjiCellEvaluation:
    physical_cell_id: str
    landmark_cycle: int
    prefix_complete: bool
    at_risk_at_landmark: bool
    outcome_status: str
    exclusion_reason: str
    l80_cycle: int | None
    followup_cycle: int | None
    valid_cycle_count: int
    raw_data_row_count: int
    blank_row_count: int
    wrong_width_row_count: int
    invalid_cycle_number_row_count: int
    nonpositive_cycle_number_row_count: int
    invalid_capacity_row_count: int
    observed_positive_cycle_gap_count: int
    source_drained_to_eof: bool


def _parse_positive_integer_cycle(value: str) -> int | None:
    raw = value.strip()
    if not raw:
        return None
    try:
        numeric = float(raw)
    except ValueError:
        return None
    if not math.isfinite(numeric) or not numeric.is_integer():
        return None
    return int(numeric)


def _parse_positive_finite_capacity(value: str) -> float | None:
    raw = value.strip()
    if not raw:
        return None
    try:
        numeric = float(raw)
    except ValueError:
        return None
    if not math.isfinite(numeric) or numeric <= 0.0:
        return None
    return numeric


def _evaluation(
    *,
    physical_cell_id: str,
    landmark_cycle: int,
    threshold_mah: float,
    capacities: dict[int, float],
    structurally_invalid: bool,
    structural_reason: str,
    raw_data_row_count: int,
    blank_row_count: int,
    wrong_width_row_count: int,
    invalid_cycle_number_row_count: int,
    nonpositive_cycle_number_row_count: int,
    invalid_capacity_row_count: int,
    source_drained_to_eof: bool,
) -> TongjiCellEvaluation:
    sorted_cycles = sorted(capacities)
    gap_count = 0
    if sorted_cycles:
        gap_count = sorted_cycles[-1] - sorted_cycles[0] + 1 - len(sorted_cycles)
    common = {
        "physical_cell_id": physical_cell_id,
        "landmark_cycle": landmark_cycle,
        "valid_cycle_count": len(capacities),
        "raw_data_row_count": raw_data_row_count,
        "blank_row_count": blank_row_count,
        "wrong_width_row_count": wrong_width_row_count,
        "invalid_cycle_number_row_count": invalid_cycle_number_row_count,
        "nonpositive_cycle_number_row_count": nonpositive_cycle_number_row_count,
        "invalid_capacity_row_count": invalid_capacity_row_count,
        "observed_positive_cycle_gap_count": gap_count,
        "source_drained_to_eof": source_drained_to_eof,
    }
    if structurally_invalid:
        return TongjiCellEvaluation(
            **common,
            prefix_complete=False,
            at_risk_at_landmark=False,
            outcome_status="prefix_incomplete",
            exclusion_reason=structural_reason,
            l80_cycle=None,
            followup_cycle=(sorted_cycles[-1] if sorted_cycles else None),
        )
    required_cycles = range(1, landmark_cycle + 1)
    if any(cycle not in capacities for cycle in required_cycles):
        return TongjiCellEvaluation(
            **common,
            prefix_complete=False,
            at_risk_at_landmark=False,
            outcome_status="prefix_incomplete",
            exclusion_reason="missing_valid_capacity_in_required_raw_cycle_1_to_p",
            l80_cycle=None,
            followup_cycle=(sorted_cycles[-1] if sorted_cycles else None),
        )

    first_crossing = next(
        (cycle for cycle in sorted_cycles if capacities[cycle] <= threshold_mah),
        None,
    )
    if first_crossing is not None and first_crossing <= landmark_cycle:
        return TongjiCellEvaluation(
            **common,
            prefix_complete=True,
            at_risk_at_landmark=False,
            outcome_status="not_at_risk_at_landmark",
            exclusion_reason="observed_l80_at_or_before_landmark",
            l80_cycle=first_crossing,
            followup_cycle=first_crossing,
        )

    post_landmark = [cycle for cycle in sorted_cycles if cycle > landmark_cycle]
    if first_crossing is not None:
        status = "observed_l80_after_landmark"
        reason = ""
        l80_cycle = first_crossing
        followup_cycle = first_crossing
    elif post_landmark:
        status = "right_censored"
        reason = ""
        l80_cycle = None
        followup_cycle = post_landmark[-1]
    else:
        status = "outcome_missing"
        reason = "no_valid_capacity_after_landmark"
        l80_cycle = None
        followup_cycle = landmark_cycle
    return TongjiCellEvaluation(
        **common,
        prefix_complete=True,
        at_risk_at_landmark=True,
        outcome_status=status,
        exclusion_reason=reason,
        l80_cycle=l80_cycle,
        followup_cycle=followup_cycle,
    )


def evaluate_tongji_csv_member(
    stream: BinaryIO,
    *,
    physical_cell_id: str,
    landmark_cycle: int,
    q_ref_mah: float,
    l80_threshold_mah: float,
    expected_header: Sequence[str] = TONGJI_EXPECTED_HEADER,
) -> TongjiCellEvaluation:
    if landmark_cycle not in {50, 100}:
        raise TongjiQualificationError("landmark cycle must be 50 or 100")
    if (
        not math.isfinite(q_ref_mah)
        or not math.isfinite(l80_threshold_mah)
        or q_ref_mah <= 0.0
        or l80_threshold_mah <= 0.0
        or not math.isclose(l80_threshold_mah, 0.8 * q_ref_mah)
    ):
        raise TongjiQualificationError("Q_ref and inclusive L80 threshold are invalid")

    capacities: dict[int, float] = {}
    raw_data_row_count = 0
    blank_row_count = 0
    wrong_width_row_count = 0
    invalid_cycle_number_row_count = 0
    nonpositive_cycle_number_row_count = 0
    invalid_capacity_row_count = 0
    structurally_invalid = False
    structural_reason = ""
    source_drained_to_eof = False

    text = io.TextIOWrapper(stream, encoding="utf-8-sig", errors="strict", newline="")
    try:
        reader = csv.reader(text, delimiter=",", strict=True)
        try:
            header = next(reader)
        except StopIteration as exc:
            raise TongjiQualificationError("CSV member is empty") from exc
        normalized_header = tuple(value.strip() for value in header)
        if normalized_header != tuple(expected_header):
            structurally_invalid = True
            structural_reason = "unexpected_csv_header"
        for row in reader:
            if not row or all(not value.strip() for value in row):
                blank_row_count += 1
                continue
            raw_data_row_count += 1
            if len(row) != len(expected_header):
                wrong_width_row_count += 1
                structurally_invalid = True
                structural_reason = structural_reason or "nonblank_row_width_mismatch"
                continue
            cycle = _parse_positive_integer_cycle(row[8])
            if cycle is None:
                invalid_cycle_number_row_count += 1
                structurally_invalid = True
                structural_reason = structural_reason or "nonintegral_cycle_number"
                continue
            if cycle <= 0:
                nonpositive_cycle_number_row_count += 1
                continue
            capacity = _parse_positive_finite_capacity(row[4])
            if capacity is None:
                invalid_capacity_row_count += 1
                continue
            previous = capacities.get(cycle)
            if previous is None or capacity > previous:
                capacities[cycle] = capacity
        source_drained_to_eof = text.read(1) == ""
    except (UnicodeDecodeError, csv.Error) as exc:
        raise TongjiQualificationError("CSV decoding or parsing failed") from exc
    finally:
        text.close()

    if not source_drained_to_eof:
        raise TongjiQualificationError("CSV member was not drained to EOF")
    return _evaluation(
        physical_cell_id=physical_cell_id,
        landmark_cycle=landmark_cycle,
        threshold_mah=l80_threshold_mah,
        capacities=capacities,
        structurally_invalid=structurally_invalid,
        structural_reason=structural_reason,
        raw_data_row_count=raw_data_row_count,
        blank_row_count=blank_row_count,
        wrong_width_row_count=wrong_width_row_count,
        invalid_cycle_number_row_count=invalid_cycle_number_row_count,
        nonpositive_cycle_number_row_count=nonpositive_cycle_number_row_count,
        invalid_capacity_row_count=invalid_capacity_row_count,
        source_drained_to_eof=source_drained_to_eof,
    )

