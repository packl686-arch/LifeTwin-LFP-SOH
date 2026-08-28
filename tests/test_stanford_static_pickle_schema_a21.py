import pickle
from pathlib import Path
from zipfile import ZipFile

from lifetwin.data.stanford_static_pickle_schema_a21 import (
    audit_stanford_static_pickle_schema_a21,
)


def _archive(path: Path, payloads: list[bytes]) -> None:
    with ZipFile(path, "w") as archive:
        for index, payload in enumerate(payloads):
            archive.writestr(f"opaque/cell_{index}.pkl", payload)


def test_a21_audits_builtin_pickles_without_deserialization(tmp_path: Path) -> None:
    archive = tmp_path / "cells.zip"
    payload = pickle.dumps({"cell_id": "opaque", "cycle_data": []}, protocol=4)
    _archive(archive, [payload, payload])
    result = audit_stanford_static_pickle_schema_a21(archive, expected_member_count=2)
    assert result["completed_member_count"] == 2
    assert result["pickle_deserialization_or_reconstruction_executed"] is False
    assert result["numeric_opcode_arguments_interpreted_or_exported"] is False
    assert result["all_streams_static_safety_and_schema_gate_status"] == "failed"


def test_a21_detects_reconstruction_opcodes_aggregately(tmp_path: Path) -> None:
    archive = tmp_path / "cells.zip"
    _archive(archive, [pickle.dumps(complex(1, 2), protocol=4)])
    result = audit_stanford_static_pickle_schema_a21(archive, expected_member_count=1)
    assert result["member_count_with_any_dangerous_opcode"] == 1
    assert result["member_count_with_reconstruction_global"] == 1
    assert "cell_0" not in repr(result)


def test_a21_malformed_member_is_counted_without_identity_export(tmp_path: Path) -> None:
    archive = tmp_path / "cells.zip"
    _archive(archive, [b"not a pickle"])
    result = audit_stanford_static_pickle_schema_a21(archive, expected_member_count=1)
    assert result["completed_member_count"] == 0
    assert sum(result["failure_counts"].values()) == 1
    assert "cell_0" not in repr(result)
