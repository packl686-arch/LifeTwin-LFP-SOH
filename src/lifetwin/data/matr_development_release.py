from __future__ import annotations

import csv
from datetime import datetime, timezone
import json
from pathlib import Path
from typing import Mapping, Sequence

from lifetwin.data.beep import BeepSummaryRecord, read_beep_summary
from lifetwin.data.development_release import (
    DevelopmentLandmarkRelease,
    DevelopmentReleaseError,
    LABEL_COLUMNS,
    load_development_release_plan,
    sha256_file,
    validate_train_authorization,
    write_development_release_package,
)
from lifetwin.data.matr_prefix_release import (
    MATR_CAMPAIGN_ID,
    MATR_CAPACITY_RULE_ID,
    MATR_CYCLE_INDEX_RULE_ID,
    MATR_L80_RULE_ID,
    MATR_NOMINAL_CAPACITY_AH,
    MATR_QREF_RULE_ID,
    MATR_SOURCE_FAMILY_ID,
    MATR_SOURCE_SNAPSHOT_ID,
    MATR_SOURCE_SNAPSHOT_MANIFEST_SHA256,
    MatrCellEvaluation,
    MatrExpectedCell,
    MatrPrefixReleaseError,
    _load_expected_cells,
    evaluate_matr_records,
    verify_frozen_matr_rule_artifact,
)
from lifetwin.data.snapshot_manifest import verify_snapshot_manifest


MATR_DEVELOPMENT_PREFIX_COLUMNS = (
    "source_family_id",
    "campaign_id",
    "snapshot_id",
    "physical_cell_id",
    "cycle_index",
    "prefix_p",
    "discharge_capacity_ah",
    "q_ref_ah",
    "q_ref_rule_id",
    "soh",
    "capacity_rule_id",
    "cycle_index_rule_id",
    "upstream_snapshot_id",
)


def matr_generator_files() -> dict[str, Path]:
    data_root = Path(__file__).resolve().parent
    return {
        "development_release_contract": data_root / "development_release.py",
        "matr_development_release": Path(__file__).resolve(),
        "matr_qualification_logic": data_root / "matr_prefix_release.py",
        "matr_summary_reader": data_root / "beep.py",
        "snapshot_manifest_verifier": data_root / "snapshot_manifest.py",
    }


def _load_qualification_counts(path: Path) -> dict[str, dict[str, int]]:
    with path.open("r", encoding="utf-8-sig", newline="") as stream:
        rows = list(csv.DictReader(stream))
    if len(rows) != 2 or {row.get("prefix_p") for row in rows} != {"50", "100"}:
        raise DevelopmentReleaseError("MATR qualification summary rows changed")
    result: dict[str, dict[str, int]] = {}
    for row in rows:
        if row.get("campaign_id") != MATR_CAMPAIGN_ID:
            raise DevelopmentReleaseError("MATR qualification campaign changed")
        if row.get("source_family_id") != MATR_SOURCE_FAMILY_ID:
            raise DevelopmentReleaseError("MATR qualification family changed")
        if row.get("snapshot_id") != MATR_SOURCE_SNAPSHOT_ID:
            raise DevelopmentReleaseError("MATR qualification snapshot changed")
        if row.get("qualification_pass") != "true":
            raise DevelopmentReleaseError("MATR qualification is not passed")
        prefix = str(row["prefix_p"])
        try:
            result[prefix] = {
                "physical_cell_count": int(row["at_risk_at_landmark_count"])
                - int(row["outcome_missing_count"]),
                "prefix_row_count": (
                    int(row["at_risk_at_landmark_count"])
                    - int(row["outcome_missing_count"])
                )
                * int(prefix),
                "label_row_count": int(row["at_risk_at_landmark_count"])
                - int(row["outcome_missing_count"]),
                "observed_event_count": int(
                    row["observed_l80_after_landmark_count"]
                ),
                "right_censored_count": int(row["right_censored_count"]),
            }
        except (KeyError, TypeError, ValueError) as exc:
            raise DevelopmentReleaseError(
                "MATR qualification counts are invalid"
            ) from exc
    return result


