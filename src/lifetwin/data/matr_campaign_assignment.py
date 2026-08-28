from __future__ import annotations

import json
from pathlib import Path
from typing import Mapping

import pandas as pd

from lifetwin.data.asset_intake import audit_matr_json
from lifetwin.data.integrity import canonical_frame_sha256, canonical_json_sha256


MATR_ASSIGNMENT_SCHEMA_VERSION = "lifetwin.matr_campaign_assignment.v0.1"
MATR_SOURCE_FAMILY_ID = "MATR_A123_FASTCHARGE"
MATR_SEVERSON_CAMPAIGN_ID = "MATR_SEVERSON_FASTCHARGE_2019"
MATR_ATTIA_CAMPAIGN_ID = "MATR_ATTIA_CLO_FASTCHARGE_2020"
MATR_LOCAL_SNAPSHOT_ID = "MATR_FASTCHARGE_LOCAL_140_JSON_20260822"
MATR_LOCAL_SNAPSHOT_MANIFEST_SHA256 = (
    "7f4c9bd6c65c344aa73b97cd305ac3e24893195adc75e061d84ba0f315f47416"
)
MATR_OFFICIAL_PROJECT_URI = (
    "https://data.matr.io/1/projects/5c48dd2bc625d700019f3204"
)
MATR_SEVERSON_REPOSITORY = (
    "https://github.com/rdbraatz/"
    "data-driven-prediction-of-battery-cycle-life-before-capacity-degradation"
)
MATR_SEVERSON_REPOSITORY_COMMIT = "1ef13d27c66dc3d73affdaa008fbeba5687b2ea4"

EXPECTED_BATCH_COUNTS = {
    "MATR_RAW_2017_05_12": 45,
    "MATR_RAW_2017_06_30": 43,
    "MATR_RAW_2018_04_12": 47,
}
OFFICIAL_BATCH_NOTEBOOKS = {
    "MATR_RAW_2017_05_12": "BuildPkl_Batch1.ipynb",
    "MATR_RAW_2017_06_30": "BuildPkl_Batch2.ipynb",
    "MATR_RAW_2018_04_12": "BuildPkl_Batch3.ipynb",
}
OFFICIAL_REPOSITORY_FILE_SHA256 = {
    "README.md": "62439bb0836f88b63ed4305ce05893db35dcddaa5d907ad07c994f4f778a51fd",
    "BuildPkl_Batch1.ipynb": (
        "6c96d93620eb194cbb8cd975a375bdea5eb9fb3236cc4fcdea5f0fde855cab76"
    ),
    "BuildPkl_Batch2.ipynb": (
        "5feb36bd585f74a3a7fddf587f70f09a2934c779a1be1f076a5bd3298b13c8fa"
    ),
    "BuildPkl_Batch3.ipynb": (
        "a460a415996b9d097ab652de7d26e152460b9099ab74072bf894191315544ff8"
    ),
    "Load Data.ipynb": (
        "bcdeb855c2f45b4f9b3f4796e9332451528207832e11c5044ce3137caa634883"
    ),
}

ASSIGNMENT_COLUMNS = (
    "assignment_schema_version",
    "source_family_id",
    "campaign_id",
    "snapshot_id",
    "physical_cell_id",
    "source_barcode",
    "transport_batch_id",
    "official_batch_notebook",
    "segment_count",
    "protocol_id",
    "channel_ids_json",
    "source_files_json",
    "assignment_basis",
    "attia_clo_membership",
    "paper_analysis_cohort_membership",
)


class MatrCampaignAssignmentError(ValueError):
    """Raised when identity-only MATR evidence cannot support campaign assignment."""


