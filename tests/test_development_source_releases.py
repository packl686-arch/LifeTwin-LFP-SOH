from __future__ import annotations

from datetime import datetime, timedelta
import json
from pathlib import Path
import zipfile

import pytest

from lifetwin.data.development_release import (
    REQUIRED_FILENAMES,
    generator_bundle_receipt,
)
from lifetwin.data.integrity import canonical_json_sha256
import lifetwin.data.isu_ilcc_development_release as isu_release
from lifetwin.data.isu_ilcc_qualification import ISUILLCCellEvaluation
import lifetwin.data.matr_development_release as matr_release
from lifetwin.data.matr_prefix_release import MatrCellEvaluation


def _write_plan(
    path: Path,
    *,
    campaign_id: str,
    source_family_id: str,
    snapshot_id: str,
    package_id: str,
    feature_columns: tuple[str, ...],
    generator_files: dict[str, Path],
) -> Path:
    generator = generator_bundle_receipt(generator_files)
    campaign = {
        "campaign_id": campaign_id,
        "source_family_id": source_family_id,
        "snapshot_id": snapshot_id,
        "intended_role": "development",
        "package_id": package_id,
        "source_snapshot_artifact": "source_snapshot.json",
        "source_snapshot_file_sha256": "a" * 64,
        "source_snapshot_content_sha256": "b" * 64,
        "qualification_summary_artifact": "qualification.csv",
        "qualification_summary_file_sha256": "c" * 64,
        "qualification_counts_by_prefix": {
            "50": {},
            "100": {},
        },
        "feature_columns": list(feature_columns),
        **generator,
    }
    payload = {
        "schema_version": "lifetwin.development_release_plan.v0.1",
        "plan_id": "SYNTHETIC_DEVELOPMENT_RELEASE_PLAN",
        "generated_at_utc": "2026-08-23T00:00:00.000Z",
        "frozen_before_train_authorization": True,
        "landmarks": [50, 100],
        "package_inventory": sorted(REQUIRED_FILENAMES),
        "campaigns": [campaign],
        "authorization_contract": {
            "schema_version": "lifetwin.train_authorization.v0.1",
            "artifact_name": "TRAIN_AUTHORIZATION.json",
            "authorized_campaign_ids": [campaign_id],
            "authorized_source_family_ids": [source_family_id],
            "required_boolean_values": {
                "development_label_release_authorized": True,
                "model_training_authorized": True,
                "formal_lodo_authorized": True,
                "holdout_input_open_authorized": False,
                "holdout_truth_release_authorized": False,
                "holdout_scoring_authorized": False,
            },
        },
        "policy": {"training_authorized_by_plan": False},
    }
    plan = {**payload, "plan_content_sha256": canonical_json_sha256(payload)}
    path.write_text(json.dumps(plan, indent=2) + "\n", encoding="utf-8")
    return path


def _matr_evaluation(
    cell_id: str, *, landmark: int, observed: bool
) -> MatrCellEvaluation:
    return MatrCellEvaluation(
        physical_cell_id=cell_id,
        landmark_cycle=landmark,
        prefix_complete=True,
        at_risk_at_landmark=True,
        outcome_status=(
            "observed_l80_after_landmark" if observed else "right_censored"
        ),
        l80_cycle=landmark + 20 if observed else None,
        followup_cycle=landmark + 40,
        released_prefix=tuple((cycle, 1.0) for cycle in range(1, landmark + 1)),
    )


def test_matr_conversion_separates_prefix_from_outcomes() -> None:
    release = matr_release.matr_evaluations_to_release(
        [
            _matr_evaluation("MATR_A", landmark=50, observed=True),
            _matr_evaluation("MATR_B", landmark=50, observed=False),
        ],
        landmark_cycle=50,
    )

    assert len(release.prefix_rows) == 100
    assert len(release.label_rows) == 2
    assert all(row["cycle_index"] <= 50 for row in release.prefix_rows)
    assert all("l80_cycle" not in row for row in release.prefix_rows)
    assert release.label_rows[0]["followup_cycle"] == 70
    assert release.label_rows[1]["l80_cycle"] is None


