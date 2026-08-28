from __future__ import annotations

from datetime import datetime, timezone
import json
from pathlib import Path

import pandas as pd
import pytest

from lifetwin.data.beep import BeepSummaryRecord
from lifetwin.data.early_cycle_contract import EarlyCycleContractError
from lifetwin.data.matr_prefix_release import (
    MATR_CAMPAIGN_ID,
    MATR_CAPACITY_RULE_ID,
    MATR_CYCLE_INDEX_RULE_ID,
    MATR_NOMINAL_CAPACITY_AH,
    MATR_QREF_RULE_ID,
    MATR_RULE_FILE_SHA256,
    MATR_SOURCE_FAMILY_ID,
    MATR_SOURCE_SNAPSHOT_ID,
    PREFIX_COLUMNS,
    MatrExpectedCell,
    MatrLandmarkQualification,
    MatrPrefixReleaseError,
    MatrReleasedPrefixReader,
    build_matr_qualification_summary,
    evaluate_matr_records,
    verify_frozen_matr_rule_artifact,
    write_matr_prefix_release,
)
from lifetwin.data.prefix_readers import read_prefix_with_receipt


ROOT = Path(__file__).resolve().parents[1]


def _record(
    filename: str,
    capacities: list[object],
    *,
    timestamp: str,
    channel_id: int,
    raw_indices: list[object] | None = None,
) -> BeepSummaryRecord:
    return BeepSummaryRecord(
        source_path=Path(filename),
        source_size_bytes=100,
        source_sha256=None,
        barcode="EL000000000001",
        protocol_raw="2017-05-12_tests/protocol.csv",
        source_domain="2017-05-12_tests",
        batch_id="MATR_RAW_2017_05_12",
        protocol_id="4C(50%)-4C",
        channel_id=channel_id,
        beep_version="synthetic-v1",
        summary={
            "cycle_index": (
                list(range(len(capacities)))
                if raw_indices is None
                else raw_indices
            ),
            "discharge_capacity": capacities,
            "date_time_iso": [timestamp] * len(capacities),
        },
    )


def _expected(*filenames: str) -> MatrExpectedCell:
    return MatrExpectedCell(
        physical_cell_id="MATR_EL000000000001",
        source_barcode="EL000000000001",
        batch_id="MATR_RAW_2017_05_12",
        protocol_id="4C(50%)-4C",
        channel_ids=frozenset(range(1, len(filenames) + 1)),
        source_files=tuple(sorted(filenames)),
    )


def _prefix_frame(landmark: int = 50) -> pd.DataFrame:
    snapshot = f"MATR_PREFIX_P{landmark}_FROM_7F4C9BD6C65C_V0_20260822"
    return pd.DataFrame.from_records(
        [
            {
                "source_family_id": MATR_SOURCE_FAMILY_ID,
                "campaign_id": MATR_CAMPAIGN_ID,
                "snapshot_id": snapshot,
                "physical_cell_id": "MATR_EL000000000001",
                "cycle_index": cycle_index,
                "discharge_capacity_ah": 1.0,
                "q_ref_ah": MATR_NOMINAL_CAPACITY_AH,
                "q_ref_rule_id": MATR_QREF_RULE_ID,
                "soh": 1.0 / MATR_NOMINAL_CAPACITY_AH,
                "capacity_rule_id": MATR_CAPACITY_RULE_ID,
                "cycle_index_rule_id": MATR_CYCLE_INDEX_RULE_ID,
                "upstream_snapshot_id": MATR_SOURCE_SNAPSHOT_ID,
            }
            for cycle_index in range(1, landmark + 1)
        ],
        columns=PREFIX_COLUMNS,
    )


def _qualification(
    landmark: int,
    *,
    observed_ids: frozenset[str] = frozenset({"MATR_EL000000000001"}),
    at_risk: int = 1,
    observed: int = 1,
) -> MatrLandmarkQualification:
    return MatrLandmarkQualification(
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
        prefix_rows=_prefix_frame(landmark),
    )


def test_frozen_rule_artifact_matches_pre_capacity_bytes(tmp_path: Path) -> None:
    source = ROOT / "research" / "early_cycle_shift" / "MATR_QUALIFICATION_RULE_V0.json"
    copied = tmp_path / "rule.json"
    copied.write_bytes(source.read_bytes())

    assert verify_frozen_matr_rule_artifact(copied) == MATR_RULE_FILE_SHA256


def test_segment_order_and_first_observed_crossing_are_deterministic() -> None:
    first = _record(
        "first.json",
        [1.0] * 60,
        timestamp="2026-01-01T00:00:00",
        channel_id=1,
    )
    second = _record(
        "second.json",
        [0.88] + [0.95] * 19,
        timestamp="2026-02-01T00:00:00",
        channel_id=2,
    )

    result = evaluate_matr_records(
        [second, first],
        expected=_expected("first.json", "second.json"),
        landmark_cycle=50,
    )

    assert result.l80_cycle == 61
    assert result.outcome_status == "observed_l80_after_landmark"
    assert result.at_risk_at_landmark is True
    assert len(result.released_prefix) == 50


