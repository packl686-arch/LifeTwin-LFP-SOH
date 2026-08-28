from __future__ import annotations

import hashlib
from pathlib import Path
from typing import Any
import zipfile

import pytest

from lifetwin.data.tongji_archive_inventory import (
    TongjiArchiveInventoryError,
    inventory_tongji_archives,
    verify_tongji_raw_snapshot,
)


ARCHIVES = (
    "Dataset_1_NCA_battery.zip",
    "Dataset_2_NCM_battery.zip",
    "Dataset_3_NCM_NCA_battery.zip",
)


def _write_zip(path: Path, names: list[str]) -> None:
    with zipfile.ZipFile(path, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        for name in names:
            archive.writestr(name, "cycle number,Q discharge/mA.h\n1,3500\n")


def _hashes(path: Path) -> tuple[str, str]:
    content = path.read_bytes()
    return (
        hashlib.md5(content, usedforsecurity=False).hexdigest(),
        hashlib.sha256(content).hexdigest(),
    )


def _snapshot(root: Path) -> dict[str, Any]:
    archives = []
    for name in ARCHIVES:
        path = root / name
        md5, sha256 = _hashes(path)
        archives.append(
            {
                "name": name,
                "size_bytes": path.stat().st_size,
                "md5": md5,
                "sha256": sha256,
            }
        )
    return {
        "campaign_id": "TONGJI_MULTI_CHEM_2022",
        "source_family_id": "TONGJI_COMMERCIAL_18650",
        "snapshot_id": "tongji-test-snapshot",
        "archives": archives,
    }


def _rule(expected_total: int) -> dict[str, Any]:
    return {
        "campaign_id": "TONGJI_MULTI_CHEM_2022",
        "source_family_id": "TONGJI_COMMERCIAL_18650",
        "source_snapshot_id": "tongji-test-snapshot",
        "source_snapshot_file_sha256": "a" * 64,
        "rule_frozen_before_zip_central_directory_access": True,
        "rule_id": "tongji-test-rule",
        "archive_strata": {
            ARCHIVES[0]: "nca",
            ARCHIVES[1]: "ncm",
            ARCHIVES[2]: "blend",
        },
        "identity_rules": {
            "identity_member_extension": ".csv",
            "expected_total_identity_count_across_archives": expected_total,
            "all_non_directory_members_must_define_one_identity": True,
        },
    }


def test_inventory_uses_only_central_directories_and_counts_composite_ids(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _write_zip(tmp_path / ARCHIVES[0], ["root/cell_1.csv", "root/cell_2.csv"])
    _write_zip(tmp_path / ARCHIVES[1], ["cell_1.csv"])
    _write_zip(tmp_path / ARCHIVES[2], ["cell_3.csv"])

    def forbidden_member_open(*args: object, **kwargs: object) -> None:
        raise AssertionError("member payload must remain closed")

    monkeypatch.setattr(zipfile.ZipFile, "open", forbidden_member_open)
    report = inventory_tongji_archives(
        tmp_path,
        _snapshot(tmp_path),
        _rule(4),
        snapshot_file_sha256="a" * 64,
        inventory_rule_file_sha256="b" * 64,
    )

    identity = report["identity_conservation"]
    assert identity["identity_gate_passed"] is True
    assert identity["total_composite_identity_count"] == 4
    assert identity["reused_normalized_basename_across_strata_count"] == 1
    assert report["assertions"]["member_payload_opened"] is False
    assert report["assertions"]["individual_member_names_exported"] is False


def test_inventory_fails_gate_for_non_csv_member(tmp_path: Path) -> None:
    _write_zip(tmp_path / ARCHIVES[0], ["cell_1.csv", "README.txt"])
    _write_zip(tmp_path / ARCHIVES[1], ["cell_2.csv"])
    _write_zip(tmp_path / ARCHIVES[2], ["cell_3.csv"])

    report = inventory_tongji_archives(
        tmp_path,
        _snapshot(tmp_path),
        _rule(3),
        snapshot_file_sha256="a" * 64,
        inventory_rule_file_sha256="b" * 64,
    )

    assert report["identity_conservation"]["identity_gate_passed"] is False
    assert report["identity_conservation"][
        "all_non_directory_members_are_csv_identities"
    ] is False


def test_inventory_fails_gate_for_duplicate_basename_within_archive(
    tmp_path: Path,
) -> None:
    _write_zip(tmp_path / ARCHIVES[0], ["a/cell_1.csv", "b/cell_1.csv"])
    _write_zip(tmp_path / ARCHIVES[1], ["cell_2.csv"])
    _write_zip(tmp_path / ARCHIVES[2], ["cell_3.csv"])

    report = inventory_tongji_archives(
        tmp_path,
        _snapshot(tmp_path),
        _rule(4),
        snapshot_file_sha256="a" * 64,
        inventory_rule_file_sha256="b" * 64,
    )

    assert report["identity_conservation"]["identity_gate_passed"] is False
    assert report["identity_conservation"][
        "unique_normalized_basenames_within_archive"
    ] is False


def test_inventory_rejects_unsafe_member_path(tmp_path: Path) -> None:
    _write_zip(tmp_path / ARCHIVES[0], ["../cell_1.csv"])
    _write_zip(tmp_path / ARCHIVES[1], ["cell_2.csv"])
    _write_zip(tmp_path / ARCHIVES[2], ["cell_3.csv"])

    with pytest.raises(TongjiArchiveInventoryError, match="unsafe"):
        inventory_tongji_archives(
            tmp_path,
            _snapshot(tmp_path),
            _rule(3),
            snapshot_file_sha256="a" * 64,
            inventory_rule_file_sha256="b" * 64,
        )


def test_snapshot_verification_detects_archive_change(tmp_path: Path) -> None:
    for index, name in enumerate(ARCHIVES, start=1):
        _write_zip(tmp_path / name, [f"cell_{index}.csv"])
    snapshot = _snapshot(tmp_path)
    with (tmp_path / ARCHIVES[0]).open("ab") as stream:
        stream.write(b"changed")

    with pytest.raises(TongjiArchiveInventoryError, match="size changed"):
        verify_tongji_raw_snapshot(tmp_path, snapshot)

