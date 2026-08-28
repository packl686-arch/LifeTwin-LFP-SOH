from __future__ import annotations

from pathlib import Path

import pytest

from scripts.validate_lifetwin_correction4_skeleton import (
    Correction4SkeletonError,
    validate,
)


def _paths() -> tuple[Path, Path, Path]:
    root = Path(__file__).resolve().parents[1]
    lock = root / (
        "research/early_cycle_shift/q1_protocol_v2/"
        "LIFETWIN_CORRECTION4_MANUSCRIPT_CLAIM_LOCK_A74R1_20260828.json"
    )
    skeleton = root / (
        "research/early_cycle_shift/manuscript/"
        "LIFETWIN_JES_SUBMISSION_SKELETON_A74R1_20260828.md"
    )
    return root, lock, skeleton


def test_current_correction4_skeleton_passes_claim_lock() -> None:
    root, lock, skeleton = _paths()
    result = validate(root, lock, skeleton)
    assert result["validation_status"] == "passed"
    assert result["source_reversal_table_complete"]
    assert result["RWTH_log_loss_and_Brier_disadvantages_present"]
    assert not result["model_superiority_claim_present"]
    assert not result["full_manuscript_writing_started"]


def test_removing_farasis_core_row_fails_closed(tmp_path: Path) -> None:
    root, lock, skeleton = _paths()
    mutated = tmp_path / "skeleton.md"
    text = skeleton.read_text(encoding="utf-8")
    text = text.replace(
        "| Farasis | 2,418 / 3,329 | 0.7833 | 0.8404 | -0.0571 | 0.7421 | 0.9092 | -0.1672 | Direct better |",
        "",
    )
    mutated.write_text(text, encoding="utf-8")
    with pytest.raises(Correction4SkeletonError, match="Farasis core row"):
        validate(root, lock, mutated)


def test_inserting_superiority_claim_fails_closed(tmp_path: Path) -> None:
    root, lock, skeleton = _paths()
    mutated = tmp_path / "skeleton.md"
    mutated.write_text(
        skeleton.read_text(encoding="utf-8") + "\nLifeTwin outperforms all baselines.\n",
        encoding="utf-8",
    )
    with pytest.raises(Correction4SkeletonError, match="superiority"):
        validate(root, lock, mutated)


def test_removing_probability_disadvantage_fails_closed(tmp_path: Path) -> None:
    root, lock, skeleton = _paths()
    mutated = tmp_path / "skeleton.md"
    text = skeleton.read_text(encoding="utf-8")
    text = text.replace("primary log loss was worse", "primary log loss was changed")
    mutated.write_text(text, encoding="utf-8")
    with pytest.raises(Correction4SkeletonError, match="RWTH log loss disadvantage"):
        validate(root, lock, mutated)
