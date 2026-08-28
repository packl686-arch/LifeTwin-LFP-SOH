from __future__ import annotations

import json
from pathlib import Path
import shutil

import pytest

from lifetwin.experiments.q1_survival_evaluation_lock import (
    LOCK_MARKDOWN_RELATIVE_PATH,
    LOCK_RELATIVE_PATH,
    SurvivalEvaluationLockError,
    validate_survival_evaluation_lock,
)


ROOT = Path(__file__).resolve().parents[1]


def test_current_survival_evaluation_lock_matches_implementation() -> None:
    receipt = validate_survival_evaluation_lock(ROOT)
    assert receipt["decision"] == "locked_training_and_holdout_still_no_go"
    assert receipt["assertions"]["right_censoring_primary"] is True
    assert receipt["assertions"]["training_authorized"] is False
    assert receipt["assertions"]["holdout_scoring_authorized"] is False


def _copy_lock_workspace(tmp_path: Path) -> Path:
    for relative in (LOCK_RELATIVE_PATH, LOCK_MARKDOWN_RELATIVE_PATH):
        destination = tmp_path / relative
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(ROOT / relative, destination)
    payload = json.loads((tmp_path / LOCK_RELATIVE_PATH).read_text(encoding="utf-8"))
    for relative in payload["implementation_sha256"]:
        destination = tmp_path / relative
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(ROOT / relative, destination)
    return tmp_path


def test_source_change_without_amendment_fails(tmp_path: Path) -> None:
    copied = _copy_lock_workspace(tmp_path)
    source = copied / "src/lifetwin/evaluation/survival.py"
    source.write_text(source.read_text(encoding="utf-8") + "\n# changed\n", encoding="utf-8")
    with pytest.raises(SurvivalEvaluationLockError, match="hash mismatch"):
        validate_survival_evaluation_lock(copied)


def test_lock_cannot_authorize_holdout_scoring(tmp_path: Path) -> None:
    copied = _copy_lock_workspace(tmp_path)
    lock_path = copied / LOCK_RELATIVE_PATH
    payload = json.loads(lock_path.read_text(encoding="utf-8"))
    payload["execution_gate"]["holdout_scoring_authorized_by_this_lock"] = True
    lock_path.write_text(json.dumps(payload), encoding="utf-8")
    with pytest.raises(SurvivalEvaluationLockError, match="holdout scoring"):
        validate_survival_evaluation_lock(copied)
