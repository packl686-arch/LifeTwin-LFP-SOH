"""A6 interval recertification for the sparse-RPT ISU-ILCC development source."""

from __future__ import annotations

from collections import Counter
import math
from pathlib import Path
from typing import Callable, Mapping, Sequence
import zipfile

import numpy as np

from lifetwin.data.isu_ilcc_member_probe import (
    CYCLING_REQUIRED_FIELDS,
    CYCLING_SELECTED_FIELDS,
    RPT_REQUIRED_FIELDS,
    RPT_SELECTED_FIELDS,
)
from lifetwin.data.isu_ilcc_qualification import (
    ISU_ILCC_QREF_AH,
    ISUILLCRPTObservation,
    _cycle_timeline,
    _mapped_rpt_observations,
    _require_mapping,
    evaluate_isu_ilcc_cell,
)
from lifetwin.data.isu_ilcc_qualification_run import (
    _json_member_map,
    _project_member,
)


VARIANTS = ("primary_80", "persistence_80", "threshold_79", "threshold_81")


def derive_isu_interval_variant(
    observations: Sequence[ISUILLCRPTObservation],
    *,
    prefix_complete: bool,
    threshold_fraction: float,
    persistence_required: bool,
    endpoint_id: str,
    landmark_coordinate: int = 100,
) -> dict[str, object]:
    if not 0 < threshold_fraction < 1:
        raise ValueError("threshold fraction must lie in (0, 1)")
    ordered = sorted(observations, key=lambda item: (item.start_ns, item.source_position))
    if any(not math.isfinite(item.capacity_ah) or item.capacity_ah <= 0 for item in ordered):
        raise ValueError("ISU mapped RPT capacity is invalid")
    threshold = threshold_fraction * ISU_ILCC_QREF_AH
    prior = [item for item in ordered if item.mapped_cycle <= landmark_coordinate]
    post = [item for item in ordered if item.mapped_cycle > landmark_coordinate]
    common = {
        "endpoint_id": endpoint_id,
        "landmark_coordinate": landmark_coordinate,
        "reference_capacity_Ah": ISU_ILCC_QREF_AH,
        "threshold_fraction": threshold_fraction,
        "threshold_capacity_Ah": threshold,
        "persistence_required": persistence_required,
        "exact_landmark_observed": any(
            item.mapped_cycle == landmark_coordinate for item in ordered
        ),
        "landmark_anchor_coordinate": prior[-1].mapped_cycle if prior else None,
        "post_landmark_observation_count": len(post),
    }
    if not prefix_complete:
        return {
            **common,
            "at_risk": False,
            "censor_type": None,
            "left_bound_coordinate": None,
            "right_bound_coordinate": None,
            "event_interval_width": None,
            "first_crossing_recovery_observed": False,
            "state": "prefix_incomplete",
        }
    if not prior:
        return {
            **common,
            "at_risk": False,
            "censor_type": None,
            "left_bound_coordinate": None,
            "right_bound_coordinate": None,
            "event_interval_width": None,
            "first_crossing_recovery_observed": False,
            "state": "no_valid_rpt_at_or_before_landmark",
        }
    if any(item.capacity_ah <= threshold for item in prior):
        return {
            **common,
            "at_risk": False,
            "censor_type": None,
            "left_bound_coordinate": None,
            "right_bound_coordinate": None,
            "event_interval_width": None,
            "first_crossing_recovery_observed": False,
            "state": "observed_crossing_at_or_before_landmark",
        }
    if not post:
        return {
            **common,
            "at_risk": False,
            "censor_type": None,
            "left_bound_coordinate": None,
            "right_bound_coordinate": None,
            "event_interval_width": None,
            "first_crossing_recovery_observed": False,
            "state": "no_valid_rpt_followup_after_landmark",
        }

    sequence = [prior[-1], *post]
    first_crossing = next(
        (
            index
            for index, item in enumerate(sequence[1:], start=1)
            if item.capacity_ah <= threshold
        ),
        None,
    )
    recovery = bool(
        first_crossing is not None
        and any(item.capacity_ah > threshold for item in sequence[first_crossing + 1 :])
    )
    if persistence_required:
        event_position = next(
            (
                index
                for index in range(1, len(sequence) - 1)
                if sequence[index].capacity_ah <= threshold
                and sequence[index + 1].capacity_ah <= threshold
            ),
            None,
        )
    else:
        event_position = first_crossing
    if event_position is None:
        above = [item for item in sequence if item.capacity_ah > threshold]
        censor = above[-1]
        return {
            **common,
            "at_risk": True,
            "censor_type": "right",
            "left_bound_coordinate": censor.mapped_cycle,
            "right_bound_coordinate": None,
            "event_interval_width": None,
            "first_crossing_recovery_observed": recovery,
            "state": (
                "right_censored_no_persistent_event"
                if persistence_required
                else "right_censored"
            ),
        }
    above_before = [
        item for item in sequence[:event_position] if item.capacity_ah > threshold
    ]
    left = above_before[-1]
    right = sequence[event_position]
    width = right.mapped_cycle - left.mapped_cycle
    if width <= 0:
        return {
            **common,
            "at_risk": True,
            "censor_type": None,
            "left_bound_coordinate": left.mapped_cycle,
            "right_bound_coordinate": right.mapped_cycle,
            "event_interval_width": width,
            "first_crossing_recovery_observed": recovery,
            "state": "nonpositive_mapped_cycle_interval_not_scoreable",
        }
    return {
        **common,
        "at_risk": True,
        "censor_type": "interval",
        "left_bound_coordinate": left.mapped_cycle,
        "right_bound_coordinate": right.mapped_cycle,
        "event_interval_width": width,
        "first_crossing_recovery_observed": recovery,
        "state": (
            "persistence_confirmed_interval_event"
            if persistence_required
            else "interval_event_observed"
        ),
    }


