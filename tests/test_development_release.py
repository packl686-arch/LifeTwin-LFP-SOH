from __future__ import annotations

from datetime import datetime, timezone
import json
from pathlib import Path

import pytest

from lifetwin.data.development_release import (
    DevelopmentLandmarkRelease,
    DevelopmentReleaseError,
    LABEL_COLUMNS,
    REQUIRED_PREFIX_COLUMNS,
    validate_development_release_package,
    validate_train_authorization,
    write_development_release_package,
)
from lifetwin.data.integrity import canonical_json_sha256


CAMPAIGN = "SYNTHETIC_DEVELOPMENT_CAMPAIGN"
FAMILY = "SYNTHETIC_DEVELOPMENT_FAMILY"
SNAPSHOT = "SYNTHETIC_DEVELOPMENT_SNAPSHOT"
PLAN_SHA256 = "a" * 64
GENERATOR_SHA256 = "b" * 64
PREFIX_COLUMNS = (*REQUIRED_PREFIX_COLUMNS, "capacity_ah", "soh")


def _authorization(path: Path, *, authorized: bool = True) -> Path:
    payload = {
        "schema_version": "lifetwin.train_authorization.v0.1",
        "authorization_id": "SYNTHETIC_TRAIN_AUTHORIZATION_V0",
        "status": "authorized" if authorized else "blocked",
        "issued_at_utc": "2026-08-23T00:00:00.000Z",
        "protocol_freeze_record_sha256": "c" * 64,
        "development_release_plan_sha256": PLAN_SHA256,
        "authorized_campaign_ids": [CAMPAIGN],
        "authorized_source_family_ids": [FAMILY],
        "development_release_generator_sha256_by_campaign": {
            CAMPAIGN: GENERATOR_SHA256
        },
        "development_label_release_authorized": authorized,
        "model_training_authorized": authorized,
        "formal_lodo_authorized": authorized,
        "holdout_input_open_authorized": False,
        "holdout_truth_release_authorized": False,
        "holdout_scoring_authorized": False,
    }
    authorization = {
        **payload,
        "authorization_content_sha256": canonical_json_sha256(payload),
    }
    path.write_text(json.dumps(authorization) + "\n", encoding="utf-8")
    return path


def _release(prefix: int, *, forbidden_column: bool = False) -> DevelopmentLandmarkRelease:
    columns = (
        (*PREFIX_COLUMNS, "observed_l80") if forbidden_column else PREFIX_COLUMNS
    )
    prefix_rows: list[dict[str, object]] = []
    labels: list[dict[str, object]] = []
    for cell_index in range(26):
        cell_id = f"CELL_{cell_index:03d}"
        for cycle in range(1, prefix + 1):
            row: dict[str, object] = {
                "source_family_id": FAMILY,
                "campaign_id": CAMPAIGN,
                "snapshot_id": SNAPSHOT,
                "physical_cell_id": cell_id,
                "cycle_index": cycle,
                "prefix_p": prefix,
                "capacity_ah": 1.0,
                "soh": 0.95,
            }
            if forbidden_column:
                row["observed_l80"] = 200
            prefix_rows.append(row)
        observed = cell_index < 25
        followup = prefix + (100 if observed else 120)
        labels.append(
            {
                "source_family_id": FAMILY,
                "campaign_id": CAMPAIGN,
                "snapshot_id": SNAPSHOT,
                "physical_cell_id": cell_id,
                "prefix_p": prefix,
                "event_observed": observed,
                "is_right_censored": not observed,
                "l80_cycle": followup if observed else None,
                "followup_cycle": followup,
                "time_to_event_or_censor": followup - prefix,
                "l80_threshold": 0.8,
                "q_ref_rule_id": "SYNTHETIC_QREF_V0",
                "l80_rule_id": "SYNTHETIC_L80_V0",
            }
        )
    return DevelopmentLandmarkRelease(
        prefix_p=prefix,
        prefix_columns=columns,
        prefix_rows=tuple(prefix_rows),
        label_rows=tuple(labels),
    )


def _metadata() -> dict[str, object]:
    return {
        "package_id": "synthetic_v0",
        "campaign_id": CAMPAIGN,
        "source_family_id": FAMILY,
        "snapshot_id": SNAPSHOT,
        "source_snapshot_sha256": "d" * 64,
        "qualification_summary_sha256": "e" * 64,
        "development_release_plan_sha256": PLAN_SHA256,
        "generator_sha256": GENERATOR_SHA256,
        "created_at_utc": datetime(2026, 8, 23, tzinfo=timezone.utc)
        .isoformat(timespec="milliseconds")
        .replace("+00:00", "Z"),
    }