def _canonical_json_cell(value: object) -> str:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def build_matr_campaign_assignment_rows(
    identity_audit: Mapping[str, object],
) -> pd.DataFrame:
    """Map identity-whitelisted local cells without reading summary or outcomes."""

    required_assertions = {
        "status": "passed",
        "json_file_count": 140,
        "unique_barcode_count": 135,
        "additional_segment_file_count": 5,
        "identity_conflict_count": 0,
        "outcome_value_materialized_count": 0,
        "read_beep_summary_call_count": 0,
    }
    for key, expected in required_assertions.items():
        if identity_audit.get(key) != expected:
            raise MatrCampaignAssignmentError(
                f"MATR identity assertion changed: {key}"
            )
    details = identity_audit.get("barcode_detail")
    if not isinstance(details, Mapping) or len(details) != 135:
        raise MatrCampaignAssignmentError("MATR barcode detail is incomplete")

    rows: list[dict[str, object]] = []
    observed_batch_counts = {batch: 0 for batch in EXPECTED_BATCH_COUNTS}
    for raw_barcode, raw_detail in sorted(details.items()):
        if not isinstance(raw_barcode, str) or not raw_barcode.strip():
            raise MatrCampaignAssignmentError("MATR barcode must be explicit")
        if not isinstance(raw_detail, Mapping):
            raise MatrCampaignAssignmentError("MATR barcode detail must be a mapping")
        batch_id = str(raw_detail.get("batch_id", ""))
        if batch_id not in EXPECTED_BATCH_COUNTS:
            raise MatrCampaignAssignmentError(
                f"Unexpected MATR transport batch: {batch_id}"
            )
        observed_batch_counts[batch_id] += 1
        segment_count = raw_detail.get("segment_count")
        channel_ids = raw_detail.get("channel_ids")
        source_files = raw_detail.get("source_files")
        protocol_id = raw_detail.get("protocol_id")
        if not isinstance(segment_count, int) or segment_count < 1:
            raise MatrCampaignAssignmentError("MATR segment count is invalid")
        channel_id_is_invalid = any(
            isinstance(value, bool) or not isinstance(value, int)
            for value in channel_ids
        ) if isinstance(channel_ids, list) else True
        if not isinstance(channel_ids, list) or not channel_ids or channel_id_is_invalid:
            raise MatrCampaignAssignmentError("MATR channel IDs are invalid")
        if (
            not isinstance(source_files, list)
            or len(source_files) != segment_count
            or any(not isinstance(value, str) or not value for value in source_files)
        ):
            raise MatrCampaignAssignmentError("MATR source-file identity is invalid")
        if not isinstance(protocol_id, str) or not protocol_id.strip():
            raise MatrCampaignAssignmentError("MATR protocol identity is invalid")

        rows.append(
            {
                "assignment_schema_version": MATR_ASSIGNMENT_SCHEMA_VERSION,
                "source_family_id": MATR_SOURCE_FAMILY_ID,
                "campaign_id": MATR_SEVERSON_CAMPAIGN_ID,
                "snapshot_id": MATR_LOCAL_SNAPSHOT_ID,
                "physical_cell_id": f"MATR_{raw_barcode}",
                "source_barcode": raw_barcode,
                "transport_batch_id": batch_id,
                "official_batch_notebook": OFFICIAL_BATCH_NOTEBOOKS[batch_id],
                "segment_count": segment_count,
                "protocol_id": protocol_id,
                "channel_ids_json": _canonical_json_cell(sorted(channel_ids)),
                "source_files_json": _canonical_json_cell(sorted(source_files)),
                "assignment_basis": "official_severson_batch_date_match_v0",
                "attia_clo_membership": "false",
                "paper_analysis_cohort_membership": (
                    "pending_11_exclusion_barcode_join"
                ),
            }
        )

    if observed_batch_counts != EXPECTED_BATCH_COUNTS:
        raise MatrCampaignAssignmentError(
            "MATR batch counts changed before campaign assignment"
        )
    if sum(int(row["segment_count"]) for row in rows) != 140:
        raise MatrCampaignAssignmentError(
            "MATR segment conservation changed before campaign assignment"
        )
    frame = pd.DataFrame.from_records(rows, columns=ASSIGNMENT_COLUMNS)
    if frame["physical_cell_id"].duplicated().any():
        raise MatrCampaignAssignmentError("MATR physical-cell IDs are duplicated")
    if frame["source_files_json"].duplicated().any():
        raise MatrCampaignAssignmentError("MATR source-file groups are duplicated")
    if set(frame["campaign_id"]) != {MATR_SEVERSON_CAMPAIGN_ID}:
        raise MatrCampaignAssignmentError("MATR local campaign assignment is mixed")
    if set(frame["attia_clo_membership"]) != {"false"}:
        raise MatrCampaignAssignmentError("MATR local Attia assignment must be empty")
    return frame


