import csv
from pathlib import Path

import pytest

from lifetwin.data.sdu_interval_qualification_a6 import (
    aggregate_sdu_a6,
    derive_sdu_a6_record,
    load_sdu_identity_crosswalk,
)
from lifetwin.data.sdu_interval_qualification_v2 import SDUCycleObservation


def _observation(cycle: int, capacity: float) -> SDUCycleObservation:
    return SDUCycleObservation(
        raw_cycle_index=cycle,
        discharge_capacity_Ah=capacity,
        mean_negative_current_A=-1.0,
        measurement_class="routine_discharge_capacity",
        row_count=3,
        finite_capacity_row_count=3,
        negative_current_row_count=2,
    )


def test_forward_identity_can_differ_from_filename() -> None:
    observations = [_observation(index, 2.4) for index in range(1, 11)]
    observations += [_observation(100, 2.2), _observation(110, 1.8)]
    record = derive_sdu_a6_record(
        observations,
        member_name="1.csv",
        battery_id=9,
        protocol_id="2",
        raw_cycle_count=12,
    )
    assert record["internal_cell_key"] == "SDU_BATTERY_009"
    assert record["variants"]["primary_80"]["at_risk"] is True
    assert record["variants"]["primary_80"]["censor_type"] == "interval"


def test_reference_below_five_fails_structurally() -> None:
    observations = [_observation(1, 2.4), _observation(100, 2.2), _observation(110, 1.8)]
    record = derive_sdu_a6_record(
        observations,
        member_name="1.csv",
        battery_id=9,
        protocol_id="2",
        raw_cycle_count=3,
    )
    assert record["variants"]["primary_80"]["state"] == "reference_observations_below_5"
    assert record["variants"]["primary_80"]["at_risk"] is False


def test_aggregate_requires_full_86_member_cohort() -> None:
    with pytest.raises(ValueError, match="86"):
        aggregate_sdu_a6([])


def test_crosswalk_hash_is_mandatory(tmp_path: Path) -> None:
    path = tmp_path / "crosswalk.csv"
    with path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(["member_name", "battery_id", "protocol_id"])
        writer.writerow(["1.csv", "9", "2"])
    with pytest.raises(ValueError, match="hash"):
        load_sdu_identity_crosswalk(path)
