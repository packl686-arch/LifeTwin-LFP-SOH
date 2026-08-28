from __future__ import annotations

import csv
from datetime import datetime, timezone
import io
import json
from pathlib import Path
import zipfile

import pytest

from lifetwin.data.tongji_prefix_package import (
    PREFIX_COLUMNS,
    TongjiPrefixPackageError,
    build_tongji_confirmation_prefix_package,
    read_tongji_member_direct_prefix,
)
from scripts.validate_confirmation_prefix_package import (
    validate_confirmation_prefix_package,
)


HEADER = (
    "time/s",
    "control/V/mA",
    "Ecell/V",
    "<I>/mA",
    "Q discharge/mA.h",
    "Q charge/mA.h",
    "control/V",
    "control/mA",
    "cycle number",
)


def _member_bytes(*, early_crossing: bool = False, disordered: bool = False) -> bytes:
    stream = io.StringIO(newline="")
    writer = csv.writer(stream, lineterminator="\n")
    writer.writerow(HEADER)
    cycles = list(range(1, 102))
    if disordered:
        cycles[49], cycles[50] = cycles[50], cycles[49]
    for cycle in cycles:
        capacity = 2700.0 if early_crossing and cycle == 80 else 3300.0
        if cycle == 101:
            capacity = "future_capacity_must_not_be_parsed"
        writer.writerow((0, 0, 0, 0, capacity, 0, 0, 0, cycle))
    return stream.getvalue().encode("utf-8")


def _archive(path: Path, *, cells: int = 26) -> None:
    with zipfile.ZipFile(path, mode="w", compression=zipfile.ZIP_DEFLATED) as archive:
        for index in range(cells):
            archive.writestr(
                f"raw_cell_{index:03d}.csv",
                _member_bytes(early_crossing=index == cells - 1),
            )


def _metadata() -> dict[str, object]:
    return {
        "package_id": "tongji_synthetic_v0",
        "role_lock_id": "SYNTHETIC_TONGJI_ROLE_LOCK_V0",
        "campaign_id": "TONGJI_MULTI_CHEM_2022",
        "source_family_id": "TONGJI_COMMERCIAL_18650",
        "snapshot_id": "SYNTHETIC_TONGJI_SNAPSHOT_V0",
        "snapshot_sha256_or_md5": "a" * 64,
        "qualification_summary_sha256": "b" * 64,
        "rights_record_id": "ZENODO_CC_BY_4_0",
        "crosswalk_sha256": "c" * 64,
        "feature_schema_id": "TONGJI_SYNTHETIC_FEATURE_SCHEMA_V0",
        "opaque_id_namespace": "tongji-synthetic-v0",
        "gate_executor_id": "lifetwin.tongji_prefix_package.test",
        "generator_artifact_sha256": "d" * 64,
        "environment_lock_sha256": "e" * 64,
        "access_log_sha256": "f" * 64,
        "access_exposure_record_ids": ["ACCESS-SYNTHETIC-TONGJI"],
    }


def test_direct_prefix_ignores_stop_sentinel_capacity() -> None:
    result = read_tongji_member_direct_prefix(
        io.BytesIO(_member_bytes()),
        landmark_cycle=100,
        q_ref_mah=3500.0,
        l80_threshold_mah=2800.0,
    )

    assert result.prefix_complete is True
    assert result.at_risk_at_landmark is True
    assert result.post_prefix_control_row_seen is True
    assert result.source_drained_to_eof is True
    assert len(result.capacities_mah) == 100
    assert result.capacities_mah[-1] == (100, 3300.0)


def test_direct_prefix_handles_disordered_rows_without_future_capacity_parse() -> None:
    result = read_tongji_member_direct_prefix(
        io.BytesIO(_member_bytes(disordered=True)),
        landmark_cycle=50,
        q_ref_mah=3500.0,
        l80_threshold_mah=2800.0,
    )

    assert result.prefix_complete is True
    assert result.at_risk_at_landmark is True
    assert result.post_prefix_control_row_seen is True
    assert result.source_drained_to_eof is True
    assert len(result.capacities_mah) == 50