def matr_campaign_assignment_manifest(
    frame: pd.DataFrame,
    *,
    crosswalk_file_sha256: str | None = None,
) -> dict[str, object]:
    if tuple(frame.columns) != ASSIGNMENT_COLUMNS:
        raise MatrCampaignAssignmentError("MATR assignment columns changed")
    if len(frame) != 135 or frame["physical_cell_id"].nunique() != 135:
        raise MatrCampaignAssignmentError("MATR assignment population changed")
    batch_counts = {
        str(batch): int(count)
        for batch, count in frame["transport_batch_id"].value_counts().sort_index().items()
    }
    if batch_counts != EXPECTED_BATCH_COUNTS:
        raise MatrCampaignAssignmentError("MATR manifest batch counts changed")
    frame_hash = canonical_frame_sha256(
        frame,
        columns=sorted(ASSIGNMENT_COLUMNS),
        sort_by=["physical_cell_id"],
    )
    payload: dict[str, object] = {
        "schema_version": MATR_ASSIGNMENT_SCHEMA_VERSION,
        "source_family_id": MATR_SOURCE_FAMILY_ID,
        "campaign_id": MATR_SEVERSON_CAMPAIGN_ID,
        "snapshot_id": MATR_LOCAL_SNAPSHOT_ID,
        "upstream_snapshot_manifest_sha256": MATR_LOCAL_SNAPSHOT_MANIFEST_SHA256,
        "official_project_uri": MATR_OFFICIAL_PROJECT_URI,
        "official_project_page_evidence": {
            "rendered_page_checked_date": "2026-08-22",
            "paper_campaign_cell_count": 124,
            "batch_dates": ["2017-05-12", "2017-06-30", "2018-04-12"],
            "license_id": "CC-BY-4.0",
            "license_scope_text": "All data is released under CC BY 4",
        },
        "official_repository": MATR_SEVERSON_REPOSITORY,
        "official_repository_commit": MATR_SEVERSON_REPOSITORY_COMMIT,
        "official_repository_file_sha256": OFFICIAL_REPOSITORY_FILE_SHA256,
        "local_identity_population": {
            "json_file_count": 140,
            "physical_cell_count": 135,
            "additional_segment_file_count": 5,
            "physical_cells_by_transport_batch": batch_counts,
        },
        "assignment": {
            "assigned_to_severson_campaign": 135,
            "assigned_to_attia_clo_campaign": 0,
            "paper_analysis_cohort_count": 124,
            "paper_exclusion_count": 11,
            "individual_124_membership_status": (
                "pending_index_to_barcode_join_not_inferred"
            ),
            "source_family_joint_holdout_required": True,
        },
        "assignment_frame_sha256": frame_hash,
        "assertions": {
            "identity_whitelist_only": True,
            "summary_parser_called": False,
            "capacity_or_curve_values_materialized": False,
            "individual_cycle_life_materialized": False,
            "attia_membership_in_local_snapshot": False,
            "campaign_identity_resolved": True,
            "paper_analysis_membership_resolved": False,
            "training_authorized_by_assignment": False,
        },
    }
    if crosswalk_file_sha256 is not None:
        if len(crosswalk_file_sha256) != 64:
            raise MatrCampaignAssignmentError("MATR crosswalk file hash is invalid")
        payload["crosswalk_file_sha256"] = crosswalk_file_sha256
    return {
        **payload,
        "manifest_content_sha256": canonical_json_sha256(payload),
    }


def audit_and_build_matr_campaign_assignment(source_directory: str | Path) -> tuple[
    pd.DataFrame, dict[str, object]
]:
    identity = audit_matr_json(Path(source_directory))
    frame = build_matr_campaign_assignment_rows(identity)
    return frame, matr_campaign_assignment_manifest(frame)
