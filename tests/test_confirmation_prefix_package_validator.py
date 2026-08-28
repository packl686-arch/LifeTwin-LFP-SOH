from __future__ import annotations

import csv
import hashlib
import json
from pathlib import Path
from typing import Any

from scripts.validate_confirmation_prefix_package import (
    CONTENT_FILES,
    FEATURE_SCHEMA_VERSION,
    HASHED_FILES,
    MINIMUM_SAMPLE_GATE_ID,
    PACKAGE_SCHEMA_VERSION,
    validate_confirmation_prefix_package,
)


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _write_json(path: Path, value: object) -> None:
    path.write_text(
        json.dumps(value, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )


def _feature_schema(feature_name: str = "capacity_ah") -> dict[str, Any]:
    return {
        "feature_schema_version": FEATURE_SCHEMA_VERSION,
        "feature_schema_id": "SYNTHETIC_FEATURE_SCHEMA_V1",
        "file_format": "csv",
        "encoding": "utf-8",
        "layout": "long_one_row_per_cell_cycle",
        "source_only_transform_fit": True,
        "target_batch_statistics_included": False,
        "columns": [
            {
                "name": "opaque_cell_id",
                "dtype": "string",
                "unit": None,
                "role": "identifier",
                "source_time_scope": "identifier",
            },
            {
                "name": "cycle_index",
                "dtype": "integer",
                "unit": "cycle",
                "role": "index",
                "source_time_scope": "at_cycle",
            },
            {
                "name": "prefix_p",
                "dtype": "integer",
                "unit": "cycle",
                "role": "prefix_marker",
                "source_time_scope": "at_or_before_cycle",
            },
            {
                "name": feature_name,
                "dtype": "float",
                "unit": "Ah",
                "role": "feature",
                "source_time_scope": "at_cycle",
            },
        ],
    }


def _write_prefix(
    path: Path,
    *,
    prefix: int,
    feature_name: str,
    future_cycle_attack: bool = False,
) -> None:
    columns = ["opaque_cell_id", "cycle_index", "prefix_p", feature_name]
    with path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=columns)
        writer.writeheader()
        for cell_index in range(25):
            opaque_id = f"opaque_{cell_index:03d}"
            for cycle in range(1, prefix + 1):
                written_cycle = 51 if future_cycle_attack and cell_index == 0 and cycle == 50 else cycle
                writer.writerow(
                    {
                        "opaque_cell_id": opaque_id,
                        "cycle_index": written_cycle,
                        "prefix_p": prefix,
                        feature_name: f"{1.2 - cycle * 0.0001:.6f}",
                    }
                )


def _manifest() -> dict[str, Any]:
    return {
        "package_schema_version": PACKAGE_SCHEMA_VERSION,
        "package_id": "synthetic_v1",
        "role_lock_id": "SYNTHETIC_ROLE_LOCK_V1",
        "campaign_id": "SYNTHETIC_CONFIRMATION_CAMPAIGN",
        "source_family_id": "SYNTHETIC_CONFIRMATION_FAMILY",
        "snapshot_id": "SYNTHETIC_SNAPSHOT_V1",
        "snapshot_sha256_or_md5": "a" * 64,
        "minimum_sample_gate_id": MINIMUM_SAMPLE_GATE_ID,
        "qualification_summary_sha256": "b" * 64,
        "rights_record_id": "SYNTHETIC_RIGHTS_RECORD_V1",
        "crosswalk_sha256": "c" * 64,
        "prefix_definition": {
            "p50": "cycles_1_through_50",
            "p100": "cycles_1_through_100",
            "p50_generation_mode": "direct_read_cap_50",
            "p100_generation_mode": "direct_read_cap_100",
        },
        "feature_schema_id": "SYNTHETIC_FEATURE_SCHEMA_V1",
        "opaque_id_namespace": "synthetic-confirmation-v1",
        "physical_cell_count": 25,
        "prefix_p50_row_count": 1250,
        "prefix_p100_row_count": 2500,
        "prefix_p50_cell_count": 25,
        "prefix_p100_cell_count": 25,
        "common_opaque_cell_count": 25,
        "created_at_utc": "2026-08-22T12:00:00Z",
        "created_at_asia_shanghai": "2026-08-22T20:00:00+08:00",
        "gate_executor_id": "synthetic_sealed_runner",
        "custody_mode": "process_sealed_same_path",
        "generator_artifact_sha256": "d" * 64,
        "environment_lock_sha256": "e" * 64,
        "opaque_id_map_sha256": "f" * 64,
        "access_log_sha256": "1" * 64,
        "all_file_sha256": {},
        "access_exposure_record_ids": ["ACCESS_LOG_SYNTHETIC_V1"],
        "release_gate_assertions": {
            "campaign_family_crosswalk_frozen": True,
            "rights_record_verified": True,
            "qualification_gate_passed": True,
            "access_exposure_record_frozen": True,
            "source_only_transforms": True,
            "no_individual_outcomes_in_package": True,
            "p50_generated_with_direct_read_cap": True,
            "p100_generated_with_direct_read_cap": True,
        },
    }


