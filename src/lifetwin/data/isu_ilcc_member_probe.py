from __future__ import annotations

from pathlib import PurePosixPath
from typing import Any
import zipfile

from lifetwin.data.early_cycle_contract import MAIN_LANDMARK_CYCLES
from lifetwin.data.isu_ilcc_qualification import evaluate_isu_ilcc_cell
from lifetwin.data.isu_ilcc_streaming_reader import (
    ISUILLCStreamingReadStats,
    project_double_encoded_json_fields,
)


ISU_ILCC_STREAMING_ACCESS_RULE_FILE_SHA256 = (
    "f9660ea88b0eef5869d42343bff801fd9648b11bd70b4890f9a43d423d416bd4"
)
CYCLING_REQUIRED_FIELDS = frozenset(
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
CYCLING_SELECTED_FIELDS = frozenset(
    {"capacity_discharge", "capacity_charge", "time_series_discharge"}
)
RPT_REQUIRED_FIELDS = frozenset(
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
RPT_SELECTED_FIELDS = frozenset({"capacity_discharge_C_5", "start_stop_time"})


class ISUILLCMemberProbeError(ValueError):
    """Raised when the first bounded raw-member probe cannot pass safely."""


def _json_member_map(archive: zipfile.ZipFile) -> dict[str, zipfile.ZipInfo]:
    result: dict[str, zipfile.ZipInfo] = {}
    for info in archive.infolist():
        if info.is_dir() or PurePosixPath(info.filename).suffix.casefold() != ".json":
            continue
        normalized = PurePosixPath(info.filename).stem.casefold()
        if normalized in result:
            raise ISUILLCMemberProbeError("duplicate normalized JSON member identity")
        result[normalized] = info
    return result


def _stats_payload(stats: ISUILLCStreamingReadStats) -> dict[str, Any]:
    return {
        "raw_source_bytes_read": stats.raw_source_bytes_read,
        "decoded_inner_bytes": stats.decoded_inner_bytes,
        "peak_raw_outer_buffer_bytes": stats.peak_raw_outer_buffer_bytes,
        "peak_decoded_chunk_bytes": stats.peak_decoded_chunk_bytes,
        "peak_inner_cursor_buffer_bytes": stats.peak_inner_cursor_buffer_bytes,
        "projected_bytes": stats.projected_bytes,
        "top_level_field_count": stats.top_level_field_count,
        "selected_field_count": stats.selected_field_count,
        "observed_top_level_keys": list(stats.observed_top_level_keys),
        "source_drained_to_eof": stats.source_drained_to_eof,
    }


def probe_smallest_paired_member(
    cycling_archive: zipfile.ZipFile,
    rpt_archive: zipfile.ZipFile,
    *,
    raw_chunk_size: int = 8 * 1024 * 1024,
    max_projected_bytes: int = 64 * 1024 * 1024,
) -> dict[str, Any]:
    cycling_members = _json_member_map(cycling_archive)
    rpt_members = _json_member_map(rpt_archive)
    if not cycling_members or set(cycling_members) != set(rpt_members):
        raise ISUILLCMemberProbeError("paired JSON identity sets do not match")
    selected_identity = min(
        cycling_members,
        key=lambda identity: (
            max(
                cycling_members[identity].file_size,
                rpt_members[identity].file_size,
            ),
            identity,
        ),
    )
    cycling_info = cycling_members[selected_identity]
    rpt_info = rpt_members[selected_identity]

    with cycling_archive.open(cycling_info, mode="r") as stream:
        cycling, cycling_stats = project_double_encoded_json_fields(
            stream,
            selected_keys=CYCLING_SELECTED_FIELDS,
            required_keys=CYCLING_REQUIRED_FIELDS,
            raw_chunk_size=raw_chunk_size,
            max_projected_bytes=max_projected_bytes,
        )
    with rpt_archive.open(rpt_info, mode="r") as stream:
        rpt, rpt_stats = project_double_encoded_json_fields(
            stream,
            selected_keys=RPT_SELECTED_FIELDS,
            required_keys=RPT_REQUIRED_FIELDS,
            raw_chunk_size=raw_chunk_size,
            max_projected_bytes=max_projected_bytes,
        )
    if cycling_stats.raw_source_bytes_read != cycling_info.file_size:
        raise ISUILLCMemberProbeError("Cycling member was not fully drained")
    if rpt_stats.raw_source_bytes_read != rpt_info.file_size:
        raise ISUILLCMemberProbeError("RPT member was not fully drained")

    cycling_for_evaluation = dict(cycling)
    for field in CYCLING_REQUIRED_FIELDS - set(cycling_for_evaluation):
        cycling_for_evaluation[field] = None
    rpt_for_evaluation = dict(rpt)
    for field in RPT_REQUIRED_FIELDS - set(rpt_for_evaluation):
        rpt_for_evaluation[field] = None
    for landmark in MAIN_LANDMARK_CYCLES:
        evaluate_isu_ilcc_cell(
            cycling_for_evaluation,
            rpt_for_evaluation,
            physical_cell_id=selected_identity,
            landmark_cycle=landmark,
        )

    return {
        "selection_rule": (
            "minimize max(Cycling uncompressed bytes, RPT uncompressed bytes), "
            "then normalized identity"
        ),
        "paired_identity_count": len(cycling_members),
        "selected_pair_count": 1,
        "selected_identity_exported": False,
        "cycling_member_uncompressed_bytes": cycling_info.file_size,
        "rpt_member_uncompressed_bytes": rpt_info.file_size,
        "cycling_stream": _stats_payload(cycling_stats),
        "rpt_stream": _stats_payload(rpt_stats),
        "source_specific_evaluator_completed_landmark_count": len(
            MAIN_LANDMARK_CYCLES
        ),
        "individual_prefix_capacity_l80_or_followup_exported": False,
        "supplemental_member_opened": False,
        "supplemental_code_executed": False,
        "qualification_claimed": False,
        "training_authorized": False,
    }