def test_matr_builder_checks_authorization_before_source_access(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    plan = _write_plan(
        tmp_path / "plan.json",
        campaign_id=matr_release.MATR_CAMPAIGN_ID,
        source_family_id=matr_release.MATR_SOURCE_FAMILY_ID,
        snapshot_id=matr_release.MATR_SOURCE_SNAPSHOT_ID,
        package_id="synthetic_matr",
        feature_columns=matr_release.MATR_DEVELOPMENT_PREFIX_COLUMNS,
        generator_files=matr_release.matr_generator_files(),
    )
    touched = False

    def forbidden_source_access(*args: object, **kwargs: object) -> None:
        nonlocal touched
        touched = True
        raise AssertionError("source access occurred before authorization")

    monkeypatch.setattr(
        matr_release, "verify_snapshot_manifest", forbidden_source_access
    )
    monkeypatch.setattr(
        matr_release, "collect_matr_development_landmark", forbidden_source_access
    )
    with pytest.raises(FileNotFoundError):
        matr_release.build_matr_development_release(
            tmp_path / "raw_does_not_exist",
            tmp_path / "development_release_synthetic_matr",
            plan_artifact=plan,
            train_authorization_artifact=tmp_path / "TRAIN_AUTHORIZATION_MISSING.json",
            source_snapshot_artifact=tmp_path / "source_snapshot.json",
            qualification_summary_artifact=tmp_path / "qualification.csv",
            qualification_rule_artifact=tmp_path / "rule.json",
            assignment_artifact=tmp_path / "assignment.csv",
        )
    assert touched is False


def _timestamp(day: int, hour: int = 0) -> str:
    return (datetime(2024, 1, 1) + timedelta(days=day, hours=hour)).isoformat()


def _double_encoded(value: object) -> bytes:
    return json.dumps(json.dumps(value)).encode("utf-8")


def _cycling(cycles: int) -> dict[str, object]:
    starts = [_timestamp(index) for index in range(1, cycles + 1)]
    stops = [_timestamp(index, 1) for index in range(1, cycles + 1)]
    return {
        "capacity_discharge": [0.25] * cycles,
        "capacity_charge": [0.25] * cycles,
        "QV_discharge": {},
        "QV_charge": {},
        "start_stop_time": {},
        "time_series_discharge": {"start": starts, "stop": stops},
        "time_series_charge": {"start": starts, "stop": stops},
    }


def _rpt(*, observed: bool) -> dict[str, object]:
    mapped = [0, 40, 80, 120]
    capacities = [0.25, 0.25, 0.25, 0.19 if observed else 0.25]
    starts = [_timestamp(0) if cycle == 0 else _timestamp(cycle, 2) for cycle in mapped]
    stops = [_timestamp(0, 1) if cycle == 0 else _timestamp(cycle, 3) for cycle in mapped]
    return {
        "capacity_discharge_C_5": capacities,
        "capacity_charge_C_5": capacities,
        "capacity_discharge_C_2": capacities,
        "capacity_charge_C_2": capacities,
        "QV_discharge_C_5": {},
        "QV_charge_C_5": {},
        "QV_discharge_C_2": {},
        "QV_charge_C_2": {},
        "start_stop_time": {"start": starts, "stop": stops},
    }


def _write_isu_archives(root: Path) -> tuple[Path, Path]:
    cycling_path = root / "Cycling_json.zip"
    rpt_path = root / "RPT_json.zip"
    with zipfile.ZipFile(cycling_path, "w", zipfile.ZIP_DEFLATED) as archive:
        archive.writestr("observed.json", _double_encoded(_cycling(120)))
        archive.writestr("censored.json", _double_encoded(_cycling(120)))
    with zipfile.ZipFile(rpt_path, "w", zipfile.ZIP_DEFLATED) as archive:
        archive.writestr("observed.json", _double_encoded(_rpt(observed=True)))
        archive.writestr("censored.json", _double_encoded(_rpt(observed=False)))
    return cycling_path, rpt_path


def test_isu_ilcc_collector_retains_only_exact_prefix_and_separate_labels(
    tmp_path: Path,
) -> None:
    cycling, rpt = _write_isu_archives(tmp_path)
    release = isu_release.collect_isu_ilcc_development_landmark(
        cycling,
        rpt,
        landmark_cycle=50,
        expected_identity_count=2,
        raw_chunk_size=128,
    )

    assert len(release.prefix_rows) == 100
    assert len(release.label_rows) == 2
    assert {row["event_observed"] for row in release.label_rows} == {True, False}
    assert all(row["prefix_p"] == 50 for row in release.prefix_rows)
    assert all("followup_cycle" not in row for row in release.prefix_rows)


def test_isu_ilcc_conversion_uses_event_time_not_full_followup() -> None:
    evaluation = ISUILLCCellEvaluation(
        physical_cell_id="ISU_A",
        landmark_cycle=50,
        prefix_complete=True,
        at_risk_at_landmark=True,
        outcome_status="observed_l80_after_landmark",
        exclusion_reason="",
        l80_cycle=80,
        followup_cycle=120,
        released_prefix=tuple(
            (cycle, 0.25, 0.25, _timestamp(cycle), _timestamp(cycle, 1))
            for cycle in range(1, 51)
        ),
        valid_mapped_rpt_count=4,
        skipped_rpt_count=0,
    )
    release = isu_release.isu_ilcc_evaluations_to_release(
        [evaluation], landmark_cycle=50
    )

    assert release.label_rows[0]["followup_cycle"] == 80
    assert release.label_rows[0]["time_to_event_or_censor"] == 30
    assert all("l80_cycle" not in row for row in release.prefix_rows)


def test_isu_ilcc_builder_checks_authorization_before_archive_access(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    plan = _write_plan(
        tmp_path / "plan.json",
        campaign_id=isu_release.ISU_ILCC_CAMPAIGN_ID,
        source_family_id=isu_release.ISU_ILCC_SOURCE_FAMILY_ID,
        snapshot_id=isu_release.ISU_ILCC_SNAPSHOT_ID,
        package_id="synthetic_isu",
        feature_columns=isu_release.ISU_ILCC_DEVELOPMENT_PREFIX_COLUMNS,
        generator_files=isu_release.isu_ilcc_generator_files(),
    )
    touched = False

    def forbidden_source_access(*args: object, **kwargs: object) -> None:
        nonlocal touched
        touched = True
        raise AssertionError("archive access occurred before authorization")

    monkeypatch.setattr(
        isu_release, "verify_archive_snapshot", forbidden_source_access
    )
    monkeypatch.setattr(
        isu_release,
        "collect_isu_ilcc_development_landmark",
        forbidden_source_access,
    )
    with pytest.raises(FileNotFoundError):
        isu_release.build_isu_ilcc_development_release(
            tmp_path / "raw_does_not_exist",
            tmp_path / "development_release_synthetic_isu",
            plan_artifact=plan,
            train_authorization_artifact=tmp_path / "TRAIN_AUTHORIZATION_MISSING.json",
            source_snapshot_artifact=tmp_path / "source_snapshot.json",
            qualification_summary_artifact=tmp_path / "qualification.csv",
            qualification_rule_artifact=tmp_path / "rule.json",
        )
    assert touched is False