def test_built_package_is_opaque_outcome_free_and_machine_valid(
    tmp_path: Path,
) -> None:
    archive_path = tmp_path / "archive.zip"
    _archive(archive_path)
    package = tmp_path / "confirmation_prefix_tongji_synthetic_v0"
    custody = tmp_path / "custody"
    result = build_tongji_confirmation_prefix_package(
        {"archive.zip": archive_path},
        {
            "archive.zip": {
                "stratum_id": "synthetic_stratum",
                "chemistry_domain": "nca",
                "q_ref_mah": 3500.0,
                "l80_threshold_mah": 2800.0,
            }
        },
        expected_identity_counts={"archive.zip": 26},
        expected_at_risk_counts={50: 26, 100: 25},
        package_directory=package,
        custody_directory=custody,
        package_metadata=_metadata(),
        opaque_key=b"k" * 32,
        now=datetime(2026, 8, 23, tzinfo=timezone.utc),
    )

    report = validate_confirmation_prefix_package(package)
    assert report["status"] == "valid_pending_release_policy_gate"
    assert report["machine_package_valid"] is True
    assert report["issues"] == []
    assert result["common_opaque_cell_count"] == 25
    assert result["prefix_passes"]["50"]["at_risk_count"] == 26
    assert result["prefix_passes"]["100"]["at_risk_count"] == 25
    assert result["assertions"]["individual_outcome_in_package"] is False
    assert result["assertions"]["training_authorized"] is False

    manifest = json.loads((package / "package_manifest.json").read_text())
    assert manifest["prefix_p50_cell_count"] == 26
    assert manifest["prefix_p100_cell_count"] == 25
    assert manifest["common_opaque_cell_count"] == 25
    assert manifest["custody_mode"] == "process_sealed_same_path"
    assert manifest["opaque_id_map_sha256"] == result["custody_receipt"][
        "opaque_id_map_sha256"
    ]
    assert set(PREFIX_COLUMNS) == set(
        next(csv.reader((package / "prefix_p050.csv").open(encoding="utf-8")))
    )

    package_text = b"".join(
        (package / filename).read_bytes()
        for filename in ("prefix_p050.csv", "prefix_p100.csv")
    )
    assert b"raw_cell_" not in package_text
    assert b"l80" not in package_text.lower()
    assert b"followup" not in package_text.lower()
    assert b"outcome" not in package_text.lower()
    assert b"raw_cell_" in (custody / "opaque_id_map.csv").read_bytes()


def test_builder_refuses_to_overwrite_package_or_custody(tmp_path: Path) -> None:
    archive_path = tmp_path / "archive.zip"
    _archive(archive_path)
    package = tmp_path / "confirmation_prefix_tongji_synthetic_v0"
    package.mkdir()
    (package / "sentinel.txt").write_text("preserve", encoding="utf-8")

    with pytest.raises(FileExistsError, match="refusing to overwrite package"):
        build_tongji_confirmation_prefix_package(
            {"archive.zip": archive_path},
            {
                "archive.zip": {
                    "stratum_id": "synthetic_stratum",
                    "chemistry_domain": "nca",
                    "q_ref_mah": 3500.0,
                    "l80_threshold_mah": 2800.0,
                }
            },
            expected_identity_counts={"archive.zip": 26},
            expected_at_risk_counts={50: 26, 100: 25},
            package_directory=package,
            custody_directory=tmp_path / "custody",
            package_metadata=_metadata(),
            opaque_key=b"k" * 32,
        )


def test_builder_rejects_short_opaque_key(tmp_path: Path) -> None:
    with pytest.raises(TongjiPrefixPackageError, match="at least 32 bytes"):
        build_tongji_confirmation_prefix_package(
            {},
            {},
            expected_identity_counts={},
            expected_at_risk_counts={50: 25, 100: 25},
            package_directory=(
                tmp_path / "confirmation_prefix_tongji_synthetic_v0"
            ),
            custody_directory=tmp_path / "custody",
            package_metadata=_metadata(),
            opaque_key=b"short",
        )