def _build_package(
    root: Path,
    *,
    feature_name: str = "capacity_ah",
    future_cycle_attack: bool = False,
    assertion_override: tuple[str, bool] | None = None,
) -> Path:
    package = root / "confirmation_prefix_synthetic_v1"
    package.mkdir()
    _write_json(package / "feature_schema.json", _feature_schema(feature_name))
    _write_prefix(
        package / "prefix_p050.csv",
        prefix=50,
        feature_name=feature_name,
        future_cycle_attack=future_cycle_attack,
    )
    _write_prefix(
        package / "prefix_p100.csv",
        prefix=100,
        feature_name=feature_name,
    )

    manifest = _manifest()
    if assertion_override is not None:
        name, value = assertion_override
        manifest["release_gate_assertions"][name] = value
    manifest["all_file_sha256"] = {
        name: _sha256(package / name) for name in CONTENT_FILES
    }
    _write_json(package / "package_manifest.json", manifest)

    hash_lines = [f"{_sha256(package / name)}  {name}" for name in sorted(HASHED_FILES)]
    (package / "hashes.sha256").write_text(
        "\n".join(hash_lines) + "\n",
        encoding="utf-8",
    )
    return package


def test_valid_synthetic_package_still_requires_release_policy_gate(
    tmp_path: Path,
) -> None:
    package = _build_package(tmp_path)

    report = validate_confirmation_prefix_package(package)

    assert report["status"] == "valid_pending_release_policy_gate"
    assert report["machine_package_valid"] is True
    assert report["issues"] == []
    assert report["training_authorized"] is False
    assert report["confirmation_prefix_release_authorized"] is False
    assert report["confirmation_scoring_authorized"] is False
    assert report["human_governance_gate_required"] is False
    assert report["release_policy_gate_required"] is True


def test_outcome_named_column_fails_closed(tmp_path: Path) -> None:
    package = _build_package(tmp_path, feature_name="observed_l80")

    report = validate_confirmation_prefix_package(package)

    assert report["status"] == "invalid"
    assert any(issue["code"] == "forbidden_column_name" for issue in report["issues"])


def test_post_prefix_cycle_fails_closed(tmp_path: Path) -> None:
    package = _build_package(tmp_path, future_cycle_attack=True)

    report = validate_confirmation_prefix_package(package)

    codes = {issue["code"] for issue in report["issues"]}
    assert report["status"] == "invalid"
    assert "post_prefix_cycle_detected" in codes
    assert "incomplete_prefix_grid" in codes


def test_content_hash_mismatch_fails_closed(tmp_path: Path) -> None:
    package = _build_package(tmp_path)
    with (package / "prefix_p050.csv").open("a", encoding="utf-8") as stream:
        stream.write("\n")

    report = validate_confirmation_prefix_package(package)

    assert report["status"] == "invalid"
    assert any(issue["code"] == "hash_mismatch" for issue in report["issues"])


def test_extra_original_id_mapping_file_is_rejected(tmp_path: Path) -> None:
    package = _build_package(tmp_path)
    (package / "original_id_mapping.csv").write_text(
        "opaque_cell_id,raw_cell_id\nopaque_000,raw_000\n",
        encoding="utf-8",
    )

    report = validate_confirmation_prefix_package(package)

    assert report["status"] == "invalid"
    assert any(issue["code"] == "package_inventory_mismatch" for issue in report["issues"])


def test_false_release_assertion_is_rejected(tmp_path: Path) -> None:
    package = _build_package(
        tmp_path,
        assertion_override=("access_exposure_record_frozen", False),
    )

    report = validate_confirmation_prefix_package(package)

    assert report["status"] == "invalid"
    assert any(
        issue["code"] == "release_gate_assertion_false" for issue in report["issues"]
    )
