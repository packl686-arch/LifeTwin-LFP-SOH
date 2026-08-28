"""A5 XJTU intent-to-evaluate and endpoint-sensitivity qualification.

This module is a forward supplement to the preserved A4/A1 54-cell custody
sensitivity.  It restores the original 55-cell physical cohort, flags the one
proxy-exposed member, and derives persistence-confirmed and 79/81% threshold
sensitivities inside the automated custody path.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass
import gc
from pathlib import Path
from typing import Callable, Sequence
from zipfile import ZipFile

import numpy as np

from lifetwin.data.xjtu_interval_qualification_v2 import (
    EXPOSED_MEMBER,
    EXPECTED_CELL_MEMBERS,
    XJTUTestCapacityObservation,
    parse_xjtu_member_bytes,
    validate_xjtu_archive_identity,
)


@dataclass(frozen=True)
class XJTUA5Endpoint:
    endpoint_id: str
    threshold_fraction: float
    persistence_required: bool
    reference_observation_count: int
    reference_capacity_Ah: float | None
    threshold_capacity_Ah: float | None
    exact_p100_observed: bool
    p100_capacity_Ah: float | None
    post_p100_observation_count: int
    at_risk_p100: bool
    censor_type: str | None
    left_bound_coordinate: int | None
    right_bound_coordinate: int | None
    event_interval_width: int | None
    first_crossing_recovery_observed: bool
    qualification_state: str

    def to_dict(self) -> dict[str, object]:
        return asdict(self)


@dataclass(frozen=True)
class XJTUA5CellRecord:
    member_name: str
    source_family_id: str
    campaign_id: str
    proxy_exposure_flag: str | None
    raw_outer_cycle_count: int
    valid_test_capacity_count: int
    primary_80: XJTUA5Endpoint
    persistence_80: XJTUA5Endpoint
    threshold_79: XJTUA5Endpoint
    threshold_81: XJTUA5Endpoint

    def to_dict(self) -> dict[str, object]:
        value = asdict(self)
        return value


def _campaign(member_name: str) -> str:
    batch = member_name.split("/")[1]
    return f"XJTU_{batch.upper().replace('-', '_')}"


def derive_xjtu_a5_endpoint(
    observations: Sequence[XJTUTestCapacityObservation],
    *,
    threshold_fraction: float,
    persistence_required: bool,
    endpoint_id: str,
) -> XJTUA5Endpoint:
    ordered = sorted(observations, key=lambda item: item.raw_outer_cycle_index)
    by_cycle = {item.raw_outer_cycle_index: item for item in ordered}
    if len(by_cycle) != len(ordered):
        raise ValueError("duplicate XJTU test-capacity coordinate")
    reference = [
        by_cycle[index].capacity_Ah for index in range(1, 11) if index in by_cycle
    ]
    p100 = by_cycle.get(100)
    post = [item for item in ordered if item.raw_outer_cycle_index > 100]
    common = {
        "endpoint_id": endpoint_id,
        "threshold_fraction": threshold_fraction,
        "persistence_required": persistence_required,
        "reference_observation_count": len(reference),
        "exact_p100_observed": p100 is not None,
        "p100_capacity_Ah": p100.capacity_Ah if p100 is not None else None,
        "post_p100_observation_count": len(post),
    }
    if len(reference) < 5:
        return XJTUA5Endpoint(
            **common,
            reference_capacity_Ah=None,
            threshold_capacity_Ah=None,
            at_risk_p100=False,
            censor_type=None,
            left_bound_coordinate=None,
            right_bound_coordinate=None,
            event_interval_width=None,
            first_crossing_recovery_observed=False,
            qualification_state="reference_observations_below_5",
        )
    reference_capacity = float(np.median(reference))
    threshold = threshold_fraction * reference_capacity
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
        return XJTUA5Endpoint(
            **common,
            reference_capacity_Ah=reference_capacity,
            threshold_capacity_Ah=threshold,
            at_risk_p100=False,
            censor_type=None,
            left_bound_coordinate=None,
            right_bound_coordinate=None,
            event_interval_width=None,
            first_crossing_recovery_observed=False,
            qualification_state=state,
        )

    sequence = [p100, *post]
    first_crossing = next(
        (
            index
            for index, item in enumerate(sequence[1:], start=1)
            if item.capacity_Ah <= threshold
        ),
        None,
    )
    recovery = bool(
        first_crossing is not None
        and any(
            item.capacity_Ah > threshold for item in sequence[first_crossing + 1 :]
        )
    )
    event_position: int | None
    if not persistence_required:
        event_position = first_crossing
    else:
        event_position = next(
            (
                index
                for index in range(1, len(sequence) - 1)
                if sequence[index].capacity_Ah <= threshold
                and sequence[index + 1].capacity_Ah <= threshold
            ),
            None,
        )
    if event_position is None:
        above = [item for item in sequence if item.capacity_Ah > threshold]
        return XJTUA5Endpoint(
            **common,
            reference_capacity_Ah=reference_capacity,
            threshold_capacity_Ah=threshold,
            at_risk_p100=True,
            censor_type="right",
            left_bound_coordinate=above[-1].raw_outer_cycle_index,
            right_bound_coordinate=None,
            event_interval_width=None,
            first_crossing_recovery_observed=recovery,
            qualification_state=(
                "right_censored_no_persistent_event"
                if persistence_required
                else "right_censored"
            ),
        )
    left_candidates = [
        item for item in sequence[:event_position] if item.capacity_Ah > threshold
    ]
    left = left_candidates[-1]
    right = sequence[event_position]
    return XJTUA5Endpoint(
        **common,
        reference_capacity_Ah=reference_capacity,
        threshold_capacity_Ah=threshold,
        at_risk_p100=True,
        censor_type="interval",
        left_bound_coordinate=left.raw_outer_cycle_index,
        right_bound_coordinate=right.raw_outer_cycle_index,
        event_interval_width=right.raw_outer_cycle_index - left.raw_outer_cycle_index,
        first_crossing_recovery_observed=recovery,
        qualification_state=(
            "persistence_confirmed_interval_event"
            if persistence_required
            else "interval_event_observed"
        ),
    )


def derive_xjtu_a5_cell(
    observations: Sequence[XJTUTestCapacityObservation],
    *,
    member_name: str,
    raw_outer_cycle_count: int,
) -> XJTUA5CellRecord:
    return XJTUA5CellRecord(
        member_name=member_name,
        source_family_id="XJTU_NMC",
        campaign_id=_campaign(member_name),
        proxy_exposure_flag=(
            "custody_compromised_proxy_exposure"
            if member_name == EXPOSED_MEMBER
            else None
        ),
        raw_outer_cycle_count=raw_outer_cycle_count,
        valid_test_capacity_count=len(observations),
        primary_80=derive_xjtu_a5_endpoint(
            observations,
            threshold_fraction=0.80,
            persistence_required=False,
            endpoint_id="primary_first_crossing_80",
        ),
        persistence_80=derive_xjtu_a5_endpoint(
            observations,
            threshold_fraction=0.80,
            persistence_required=True,
            endpoint_id="sensitivity_persistence_confirmed_80",
        ),
        threshold_79=derive_xjtu_a5_endpoint(
            observations,
            threshold_fraction=0.79,
            persistence_required=False,
            endpoint_id="sensitivity_first_crossing_79",
        ),
        threshold_81=derive_xjtu_a5_endpoint(
            observations,
            threshold_fraction=0.81,
            persistence_required=False,
            endpoint_id="sensitivity_first_crossing_81",
        ),
    )


def _endpoint_summary(
    records: Sequence[XJTUA5CellRecord], field: str
) -> dict[str, object]:
    endpoints = [getattr(record, field) for record in records]
    at_risk = [item for item in endpoints if item.at_risk_p100]
    events = [item for item in at_risk if item.censor_type == "interval"]
    censored = [item for item in at_risk if item.censor_type == "right"]
    widths = np.asarray([item.event_interval_width for item in events], dtype=float)
    recovered = [item for item in at_risk if item.first_crossing_recovery_observed]
    return {
        "endpoint_id": endpoints[0].endpoint_id,
        "threshold_fraction": endpoints[0].threshold_fraction,
        "persistence_required": endpoints[0].persistence_required,
        "p100_at_risk_count": len(at_risk),
        "p100_interval_event_count": len(events),
        "p100_right_censor_count": len(censored),
        "first_crossing_recovery_count": len(recovered),
        "first_crossing_recovery_fraction_among_at_risk": (
            len(recovered) / len(at_risk) if at_risk else None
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


def aggregate_xjtu_a5(records: Sequence[XJTUA5CellRecord]) -> dict[str, object]:
    if len(records) != 55:
        raise ValueError("XJTU A5 must retain the original 55-cell cohort")
    flagged = [record for record in records if record.proxy_exposure_flag]
    if len(flagged) != 1 or flagged[0].member_name != EXPOSED_MEMBER:
        raise ValueError("XJTU A5 proxy-exposure flag changed")
    sensitivity = [record for record in records if not record.proxy_exposure_flag]
    primary_itt = {
        field: _endpoint_summary(records, field)
        for field in ("primary_80", "persistence_80", "threshold_79", "threshold_81")
    }
    exclusion = {
        field: _endpoint_summary(sensitivity, field)
        for field in ("primary_80", "persistence_80", "threshold_79", "threshold_81")
    }
    primary_support = primary_itt["primary_80"]["support_status"]
    return {
        "run_id": "XJTU_INTERVAL_QUALIFICATION_V2_1_A5_A2",
        "execution_status": "completed",
        "computation_status": "completed",
        "scientific_gate_status": (
            "passed_support_gate"
            if primary_support == "sufficient_25_25"
            else "failed_support_gate"
        ),
        "support_status": primary_support,
        "source_family_id": "XJTU_NMC",
        "evidence_role": "process_sealed_internal_holdout_with_aggregate_qualification_exposure",
        "primary_cohort": "55_cell_intent_to_evaluate",
        "sensitivity_cohort": "54_cell_proxy_exclusion",
        "proxy_exposed_cell_count": 1,
        "primary_55": primary_itt,
        "exclusion_sensitivity_54": exclusion,
        "individual_truth_released_to_modeling_path": False,
        "training_authorized": False,
        "holdout_scoring_authorized": False,
    }


def qualify_xjtu_a5_archive(
    path: Path,
    *,
    progress: Callable[[int, int], None] | None = None,
) -> tuple[list[XJTUA5CellRecord], dict[str, object]]:
    validate_xjtu_archive_identity(path)
    records: list[XJTUA5CellRecord] = []
    with ZipFile(path) as archive:
        for position, member in enumerate(EXPECTED_CELL_MEMBERS, start=1):
            payload = archive.read(member)
            try:
                observations, raw_count = parse_xjtu_member_bytes(payload)
            finally:
                del payload
                gc.collect()
            records.append(
                derive_xjtu_a5_cell(
                    observations,
                    member_name=member,
                    raw_outer_cycle_count=raw_count,
                )
            )
            if progress is not None:
                progress(position, len(EXPECTED_CELL_MEMBERS))
    return records, aggregate_xjtu_a5(records)