def derive_isu_a6_record(
    cycling_value: object,
    rpt_value: object,
    *,
    physical_cell_id: str,
) -> dict[str, object]:
    legacy = evaluate_isu_ilcc_cell(
        cycling_value,
        rpt_value,
        physical_cell_id=physical_cell_id,
        landmark_cycle=100,
    )
    cycling = _require_mapping(cycling_value, context="cycling payload")
    rpt = _require_mapping(rpt_value, context="RPT payload")
    cycle_stop_ns, _, _, raw_cycle_count = _cycle_timeline(cycling)
    observations, skipped = _mapped_rpt_observations(
        rpt,
        cycle_stop_ns=cycle_stop_ns,
        raw_cycle_count=raw_cycle_count,
    )
    definitions = (
        ("primary_80", 0.80, False, "primary_first_crossing_80"),
        ("persistence_80", 0.80, True, "sensitivity_persistence_confirmed_80"),
        ("threshold_79", 0.79, False, "sensitivity_first_crossing_79"),
        ("threshold_81", 0.81, False, "sensitivity_first_crossing_81"),
    )
    variants = {
        name: derive_isu_interval_variant(
            observations,
            prefix_complete=legacy.prefix_complete,
            threshold_fraction=threshold,
            persistence_required=persistence,
            endpoint_id=endpoint_id,
        )
        for name, threshold, persistence, endpoint_id in definitions
    }
    mapped = np.asarray([item.mapped_cycle for item in observations], dtype=float)
    gaps = np.diff(mapped)
    return {
        "source_family_id": "UCONN_ISU_ILCC_AGING",
        "campaign_id": "ISU_ILCC_2024",
        "physical_cell_id": physical_cell_id,
        "measurement_class": "raw_sparse_RPT_C5_discharge_capacity_Ah",
        "coordinate_class": "RPT_timestamp_mapped_to_documented_raw_cycling_position",
        "reference_capacity_Ah": ISU_ILCC_QREF_AH,
        "valid_mapped_rpt_count": len(observations),
        "skipped_rpt_count": skipped,
        "mapped_rpt_gap_median": float(np.median(gaps)) if gaps.size else None,
        "mapped_rpt_gap_q90": float(np.quantile(gaps, 0.9)) if gaps.size else None,
        "mapped_rpt_gap_max": float(np.max(gaps)) if gaps.size else None,
        "post_result_mechanical_recertification": True,
        "variants": variants,
    }


