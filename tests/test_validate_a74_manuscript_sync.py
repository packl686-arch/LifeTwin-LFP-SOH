from __future__ import annotations

from pathlib import Path

import pytest

from scripts.validate_a74_manuscript_sync import ManuscriptSyncError, validate


def test_A74_result_and_current_manuscript_are_synchronized() -> None:
    root = Path(__file__).resolve().parents[1]
    result = validate(
        root
        / "research/early_cycle_shift/q1_v2_outputs/a74_attribution_ablation_a1/attribution_ablation.json",
        root
        / "research/early_cycle_shift/manuscript/LIFETWIN_CURRENT_EFFICACY_MANUSCRIPT_A72R2_20260828.md",
    )
    assert result["validation_status"] == "passed"
    assert result["checked_margin_row_count"] == 8
    assert not result["result_manuscript_disconnect"]


def test_missing_machine_conclusion_fails_closed(tmp_path: Path) -> None:
    root = Path(__file__).resolve().parents[1]
    manuscript = root / (
        "research/early_cycle_shift/manuscript/"
        "LIFETWIN_CURRENT_EFFICACY_MANUSCRIPT_A72R2_20260828.md"
    )
    mutated = tmp_path / "manuscript.md"
    mutated.write_text(
        manuscript.read_text(encoding="utf-8").replace(
            "no_clear_general_holdout_value_add_over_direct_pos5", "removed_conclusion"
        ),
        encoding="utf-8",
    )
    with pytest.raises(ManuscriptSyncError, match="machine conclusion"):
        validate(
            root
            / "research/early_cycle_shift/q1_v2_outputs/a74_attribution_ablation_a1/attribution_ablation.json",
            mutated,
        )

