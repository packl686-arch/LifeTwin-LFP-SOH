from __future__ import annotations

import hashlib
from pathlib import Path
from typing import Any
import zipfile

from lifetwin.data.tongji_header_probe import probe_tongji_headers


ARCHIVES = (
    "Dataset_1_NCA_battery.zip",
    "Dataset_2_NCM_battery.zip",
    "Dataset_3_NCM_NCA_battery.zip",
)
HEADER = (
    "cycle number,Q charge/mA.h,Q discharge/mA.h,E charge/W.h,"
    "E discharge/W.h,time/s,voltage/V,current/mA,temperature/degC\r\n"
)


def _write_zip(path: Path, header: str = HEADER) -> None:
    with zipfile.ZipFile(path, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        archive.writestr("larger.csv", header + "1,1,1,1,1,1,1,1,1\n" * 20)
        archive.writestr(
            "smallest.csv",
            header.encode("utf-8") + b"\xff\xfeunread-invalid-data-row",
        )


def _snapshot(root: Path) -> dict[str, Any]:
    archives = []
    for name in ARCHIVES:
        path = root / name
        content = path.read_bytes()
        archives.append(
            {
                "name": name,
                "size_bytes": len(content),
                "md5": hashlib.md5(content, usedforsecurity=False).hexdigest(),
                "sha256": hashlib.sha256(content).hexdigest(),
            }
        )
    return {
        "campaign_id": "TONGJI_MULTI_CHEM_2022",
        "source_family_id": "TONGJI_COMMERCIAL_18650",
        "snapshot_id": "tongji-test-snapshot",
        "archives": archives,
    }


def _inventory() -> dict[str, Any]:
    return {
        "snapshot_id": "tongji-test-snapshot",
        "identity_conservation": {"identity_gate_passed": True},
        "inventory_content_sha256": "c" * 64,
    }


def _rule(maximum_header_bytes: int = 16_384) -> dict[str, Any]:
    return {
        "campaign_id": "TONGJI_MULTI_CHEM_2022",
        "snapshot_id": "tongji-test-snapshot",
        "archive_inventory_file_sha256": "a" * 64,
        "archive_inventory_content_sha256": "c" * 64,
        "rule_frozen_before_first_csv_member_open": True,
        "rule_id": "tongji-header-test-rule",
        "selection": {"selection_rule": "smallest"},
        "access": {"maximum_header_bytes_per_member": maximum_header_bytes},
        "schema_gate": {
            "expected_header_column_count": 9,
            "required_normalized_header_names": [
                "cycle number",
                "q discharge/ma.h",
            ],
        },
    }


def test_probe_reads_only_header_and_ignores_invalid_second_line(tmp_path: Path) -> None:
    for name in ARCHIVES:
        _write_zip(tmp_path / name)

    report = probe_tongji_headers(
        tmp_path,
        _snapshot(tmp_path),
        _inventory(),
        _rule(),
        inventory_file_sha256="a" * 64,
        probe_rule_file_sha256="b" * 64,
    )

    assert report["schema_gate_passed"] is True
    assert report["shared_header"] is not None
    assert len(report["shared_header"]) == 9
    assert report["issues"] == []
    assert report["assertions"]["data_row_read"] is False
    assert report["assertions"]["csv_numeric_value_parsed"] is False


def test_probe_fails_closed_when_headers_differ(tmp_path: Path) -> None:
    _write_zip(tmp_path / ARCHIVES[0])
    _write_zip(tmp_path / ARCHIVES[1])
    _write_zip(tmp_path / ARCHIVES[2], HEADER.replace("temperature/degC", "temp/C"))

    report = probe_tongji_headers(
        tmp_path,
        _snapshot(tmp_path),
        _inventory(),
        _rule(),
        inventory_file_sha256="a" * 64,
        probe_rule_file_sha256="b" * 64,
    )

    assert report["schema_gate_passed"] is False
    assert "selected_headers_do_not_match_exactly" in report["issues"]
    assert report["shared_header"] is None


def test_probe_fails_closed_when_header_exceeds_bound(tmp_path: Path) -> None:
    for name in ARCHIVES:
        _write_zip(tmp_path / name)

    report = probe_tongji_headers(
        tmp_path,
        _snapshot(tmp_path),
        _inventory(),
        _rule(maximum_header_bytes=8),
        inventory_file_sha256="a" * 64,
        probe_rule_file_sha256="b" * 64,
    )

    assert report["schema_gate_passed"] is False
    assert sum(
        "header_exceeds_byte_limit" in issue for issue in report["issues"]
    ) == 3
    assert "selected_headers_do_not_match_exactly" in report["issues"]
    assert report["assertions"]["data_row_read"] is False
