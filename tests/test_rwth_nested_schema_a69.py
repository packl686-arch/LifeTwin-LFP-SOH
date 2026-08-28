from __future__ import annotations

from pathlib import Path
import zipfile

import pytest

from lifetwin.data.rwth_nested_schema_a69 import (
    A69ContractError,
    inventory_nested_rwth_archive,
)


def _outer_with_inner(
    path: Path,
    *,
    inner_members: dict[str, bytes],
    outer_compression: int = zipfile.ZIP_STORED,
) -> None:
    inner_path = path.parent / "inner.zip"
    with zipfile.ZipFile(inner_path, "w", compression=zipfile.ZIP_DEFLATED) as inner:
        for name, payload in inner_members.items():
            inner.writestr(name, payload)
    with zipfile.ZipFile(path, "w", compression=outer_compression, allowZip64=True) as outer:
        outer.write(inner_path, "container/Rawdata.zip")


def test_nested_inventory_reads_only_header_and_magic(tmp_path: Path) -> None:
    outer = tmp_path / "outer.zip"
    _outer_with_inner(
        outer,
        inner_members={
            "cell_01.csv": b"time,current,capacity\n1,2,3\n4,5,6\n",
            "metadata.bin": b"MATLAB 5.0 MAT-file" + b"x" * 100,
        },
    )
    result = inventory_nested_rwth_archive(
        outer,
        nested_member_name="container/Rawdata.zip",
    )
    assert result["nested_member_count"] == 2
    text = next(row for row in result["nested_members"] if row["suffix"] == ".csv")
    assert text["text_header"] == "time,current,capacity"
    assert "1,2,3" not in text["text_header"]
    binary = next(row for row in result["nested_members"] if row["suffix"] == ".bin")
    assert binary["magic_hex"] == (b"MATLAB 5.0 MAT-file"[:16]).hex()
    assert result["numeric_rows_read"] is False


def test_nested_inventory_rejects_compressed_outer_member(tmp_path: Path) -> None:
    outer = tmp_path / "compressed_outer.zip"
    _outer_with_inner(
        outer,
        inner_members={"cell.csv": b"a,b\n1,2\n"},
        outer_compression=zipfile.ZIP_DEFLATED,
    )
    with pytest.raises(A69ContractError, match="ZIP_STORED"):
        inventory_nested_rwth_archive(
            outer,
            nested_member_name="container/Rawdata.zip",
        )


def test_nested_inventory_rejects_unsafe_member_and_empty_header(tmp_path: Path) -> None:
    unsafe = tmp_path / "unsafe.zip"
    _outer_with_inner(unsafe, inner_members={"../cell.csv": b"a,b\n1,2\n"})
    with pytest.raises(A69ContractError, match="unsafe"):
        inventory_nested_rwth_archive(
            unsafe,
            nested_member_name="container/Rawdata.zip",
        )

    empty = tmp_path / "empty.zip"
    _outer_with_inner(empty, inner_members={"cell.csv": b"\n1,2\n"})
    with pytest.raises(A69ContractError, match="header is empty"):
        inventory_nested_rwth_archive(
            empty,
            nested_member_name="container/Rawdata.zip",
        )
