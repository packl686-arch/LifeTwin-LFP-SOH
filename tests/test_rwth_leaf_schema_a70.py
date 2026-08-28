from __future__ import annotations

import io
from pathlib import Path
import zipfile

import pytest

from lifetwin.data.rwth_leaf_schema_a70 import (
    A70ContractError,
    inventory_rwth_session_archives,
)


def _zip_bytes(members: dict[str, bytes]) -> bytes:
    target = io.BytesIO()
    with zipfile.ZipFile(target, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        for name, payload in members.items():
            archive.writestr(name, payload)
    return target.getvalue()


def _fixture(path: Path, *, unsafe_leaf: bool = False) -> None:
    leaf_name = "../escape.csv" if unsafe_leaf else "measurement.csv"
    stored_session = _zip_bytes({leaf_name: b"time,current,capacity\n1,2,3\n"})
    deflated_session = _zip_bytes({"meta.bin": b"binary-format" + b"x" * 50})
    middle_bytes = io.BytesIO()
    with zipfile.ZipFile(middle_bytes, "w") as middle:
        middle.writestr("cell01/session01.zip", stored_session, compress_type=zipfile.ZIP_STORED)
        middle.writestr(
            "cell01/session02.zip",
            deflated_session,
            compress_type=zipfile.ZIP_DEFLATED,
        )
        middle.writestr("cell02/empty.zip", b"", compress_type=zipfile.ZIP_STORED)
    with zipfile.ZipFile(path, "w", allowZip64=True) as outer:
        outer.writestr("container/Rawdata.zip", middle_bytes.getvalue())


def test_session_inventory_handles_stored_deflated_and_empty(tmp_path: Path) -> None:
    outer = tmp_path / "outer.zip"
    _fixture(outer)
    result = inventory_rwth_session_archives(
        outer,
        nested_member_name="container/Rawdata.zip",
    )
    assert result["session_archive_count"] == 3
    assert result["completed_session_archive_count"] == 2
    assert result["empty_session_archive_count"] == 1
    assert result["leaf_member_count"] == 2
    csv = next(row for row in result["leaf_records"] if row["leaf_suffix"] == ".csv")
    assert csv["text_header"] == "time,current,capacity"
    assert "1,2,3" not in csv["text_header"]
    binary = next(row for row in result["leaf_records"] if row["leaf_suffix"] == ".bin")
    assert binary["payload_bytes_exposed_to_inventory"] == 16
    modes = {row["access_mode"] for row in result["session_records"] if row["access_mode"]}
    assert modes == {"direct_stored_window", "bounded_deflated_materialization"}
    assert result["numeric_rows_read"] is False


def test_session_inventory_rejects_unsafe_leaf(tmp_path: Path) -> None:
    outer = tmp_path / "unsafe.zip"
    _fixture(outer, unsafe_leaf=True)
    with pytest.raises(A70ContractError, match="unsafe"):
        inventory_rwth_session_archives(
            outer,
            nested_member_name="container/Rawdata.zip",
        )


def test_session_inventory_rejects_non_zip_middle_file(tmp_path: Path) -> None:
    middle = io.BytesIO()
    with zipfile.ZipFile(middle, "w") as archive:
        archive.writestr("not-a-session.csv", b"a,b\n1,2\n")
    outer = tmp_path / "outer.zip"
    with zipfile.ZipFile(outer, "w") as archive:
        archive.writestr("container/Rawdata.zip", middle.getvalue())
    with pytest.raises(A70ContractError, match="non-ZIP"):
        inventory_rwth_session_archives(
            outer,
            nested_member_name="container/Rawdata.zip",
        )
