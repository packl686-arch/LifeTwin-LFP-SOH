from __future__ import annotations

from datetime import datetime, timezone
import json

import pandas as pd
import pytest

from lifetwin.data.early_cycle_contract import EarlyCycleContractError
from lifetwin.data.hust_prefix_release import (
    HUST_CAMPAIGN_ID,
    HUST_CAPACITY_RULE_ID,
    HUST_CYCLE_INDEX_RULE_ID,
    HUST_NOMINAL_CAPACITY_AH,
    HUST_QREF_RULE_ID,
    HUST_SOURCE_FAMILY_ID,
    HUST_SOURCE_SNAPSHOT_ID,
    PREFIX_COLUMNS,
    HustLandmarkQualification,
    HustPrefixReleaseError,
    HustReleasedPrefixReader,
    build_hust_qualification_summary,
    evaluate_hust_object,
    hust_qualification_rule,
    hust_qualification_rule_sha256,
    verify_frozen_hust_rule_artifact,
    write_hust_prefix_release,
)
from lifetwin.data.prefix_readers import read_prefix_with_receipt


def _cycle(number: int, capacity: object) -> dict[str, object]:
    return {
        "cycle_number": number,
        "current_in_A": [1.0, -1.0],
        "voltage_in_V": [3.4, 2.9],
        "charge_capacity_in_Ah": [0.0, 1.0],
        "discharge_capacity_in_Ah": [0.0, capacity],
        "time_in_s": [0.0, 1.0],
        "temperature_in_C": None,
        "internal_resistance_in_ohm": None,
    }


def _cell(capacities: list[object], cell_id: str = "HUST_1-1") -> dict[str, object]:
    protocol = {
        "rate_in_C": 1.0,
        "current_in_A": None,
        "voltage_in_V": None,
        "power_in_W": None,
        "start_voltage_in_V": None,
        "start_soc": 1.0,
        "end_voltage_in_V": 2.0,
        "end_soc": 0.0,
    }
    return {
        "cell_id": cell_id,
        "cycle_data": [
            _cycle(index, capacity)
            for index, capacity in enumerate(capacities, start=1)
        ],
        "form_factor": "cylindrical_18650",
        "anode_material": "graphite",
        "cathode_material": "LFP",
        "nominal_capacity_in_Ah": HUST_NOMINAL_CAPACITY_AH,
        "charge_protocol": [protocol],
        "discharge_protocol": [protocol],
        "SOC_interval": [0, 1],
    }


def _prefix_frame(cell_id: str = "HUST_1-1", landmark: int = 50) -> pd.DataFrame:
    release_snapshot = "HUST_PREFIX_P50_FROM_D6E0BE705B3D_V0_20260822"
    rows = []
    for cycle_index in range(1, landmark + 1):
        capacity = 1.0
        rows.append(
            {
                "source_family_id": HUST_SOURCE_FAMILY_ID,
                "campaign_id": HUST_CAMPAIGN_ID,
                "snapshot_id": release_snapshot,
                "physical_cell_id": cell_id,
                "cycle_index": cycle_index,
                "discharge_capacity_ah": capacity,
                "q_ref_ah": HUST_NOMINAL_CAPACITY_AH,
                "q_ref_rule_id": HUST_QREF_RULE_ID,
                "soh": capacity / HUST_NOMINAL_CAPACITY_AH,
                "capacity_rule_id": HUST_CAPACITY_RULE_ID,
                "cycle_index_rule_id": HUST_CYCLE_INDEX_RULE_ID,
                "upstream_snapshot_id": HUST_SOURCE_SNAPSHOT_ID,
            }
        )
    return pd.DataFrame.from_records(rows, columns=PREFIX_COLUMNS)


def _qualification(
    landmark: int,
    *,
    observed_ids: frozenset[str] = frozenset({"HUST_1-1"}),
    at_risk: int = 1,
    observed: int = 1,
) -> HustLandmarkQualification:
    frame = _prefix_frame(landmark=landmark)
    if landmark == 100:
        frame["snapshot_id"] = "HUST_PREFIX_P100_FROM_D6E0BE705B3D_V0_20260822"
    return HustLandmarkQualification(
        landmark_cycle=landmark,
        physical_cells_total=at_risk,
        prefix_complete_count=at_risk,
        prefix_incomplete_count=0,
        at_risk_at_landmark_count=at_risk,
        not_at_risk_at_landmark_count=0,
        observed_l80_after_landmark_count=observed,
        right_censored_count=at_risk - observed,
        outcome_missing_count=0,
        other_excluded_after_prefix_count=0,
        observed_l80_cell_ids=observed_ids,
        prefix_rows=frame,
    )


def test_frozen_rule_artifact_matches_code(tmp_path) -> None:
    rule_path = tmp_path / "rule.json"
    rule_path.write_text(
        json.dumps(hust_qualification_rule(), ensure_ascii=False), encoding="utf-8"
    )

    assert verify_frozen_hust_rule_artifact(rule_path) == (
        hust_qualification_rule_sha256()
    )


