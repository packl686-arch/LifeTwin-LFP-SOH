from __future__ import annotations

from collections import Counter
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable
import zipfile

from lifetwin.data.isu_ilcc_member_probe import (
    CYCLING_REQUIRED_FIELDS,
    CYCLING_SELECTED_FIELDS,
    RPT_REQUIRED_FIELDS,
    RPT_SELECTED_FIELDS,
)
from lifetwin.data.isu_ilcc_qualification import (
    ISUILLCCellEvaluation,
    evaluate_isu_ilcc_cell,
)
from lifetwin.data.isu_ilcc_streaming_reader import (
    ISUILLCStreamingReadStats,
    project_double_encoded_json_fields,
)


class ISUILLCQualificationRunError(ValueError):
    """Raised when a full independent landmark pass cannot finish safely."""


@dataclass
class _StreamAggregate:
    member_count: int = 0
    raw_source_bytes_read: int = 0
    decoded_inner_bytes: int = 0
    projected_bytes: int = 0
    maximum_peak_raw_outer_buffer_bytes: int = 0
    maximum_peak_decoded_chunk_bytes: int = 0
    maximum_peak_inner_cursor_buffer_bytes: int = 0
    maximum_projected_bytes_for_one_member: int = 0
    observed_top_level_key_sets: set[tuple[str, ...]] = field(default_factory=set)

    def add(self, stats: ISUILLCStreamingReadStats) -> None:
        self.member_count += 1
        self.raw_source_bytes_read += stats.raw_source_bytes_read
        self.decoded_inner_bytes += stats.decoded_inner_bytes
        self.projected_bytes += stats.projected_bytes
        self.maximum_peak_raw_outer_buffer_bytes = max(
            self.maximum_peak_raw_outer_buffer_bytes,
            stats.peak_raw_outer_buffer_bytes,
        )
        self.maximum_peak_decoded_chunk_bytes = max(
            self.maximum_peak_decoded_chunk_bytes,
            stats.peak_decoded_chunk_bytes,
        )
        self.maximum_peak_inner_cursor_buffer_bytes = max(
            self.maximum_peak_inner_cursor_buffer_bytes,
            stats.peak_inner_cursor_buffer_bytes,
        )
        self.maximum_projected_bytes_for_one_member = max(
            self.maximum_projected_bytes_for_one_member,
            stats.projected_bytes,
        )
        self.observed_top_level_key_sets.add(stats.observed_top_level_keys)

    def as_dict(self) -> dict[str, Any]:
        return {
            "member_count": self.member_count,
            "raw_source_bytes_read": self.raw_source_bytes_read,
            "decoded_inner_bytes": self.decoded_inner_bytes,
            "projected_bytes": self.projected_bytes,
            "maximum_peak_raw_outer_buffer_bytes": (
                self.maximum_peak_raw_outer_buffer_bytes
            ),
            "maximum_peak_decoded_chunk_bytes": (
                self.maximum_peak_decoded_chunk_bytes
            ),
            "maximum_peak_inner_cursor_buffer_bytes": (
                self.maximum_peak_inner_cursor_buffer_bytes
            ),
            "maximum_projected_bytes_for_one_member": (
                self.maximum_projected_bytes_for_one_member
            ),
            "observed_top_level_key_set_count": len(
                self.observed_top_level_key_sets
            ),
            "observed_top_level_key_sets": [
                list(item) for item in sorted(self.observed_top_level_key_sets)
            ],
        }


@dataclass
class ISUILLCLandmarkPassResult:
    landmark_cycle: int
    physical_cells_total: int
    prefix_complete_count: int
    prefix_incomplete_count: int
    at_risk_count: int
    not_at_risk_count: int
    observed_l80_count: int
    right_censored_count: int
    outcome_missing_count: int
    other_excluded_after_prefix_count: int
    released_population_count: int
    released_prefix_row_count: int
    exclusion_reason_counts: dict[str, int]
    observed_l80_identities: frozenset[str]
    cycling_stream: dict[str, Any]
    rpt_stream: dict[str, Any]

    def aggregate_dict(self) -> dict[str, Any]:
        return {
            "landmark_cycle": self.landmark_cycle,
            "physical_cells_total": self.physical_cells_total,
            "prefix_complete_count": self.prefix_complete_count,
            "prefix_incomplete_count": self.prefix_incomplete_count,
            "at_risk_count": self.at_risk_count,
            "not_at_risk_count": self.not_at_risk_count,
            "observed_l80_count": self.observed_l80_count,
            "right_censored_count": self.right_censored_count,
            "outcome_missing_count": self.outcome_missing_count,
            "other_excluded_after_prefix_count": (
                self.other_excluded_after_prefix_count
            ),
            "released_population_count": self.released_population_count,
            "released_prefix_row_count": self.released_prefix_row_count,
            "complete_released_prefix_grid": self.released_prefix_row_count
            == self.released_population_count * self.landmark_cycle,
            "exclusion_reason_counts": self.exclusion_reason_counts,
            "individual_identities_exported": False,
            "individual_outcomes_exported": False,
            "cycling_stream": self.cycling_stream,
            "rpt_stream": self.rpt_stream,
        }


def _json_member_map(archive: zipfile.ZipFile) -> dict[str, zipfile.ZipInfo]:
    result: dict[str, zipfile.ZipInfo] = {}
    for info in archive.infolist():
        if info.is_dir() or Path(info.filename).suffix.casefold() != ".json":
            continue
        normalized = Path(info.filename).stem.casefold()
        if normalized in result:
            raise ISUILLCQualificationRunError(
                "duplicate normalized JSON member identity"
            )
        result[normalized] = info
    return result


