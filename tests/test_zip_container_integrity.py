from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

import pytest

from lifetwin.data.zip_container_integrity import (
    ZipContainerIntegrityError,
    validate_zip_container_without_member_names,
)


def test_zip_container_validation_counts_entries_without_names(tmp_path: Path) -> None:
    archive = tmp_path / "example.zip"
    with ZipFile(archive, "w", compression=ZIP_DEFLATED) as target:
        target.writestr("private_cell_A.csv", "x,y\n1,2\n")
        target.writestr("private_cell_B.csv", "x,y\n3,4\n")
    result = validate_zip_container_without_member_names(archive)
    assert result["central_directory_entry_count"] == 2
    assert result["member_names_read_or_returned"] is False
    assert result["member_payloads_read"] is False
    assert result["zip_structure_integrity_verified"] is True
    assert "private_cell" not in repr(result)


def test_truncated_zip_fails_container_validation(tmp_path: Path) -> None:
    archive = tmp_path / "truncated.zip"
    with ZipFile(archive, "w") as target:
        target.writestr("cell.csv", "value\n1\n")
    archive.write_bytes(archive.read_bytes()[:-8])
    with pytest.raises(ZipContainerIntegrityError):
        validate_zip_container_without_member_names(archive)
