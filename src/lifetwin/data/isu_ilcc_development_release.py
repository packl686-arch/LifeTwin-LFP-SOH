from __future__ import annotations

import csv
from datetime import datetime, timezone
from pathlib import Path
from typing import Mapping, Sequence
import zipfile

from lifetwin.data.development_release import (
    DevelopmentLandmarkRelease,
    DevelopmentReleaseError,
    LABEL_COLUMNS,
    load_development_release_plan,
    sha256_file,
    validate_train_authorization,
    write_development_release_package,
)
from lifetwin.data.isu_ilcc_archive_inventory import (
    load_archive_snapshot,
    verify_archive_snapshot,
)
from lifetwin.data.isu_ilcc_member_probe import (
    CYCLING_REQUIRED_FIELDS,
    CYCLING_SELECTED_FIELDS,
    RPT_REQUIRED_FIELDS,
    RPT_SELECTED_FIELDS,
)
from lifetwin.data.isu_ilcc_qualification import (
    ISU_ILCC_CAMPAIGN_ID,
    ISU_ILCC_CYCLE_INDEX_RULE_ID,
    ISU_ILCC_L80_RULE_ID,
    ISU_ILCC_QREF_AH,
    ISU_ILCC_QREF_RULE_ID,
    ISU_ILCC_RULE_FILE_SHA256,
    ISU_ILCC_SNAPSHOT_ID,
    ISU_ILCC_SOURCE_FAMILY_ID,
    ISUILLCCellEvaluation,
    evaluate_isu_ilcc_cell,
    verify_isu_ilcc_rule_artifact,
)
from lifetwin.data.isu_ilcc_qualification_run import (
    ISUILLCQualificationRunError,
    _json_member_map,
    _project_member,
)


ISU_ILCC_PREFIX_CAPACITY_RULE_ID = (
    "ISU_ILCC_RAW_CYCLING_DISCHARGE_AND_CHARGE_CAPACITY_V0"
)
ISU_ILCC_DEVELOPMENT_PREFIX_COLUMNS = (
    "source_family_id",
    "campaign_id",
    "snapshot_id",
    "physical_cell_id",
    "cycle_index",
    "prefix_p",
    "discharge_capacity_ah",
    "charge_capacity_ah",
    "discharge_start",
    "discharge_stop",
    "q_ref_ah",
    "q_ref_rule_id",
    "soh_discharge",
    "capacity_rule_id",
    "cycle_index_rule_id",
    "upstream_snapshot_id",
)


def isu_ilcc_generator_files() -> dict[str, Path]:
    data_root = Path(__file__).resolve().parent
    return {
        "development_release_contract": data_root / "development_release.py",
        "isu_ilcc_archive_verifier": data_root / "isu_ilcc_archive_inventory.py",
        "isu_ilcc_development_release": Path(__file__).resolve(),
        "isu_ilcc_member_projection": data_root / "isu_ilcc_member_probe.py",
        "isu_ilcc_qualification_logic": data_root / "isu_ilcc_qualification.py",
        "isu_ilcc_qualification_run": data_root / "isu_ilcc_qualification_run.py",
        "isu_ilcc_streaming_reader": data_root / "isu_ilcc_streaming_reader.py",
    }


def _load_qualification_counts(path: Path) -> dict[str, dict[str, int]]:
    with path.open("r", encoding="utf-8-sig", newline="") as stream:
        rows = list(csv.DictReader(stream))
    if len(rows) != 2 or {row.get("prefix_p") for row in rows} != {"50", "100"}:
        raise DevelopmentReleaseError("ISU-ILCC qualification rows changed")
    result: dict[str, dict[str, int]] = {}
    for row in rows:
        if row.get("campaign_id") != ISU_ILCC_CAMPAIGN_ID:
            raise DevelopmentReleaseError("ISU-ILCC qualification campaign changed")
        if row.get("source_family_id") != ISU_ILCC_SOURCE_FAMILY_ID:
            raise DevelopmentReleaseError("ISU-ILCC qualification family changed")
        if row.get("snapshot_id") != ISU_ILCC_SNAPSHOT_ID:
            raise DevelopmentReleaseError("ISU-ILCC qualification snapshot changed")
        if row.get("qualification_pass") != "true":
            raise DevelopmentReleaseError("ISU-ILCC qualification is not passed")
        prefix = str(row["prefix_p"])
        try:
            released = int(row["at_risk_at_landmark_count"]) - int(
                row["outcome_missing_count"]
            )
            result[prefix] = {
                "physical_cell_count": released,
                "prefix_row_count": released * int(prefix),
                "label_row_count": released,
                "observed_event_count": int(
                    row["observed_l80_after_landmark_count"]
                ),
                "right_censored_count": int(row["right_censored_count"]),
            }
        except (KeyError, TypeError, ValueError) as exc:
            raise DevelopmentReleaseError(
                "ISU-ILCC qualification counts are invalid"
            ) from exc
    return result


