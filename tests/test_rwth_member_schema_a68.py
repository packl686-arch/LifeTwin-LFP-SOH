from __future__ import annotations

from pathlib import Path
import zipfile

import pytest

from lifetwin.data.rwth_member_schema_a68 import (
    A68ContractError,
    inventory_rwth_archive,
)


def test_inventory_reads_header_not_numeric_rows(tmp_path: Path) -> None:
    archive_path = tmp_path / "rwth.zip"
    with zipfile.ZipFile(archive_path, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        archive.writestr("cells/cell_01.csv", "time,current,capacity\n1,2,3\n4,5,6\n")
        archive.writestr("container.bin", b"PK\x03\x04" + b"x" * 100)
    result = inventory_rwth_archive(archive_path)
    assert result["member_count"] == 2
    text = next(row for row in result["members"] if row["suffix"] == ".csv")
    assert text["text_header"] == "time,current,capacity"
    assert "1,2,3" not in text["text_header"]
    binary = next(row for row in result["members"] if row["suffix"] == ".bin")
    assert binary["magic_hex"].startswith("504b0304")
    assert binary["payload_bytes_exposed_to_inventory"] == 16
    assert result["numeric_rows_read"] is False
    assert result["qualification_counts_computed"] is False


def test_inventory_rejects_path_traversal_and_empty_header(tmp_path: Path) -> None:
    traversal = tmp_path / "traversal.zip"
    with zipfile.ZipFile(traversal, "w") as archive:
        archive.writestr("../cell.csv", "a,b\n1,2\n")
    with pytest.raises(A68ContractError, match="unsafe"):
        inventory_rwth_archive(traversal)

    empty = tmp_path / "empty.zip"
    with zipfile.ZipFile(empty, "w") as archive:
        archive.writestr("cell.csv", "\n1,2\n")
    with pytest.raises(A68ContractError, match="header is empty"):
        inventory_rwth_archive(empty)


def test_inventory_rejects_unbounded_header(tmp_path: Path) -> None:
    archive_path = tmp_path / "long.zip"
    with zipfile.ZipFile(archive_path, "w") as archive:
        archive.writestr("cell.csv", "x" * 70000)
    with pytest.raises(A68ContractError, match="bounded"):
        inventory_rwth_archive(archive_path)

