from __future__ import annotations

import hashlib
from pathlib import Path
import stat
from typing import Any
import zipfile

import pytest

from lifetwin.data.integrity import canonical_json_sha256
from lifetwin.data.isu_ilcc_archive_inventory import (
    ISUILLCArchiveInventoryError,
    build_archive_snapshot,
    inventory_isu_ilcc_archives,
)


def _write_zip(path: Path, names: list[str]) -> None:
    with zipfile.ZipFile(path, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        for name in names:
            archive.writestr(name, "{}")


def _hashes(path: Path) -> tuple[str, str]:
    content = path.read_bytes()
    return (
        hashlib.md5(content, usedforsecurity=False).hexdigest(),
        hashlib.sha256(content).hexdigest(),
    )


def _manifest(root: Path) -> dict[str, Any]:
    archives = []
    for name in ("RPT_json.zip", "Cycling_json.zip"):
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
        "campaign_id": "ISU_ILCC_2024",
        "source_family_id": "UCONN_ISU_ILCC_AGING",
        "snapshot_id": "test-snapshot",
        "upstream_document_snapshot_id": "test-docs",
        "archives": archives,
    }


def _docs_probe(count: int) -> dict[str, Any]:
    return {"valid_cells": {"identity_count": count}}


def _identity_commitment(names: list[str]) -> dict[str, Any]:
    return {
        "campaign_id": "ISU_ILCC_2024",
        "upstream_document_snapshot_id": "test-docs",
        "identity_count": len(names),
        "normalized_identity_set_sha256": canonical_json_sha256(
            sorted(name.casefold() for name in names)
        ),
        "commitment_content_sha256": "a" * 64,
    }


def _inventory_rule(count: int) -> dict[str, Any]:
    return {
        "campaign_id": "ISU_ILCC_2024",
        "source_snapshot_id": "test-snapshot",
        "rule_id": "test-rule",
        "identity_rules": {
            "identity_member_extension": ".json",
            "expected_identity_count_per_archive": count,
        },
        "supplemental_member_rules": {
            "allowed_extensions": [".m"],
            "maximum_total_count_across_archives": 1,
            "maximum_uncompressed_bytes_per_supplemental_member": 1024,
            "maximum_total_uncompressed_supplemental_bytes": 1024,
        },
    }


