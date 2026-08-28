"""Forward A6 SDU interval qualification using the outcome-free identity crosswalk."""

from __future__ import annotations

from collections import Counter
import csv
import hashlib
from pathlib import Path
from typing import Callable, Sequence
from zipfile import ZipFile

import numpy as np

from lifetwin.data.interval_endpoint_variants_a5 import (
    CapacityVisit,
    derive_four_a5_variants,
)
from lifetwin.data.sdu_interval_qualification_v2 import (
    EXPECTED_MEMBERS,
    SDUCycleObservation,
    _read_header,
    summarize_sdu_member,
    validate_sdu_archive_identity,
)


EXPECTED_CROSSWALK_SHA256 = (
    "737bb69c1d71872f201cb70e73df7d02b96e26a1a18ab8a151de534ecfd9124a"
)
VARIANTS = ("primary_80", "persistence_80", "threshold_79", "threshold_81")


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def load_sdu_identity_crosswalk(path: str | Path) -> dict[str, tuple[int, str]]:
    source = Path(path)
    if _sha256(source) != EXPECTED_CROSSWALK_SHA256:
        raise ValueError("SDU A6 identity crosswalk hash drifted")
    with source.open(encoding="utf-8", newline="") as stream:
        rows = list(csv.DictReader(stream))
    if len(rows) != 86:
        raise ValueError("SDU A6 identity crosswalk row count drifted")
    mapping: dict[str, tuple[int, str]] = {}
    battery_ids: list[int] = []
    for row in rows:
        member = row["member_name"]
        battery_id = int(row["battery_id"])
        protocol_id = row["protocol_id"].strip()
        if member in mapping or not protocol_id:
            raise ValueError("SDU A6 identity crosswalk is invalid")
        mapping[member] = (battery_id, protocol_id)
        battery_ids.append(battery_id)
    if set(mapping) != set(EXPECTED_MEMBERS):
        raise ValueError("SDU A6 crosswalk member set drifted")
    if len(set(battery_ids)) != 86:
        raise ValueError("SDU A6 Battery_ID mapping is not one-to-one")
    return mapping


def _routine_visits(
    observations: Sequence[SDUCycleObservation],
) -> list[CapacityVisit]:
    return [
        CapacityVisit(item.raw_cycle_index, item.discharge_capacity_Ah)
        for item in observations
        if item.measurement_class == "routine_discharge_capacity"
    ]


def _gap_summary(visits: Sequence[CapacityVisit]) -> dict[str, float | None]:
    coordinates = np.asarray([item.coordinate for item in visits], dtype=float)
    gaps = np.diff(coordinates)
    return {
        "median": float(np.median(gaps)) if gaps.size else None,
        "q90": float(np.quantile(gaps, 0.9)) if gaps.size else None,
        "max": float(np.max(gaps)) if gaps.size else None,
    }


def derive_sdu_a6_record(
    observations: Sequence[SDUCycleObservation],
    *,
    member_name: str,
    battery_id: int,
    protocol_id: str,
    raw_cycle_count: int,
) -> dict[str, object]:
    routine = _routine_visits(observations)
    by_coordinate = {item.coordinate: item.capacity_Ah for item in routine}
    if len(by_coordinate) != len(routine):
        raise ValueError("SDU A6 routine cycle coordinate duplicated")
    reference_values = [
        by_coordinate[index] for index in range(1, 11) if index in by_coordinate
    ]
    if len(reference_values) >= 5:
        reference = float(np.median(reference_values))
        derived = derive_four_a5_variants(
            routine,
            reference_capacity_Ah=reference,
            landmark_coordinate=100,
        )
        variants = {name: item.to_dict() for name, item in derived.items()}
    else:
        # Represent structural failure explicitly; never invent a reference
        # capacity merely to satisfy the shared endpoint helper's type.
        by_coordinate = {item.coordinate: item.capacity_Ah for item in routine}
        exact_landmark = 100 in by_coordinate
        post_count = sum(value > 100 for value in by_coordinate)
        variants = {
            name: {
                "endpoint_id": endpoint_id,
                "landmark_coordinate": 100,
                "reference_capacity_Ah": None,
                "threshold_fraction": threshold,
                "threshold_capacity_Ah": None,
                "persistence_required": persistence,
                "exact_landmark_observed": exact_landmark,
                "landmark_capacity_Ah": by_coordinate.get(100),
                "post_landmark_observation_count": post_count,
                "at_risk": False,
                "censor_type": None,
                "left_bound_coordinate": None,
                "right_bound_coordinate": None,
                "event_interval_width": None,
                "first_crossing_recovery_observed": False,
                "state": "reference_observations_below_5",
            }
            for name, endpoint_id, threshold, persistence in (
                ("primary_80", "primary_first_crossing_80", 0.80, False),
                ("persistence_80", "sensitivity_persistence_confirmed_80", 0.80, True),
                ("threshold_79", "sensitivity_first_crossing_79", 0.79, False),
                ("threshold_81", "sensitivity_first_crossing_81", 0.81, False),
            )
        }
        reference = None
    return {
        "source_family_id": "SDU_MULTI_STAGE_NMC",
        "campaign_id": "SDU_PRIMARY_USE_PHASE_2025",
        "internal_cell_key": f"SDU_BATTERY_{battery_id:03d}",
        "member_name": member_name,
        "battery_id": battery_id,
        "protocol_id": protocol_id,
        "raw_cycle_count": raw_cycle_count,
        "valid_capacity_cycle_count": len(observations),
        "routine_capacity_cycle_count": len(routine),
        "diagnostic_capacity_cycle_count": len(observations) - len(routine),
        "reference_observation_count": len(reference_values),
        "reference_capacity_Ah": reference,
        "routine_inspection_gap": _gap_summary(routine),
        "identity_rule": "member_to_first_row_Battery_ID_one_to_one_A5_crosswalk",
        "variants": variants,
    }


