from __future__ import annotations

import hashlib
import json
from pathlib import Path

import pytest
from scipy.io import savemat

from lifetwin.experiments.mat_structure_inventory_a52 import (
    A52ContractError,
    run_a52,
)


def test_header_inventory_does_not_export_values(tmp_path: Path) -> None:
    mat_path = tmp_path / "candidate.mat"
    savemat(mat_path, {"cell_data": [[1.0, 2.0]], "metadata": {"x": 7}})
    digest = hashlib.sha256(mat_path.read_bytes()).hexdigest()
    protocol = {
        "protocol_id": "TEST_A52",
        "run_id": "TEST_A52_A1",
        "status": "preexecution_metadata_only",
        "candidates": [{"path": str(mat_path), "sha256": digest}],
    }
    protocol_path = tmp_path / "protocol.json"
    protocol_path.write_text(json.dumps(protocol), encoding="utf-8")
    output = run_a52(protocol_path, tmp_path / "out.json")
    assert output["payload_values_read"] is False
    assert output["individual_rows_exported"] is False
    assert output["files"][0]["metadata_read_status"] == "completed_header_only"
    assert output["files"][0]["variables"][0]["name"] == "cell_data"
    assert output["candidate_assessment"]["source_family_increment"] == 0


def test_candidate_hash_drift_fails_closed(tmp_path: Path) -> None:
    mat_path = tmp_path / "candidate.mat"
    savemat(mat_path, {"x": [[1.0]]})
    protocol = {
        "protocol_id": "TEST_A52",
        "run_id": "TEST_A52_A1",
        "status": "preexecution_metadata_only",
        "candidates": [{"path": str(mat_path), "sha256": "0" * 64}],
    }
    protocol_path = tmp_path / "protocol.json"
    protocol_path.write_text(json.dumps(protocol), encoding="utf-8")
    with pytest.raises(A52ContractError, match="hash mismatch"):
        run_a52(protocol_path, tmp_path / "out.json")
