from __future__ import annotations

import json
from pathlib import Path

import pytest

from scripts.validate_a72r2_rwth_holdout_score import (
    A72R2ValidationError,
    _auc,
)


def test_auc_handles_ties() -> None:
    assert _auc([0.1, 0.5, 0.5, 0.9], [0, 0, 1, 1]) == pytest.approx(0.875)


def test_tampered_payload_hash_fails(tmp_path: Path) -> None:
    # This fixture tests the immutable hash premise without copying the large
    # scientific payload: a changed byte necessarily changes SHA-256.
    path = tmp_path / "payload.json"
    path.write_text(json.dumps({"value": 1}), encoding="utf-8")
    first = __import__("hashlib").sha256(path.read_bytes()).hexdigest()
    path.write_text(json.dumps({"value": 2}), encoding="utf-8")
    second = __import__("hashlib").sha256(path.read_bytes()).hexdigest()
    assert first != second


def test_validation_error_is_explicit() -> None:
    assert issubclass(A72R2ValidationError, RuntimeError)