def test_crossing_is_not_erased_by_later_capacity_recovery() -> None:
    record = _record(
        "cell.json",
        [1.0] * 39 + [0.88] + [1.0] * 60,
        timestamp="2026-01-01T00:00:00",
        channel_id=1,
    )

    result = evaluate_matr_records(
        [record], expected=_expected("cell.json"), landmark_cycle=50
    )

    assert result.l80_cycle == 40
    assert result.outcome_status == "not_at_risk_at_landmark"
    assert result.released_prefix == ()


def test_censoring_and_missing_followup_are_distinct() -> None:
    censored = evaluate_matr_records(
        [
            _record(
                "cell.json",
                [1.0] * 51,
                timestamp="2026-01-01T00:00:00",
                channel_id=1,
            )
        ],
        expected=_expected("cell.json"),
        landmark_cycle=50,
    )
    missing = evaluate_matr_records(
        [
            _record(
                "cell.json",
                [1.0] * 50,
                timestamp="2026-01-01T00:00:00",
                channel_id=1,
            )
        ],
        expected=_expected("cell.json"),
        landmark_cycle=50,
    )

    assert censored.outcome_status == "right_censored"
    assert len(censored.released_prefix) == 50
    assert missing.outcome_status == "outcome_missing"
    assert missing.released_prefix == ()


@pytest.mark.parametrize("invalid", [True, 0.0, -0.1, float("nan"), "1.0"])
def test_invalid_capacity_fails_closed(invalid: object) -> None:
    record = _record(
        "cell.json",
        [1.0, invalid],
        timestamp="2026-01-01T00:00:00",
        channel_id=1,
    )

    with pytest.raises(MatrPrefixReleaseError):
        evaluate_matr_records(
            [record], expected=_expected("cell.json"), landmark_cycle=50
        )


def test_raw_segment_cycle_index_attack_fails_closed() -> None:
    record = _record(
        "cell.json",
        [1.0, 1.0],
        timestamp="2026-01-01T00:00:00",
        channel_id=1,
        raw_indices=[0, 2],
    )

    with pytest.raises(MatrPrefixReleaseError, match="raw segment cycle index"):
        evaluate_matr_records(
            [record], expected=_expected("cell.json"), landmark_cycle=50
        )


def test_released_prefix_reader_enforces_exact_package_cap(tmp_path: Path) -> None:
    manifest = write_matr_prefix_release(
        _qualification(50),
        tmp_path / "p50",
        rule_sha256=MATR_RULE_FILE_SHA256,
    )
    reader = MatrReleasedPrefixReader(tmp_path / "p50")

    frame, receipt = read_prefix_with_receipt(reader, landmark_cycle=50)

    assert len(frame) == 50
    assert receipt.complete_grid is True
    assert receipt.max_cycle_index == 50
    assert receipt.content_sha256 == manifest["prefix_file"][
        "canonical_frame_sha256"
    ]
    with pytest.raises(EarlyCycleContractError, match="exact frozen landmark"):
        reader.read_prefix(100)


def test_released_prefix_reader_rejects_byte_tampering(tmp_path: Path) -> None:
    output = tmp_path / "p50"
    write_matr_prefix_release(
        _qualification(50), output, rule_sha256=MATR_RULE_FILE_SHA256
    )
    prefix_path = output / "prefix_rows.csv"
    prefix_path.write_text(prefix_path.read_text(encoding="utf-8") + "\n")

    with pytest.raises(MatrPrefixReleaseError, match="bytes changed"):
        MatrReleasedPrefixReader(output).read_prefix(50)


def test_qualification_summary_requires_common_observed_cells() -> None:
    shared = frozenset(f"MATR_{index}" for index in range(25))
    qualifications = {
        50: _qualification(50, observed_ids=shared, at_risk=25, observed=25),
        100: _qualification(100, observed_ids=shared, at_risk=25, observed=25),
    }
    manifests = {
        50: {"manifest_content_sha256": "a" * 64},
        100: {"manifest_content_sha256": "b" * 64},
    }

    summary, bundle = build_matr_qualification_summary(
        qualifications,
        release_manifests=manifests,
        generated_at=datetime(2026, 8, 23, tzinfo=timezone.utc),
    )

    assert list(summary["qualification_pass"]) == ["true", "true"]
    assert bundle["common_p50_p100_observed_l80_count"] == 25
    assert bundle["count_gate_pass"] is True
    assert bundle["training_authorized"] is False
    assert not any("cell_id" in column for column in summary.columns)


def test_rule_tampering_is_rejected(tmp_path: Path) -> None:
    source = ROOT / "research" / "early_cycle_shift" / "MATR_QUALIFICATION_RULE_V0.json"
    rule = json.loads(source.read_text(encoding="utf-8"))
    rule["rules"]["q_ref_ah"] = 1.2
    tampered = tmp_path / "tampered.json"
    tampered.write_text(json.dumps(rule), encoding="utf-8")

    with pytest.raises(MatrPrefixReleaseError, match="bytes changed"):
        verify_frozen_matr_rule_artifact(tampered)