def _evaluation_to_rows(
    evaluation: ISUILLCCellEvaluation,
) -> tuple[list[dict[str, object]], dict[str, object] | None]:
    if evaluation.outcome_status not in {
        "observed_l80_after_landmark",
        "right_censored",
    }:
        return [], None
    prefix = evaluation.landmark_cycle
    prefix_rows = [
        {
            "source_family_id": ISU_ILCC_SOURCE_FAMILY_ID,
            "campaign_id": ISU_ILCC_CAMPAIGN_ID,
            "snapshot_id": ISU_ILCC_SNAPSHOT_ID,
            "physical_cell_id": evaluation.physical_cell_id,
            "cycle_index": cycle_index,
            "prefix_p": prefix,
            "discharge_capacity_ah": discharge_capacity,
            "charge_capacity_ah": charge_capacity,
            "discharge_start": discharge_start,
            "discharge_stop": discharge_stop,
            "q_ref_ah": ISU_ILCC_QREF_AH,
            "q_ref_rule_id": ISU_ILCC_QREF_RULE_ID,
            "soh_discharge": discharge_capacity / ISU_ILCC_QREF_AH,
            "capacity_rule_id": ISU_ILCC_PREFIX_CAPACITY_RULE_ID,
            "cycle_index_rule_id": ISU_ILCC_CYCLE_INDEX_RULE_ID,
            "upstream_snapshot_id": ISU_ILCC_SNAPSHOT_ID,
        }
        for (
            cycle_index,
            discharge_capacity,
            charge_capacity,
            discharge_start,
            discharge_stop,
        ) in evaluation.released_prefix
    ]
    observed = evaluation.outcome_status == "observed_l80_after_landmark"
    followup = evaluation.l80_cycle if observed else evaluation.followup_cycle
    if followup is None:
        raise DevelopmentReleaseError("ISU-ILCC released outcome has no follow-up")
    label = {
        "source_family_id": ISU_ILCC_SOURCE_FAMILY_ID,
        "campaign_id": ISU_ILCC_CAMPAIGN_ID,
        "snapshot_id": ISU_ILCC_SNAPSHOT_ID,
        "physical_cell_id": evaluation.physical_cell_id,
        "prefix_p": prefix,
        "event_observed": observed,
        "is_right_censored": not observed,
        "l80_cycle": evaluation.l80_cycle if observed else None,
        "followup_cycle": followup,
        "time_to_event_or_censor": followup - prefix,
        "l80_threshold": 0.8,
        "q_ref_rule_id": ISU_ILCC_QREF_RULE_ID,
        "l80_rule_id": ISU_ILCC_L80_RULE_ID,
    }
    if tuple(label) != LABEL_COLUMNS:
        raise DevelopmentReleaseError("ISU-ILCC label schema construction changed")
    return prefix_rows, label


def isu_ilcc_evaluations_to_release(
    evaluations: Sequence[ISUILLCCellEvaluation], *, landmark_cycle: int
) -> DevelopmentLandmarkRelease:
    prefix_rows: list[dict[str, object]] = []
    labels: list[dict[str, object]] = []
    for evaluation in sorted(evaluations, key=lambda item: item.physical_cell_id):
        if evaluation.landmark_cycle != landmark_cycle:
            raise DevelopmentReleaseError("ISU-ILCC evaluation landmark changed")
        rows, label = _evaluation_to_rows(evaluation)
        prefix_rows.extend(rows)
        if label is not None:
            labels.append(label)
    return DevelopmentLandmarkRelease(
        prefix_p=landmark_cycle,
        prefix_columns=ISU_ILCC_DEVELOPMENT_PREFIX_COLUMNS,
        prefix_rows=tuple(prefix_rows),
        label_rows=tuple(labels),
    )