def _receipt(path: Path) -> dict[str, str]:
    return validate_train_authorization(
        path,
        campaign_id=CAMPAIGN,
        source_family_id=FAMILY,
        development_release_plan_sha256=PLAN_SHA256,
        generator_sha256=GENERATOR_SHA256,
    )


def test_authorization_must_explicitly_enable_development_release(
    tmp_path: Path,
) -> None:
    path = _authorization(tmp_path / "auth.json", authorized=False)

    with pytest.raises(DevelopmentReleaseError, match="not authorized"):
        _receipt(path)


def test_development_package_separates_prefix_and_labels_and_validates(
    tmp_path: Path,
) -> None:
    auth = _authorization(tmp_path / "auth.json")
    output = tmp_path / "development_release_synthetic_v0"
    manifest = write_development_release_package(
        {50: _release(50), 100: _release(100)},
        output,
        package_metadata=_metadata(),
        feature_schema={
            "schema_version": "synthetic-feature-schema-v0",
            "outcome_fields_present": False,
        },
        authorization_receipt=_receipt(auth),
    )

    report = validate_development_release_package(output)
    assert report["status"] == "valid"
    assert report["machine_package_valid"] is True
    assert report["issues"] == []
    assert report["training_authorized_by_validation"] is False
    assert report["holdout_input_open_authorized"] is False
    assert manifest["common_observed_event_count"] == 25
    assert manifest["landmark_counts"]["50"]["physical_cell_count"] == 26
    assert manifest["landmark_counts"]["100"]["observed_event_count"] == 25
    assert manifest["assertions"]["prefix_and_label_tables_physically_separate"]
    assert manifest["assertions"]["package_itself_authorizes_training"] is False

    prefix_header = (output / "prefix_p050.csv").read_text(
        encoding="utf-8"
    ).splitlines()[0]
    label_header = (output / "labels_p050.csv").read_text(
        encoding="utf-8"
    ).splitlines()[0]
    assert "l80_cycle" not in prefix_header
    assert tuple(label_header.split(",")) == LABEL_COLUMNS


def test_outcome_column_in_prefix_fails_before_output(tmp_path: Path) -> None:
    auth = _authorization(tmp_path / "auth.json")
    output = tmp_path / "development_release_synthetic_v0"

    with pytest.raises(DevelopmentReleaseError, match="forbidden outcome"):
        write_development_release_package(
            {50: _release(50, forbidden_column=True), 100: _release(100)},
            output,
            package_metadata=_metadata(),
            feature_schema={"schema_version": "synthetic"},
            authorization_receipt=_receipt(auth),
        )
    assert not output.exists()


def test_package_byte_tampering_is_detected(tmp_path: Path) -> None:
    auth = _authorization(tmp_path / "auth.json")
    output = tmp_path / "development_release_synthetic_v0"
    write_development_release_package(
        {50: _release(50), 100: _release(100)},
        output,
        package_metadata=_metadata(),
        feature_schema={"schema_version": "synthetic"},
        authorization_receipt=_receipt(auth),
    )
    with (output / "prefix_p050.csv").open("a", encoding="utf-8") as stream:
        stream.write("\n")

    report = validate_development_release_package(output)
    assert report["status"] == "invalid"
    assert any("hash changed" in issue for issue in report["issues"])


def test_censored_label_must_not_contain_l80(tmp_path: Path) -> None:
    release = _release(50)
    labels = [dict(row) for row in release.label_rows]
    labels[-1]["l80_cycle"] = 300
    attacked = DevelopmentLandmarkRelease(
        prefix_p=50,
        prefix_columns=release.prefix_columns,
        prefix_rows=release.prefix_rows,
        label_rows=tuple(labels),
    )
    auth = _authorization(tmp_path / "auth.json")

    with pytest.raises(DevelopmentReleaseError, match="cannot contain L80"):
        write_development_release_package(
            {50: attacked, 100: _release(100)},
            tmp_path / "development_release_synthetic_v0",
            package_metadata=_metadata(),
            feature_schema={"schema_version": "synthetic"},
            authorization_receipt=_receipt(auth),
        )
