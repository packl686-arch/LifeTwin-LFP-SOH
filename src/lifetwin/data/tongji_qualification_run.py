from __future__ import annotations

from collections import Counter
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable, Mapping
import unicodedata
import zipfile

from lifetwin.data.tongji_qualification import (
    TONGJI_EXPECTED_HEADER,
    TongjiCellEvaluation,
    evaluate_tongji_csv_member,
)


class TongjiQualificationRunError(ValueError):
    """Raised when a full Tongji landmark pass cannot finish safely."""


def _normalize(value: str) -> str:
    return unicodedata.normalize("NFC", value).casefold()


@dataclass
class TongjiLandmarkPassResult:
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
    exclusion_reason_counts: dict[str, int]
    observed_l80_identities: frozenset[str]
    stream_audit: dict[str, Any]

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
            "exclusion_reason_counts": self.exclusion_reason_counts,
            "individual_identities_exported": False,
            "individual_outcomes_exported": False,
            "individual_prefix_package_written": False,
            "stream_audit": self.stream_audit,
        }


def _csv_member_map(archive: zipfile.ZipFile) -> dict[str, zipfile.ZipInfo]:
    result: dict[str, zipfile.ZipInfo] = {}
    for info in archive.infolist():
        if info.is_dir() or Path(info.filename).suffix.casefold() != ".csv":
            continue
        normalized = _normalize(Path(info.filename).stem)
        if normalized in result:
            raise TongjiQualificationRunError(
                "duplicate normalized CSV basename within archive"
            )
        result[normalized] = info
    return result


def run_tongji_landmark_pass(
    archive_paths: Mapping[str, str | Path],
    stratum_rules: Mapping[str, Mapping[str, object]],
    *,
    landmark_cycle: int,
    expected_identity_counts: Mapping[str, int],
    progress: Callable[[int, int], None] | None = None,
) -> TongjiLandmarkPassResult:
    evaluations: list[TongjiCellEvaluation] = []
    expected_total = sum(expected_identity_counts.values())
    member_count_by_archive: dict[str, int] = {}
    uncompressed_bytes_by_archive: dict[str, int] = {}
    total_raw_data_rows = 0
    total_blank_rows = 0
    total_wrong_width_rows = 0
    total_invalid_cycle_rows = 0
    total_nonpositive_cycle_rows = 0
    total_invalid_capacity_rows = 0
    total_observed_cycle_gaps = 0
    members_drained_to_eof = 0
    ordinal = 0

    for archive_name in sorted(archive_paths):
        if archive_name not in stratum_rules:
            raise TongjiQualificationRunError("missing stratum rule")
        try:
            stratum_id = str(stratum_rules[archive_name]["stratum_id"])
            q_ref_mah = float(stratum_rules[archive_name]["q_ref_mah"])
            threshold_mah = float(stratum_rules[archive_name]["l80_threshold_mah"])
        except (KeyError, TypeError, ValueError) as exc:
            raise TongjiQualificationRunError("invalid stratum rule") from exc
        with zipfile.ZipFile(archive_paths[archive_name], mode="r") as archive:
            members = _csv_member_map(archive)
            if len(members) != expected_identity_counts.get(archive_name):
                raise TongjiQualificationRunError(
                    "CSV identity count differs from frozen inventory"
                )
            member_count_by_archive[archive_name] = len(members)
            uncompressed_bytes_by_archive[archive_name] = sum(
                info.file_size for info in members.values()
            )
            for basename in sorted(members):
                ordinal += 1
                physical_cell_id = f"{stratum_id}:{basename}"
                try:
                    with archive.open(members[basename], mode="r") as stream:
                        evaluation = evaluate_tongji_csv_member(
                            stream,
                            physical_cell_id=physical_cell_id,
                            landmark_cycle=landmark_cycle,
                            q_ref_mah=q_ref_mah,
                            l80_threshold_mah=threshold_mah,
                            expected_header=TONGJI_EXPECTED_HEADER,
                        )
                except Exception as exc:
                    raise TongjiQualificationRunError(
                        f"landmark {landmark_cycle} failed at deterministic ordinal "
                        f"{ordinal}; identity suppressed"
                    ) from exc
                evaluations.append(evaluation)
                total_raw_data_rows += evaluation.raw_data_row_count
                total_blank_rows += evaluation.blank_row_count
                total_wrong_width_rows += evaluation.wrong_width_row_count
                total_invalid_cycle_rows += (
                    evaluation.invalid_cycle_number_row_count
                )
                total_nonpositive_cycle_rows += (
                    evaluation.nonpositive_cycle_number_row_count
                )
                total_invalid_capacity_rows += evaluation.invalid_capacity_row_count
                total_observed_cycle_gaps += (
                    evaluation.observed_positive_cycle_gap_count
                )
                members_drained_to_eof += int(evaluation.source_drained_to_eof)
                if progress is not None:
                    progress(ordinal, expected_total)

    if len(evaluations) != expected_total:
        raise TongjiQualificationRunError("total CSV identity count changed")
    statuses = Counter(item.outcome_status for item in evaluations)
    reasons = Counter(
        item.exclusion_reason for item in evaluations if item.exclusion_reason
    )
    prefix_complete_count = sum(item.prefix_complete for item in evaluations)
    at_risk_count = sum(item.at_risk_at_landmark for item in evaluations)
    observed_identities = frozenset(
        item.physical_cell_id
        for item in evaluations
        if item.outcome_status == "observed_l80_after_landmark"
    )
    result = TongjiLandmarkPassResult(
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
        exclusion_reason_counts=dict(sorted(reasons.items())),
        observed_l80_identities=observed_identities,
        stream_audit={
            "member_count": len(evaluations),
            "member_count_by_archive": member_count_by_archive,
            "uncompressed_member_bytes_by_archive": uncompressed_bytes_by_archive,
            "total_uncompressed_member_bytes": sum(
                uncompressed_bytes_by_archive.values()
            ),
            "members_drained_to_eof": members_drained_to_eof,
            "all_members_drained_to_eof": members_drained_to_eof
            == len(evaluations),
            "total_raw_data_rows": total_raw_data_rows,
            "total_blank_rows": total_blank_rows,
            "total_wrong_width_rows": total_wrong_width_rows,
            "total_invalid_cycle_number_rows": total_invalid_cycle_rows,
            "total_nonpositive_cycle_number_rows": total_nonpositive_cycle_rows,
            "total_invalid_capacity_rows": total_invalid_capacity_rows,
            "total_observed_positive_cycle_gaps": total_observed_cycle_gaps,
            "only_cycle_number_and_discharge_capacity_parsed_as_numeric": True,
        },
    )
    if result.physical_cells_total != (
        result.prefix_complete_count + result.prefix_incomplete_count
    ):
        raise TongjiQualificationRunError("physical-cell conservation failed")
    if result.prefix_complete_count != (
        result.at_risk_count
        + result.not_at_risk_count
        + result.other_excluded_after_prefix_count
    ):
        raise TongjiQualificationRunError("prefix-complete conservation failed")
    if result.at_risk_count != (
        result.observed_l80_count
        + result.right_censored_count
        + result.outcome_missing_count
    ):
        raise TongjiQualificationRunError("at-risk conservation failed")
    if members_drained_to_eof != len(evaluations):
        raise TongjiQualificationRunError("not all CSV members reached EOF")
    return result