def load_isu_a6_records(
    cycling_archive_path: str | Path,
    rpt_archive_path: str | Path,
    *,
    expected_identity_count: int = 251,
    raw_chunk_size: int = 8 * 1024 * 1024,
    max_projected_bytes: int = 64 * 1024 * 1024,
    progress: Callable[[int, int], None] | None = None,
) -> tuple[list[dict[str, object]], dict[str, int]]:
    records: list[dict[str, object]] = []
    cycling_bytes = 0
    rpt_bytes = 0
    with (
        zipfile.ZipFile(cycling_archive_path, mode="r") as cycling_archive,
        zipfile.ZipFile(rpt_archive_path, mode="r") as rpt_archive,
    ):
        cycling_members = _json_member_map(cycling_archive)
        rpt_members = _json_member_map(rpt_archive)
        if set(cycling_members) != set(rpt_members):
            raise ValueError("ISU Cycling and RPT identities differ")
        if len(cycling_members) != expected_identity_count:
            raise ValueError("ISU paired identity count drifted")
        identities = sorted(cycling_members)
        for ordinal, identity in enumerate(identities, start=1):
            cycling, cycling_stats = _project_member(
                cycling_archive,
                cycling_members[identity],
                selected_fields=CYCLING_SELECTED_FIELDS,
                required_fields=CYCLING_REQUIRED_FIELDS,
                raw_chunk_size=raw_chunk_size,
                max_projected_bytes=max_projected_bytes,
            )
            rpt, rpt_stats = _project_member(
                rpt_archive,
                rpt_members[identity],
                selected_fields=RPT_SELECTED_FIELDS,
                required_fields=RPT_REQUIRED_FIELDS,
                raw_chunk_size=raw_chunk_size,
                max_projected_bytes=max_projected_bytes,
            )
            cycling_full: dict[str, object] = dict(cycling)
            rpt_full: dict[str, object] = dict(rpt)
            for field in CYCLING_REQUIRED_FIELDS - set(cycling_full):
                cycling_full[field] = None
            for field in RPT_REQUIRED_FIELDS - set(rpt_full):
                rpt_full[field] = None
            records.append(
                derive_isu_a6_record(
                    cycling_full,
                    rpt_full,
                    physical_cell_id=identity,
                )
            )
            cycling_bytes += cycling_stats.raw_source_bytes_read
            rpt_bytes += rpt_stats.raw_source_bytes_read
            if progress is not None:
                progress(ordinal, len(identities))
    return records, {
        "cycling_raw_member_bytes_read": cycling_bytes,
        "rpt_raw_member_bytes_read": rpt_bytes,
    }


def _summary(records: Sequence[dict[str, object]], variant: str) -> dict[str, object]:
    endpoints = [record["variants"][variant] for record in records]  # type: ignore[index]
    at_risk = [item for item in endpoints if item["at_risk"]]  # type: ignore[index]
    events = [item for item in at_risk if item["censor_type"] == "interval"]  # type: ignore[index]
    censored = [item for item in at_risk if item["censor_type"] == "right"]  # type: ignore[index]
    unresolved = [item for item in at_risk if item["censor_type"] is None]  # type: ignore[index]
    widths = np.asarray([item["event_interval_width"] for item in events], dtype=float)  # type: ignore[index]
    states = Counter(str(item["state"]) for item in endpoints)  # type: ignore[index]
    return {
        "p100_at_risk_count": len(at_risk),
        "p100_interval_event_count": len(events),
        "p100_right_censor_count": len(censored),
        "p100_unscoreable_mapping_count": len(unresolved),
        "first_crossing_recovery_count": sum(
            bool(item["first_crossing_recovery_observed"]) for item in at_risk  # type: ignore[index]
        ),
        "qualification_state_counts": dict(sorted(states.items())),
        "qualification_state_count_sum": sum(states.values()),
        "interval_width_median": float(np.median(widths)) if widths.size else None,
        "interval_width_q90": float(np.quantile(widths, 0.9)) if widths.size else None,
        "interval_width_max": float(np.max(widths)) if widths.size else None,
        "support_status": (
            "sufficient_25_25"
            if len(at_risk) >= 25 and len(events) >= 25 and not unresolved
            else "insufficient_or_unscoreable"
        ),
    }


def aggregate_isu_a6(
    records: Sequence[dict[str, object]], stream_counts: Mapping[str, int]
) -> dict[str, object]:
    if len(records) != 251:
        raise ValueError("ISU A6 aggregate requires 251 physical cells")
    variants = {name: _summary(records, name) for name in VARIANTS}
    for result in variants.values():
        if result["qualification_state_count_sum"] != 251:
            raise ValueError("ISU A6 endpoint-state conservation failed")
    primary = variants["primary_80"]
    support = str(primary["support_status"])
    gaps = np.asarray(
        [
            record["mapped_rpt_gap_median"]
            for record in records
            if record["mapped_rpt_gap_median"] is not None
        ],
        dtype=float,
    )
    return {
        "run_id": "ISU_INTERVAL_RECERTIFICATION_A6_A1",
        "execution_status": "completed",
        "computation_status": "completed",
        "scientific_gate_status": (
            "passed_support_gate"
            if support == "sufficient_25_25"
            else "failed_support_gate"
        ),
        "support_status": support,
        "source_family_id": "UCONN_ISU_ILCC_AGING",
        "role": "development_only",
        "physical_cell_count": len(records),
        "post_result_mechanical_recertification": True,
        "variants": variants,
        "cell_median_RPT_gap_median": float(np.median(gaps)) if gaps.size else None,
        "cell_median_RPT_gap_q90": float(np.quantile(gaps, 0.9)) if gaps.size else None,
        "stream_counts": dict(stream_counts),
        "training_authorized": False,
    }