def test_inventory_uses_central_directory_and_pairs_identities(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    names = ["raw/G1C1.json", "raw/G1C2.json"]
    _write_zip(tmp_path / "RPT_json.zip", names)
    _write_zip(tmp_path / "Cycling_json.zip", names)

    def forbidden_member_open(*args: object, **kwargs: object) -> None:
        raise AssertionError("member payload must not be opened")

    monkeypatch.setattr(zipfile.ZipFile, "open", forbidden_member_open)
    report = inventory_isu_ilcc_archives(
        tmp_path,
        _manifest(tmp_path),
        _docs_probe(2),
        _identity_commitment(["G1C1", "G1C2"]),
        _inventory_rule(2),
        inventory_rule_file_sha256="b" * 64,
    )

    assert report["pair_conservation"]["identity_gate_passed"] is True
    assert report["pair_conservation"]["exact_normalized_basename_set_match"] is True
    assert (
        report["pair_conservation"][
            "exact_official_valid_cells_identity_set_match"
        ]
        is True
    )
    assert report["assertions"]["member_payload_opened"] is False
    assert all(item["file_count"] == 2 for item in report["archives"])


def test_inventory_reports_pair_mismatch_without_exporting_names(tmp_path: Path) -> None:
    _write_zip(tmp_path / "RPT_json.zip", ["G1C1.json", "G1C2.json"])
    _write_zip(tmp_path / "Cycling_json.zip", ["G1C1.json", "G1C3.json"])

    report = inventory_isu_ilcc_archives(
        tmp_path,
        _manifest(tmp_path),
        _docs_probe(2),
        _identity_commitment(["G1C1", "G1C2"]),
        _inventory_rule(2),
        inventory_rule_file_sha256="b" * 64,
    )

    assert report["pair_conservation"]["identity_gate_passed"] is False
    assert report["pair_conservation"]["rpt_only_identity_count"] == 1
    assert report["pair_conservation"]["cycling_only_identity_count"] == 1
    assert "G1C2" not in str(report)
    assert "G1C3" not in str(report)


def test_inventory_rejects_unsafe_member_path(tmp_path: Path) -> None:
    _write_zip(tmp_path / "RPT_json.zip", ["../G1C1.json"])
    _write_zip(tmp_path / "Cycling_json.zip", ["../G1C1.json"])

    with pytest.raises(ISUILLCArchiveInventoryError, match="unsafe"):
        inventory_isu_ilcc_archives(
            tmp_path,
            _manifest(tmp_path),
            _docs_probe(1),
            _identity_commitment(["G1C1"]),
            _inventory_rule(1),
            inventory_rule_file_sha256="b" * 64,
        )


def test_inventory_blocks_symbolic_link_member(tmp_path: Path) -> None:
    for archive_name in ("RPT_json.zip", "Cycling_json.zip"):
        with zipfile.ZipFile(tmp_path / archive_name, "w") as archive:
            info = zipfile.ZipInfo("G1C1.json")
            info.create_system = 3
            info.external_attr = (stat.S_IFLNK | 0o777) << 16
            archive.writestr(info, "target.json")

    report = inventory_isu_ilcc_archives(
        tmp_path,
        _manifest(tmp_path),
        _docs_probe(1),
        _identity_commitment(["G1C1"]),
        _inventory_rule(1),
        inventory_rule_file_sha256="b" * 64,
    )

    assert report["pair_conservation"]["identity_gate_passed"] is False
    assert report["pair_conservation"]["no_symbolic_link_members"] is False
    assert all(item["symbolic_link_count"] == 1 for item in report["archives"])


def test_inventory_blocks_same_count_wrong_official_identity_set(tmp_path: Path) -> None:
    names = ["G1C1.json", "G1C2.json"]
    _write_zip(tmp_path / "RPT_json.zip", names)
    _write_zip(tmp_path / "Cycling_json.zip", names)

    report = inventory_isu_ilcc_archives(
        tmp_path,
        _manifest(tmp_path),
        _docs_probe(2),
        _identity_commitment(["G1C1", "G1C9"]),
        _inventory_rule(2),
        inventory_rule_file_sha256="b" * 64,
    )

    assert report["pair_conservation"]["identity_gate_passed"] is False
    assert (
        report["pair_conservation"][
            "exact_official_valid_cells_identity_set_match"
        ]
        is False
    )


def test_inventory_allows_one_bounded_unopened_matlab_supplement(
    tmp_path: Path,
) -> None:
    with zipfile.ZipFile(
        tmp_path / "RPT_json.zip", "w", compression=zipfile.ZIP_DEFLATED
    ) as archive:
        archive.writestr("G1C1.json", "{}")
        archive.writestr("supplement.m", "function x = closed(); x = 1; end")
    _write_zip(tmp_path / "Cycling_json.zip", ["G1C1.json"])

    report = inventory_isu_ilcc_archives(
        tmp_path,
        _manifest(tmp_path),
        _docs_probe(1),
        _identity_commitment(["G1C1"]),
        _inventory_rule(1),
        inventory_rule_file_sha256="b" * 64,
    )

    assert report["pair_conservation"]["identity_gate_passed"] is True
    policy = report["pair_conservation"]["supplemental_non_data_policy"]
    assert policy["passed"] is True
    assert policy["observed_total_count"] == 1
    assert policy["payload_opened"] is False


def test_archive_snapshot_digest_shape_is_canonical() -> None:
    payload = {"schema_version": "test", "archives": []}
    assert canonical_json_sha256(payload) == canonical_json_sha256(
        {"archives": [], "schema_version": "test"}
    )


def test_build_archive_snapshot_hashes_bytes_without_zip_inventory(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _write_zip(tmp_path / "RPT_json.zip", ["G1C1.json"])
    _write_zip(tmp_path / "Cycling_json.zip", ["G1C1.json"])
    required_files = []
    for index, name in enumerate(("RPT_json.zip", "Cycling_json.zip"), start=1):
        path = tmp_path / name
        md5, _ = _hashes(path)
        required_files.append(
            {
                "figshare_file_id": index,
                "name": name,
                "download_uri": f"https://example.invalid/{index}",
                "expected_size_bytes": path.stat().st_size,
                "expected_md5": md5,
                "semantic_role": "raw_candidate",
            }
        )
    plan = {
        "schema_version": "lifetwin.raw_transport_plan.v0.1",
        "campaign_id": "ISU_ILCC_2024",
        "source_family_id": "UCONN_ISU_ILCC_AGING",
        "upstream_metadata_snapshot_id": "metadata-test",
        "required_files": required_files,
    }

    def forbidden_zip_open(*args: object, **kwargs: object) -> None:
        raise AssertionError("ZIP semantics must not be opened while freezing bytes")

    monkeypatch.setattr(zipfile.ZipFile, "__init__", forbidden_zip_open)
    report = build_archive_snapshot(
        tmp_path,
        plan,
        generated_at_utc="2026-08-22T00:00:00.000Z",
        transport_plan_file_sha256="a" * 64,
        upstream_document_snapshot_id="docs-test",
    )

    assert report["transport_status"] == "complete_verified"
    assert report["assertions"]["zip_central_directory_opened"] is False
    assert len(report["archives"]) == 2
