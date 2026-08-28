from __future__ import annotations

import json
from pathlib import Path
import shutil

import pytest

from scripts.run_a54_synthetic_inspection_schedule_sensitivity import DEFAULT_OUTPUT
from scripts.validate_a54_synthetic_schedule_result import (
    A54ResultValidationError,
    validate,
)


def _copy_payload(tmp_path: Path) -> Path:
    target = tmp_path / "a54"
    shutil.copytree(DEFAULT_OUTPUT, target)
    return target


def test_current_a54_payload_passes_read_only_semantic_validation() -> None:
    result = validate(DEFAULT_OUTPUT)
    assert result["validation_status"] == "passed"
    assert result["coarsening_identity"] == "passed"
    assert result["project_data_read"] is False
    assert result["scientific_evidence_increment"] == 0


@pytest.mark.parametrize("mutation", ["aggregate", "manifest", "complete"])
def test_tampered_a54_payload_fails_closed(
    tmp_path: Path, mutation: str
) -> None:
    target = _copy_payload(tmp_path)
    if mutation == "aggregate":
        path = target / "aggregate_schedule_sensitivity.json"
        payload = json.loads(path.read_text(encoding="utf-8"))
        payload["raw_common_minus_dense_nll"] = 0.0
        path.write_text(json.dumps(payload), encoding="utf-8")
    elif mutation == "manifest":
        path = target / "PAYLOAD_MANIFEST.json"
        payload = json.loads(path.read_text(encoding="utf-8"))
        payload["payloads"]["schedule_sensitivity_report.md"]["sha256"] = "0" * 64
        path.write_text(json.dumps(payload), encoding="utf-8")
        complete_path = target / "COMPLETE.json"
        complete = json.loads(complete_path.read_text(encoding="utf-8"))
        import hashlib

        complete["payload_manifest_sha256"] = hashlib.sha256(path.read_bytes()).hexdigest()
        complete_path.write_text(json.dumps(complete), encoding="utf-8")
    else:
        path = target / "COMPLETE.json"
        payload = json.loads(path.read_text(encoding="utf-8"))
        payload["scientific_evidence_increment"] = 1
        path.write_text(json.dumps(payload), encoding="utf-8")
    with pytest.raises(A54ResultValidationError):
        validate(target)