def _project_member(
    archive: zipfile.ZipFile,
    info: zipfile.ZipInfo,
    *,
    selected_fields: frozenset[str],
    required_fields: frozenset[str],
    raw_chunk_size: int,
    max_projected_bytes: int,
) -> tuple[dict[str, object], ISUILLCStreamingReadStats]:
    with archive.open(info, mode="r") as stream:
        payload, stats = project_double_encoded_json_fields(
            stream,
            selected_keys=selected_fields,
            required_keys=required_fields,
            raw_chunk_size=raw_chunk_size,
            max_projected_bytes=max_projected_bytes,
        )
    if not stats.source_drained_to_eof or stats.raw_source_bytes_read != info.file_size:
        raise ISUILLCQualificationRunError("member was not fully drained to EOF")
    return payload, stats


def _evaluation_counts(
    evaluations: list[ISUILLCCellEvaluation],
) -> tuple[Counter[str], Counter[str]]:
    statuses = Counter(item.outcome_status for item in evaluations)
    reasons = Counter(
        item.exclusion_reason for item in evaluations if item.exclusion_reason
    )
    return statuses, reasons


def run_isu_ilcc_landmark_pass(
    cycling_archive_path: str | Path,
    rpt_archive_path: str | Path,
    *,
    landmark_cycle: int,
    expected_identity_count: int,
    raw_chunk_size: int = 8 * 1024 * 1024,
    max_projected_bytes: int = 64 * 1024 * 1024,
    progress: Callable[[int, int], None] | None = None,
) -> ISUILLCLandmarkPassResult:
    """Independently reread every paired member for one frozen landmark."""

    evaluations: list[ISUILLCCellEvaluation] = []
    cycling_aggregate = _StreamAggregate()
    rpt_aggregate = _StreamAggregate()
    with (
        zipfile.ZipFile(cycling_archive_path, mode="r") as cycling_archive,
        zipfile.ZipFile(rpt_archive_path, mode="r") as rpt_archive,
    ):
        cycling_members = _json_member_map(cycling_archive)
        rpt_members = _json_member_map(rpt_archive)
        if set(cycling_members) != set(rpt_members):
            raise ISUILLCQualificationRunError(
                "Cycling and RPT JSON identity sets do not match"
            )
        if len(cycling_members) != expected_identity_count:
            raise ISUILLCQualificationRunError(
                "paired JSON identity count differs from the frozen count"
            )
        identities = sorted(cycling_members)
        total = len(identities)
        for ordinal, identity in enumerate(identities, start=1):
            try:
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
                cycling_for_evaluation = dict(cycling)
                for field_name in CYCLING_REQUIRED_FIELDS - set(
                    cycling_for_evaluation
                ):
                    cycling_for_evaluation[field_name] = None
                rpt_for_evaluation = dict(rpt)
                for field_name in RPT_REQUIRED_FIELDS - set(rpt_for_evaluation):
                    rpt_for_evaluation[field_name] = None
                evaluation = evaluate_isu_ilcc_cell(
                    cycling_for_evaluation,
                    rpt_for_evaluation,
                    physical_cell_id=identity,
                    landmark_cycle=landmark_cycle,
                )
            except Exception as exc:
                raise ISUILLCQualificationRunError(
                    f"landmark {landmark_cycle} failed at deterministic ordinal "
                    f"{ordinal}; identity suppressed"
                ) from exc
            cycling_aggregate.add(cycling_stats)
            rpt_aggregate.add(rpt_stats)
            evaluations.append(evaluation)
            if progress is not None:
                progress(ordinal, total)

    statuses, reasons = _evaluation_counts(evaluations)
    prefix_complete_count = sum(item.prefix_complete for item in evaluations)
    at_risk_count = sum(item.at_risk_at_landmark for item in evaluations)
    observed_identities = frozenset(
        item.physical_cell_id
        for item in evaluations
        if item.outcome_status == "observed_l80_after_landmark"
    )
    released_population_count = sum(bool(item.released_prefix) for item in evaluations)
    released_prefix_row_count = sum(len(item.released_prefix) for item in evaluations)
    result = ISUILLCLandmarkPassResult(
        landmark_cycle=landmark_cycle,
        physical_cells_total=len(evaluations),
        prefix_complete_count=prefix_complete_count,
        prefix_incomplete_count=statuses["prefix_incomplete"],
        at_risk_count=at_risk_count,
        not_at_risk_count=statuses["not_at_risk_at_landmark"],
        observed_l80_count=statuses["observed_l80_after_landmark"],
        right_censored_count=statuses["right_censored"],
        outcome_missing_count=statuses["outcome_missing"],
        other_excluded_after_prefix_count=statuses["other_excluded_after_prefix"],
        released_population_count=released_population_count,
        released_prefix_row_count=released_prefix_row_count,
        exclusion_reason_counts=dict(sorted(reasons.items())),
        observed_l80_identities=observed_identities,
        cycling_stream=cycling_aggregate.as_dict(),
        rpt_stream=rpt_aggregate.as_dict(),
    )
    if result.physical_cells_total != (
        result.prefix_complete_count + result.prefix_incomplete_count
    ):
        raise ISUILLCQualificationRunError("physical-cell conservation failed")
    if result.prefix_complete_count != (
        result.at_risk_count
        + result.not_at_risk_count
        + result.other_excluded_after_prefix_count
    ):
        raise ISUILLCQualificationRunError("prefix-complete conservation failed")
    if result.at_risk_count != (
        result.observed_l80_count
        + result.right_censored_count
        + result.outcome_missing_count
    ):
        raise ISUILLCQualificationRunError("at-risk conservation failed")
    if released_prefix_row_count != released_population_count * landmark_cycle:
        raise ISUILLCQualificationRunError("released prefix grid is incomplete")
    return result