def _evaluation_to_rows(
    evaluation: MatrCellEvaluation,
) -> tuple[list[dict[str, object]], dict[str, object] | None]:
    if evaluation.outcome_status not in {
        "observed_l80_after_landmark",
        "right_censored",
    }:
        return [], None
    prefix = evaluation.landmark_cycle
    prefix_rows = [
        {
            "source_family_id": MATR_SOURCE_FAMILY_ID,
            "campaign_id": MATR_CAMPAIGN_ID,
            "snapshot_id": MATR_SOURCE_SNAPSHOT_ID,
            "physical_cell_id": evaluation.physical_cell_id,
            "cycle_index": cycle_index,
            "prefix_p": prefix,
            "discharge_capacity_ah": capacity,
            "q_ref_ah": MATR_NOMINAL_CAPACITY_AH,
            "q_ref_rule_id": MATR_QREF_RULE_ID,
            "soh": capacity / MATR_NOMINAL_CAPACITY_AH,
            "capacity_rule_id": MATR_CAPACITY_RULE_ID,
            "cycle_index_rule_id": MATR_CYCLE_INDEX_RULE_ID,
            "upstream_snapshot_id": MATR_SOURCE_SNAPSHOT_ID,
        }
        for cycle_index, capacity in evaluation.released_prefix
    ]
    observed = evaluation.outcome_status == "observed_l80_after_landmark"
    followup = evaluation.l80_cycle if observed else evaluation.followup_cycle
    if followup is None:
        raise DevelopmentReleaseError("MATR released outcome has no follow-up")
    label = {
        "source_family_id": MATR_SOURCE_FAMILY_ID,
        "campaign_id": MATR_CAMPAIGN_ID,
        "snapshot_id": MATR_SOURCE_SNAPSHOT_ID,
        "physical_cell_id": evaluation.physical_cell_id,
        "prefix_p": prefix,
        "event_observed": observed,
        "is_right_censored": not observed,
        "l80_cycle": evaluation.l80_cycle if observed else None,
        "followup_cycle": followup,
        "time_to_event_or_censor": followup - prefix,
        "l80_threshold": 0.8,
        "q_ref_rule_id": MATR_QREF_RULE_ID,
        "l80_rule_id": MATR_L80_RULE_ID,
    }
    if tuple(label) != LABEL_COLUMNS:
        raise DevelopmentReleaseError("MATR label schema construction changed")
    return prefix_rows, label


def matr_evaluations_to_release(
    evaluations: Sequence[MatrCellEvaluation], *, landmark_cycle: int
) -> DevelopmentLandmarkRelease:
    prefix_rows: list[dict[str, object]] = []
    labels: list[dict[str, object]] = []
    for evaluation in sorted(evaluations, key=lambda item: item.physical_cell_id):
        if evaluation.landmark_cycle != landmark_cycle:
            raise DevelopmentReleaseError("MATR evaluation landmark changed")
        rows, label = _evaluation_to_rows(evaluation)
        prefix_rows.extend(rows)
        if label is not None:
            labels.append(label)
    return DevelopmentLandmarkRelease(
        prefix_p=landmark_cycle,
        prefix_columns=MATR_DEVELOPMENT_PREFIX_COLUMNS,
        prefix_rows=tuple(prefix_rows),
        label_rows=tuple(labels),
    )


def collect_matr_development_landmark(
    source_directory: str | Path,
    *,
    landmark_cycle: int,
    assignment_artifact: str | Path,
) -> DevelopmentLandmarkRelease:
    source_root = Path(source_directory)
    expected_cells: Sequence[MatrExpectedCell] = _load_expected_cells(
        assignment_artifact
    )
    evaluations: list[MatrCellEvaluation] = []
    for expected in expected_cells:
        records: list[BeepSummaryRecord] = []
        for filename in expected.source_files:
            path = source_root / filename
            if not path.is_file() or path.is_symlink():
                raise MatrPrefixReleaseError(f"MATR segment is missing: {filename}")
            records.append(read_beep_summary(path, hash_source=False))
        evaluations.append(
            evaluate_matr_records(
                records,
                expected=expected,
                landmark_cycle=landmark_cycle,
            )
        )
    if len(evaluations) != 135:
        raise DevelopmentReleaseError("MATR development pass did not conserve 135 cells")
    return matr_evaluations_to_release(
        evaluations, landmark_cycle=landmark_cycle
    )


def _release_counts(release: DevelopmentLandmarkRelease) -> dict[str, int]:
    observed = sum(bool(row["event_observed"]) for row in release.label_rows)
    return {
        "physical_cell_count": len(release.label_rows),
        "prefix_row_count": len(release.prefix_rows),
        "label_row_count": len(release.label_rows),
        "observed_event_count": observed,
        "right_censored_count": len(release.label_rows) - observed,
    }


