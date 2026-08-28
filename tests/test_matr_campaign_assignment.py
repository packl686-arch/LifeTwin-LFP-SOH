from __future__ import annotations

import copy

import pytest

from lifetwin.data.matr_campaign_assignment import (
    MATR_SEVERSON_CAMPAIGN_ID,
    MatrCampaignAssignmentError,
    build_matr_campaign_assignment_rows,
    matr_campaign_assignment_manifest,
)


def _identity() -> dict[str, object]:
    batch_specs = (
        ("MATR_RAW_2017_05_12", 45),
        ("MATR_RAW_2017_06_30", 43),
        ("MATR_RAW_2018_04_12", 47),
    )
    details: dict[str, object] = {}
    counter = 0
    for batch_id, count in batch_specs:
        for index in range(count):
            source_files = [f"FastCharge_{counter:06d}_structure.json"]
            if counter < 5:
                source_files.append(
                    f"FastCharge_{counter:06d}_2_structure.json"
                )
            details[f"EL{counter:012d}"] = {
                "segment_count": len(source_files),
                "batch_id": batch_id,
                "protocol_id": f"protocol-{index % 10}",
                "channel_ids": [index],
                "source_files": source_files,
            }
            counter += 1
    return {
        "status": "passed",
        "json_file_count": 140,
        "unique_barcode_count": 135,
        "additional_segment_file_count": 5,
        "identity_conflict_count": 0,
        "outcome_value_materialized_count": 0,
        "read_beep_summary_call_count": 0,
        "barcode_detail": details,
    }


def test_assignment_maps_all_local_cells_to_severson_not_attia() -> None:
    frame = build_matr_campaign_assignment_rows(_identity())
    manifest = matr_campaign_assignment_manifest(frame)

    assert len(frame) == 135
    assert set(frame["campaign_id"]) == {MATR_SEVERSON_CAMPAIGN_ID}
    assert set(frame["attia_clo_membership"]) == {"false"}
    assert manifest["assignment"]["assigned_to_severson_campaign"] == 135
    assert manifest["assignment"]["assigned_to_attia_clo_campaign"] == 0
    assert manifest["assignment"]["paper_analysis_cohort_count"] == 124
    assert manifest["assignment"]["paper_exclusion_count"] == 11
    assert manifest["assertions"]["training_authorized_by_assignment"] is False


def test_assignment_conserves_all_140_source_segments() -> None:
    frame = build_matr_campaign_assignment_rows(_identity())

    assert int(frame["segment_count"].sum()) == 140


def test_manifest_hash_covers_crosswalk_file_hash() -> None:
    frame = build_matr_campaign_assignment_rows(_identity())
    manifest = matr_campaign_assignment_manifest(
        frame,
        crosswalk_file_sha256="a" * 64,
    )

    assert manifest["crosswalk_file_sha256"] == "a" * 64


def test_assignment_rejects_unexpected_transport_batch() -> None:
    identity = _identity()
    detail = next(iter(identity["barcode_detail"].values()))
    detail["batch_id"] = "MATR_RAW_2019_01_24"

    with pytest.raises(MatrCampaignAssignmentError, match="Unexpected"):
        build_matr_campaign_assignment_rows(identity)


def test_assignment_rejects_any_summary_or_outcome_access() -> None:
    identity = copy.deepcopy(_identity())
    identity["outcome_value_materialized_count"] = 1

    with pytest.raises(MatrCampaignAssignmentError, match="assertion changed"):
        build_matr_campaign_assignment_rows(identity)