def test_hust_evaluation_uses_first_observed_crossing_and_exact_prefix() -> None:
    capacities = [1.0] * 80 + [0.88] + [0.95] * 19

    result = evaluate_hust_object(
        _cell(capacities), expected_cell_id="HUST_1-1", landmark_cycle=50
    )

    assert result.prefix_complete is True
    assert result.at_risk_at_landmark is True
    assert result.l80_cycle == 81
    assert result.outcome_status == "observed_l80_after_landmark"
    assert len(result.released_prefix) == 50
    assert result.released_prefix[-1] == (50, 1.0)


def test_hust_evaluation_does_not_erase_early_crossing_after_recovery() -> None:
    capacities = [1.0] * 39 + [0.88] + [1.0] * 60

    result = evaluate_hust_object(
        _cell(capacities), expected_cell_id="HUST_1-1", landmark_cycle=50
    )

    assert result.l80_cycle == 40
    assert result.at_risk_at_landmark is False
    assert result.outcome_status == "not_at_risk_at_landmark"
    assert result.released_prefix == ()


def test_hust_evaluation_distinguishes_censoring_from_missing_followup() -> None:
    censored = evaluate_hust_object(
        _cell([1.0] * 51), expected_cell_id="HUST_1-1", landmark_cycle=50
    )
    missing = evaluate_hust_object(
        _cell([1.0] * 50), expected_cell_id="HUST_1-1", landmark_cycle=50
    )

    assert censored.outcome_status == "right_censored"
    assert len(censored.released_prefix) == 50
    assert missing.outcome_status == "outcome_missing"
    assert missing.released_prefix == ()


@pytest.mark.parametrize("invalid", [True, -0.1, float("nan"), "1.0"])
def test_hust_evaluation_rejects_invalid_capacity_value(invalid: object) -> None:
    with pytest.raises(HustPrefixReleaseError):
        evaluate_hust_object(
            _cell([1.0, invalid]),
            expected_cell_id="HUST_1-1",
            landmark_cycle=50,
        )


def test_released_prefix_reader_enforces_exact_package_cap(tmp_path) -> None:
    qualification = _qualification(50)
    manifest = write_hust_prefix_release(
        qualification,
        tmp_path / "p50",
        rule_sha256=hust_qualification_rule_sha256(),
    )
    reader = HustReleasedPrefixReader(tmp_path / "p50")

    frame, receipt = read_prefix_with_receipt(reader, landmark_cycle=50)

    assert len(frame) == 50
    assert receipt.complete_grid is True
    assert receipt.max_cycle_index == 50
    assert receipt.content_sha256 == manifest["prefix_file"][
        "canonical_frame_sha256"
    ]
    with pytest.raises(EarlyCycleContractError, match="exact frozen landmark"):
        reader.read_prefix(100)


def test_released_prefix_reader_rejects_byte_tampering(tmp_path) -> None:
    qualification = _qualification(50)
    output = tmp_path / "p50"
    write_hust_prefix_release(
        qualification,
        output,
        rule_sha256=hust_qualification_rule_sha256(),
    )
    prefix_path = output / "prefix_rows.csv"
    prefix_path.write_text(prefix_path.read_text(encoding="utf-8") + "\n")

    with pytest.raises(HustPrefixReleaseError, match="bytes changed"):
        HustReleasedPrefixReader(output).read_prefix(50)


def test_qualification_summary_applies_common_observed_gate() -> None:
    shared = frozenset(f"HUST_{index}" for index in range(25))
    qualifications = {
        50: _qualification(50, observed_ids=shared, at_risk=25, observed=25),
        100: _qualification(100, observed_ids=shared, at_risk=25, observed=25),
    }
    manifests = {
        50: {"manifest_content_sha256": "a" * 64},
        100: {"manifest_content_sha256": "b" * 64},
    }

    summary, bundle = build_hust_qualification_summary(
        qualifications,
        release_manifests=manifests,
        generated_at=datetime(2026, 8, 22, tzinfo=timezone.utc),
    )

    assert list(summary["qualification_pass"]) == ["true", "true"]
    assert list(summary["common_p50_p100_observed_l80_count"]) == [25, 25]
    assert bundle["count_gate_pass"] is True
    assert bundle["training_authorized"] is False
    assert not any("cell_id" in column for column in summary.columns)


def test_qualification_summary_blocks_when_common_cohort_is_too_small() -> None:
    qualifications = {
        50: _qualification(
            50,
            observed_ids=frozenset(f"HUST_A{index}" for index in range(25)),
            at_risk=25,
            observed=25,
        ),
        100: _qualification(
            100,
            observed_ids=frozenset(f"HUST_B{index}" for index in range(25)),
            at_risk=25,
            observed=25,
        ),
    }
    manifests = {
        50: {"manifest_content_sha256": "a" * 64},
        100: {"manifest_content_sha256": "b" * 64},
    }

    summary, bundle = build_hust_qualification_summary(
        qualifications,
        release_manifests=manifests,
    )

    assert list(summary["qualification_pass"]) == ["false", "false"]
    assert bundle["common_p50_p100_observed_l80_count"] == 0
    assert bundle["count_gate_pass"] is False
    assert bundle["confirmation_scoring_authorized"] is False