def build_matr_development_release(
    source_directory: str | Path,
    output_directory: str | Path,
    *,
    plan_artifact: str | Path,
    train_authorization_artifact: str | Path,
    source_snapshot_artifact: str | Path,
    qualification_summary_artifact: str | Path,
    qualification_rule_artifact: str | Path,
    assignment_artifact: str | Path,
) -> dict[str, object]:
    """Build MATR development data only after an exact TRAIN_AUTHORIZATION."""

    plan_receipt = load_development_release_plan(
        plan_artifact,
        campaign_id=MATR_CAMPAIGN_ID,
        generator_files=matr_generator_files(),
    )
    campaign = plan_receipt["campaign"]
    if not isinstance(campaign, Mapping):
        raise DevelopmentReleaseError("MATR campaign plan is invalid")
    if campaign["source_family_id"] != MATR_SOURCE_FAMILY_ID or campaign[
        "snapshot_id"
    ] != MATR_SOURCE_SNAPSHOT_ID:
        raise DevelopmentReleaseError("MATR campaign plan identity changed")
    generator_sha256 = str(plan_receipt["generator_bundle_sha256"])
    authorization = validate_train_authorization(
        train_authorization_artifact,
        campaign_id=MATR_CAMPAIGN_ID,
        source_family_id=MATR_SOURCE_FAMILY_ID,
        development_release_plan_sha256=str(plan_receipt["plan_file_sha256"]),
        generator_sha256=generator_sha256,
    )

    # Raw-data and label-bearing artifacts are deliberately untouched until the
    # authorization above succeeds.
    snapshot_path = Path(source_snapshot_artifact)
    qualification_path = Path(qualification_summary_artifact)
    if snapshot_path.name != campaign["source_snapshot_artifact"] or (
        sha256_file(snapshot_path) != campaign["source_snapshot_file_sha256"]
    ):
        raise DevelopmentReleaseError("MATR source snapshot artifact changed")
    if qualification_path.name != campaign["qualification_summary_artifact"] or (
        sha256_file(qualification_path)
        != campaign["qualification_summary_file_sha256"]
    ):
        raise DevelopmentReleaseError("MATR qualification summary changed")
    qualification_counts = _load_qualification_counts(qualification_path)
    if qualification_counts != campaign["qualification_counts_by_prefix"]:
        raise DevelopmentReleaseError("MATR planned qualification counts changed")
    snapshot = json.loads(snapshot_path.read_text(encoding="utf-8"))
    if snapshot.get("manifest_content_sha256") != (
        MATR_SOURCE_SNAPSHOT_MANIFEST_SHA256
    ):
        raise DevelopmentReleaseError("MATR source snapshot content changed")
    if snapshot.get("manifest_content_sha256") != campaign[
        "source_snapshot_content_sha256"
    ]:
        raise DevelopmentReleaseError("MATR plan points to another source snapshot")
    verify_frozen_matr_rule_artifact(qualification_rule_artifact)
    verify_snapshot_manifest(source_directory, snapshot)

    releases = {
        prefix: collect_matr_development_landmark(
            source_directory,
            landmark_cycle=prefix,
            assignment_artifact=assignment_artifact,
        )
        for prefix in (50, 100)
    }
    actual_counts = {
        str(prefix): _release_counts(releases[prefix]) for prefix in (50, 100)
    }
    if actual_counts != campaign["qualification_counts_by_prefix"]:
        raise DevelopmentReleaseError("MATR development release counts changed")
    if list(MATR_DEVELOPMENT_PREFIX_COLUMNS) != campaign["feature_columns"]:
        raise DevelopmentReleaseError("MATR planned feature columns changed")
    created_at = datetime.now(timezone.utc).isoformat(
        timespec="milliseconds"
    ).replace("+00:00", "Z")
    return write_development_release_package(
        releases,
        output_directory,
        package_metadata={
            "package_id": campaign["package_id"],
            "campaign_id": MATR_CAMPAIGN_ID,
            "source_family_id": MATR_SOURCE_FAMILY_ID,
            "snapshot_id": MATR_SOURCE_SNAPSHOT_ID,
            "source_snapshot_sha256": campaign["source_snapshot_content_sha256"],
            "qualification_summary_sha256": campaign[
                "qualification_summary_file_sha256"
            ],
            "development_release_plan_sha256": plan_receipt[
                "plan_file_sha256"
            ],
            "generator_sha256": generator_sha256,
            "created_at_utc": created_at,
        },
        feature_schema={
            "schema_version": "lifetwin-matr-development-features-v0.1",
            "capacity_unit": "Ah",
            "soh_definition": "discharge_capacity_ah / 1.1 Ah",
            "source_boundary": "BEEP header and summary before cycles_interpolated",
            "outcome_fields_present": False,
        },
        authorization_receipt=authorization,
    )