def collect_isu_ilcc_development_landmark(
    cycling_archive_path: str | Path,
    rpt_archive_path: str | Path,
    *,
    landmark_cycle: int,
    expected_identity_count: int,
    raw_chunk_size: int = 8 * 1024 * 1024,
    max_projected_bytes: int = 64 * 1024 * 1024,
) -> DevelopmentLandmarkRelease:
    evaluations: list[ISUILLCCellEvaluation] = []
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
        for ordinal, identity in enumerate(sorted(cycling_members), start=1):
            try:
                cycling, _ = _project_member(
                    cycling_archive,
                    cycling_members[identity],
                    selected_fields=CYCLING_SELECTED_FIELDS,
                    required_fields=CYCLING_REQUIRED_FIELDS,
                    raw_chunk_size=raw_chunk_size,
                    max_projected_bytes=max_projected_bytes,
                )
                rpt, _ = _project_member(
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
                evaluations.append(
                    evaluate_isu_ilcc_cell(
                        cycling_for_evaluation,
                        rpt_for_evaluation,
                        physical_cell_id=identity,
                        landmark_cycle=landmark_cycle,
                    )
                )
            except Exception as exc:
                raise ISUILLCQualificationRunError(
                    f"development landmark {landmark_cycle} failed at "
                    f"deterministic ordinal {ordinal}; identity suppressed"
                ) from exc
    return isu_ilcc_evaluations_to_release(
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


def build_isu_ilcc_development_release(
    source_directory: str | Path,
    output_directory: str | Path,
    *,
    plan_artifact: str | Path,
    train_authorization_artifact: str | Path,
    source_snapshot_artifact: str | Path,
    qualification_summary_artifact: str | Path,
    qualification_rule_artifact: str | Path,
) -> dict[str, object]:
    """Build ISU-ILCC development data only after TRAIN_AUTHORIZATION."""

    plan_receipt = load_development_release_plan(
        plan_artifact,
        campaign_id=ISU_ILCC_CAMPAIGN_ID,
        generator_files=isu_ilcc_generator_files(),
    )
    campaign = plan_receipt["campaign"]
    if not isinstance(campaign, Mapping):
        raise DevelopmentReleaseError("ISU-ILCC campaign plan is invalid")
    if campaign["source_family_id"] != ISU_ILCC_SOURCE_FAMILY_ID or campaign[
        "snapshot_id"
    ] != ISU_ILCC_SNAPSHOT_ID:
        raise DevelopmentReleaseError("ISU-ILCC campaign plan identity changed")
    generator_sha256 = str(plan_receipt["generator_bundle_sha256"])
    authorization = validate_train_authorization(
        train_authorization_artifact,
        campaign_id=ISU_ILCC_CAMPAIGN_ID,
        source_family_id=ISU_ILCC_SOURCE_FAMILY_ID,
        development_release_plan_sha256=str(plan_receipt["plan_file_sha256"]),
        generator_sha256=generator_sha256,
    )

    # No raw archive or label-bearing qualification file is touched before the
    # authorization gate above succeeds.
    snapshot_path = Path(source_snapshot_artifact)
    qualification_path = Path(qualification_summary_artifact)
    if snapshot_path.name != campaign["source_snapshot_artifact"] or (
        sha256_file(snapshot_path) != campaign["source_snapshot_file_sha256"]
    ):
        raise DevelopmentReleaseError("ISU-ILCC source snapshot artifact changed")
    if qualification_path.name != campaign["qualification_summary_artifact"] or (
        sha256_file(qualification_path)
        != campaign["qualification_summary_file_sha256"]
    ):
        raise DevelopmentReleaseError("ISU-ILCC qualification summary changed")
    qualification_counts = _load_qualification_counts(qualification_path)
    if qualification_counts != campaign["qualification_counts_by_prefix"]:
        raise DevelopmentReleaseError(
            "ISU-ILCC planned qualification counts changed"
        )
    if sha256_file(qualification_rule_artifact) != ISU_ILCC_RULE_FILE_SHA256:
        raise DevelopmentReleaseError("ISU-ILCC qualification rule bytes changed")
    verify_isu_ilcc_rule_artifact(qualification_rule_artifact)
    snapshot = load_archive_snapshot(snapshot_path)
    if snapshot.get("snapshot_content_sha256") != campaign[
        "source_snapshot_content_sha256"
    ]:
        raise DevelopmentReleaseError("ISU-ILCC plan points to another snapshot")

    releases: dict[int, DevelopmentLandmarkRelease] = {}
    for prefix in (50, 100):
        verified = verify_archive_snapshot(source_directory, snapshot)
        releases[prefix] = collect_isu_ilcc_development_landmark(
            verified["Cycling_json.zip"],
            verified["RPT_json.zip"],
            landmark_cycle=prefix,
            expected_identity_count=251,
        )
    actual_counts = {
        str(prefix): _release_counts(releases[prefix]) for prefix in (50, 100)
    }
    if actual_counts != campaign["qualification_counts_by_prefix"]:
        raise DevelopmentReleaseError("ISU-ILCC development counts changed")
    if list(ISU_ILCC_DEVELOPMENT_PREFIX_COLUMNS) != campaign["feature_columns"]:
        raise DevelopmentReleaseError("ISU-ILCC planned feature columns changed")
    created_at = datetime.now(timezone.utc).isoformat(
        timespec="milliseconds"
    ).replace("+00:00", "Z")
    return write_development_release_package(
        releases,
        output_directory,
        package_metadata={
            "package_id": campaign["package_id"],
            "campaign_id": ISU_ILCC_CAMPAIGN_ID,
            "source_family_id": ISU_ILCC_SOURCE_FAMILY_ID,
            "snapshot_id": ISU_ILCC_SNAPSHOT_ID,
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
            "schema_version": "lifetwin-isu-ilcc-development-features-v0.1",
            "capacity_unit": "Ah",
            "soh_definition": "cycling discharge capacity / 0.25 Ah",
            "source_boundary": "selected raw cycling and RPT JSON fields",
            "outcome_fields_present": False,
        },
        authorization_receipt=authorization,
    )