def _variant_summary(records: Sequence[dict[str, object]], name: str) -> dict[str, object]:
    endpoints = [record["variants"][name] for record in records]  # type: ignore[index]
    at_risk = [item for item in endpoints if item["at_risk"]]  # type: ignore[index]
    events = [item for item in at_risk if item["censor_type"] == "interval"]  # type: ignore[index]
    right = [item for item in at_risk if item["censor_type"] == "right"]  # type: ignore[index]
    widths = np.asarray([item["event_interval_width"] for item in events], dtype=float)  # type: ignore[index]
    states = Counter(str(item["state"]) for item in endpoints)  # type: ignore[index]
    return {
        "p100_at_risk_count": len(at_risk),
        "p100_interval_event_count": len(events),
        "p100_right_censor_count": len(right),
        "qualification_state_counts": dict(sorted(states.items())),
        "qualification_state_count_sum": sum(states.values()),
        "first_crossing_recovery_count": sum(
            bool(item["first_crossing_recovery_observed"]) for item in at_risk  # type: ignore[index]
        ),
        "interval_width_median": float(np.median(widths)) if widths.size else None,
        "interval_width_q90": float(np.quantile(widths, 0.9)) if widths.size else None,
        "interval_width_max": float(np.max(widths)) if widths.size else None,
        "support_status": (
            "sufficient_25_25"
            if len(at_risk) >= 25 and len(events) >= 25
            else "insufficient_25_25"
        ),
    }


def aggregate_sdu_a6(records: Sequence[dict[str, object]]) -> dict[str, object]:
    if len(records) != 86:
        raise ValueError("SDU A6 must conserve all 86 physical members")
    variants = {name: _variant_summary(records, name) for name in VARIANTS}
    for result in variants.values():
        if result["qualification_state_count_sum"] != 86:
            raise ValueError("SDU A6 qualification-state conservation failed")
    primary = variants["primary_80"]
    scientific = (
        "passed_support_gate"
        if primary["support_status"] == "sufficient_25_25"
        else "failed_support_gate"
    )
    gaps = np.asarray(
        [
            record["routine_inspection_gap"]["median"]  # type: ignore[index]
            for record in records
            if record["routine_inspection_gap"]["median"] is not None  # type: ignore[index]
        ],
        dtype=float,
    )
    return {
        "run_id": "SDU_INTERVAL_QUALIFICATION_V2_1_A6_A2",
        "execution_status": "completed",
        "computation_status": "completed",
        "scientific_gate_status": scientific,
        "support_status": primary["support_status"],
        "source_family_id": "SDU_MULTI_STAGE_NMC",
        "role": "development_only",
        "physical_cell_count": len(records),
        "identity_crosswalk_one_to_one": True,
        "filename_equality_required": False,
        "post_failure_forward_identity_correction": True,
        "variants": variants,
        "cell_median_routine_gap_median": float(np.median(gaps)) if gaps.size else None,
        "cell_median_routine_gap_q90": float(np.quantile(gaps, 0.9)) if gaps.size else None,
        "cell_median_routine_gap_max": float(np.max(gaps)) if gaps.size else None,
        "source_family_count_increment": int(scientific == "passed_support_gate"),
        "same_run_id_retry_allowed": False,
        "training_authorized": False,
        "holdout_scoring_authorized": False,
    }


def qualify_sdu_archive_a6(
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
                observations, protocol, raw_cycle_count = summarize_sdu_member(
                    data_stream,
                    expected_cell_id=battery_id,
                    chunksize=chunksize,
                )
            if protocol != expected_protocol:
                raise ValueError("SDU A6 Protocol_ID differs from identity crosswalk")
            records.append(
                derive_sdu_a6_record(
                    observations,
                    member_name=member,
                    battery_id=battery_id,
                    protocol_id=protocol,
                    raw_cycle_count=raw_cycle_count,
                )
            )
            if progress is not None:
                progress(ordinal, len(EXPECTED_MEMBERS))
    return records, aggregate_sdu_a6(records)
