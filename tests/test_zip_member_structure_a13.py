from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

import pytest

from lifetwin.data.zip_member_structure_a13 import (
    ZipMemberStructureA13Error,
    audit_zip_member_structure_a13,
)


def test_a13_exports_aggregate_structure_without_names(tmp_path: Path) -> None:
    archive = tmp_path / "safe.zip"
    with ZipFile(archive, "w", compression=ZIP_DEFLATED) as target:
        target.writestr("type_A/", b"")
        target.writestr("type_A/private_cell_001.parquet", b"opaque")
        target.writestr("type_B/private_cell_002.xlsx", b"opaque")
    result = audit_zip_member_structure_a13(archive)
    assert result["member_count"] == 3
    assert result["file_count"] == 2
    assert result["directory_count"] == 1
    assert result["extension_counts"] == {
        ".parquet": 1,
        ".xlsx": 1,
        "<directory>": 1,
    }
    assert result["individual_member_names_exported"] is False
    assert result["member_payloads_decompressed_or_read"] is False
    assert "private_cell" not in repr(result)
    assert "type_A" not in repr(result)


def test_a13_rejects_path_traversal(tmp_path: Path) -> None:
    archive = tmp_path / "unsafe.zip"
    with ZipFile(archive, "w") as target:
        target.writestr("../escape.parquet", b"opaque")
    with pytest.raises(ZipMemberStructureA13Error, match="unsafe member path"):
        audit_zip_member_structure_a13(archive)


def test_a13_rejects_casefold_duplicates(tmp_path: Path) -> None:
    archive = tmp_path / "duplicate.zip"
    with ZipFile(archive, "w") as target:
        target.writestr("A/cell.parquet", b"one")
        target.writestr("a/CELL.PARQUET", b"two")
    with pytest.raises(ZipMemberStructureA13Error, match="duplicate"):
        audit_zip_member_structure_a13(archive)
